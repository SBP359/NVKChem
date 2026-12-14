"""Molecular graph model, RDKit bridge, lone-pair solver, and bounding boxes.

This module defines the core chemical primitives (:class:`Atom`, :class:`Bond`,
:class:`LonePair`, and :class:`Molecule`) supporting skeletal, condensed, and
full Lewis structures, superatom/R-group labels, 3D stereochemical bonds,
mechanistic forming/cleaving/dative bonds, automatic lone-pair and formal-charge
placement, and RDKit SMILES/SMARTS 2D coordinate generation with a built-in
pure-Python fallback when RDKit is not installed.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
import math
import re
from typing import Literal, Sequence

from nvkchem.core.geometry import BBox, Vec2, find_widest_angular_slots

ACS_BOND_LENGTH: float = 36.0

BondType = Literal[
    "single",
    "double",
    "triple",
    "aromatic",
    "wedge",
    "hash",
    "wavy",
    "dashed",
    "dotted",
    "dative",
    "hydrogen",
]
StructureMode = Literal["skeletal", "condensed", "lewis"]
ChargeStyle = Literal["circled", "plain"]


def estimate_formula_dimensions(text: str, font_size: float = 14.0) -> tuple[float, float]:
    """Estimate rendered width and height of a chemical label in SVG units.

    Accounts for narrower subscript/superscript characters and multi-character
    superatoms such as ``(R2N)3P=O`` or ``H3C``.

    Args:
        text: Chemical label string.
        font_size: Base font size in SVG px/pt.

    Returns:
        Tuple ``(width, height)`` in SVG units.
    """
    if not text:
        return (0.0, 0.0)
    width = 0.0
    for ch in text:
        if ch.isdigit() or ch in "+-‡":
            width += font_size * 0.48
        elif ch in "()[]":
            width += font_size * 0.36
        elif ch in "ilIj1":
            width += font_size * 0.34
        elif ch in "MW":
            width += font_size * 0.85
        elif ch.isupper():
            width += font_size * 0.68
        else:
            width += font_size * 0.56
    return (max(width, font_size * 0.65), font_size * 1.15)


@dataclass
class LonePair:
    """Explicit electron pair rendered as two dots around a heteroatom.

    Args:
        angle_deg: Optional manual placement angle in degrees (SVG coordinates:
            0 = right, 90 = down, -90 = up, 180 = left). ``None`` invokes the
            automatic widest-gap angular slot solver.
        color: Optional override color (hex or CSS color).
        id: Optional identifier for referencing from curved arrows.
    """

    angle_deg: float | None = None
    color: str | None = None
    id: str | None = None


@dataclass
class Atom:
    """A single atom or superatom/R-group node in a :class:`Molecule`.

    Args:
        index: Zero-based index within the parent molecule.
        symbol: Element symbol or superatom string (e.g., ``"C"``, ``"O"``,
            ``"NR2"``, ``"R2N"``, ``"(R2N)3P=O"``, ``"Cl3SiO"``).
        pos: 2D position in local molecule coordinates (SVG units).
        charge: Integer formal charge (e.g., ``+1``, ``-1``, ``0``).
        charge_style: ``"circled"`` for ``⊕``/``⊖`` or ``"plain"`` for ``+``/``-``.
        charge_angle_deg: Optional manual angle in degrees for formal charge placement.
        charge_color: Optional color override for the formal charge symbol.
        lone_pairs: List of explicit :class:`LonePair` objects on this atom.
        color: Optional color override for the atom label.
        show_label: Explicit visibility override. ``None`` uses the parent
            molecule's ``mode`` rules (hides neutral internal carbons in skeletal mode).
        explicit_h: Count of implicit/attached hydrogens to display inline
            (e.g., ``2`` on ``N`` renders as ``NH2`` or ``H2N``).
        radical: Whether to render a single radical electron dot.
        label_align: Horizontal text alignment hint for multi-char labels.
    """

    index: int
    symbol: str
    pos: Vec2
    charge: int = 0
    charge_style: ChargeStyle = "circled"
    charge_angle_deg: float | None = None
    charge_color: str | None = None
    lone_pairs: list[LonePair] = field(default_factory=list)
    color: str | None = None
    show_label: bool | None = None
    explicit_h: int = 0
    radical: bool = False
    partial_charge: str | None = None
    partial_charge_angle_deg: float | None = None
    label_align: Literal["auto", "left", "right", "center"] = "auto"

    def formatted_label(self, mode: StructureMode = "skeletal", neighbor_dx: float = 0.0) -> str:
        """Compute the displayed chemical text for this atom.

        Args:
            mode: Parent molecule structure mode.
            neighbor_dx: Mean x-offset of bonded neighbors (used to flip
                ``CH3`` to ``H3C`` when bonded to the right).

        Returns:
            Display string, or ``""`` if the atom is an unlabeled skeletal carbon.
        """
        is_plain_carbon = self.symbol == "C"
        visible = self.show_label
        if visible is None:
            if mode in ("lewis", "condensed"):
                visible = True
            else:
                visible = (
                    not is_plain_carbon
                    or self.charge != 0
                    or self.radical
                    or len(self.lone_pairs) > 0
                )
        if not visible:
            return ""

        if self.explicit_h <= 0:
            return self.symbol

        h_str = "H" if self.explicit_h == 1 else f"H{self.explicit_h}"
        if neighbor_dx > 4.0 and self.symbol in ("C", "N", "O", "S", "P"):
            return f"{h_str}{self.symbol}"
        return f"{self.symbol}{h_str}"


@dataclass
class Bond:
    """A chemical bond or mechanistic interaction connecting two atoms.

    Args:
        index: Zero-based index within the parent molecule.
        a1: Index of the starting atom (narrow end for wedges/hashes).
        a2: Index of the ending atom (wide end for wedges/hashes).
        bond_type: Visual bond style (single, double, triple, wedge, hash,
            wavy, dashed, dotted, dative, hydrogen).
        double_side: Side offset for double bonds (``"auto"`` places the second
            line inside rings or centered for acyclic double bonds).
        color: Optional color override for this bond.
        label: Optional short text label placed beside the bond midpoint.
    """

    index: int
    a1: int
    a2: int
    bond_type: BondType = "single"
    double_side: Literal["auto", "left", "right", "center"] = "auto"
    color: str | None = None
    label: str | None = None


@dataclass(frozen=True, slots=True)
class ResolvedLonePair:
    """World-space resolved geometry for a single lone pair."""

    atom_index: int
    lp_index: int
    center: Vec2
    dot1: Vec2
    dot2: Vec2
    normal: Vec2
    color: str | None
    id: str | None = None


@dataclass(frozen=True, slots=True)
class ResolvedCharge:
    """World-space resolved geometry for a formal charge badge."""

    atom_index: int
    center: Vec2
    charge: int
    style: ChargeStyle
    color: str | None


class Molecule:
    """2D chemical structure graph with coordinates, stereochemistry, and annotations.

    Supports manual construction, RDKit SMILES/SMARTS import (with pure-Python
    fallback), rigid-body transforms, ring-aware double-bond placement, automatic
    lone-pair/charge slot finding, and exact visual bounding-box computation.

    Args:
        name: Unique identifier for referencing this molecule in layouts and arrows.
        mode: Rendering mode (``"skeletal"``, ``"condensed"``, or ``"lewis"``).
        annotation: Optional text label positioned cleanly below or above the molecule.
        annotation_pos: ``"below"`` or ``"above"``.
        annotation_color: Optional CSS/hex color for the annotation text.

    Example:
        >>> mol = Molecule("water", mode="lewis")
        >>> o = mol.add_atom("O", 0, 0, color="#C62828")
        >>> h1 = mol.add_atom("H", -28, 18)
        >>> h2 = mol.add_atom("H", 28, 18)
        >>> mol.add_bond(o, h1)
        0
        >>> mol.add_bond(o, h2)
        1
        >>> mol.add_lone_pair(o, count=2, color="#C62828")
        [0, 1]
    """

    def __init__(
        self,
        name: str = "mol",
        *,
        mode: StructureMode = "skeletal",
        annotation: str | None = None,
        annotation_pos: Literal["below", "above"] = "below",
        annotation_color: str | None = None,
    ) -> None:
        self.name: str = name
        self.mode: StructureMode = mode
        self.atoms: list[Atom] = []
        self.bonds: list[Bond] = []
        self.annotation: str | None = annotation
        self.annotation_pos: Literal["below", "above"] = annotation_pos
        self.annotation_color: str | None = annotation_color

    def add_atom(
        self,
        symbol: str,
        x: float,
        y: float,
        *,
        charge: int = 0,
        charge_style: ChargeStyle = "circled",
        charge_angle_deg: float | None = None,
        charge_color: str | None = None,
        color: str | None = None,
        show_label: bool | None = None,
        explicit_h: int = 0,
        radical: bool = False,
        partial_charge: str | None = None,
        partial_charge_angle_deg: float | None = None,
        lone_pairs: int = 0,
        lone_pair_color: str | None = None,
    ) -> int:
        """Add an atom or superatom node and return its zero-based index."""
        idx = len(self.atoms)
        lps = [LonePair(color=lone_pair_color) for _ in range(lone_pairs)]
        self.atoms.append(
            Atom(
                index=idx,
                symbol=symbol,
                pos=Vec2(float(x), float(y)),
                charge=charge,
                charge_style=charge_style,
                charge_angle_deg=charge_angle_deg,
                charge_color=charge_color,
                lone_pairs=lps,
                color=color,
                show_label=show_label,
                explicit_h=explicit_h,
                radical=radical,
                partial_charge=partial_charge,
                partial_charge_angle_deg=partial_charge_angle_deg,
            )
        )
        return idx

    def add_bond(
        self,
        a1: int,
        a2: int,
        bond_type: BondType = "single",
        *,
        double_side: Literal["auto", "left", "right", "center"] = "auto",
        color: str | None = None,
        label: str | None = None,
    ) -> int:
        """Add a bond between atom indices ``a1`` and ``a2`` and return its index."""
        if not (0 <= a1 < len(self.atoms)) or not (0 <= a2 < len(self.atoms)):
            raise IndexError(f"Bond atom indices ({a1}, {a2}) out of range for {len(self.atoms)} atoms.")
        idx = len(self.bonds)
        self.bonds.append(
            Bond(
                index=idx,
                a1=a1,
                a2=a2,
                bond_type=bond_type,
                double_side=double_side,
                color=color,
                label=label,
            )
        )
        return idx

    def add_lone_pair(
        self,
        atom_idx: int,
        count: int = 1,
        *,
        angle_deg: float | None = None,
        color: str | None = None,
        lp_id: str | None = None,
    ) -> list[int]:
        """Attach one or more lone pairs to ``atom_idx`` and return their local indices."""
        atom = self.atoms[atom_idx]
        created: list[int] = []
        for i in range(count):
            local_idx = len(atom.lone_pairs)
            atom.lone_pairs.append(
                LonePair(
                    angle_deg=angle_deg if count == 1 else None,
                    color=color,
                    id=lp_id if count == 1 else (f"{lp_id}_{i}" if lp_id else None),
                )
            )
            created.append(local_idx)
        return created

    def set_atom_pos(self, atom_idx: int, x: float, y: float) -> Molecule:
        """Manually override the 2D coordinates of ``atom_idx``."""
        self.atoms[atom_idx].pos = Vec2(float(x), float(y))
        return self

    def set_atom_color(self, atom_idx: int, color: str) -> Molecule:
        """Set semantic color for ``atom_idx``."""
        self.atoms[atom_idx].color = color
        return self

    def set_bond_color(self, bond_idx: int, color: str) -> Molecule:
        """Set semantic color for ``bond_idx``."""
        self.bonds[bond_idx].color = color
        return self

    def translate(self, dx: float, dy: float) -> Molecule:
        """Translate all atom coordinates by ``(dx, dy)`` in place."""
        delta = Vec2(dx, dy)
        for atom in self.atoms:
            atom.pos = atom.pos + delta
        return self

    def center_at_origin(self) -> Molecule:
        """Shift coordinates so the molecule's geometric center sits at ``(0, 0)``."""
        if not self.atoms:
            return self
        bb = self.bounding_box(include_annotations=False)
        c = bb.center
        return self.translate(-c.x, -c.y)

    def rotate(self, angle_deg: float, origin: Vec2 | None = None) -> Molecule:
        """Rotate all atoms by ``angle_deg`` degrees clockwise around ``origin``."""
        if not self.atoms:
            return self
        pivot = origin if origin is not None else self.bounding_box(include_annotations=False).center
        rad = math.radians(angle_deg)
        for atom in self.atoms:
            atom.pos = pivot + (atom.pos - pivot).rotate(rad)
            for lp in atom.lone_pairs:
                if lp.angle_deg is not None:
                    lp.angle_deg = (lp.angle_deg + angle_deg) % 360.0
            if atom.charge_angle_deg is not None:
                atom.charge_angle_deg = (atom.charge_angle_deg + angle_deg) % 360.0
        return self

    def mirror_x(self) -> Molecule:
        """Mirror the molecule horizontally across its center x-axis."""
        if not self.atoms:
            return self
        cx = self.bounding_box(include_annotations=False).center.x
        for atom in self.atoms:
            atom.pos = Vec2(2.0 * cx - atom.pos.x, atom.pos.y)
            for lp in atom.lone_pairs:
                if lp.angle_deg is not None:
                    lp.angle_deg = (180.0 - lp.angle_deg) % 360.0
            if atom.charge_angle_deg is not None:
                atom.charge_angle_deg = (180.0 - atom.charge_angle_deg) % 360.0
        return self

    def mirror_y(self) -> Molecule:
        """Mirror the molecule vertically across its center y-axis."""
        if not self.atoms:
            return self
        cy = self.bounding_box(include_annotations=False).center.y
        for atom in self.atoms:
            atom.pos = Vec2(atom.pos.x, 2.0 * cy - atom.pos.y)
            for lp in atom.lone_pairs:
                if lp.angle_deg is not None:
                    lp.angle_deg = (-lp.angle_deg) % 360.0
            if atom.charge_angle_deg is not None:
                atom.charge_angle_deg = (-atom.charge_angle_deg) % 360.0
        return self

    def scale(self, factor: float) -> Molecule:
        """Scale all atom coordinates about the geometric center by ``factor``."""
        if not self.atoms:
            return self
        c = self.bounding_box(include_annotations=False).center
        for atom in self.atoms:
            atom.pos = c + (atom.pos - c) * factor
        return self

    def normalize_bond_length(self, target_length: float = ACS_BOND_LENGTH) -> Molecule:
        """Scale coordinates so the median bond length equals ``target_length``."""
        lengths = [
            self.atoms[b.a1].pos.distance_to(self.atoms[b.a2].pos)
            for b in self.bonds
            if self.atoms[b.a1].pos.distance_to(self.atoms[b.a2].pos) > 1e-6
        ]
        if not lengths:
            return self
        lengths.sort()
        median = lengths[len(lengths) // 2]
        if median > 1e-6:
            self.scale(target_length / median)
        return self

    def copy(self, new_name: str | None = None) -> Molecule:
        """Return a deep copy of this molecule."""
        clone = Molecule(
            name=new_name or self.name,
            mode=self.mode,
            annotation=self.annotation,
            annotation_pos=self.annotation_pos,
            annotation_color=self.annotation_color,
        )
        for a in self.atoms:
            clone.atoms.append(
                Atom(
                    index=a.index,
                    symbol=a.symbol,
                    pos=a.pos,
                    charge=a.charge,
                    charge_style=a.charge_style,
                    charge_angle_deg=a.charge_angle_deg,
                    charge_color=a.charge_color,
                    lone_pairs=[LonePair(lp.angle_deg, lp.color, lp.id) for lp in a.lone_pairs],
                    color=a.color,
                    show_label=a.show_label,
                    explicit_h=a.explicit_h,
                    radical=a.radical,
                    partial_charge=a.partial_charge,
                    partial_charge_angle_deg=a.partial_charge_angle_deg,
                    label_align=a.label_align,
                )
            )
        for b in self.bonds:
            clone.bonds.append(
                Bond(
                    index=b.index,
                    a1=b.a1,
                    a2=b.a2,
                    bond_type=b.bond_type,
                    double_side=b.double_side,
                    color=b.color,
                    label=b.label,
                )
            )
        return clone

    def neighbors(self, atom_idx: int) -> list[int]:
        """Return indices of all atoms bonded to ``atom_idx``."""
        nbrs: list[int] = []
        for b in self.bonds:
            if b.a1 == atom_idx:
                nbrs.append(b.a2)
            elif b.a2 == atom_idx:
                nbrs.append(b.a1)
        return nbrs

    def neighbor_angles(self, atom_idx: int) -> list[float]:
        """Return polar angles (radians) from ``atom_idx`` to each bonded neighbor."""
        origin = self.atoms[atom_idx].pos
        return [(self.atoms[n].pos - origin).angle() for n in self.neighbors(atom_idx)]

    def atom_display_label(self, atom_idx: int) -> str:
        """Return the rendered label string for ``atom_idx``."""
        atom = self.atoms[atom_idx]
        nbrs = self.neighbors(atom_idx)
        mean_dx = (
            sum(self.atoms[n].pos.x - atom.pos.x for n in nbrs) / len(nbrs) if nbrs else 0.0
        )
        return atom.formatted_label(self.mode, neighbor_dx=mean_dx)

    def atom_label_bbox(self, atom_idx: int, font_size: float = 14.0) -> BBox:
        """Return the tight bounding box around an atom's rendered symbol."""
        atom = self.atoms[atom_idx]
        lbl = self.atom_display_label(atom_idx)
        if not lbl:
            return BBox.from_center(atom.pos, 4.0, 4.0)
        w, h = estimate_formula_dimensions(lbl, font_size)
        return BBox.from_center(atom.pos, w + 4.0, h + 2.0)

    def inspect_atoms(self) -> str:
        """Return a human-readable table of atom indices, symbols, coordinates, and bonds."""
        lines = [f"Molecule '{self.name}' ({len(self.atoms)} atoms, {len(self.bonds)} bonds):"]
        for a in self.atoms:
            nbrs = self.neighbors(a.index)
            lines.append(
                f"  [{a.index:>2}] {a.symbol:<10} pos=({a.pos.x:6.1f}, {a.pos.y:6.1f}) "
                f"q={a.charge:+d} lp={len(a.lone_pairs)} nbrs={nbrs}"
            )
        return "\n".join(lines)

    def compute_ring_centers(self) -> dict[tuple[int, int], Vec2]:
        """Map each bond ``(min(a1,a2), max(a1,a2))`` in a 3-8 membered ring to its centroid.

        Used to automatically align double bonds toward the ring interior.
        """
        adj: dict[int, list[int]] = {i: [] for i in range(len(self.atoms))}
        for b in self.bonds:
            adj[b.a1].append(b.a2)
            adj[b.a2].append(b.a1)

        bond_to_center: dict[tuple[int, int], Vec2] = {}
        for b in self.bonds:
            if b.bond_type != "double":
                continue
            # Shortest path from a1 to a2 excluding direct edge (a1, a2)
            queue: deque[tuple[int, list[int]]] = deque([(b.a1, [b.a1])])
            visited: set[int] = {b.a1}
            found_ring: list[int] | None = None
            while queue:
                curr, path = queue.popleft()
                if len(path) >= 8:
                    continue
                for nxt in adj[curr]:
                    if curr == b.a1 and nxt == b.a2:
                        continue
                    if nxt == b.a2:
                        found_ring = path + [nxt]
                        break
                    if nxt not in visited:
                        visited.add(nxt)
                        queue.append((nxt, path + [nxt]))
                if found_ring is not None:
                    break
            if found_ring is not None and 3 <= len(found_ring) <= 8:
                cx = sum(self.atoms[i].pos.x for i in found_ring) / len(found_ring)
                cy = sum(self.atoms[i].pos.y for i in found_ring) / len(found_ring)
                key = (min(b.a1, b.a2), max(b.a1, b.a2))
                bond_to_center[key] = Vec2(cx, cy)
        return bond_to_center

    def resolve_lone_pairs(
        self,
        *,
        offset: float = 13.0,
        dot_spacing: float = 4.4,
        font_size: float = 14.0,
    ) -> list[ResolvedLonePair]:
        """Compute collision-free world coordinates for every lone pair in the molecule."""
        resolved: list[ResolvedLonePair] = []
        for atom in self.atoms:
            if not atom.lone_pairs:
                continue
            bond_angles = self.neighbor_angles(atom.index)
            manual_angles: dict[int, float] = {}
            auto_indices: list[int] = []
            for idx, lp in enumerate(atom.lone_pairs):
                if lp.angle_deg is not None:
                    manual_angles[idx] = math.radians(lp.angle_deg)
                else:
                    auto_indices.append(idx)

            occupied = list(bond_angles) + list(manual_angles.values())
            auto_angles = find_widest_angular_slots(occupied, count=len(auto_indices))
            angle_map = dict(manual_angles)
            for idx, ang in zip(auto_indices, auto_angles):
                angle_map[idx] = ang

            lbl = self.atom_display_label(atom.index)
            w, h = estimate_formula_dimensions(lbl, font_size) if lbl else (0.0, 0.0)
            rad_x = max(offset, w * 0.5 + 5.5)
            rad_y = max(offset, h * 0.5 + 5.5)

            for idx, lp in enumerate(atom.lone_pairs):
                ang = angle_map[idx]
                normal = Vec2(math.cos(ang), math.sin(ang))
                # Elliptical clearance around multi-character labels
                center = Vec2(atom.pos.x + normal.x * rad_x, atom.pos.y + normal.y * rad_y)
                tangent = normal.perp_left() * (dot_spacing * 0.5)
                resolved.append(
                    ResolvedLonePair(
                        atom_index=atom.index,
                        lp_index=idx,
                        center=center,
                        dot1=center - tangent,
                        dot2=center + tangent,
                        normal=normal,
                        color=lp.color or atom.color,
                        id=lp.id,
                    )
                )
        return resolved

    def resolve_charges(
        self,
        *,
        offset: float = 15.0,
        font_size: float = 14.0,
    ) -> list[ResolvedCharge]:
        """Compute collision-free positions for all formal charges, avoiding bonds and lone pairs."""
        lps = self.resolve_lone_pairs(font_size=font_size)
        lp_angles_by_atom: dict[int, list[float]] = {}
        for rlp in lps:
            lp_angles_by_atom.setdefault(rlp.atom_index, []).append(rlp.normal.angle())

        resolved: list[ResolvedCharge] = []
        for atom in self.atoms:
            if atom.charge == 0:
                continue
            if atom.charge_angle_deg is not None:
                ang = math.radians(atom.charge_angle_deg)
            else:
                occupied = self.neighbor_angles(atom.index) + lp_angles_by_atom.get(atom.index, [])
                # Prefer upper-right (-45 deg) when unobstructed
                slots = find_widest_angular_slots(occupied, count=1, preferred_angle=-math.pi / 4.0)
                ang = slots[0]
            lbl = self.atom_display_label(atom.index)
            w, h = estimate_formula_dimensions(lbl, font_size) if lbl else (0.0, 0.0)
            rx = max(offset, w * 0.5 + 7.5)
            ry = max(offset, h * 0.5 + 7.5)
            center = Vec2(atom.pos.x + math.cos(ang) * rx, atom.pos.y + math.sin(ang) * ry)
            resolved.append(
                ResolvedCharge(
                    atom_index=atom.index,
                    center=center,
                    charge=atom.charge,
                    style=atom.charge_style,
                    color=atom.charge_color or atom.color,
                )
            )
        return resolved

    def anchor_point(
        self,
        kind: Literal["atom", "lone_pair", "bond"],
        index: int,
        lp_index: int = 0,
        font_size: float = 14.0,
    ) -> tuple[Vec2, Vec2 | None]:
        """Resolve an anchor target (atom, lone pair, or bond midpoint) to ``(pos, normal)``."""
        if kind == "atom":
            atom = self.atoms[index]
            occ = self.neighbor_angles(index)
            slots = find_widest_angular_slots(occ, count=1)
            norm = Vec2.from_polar(1.0, slots[0]) if slots else Vec2(0.0, -1.0)
            return (atom.pos, norm)
        if kind == "lone_pair":
            lps = [lp for lp in self.resolve_lone_pairs(font_size=font_size) if lp.atom_index == index]
            if lp_index < len(lps):
                return (lps[lp_index].center, lps[lp_index].normal)
            return (self.atoms[index].pos, Vec2(0.0, -1.0))
        if kind == "bond":
            b = self.bonds[index]
            p1 = self.atoms[b.a1].pos
            p2 = self.atoms[b.a2].pos
            mid = p1.lerp(p2, 0.5)
            normal = (p2 - p1).normalized().perp_left()
            return (mid, normal)
        raise ValueError(f"Unknown anchor kind: {kind!r}")

    def obstacle_boxes(self, font_size: float = 14.0) -> list[BBox]:
        """Return bounding boxes of all atoms, bonds, lone pairs, and charges for arrow routing."""
        boxes: list[BBox] = []
        for a in self.atoms:
            boxes.append(self.atom_label_bbox(a.index, font_size=font_size))
        for b in self.bonds:
            p1 = self.atoms[b.a1].pos
            p2 = self.atoms[b.a2].pos
            # Approximate bond with 3 tight boxes along its interior
            for frac in (0.3, 0.5, 0.7):
                boxes.append(BBox.from_center(p1.lerp(p2, frac), 6.0, 6.0))
        for lp in self.resolve_lone_pairs(font_size=font_size):
            boxes.append(BBox.from_center(lp.center, 8.0, 8.0))
        for ch in self.resolve_charges(font_size=font_size):
            boxes.append(BBox.from_center(ch.center, 14.0, 14.0))
        return boxes

    def bounding_box(
        self,
        *,
        include_annotations: bool = True,
        font_size: float = 14.0,
        annotation_font_size: float = 12.0,
    ) -> BBox:
        """Compute the exact visual bounding box of this molecule."""
        boxes: list[BBox] = []
        for a in self.atoms:
            boxes.append(self.atom_label_bbox(a.index, font_size=font_size))
        for lp in self.resolve_lone_pairs(font_size=font_size):
            boxes.append(BBox.from_center(lp.center, 9.0, 9.0))
        for ch in self.resolve_charges(font_size=font_size):
            boxes.append(BBox.from_center(ch.center, 15.0, 15.0))
        if not boxes:
            return BBox(0.0, 0.0, 0.0, 0.0)
        core_bb = BBox.merge(boxes)
        if include_annotations and self.annotation:
            aw, ah = estimate_formula_dimensions(self.annotation, annotation_font_size)
            cx = core_bb.center.x
            if self.annotation_pos == "below":
                ann_bb = BBox(cx - aw * 0.5, core_bb.ymax + 6.0, cx + aw * 0.5, core_bb.ymax + 6.0 + ah)
            else:
                ann_bb = BBox(cx - aw * 0.5, core_bb.ymin - 6.0 - ah, cx + aw * 0.5, core_bb.ymin - 6.0)
            core_bb = core_bb.union(ann_bb)
        return core_bb

    @classmethod
    def from_smiles(
        cls,
        smiles: str,
        *,
        name: str = "mol",
        mode: StructureMode = "skeletal",
        bond_length: float = ACS_BOND_LENGTH,
        annotation: str | None = None,
        annotation_pos: Literal["below", "above"] = "below",
        annotation_color: str | None = None,
    ) -> Molecule:
        """Construct a 2D :class:`Molecule` from a SMILES or SMARTS string.

        Uses RDKit (``rdkit.Chem.AllChem.Compute2DCoords``) when available and
        normalizes median bond lengths to ``bond_length`` (ACS 1996 default: 36.0).
        Falls back to a built-in pure-Python SMILES parser and 2D layout engine
        when RDKit is not installed.

        Args:
            smiles: Valid SMILES string (e.g., ``"CC(=O)O"``, ``"c1ccccc1"``).
            name: Molecule identifier.
            mode: Display mode (``"skeletal"``, ``"condensed"``, ``"lewis"``).
            bond_length: Target uniform bond length in SVG units.
            annotation: Optional species label placed below/above the molecule.
            annotation_pos: ``"below"`` or ``"above"``.
            annotation_color: Optional annotation color.

        Returns:
            A centered, normalized :class:`Molecule`.
        """
        try:
            from rdkit import Chem  # type: ignore[import-not-found]
            from rdkit.Chem import AllChem  # type: ignore[import-not-found]

            rd_mol = Chem.MolFromSmiles(smiles)
            if rd_mol is None:
                rd_mol = Chem.MolFromSmarts(smiles)
            if rd_mol is None:
                raise ValueError(f"RDKit could not parse SMILES/SMARTS: {smiles!r}")
            # Kekulize aromatic rings so standard Kekule structures (e.g. benzene,
            # nitrobenzene, phenol) receive true alternating single/double bonds;
            # any remaining non-kekulizable aromatic bond maps to "aromatic" (never "double").
            try:
                Chem.Kekulize(rd_mol, clearAromaticFlags=False)
            except Exception:
                pass
            AllChem.Compute2DCoords(rd_mol)
            conf = rd_mol.GetConformer()
            mol = cls(
                name=name,
                mode=mode,
                annotation=annotation,
                annotation_pos=annotation_pos,
                annotation_color=annotation_color,
            )
            for idx, rd_atom in enumerate(rd_mol.GetAtoms()):
                pt = conf.GetAtomPosition(idx)
                sym = rd_atom.GetSymbol()
                q = rd_atom.GetFormalCharge()
                h_count = rd_atom.GetTotalNumHs() if sym != "C" or mode == "condensed" else 0
                mol.add_atom(
                    sym,
                    pt.x * bond_length,
                    -pt.y * bond_length,
                    charge=q,
                    explicit_h=h_count,
                )
            bond_map = {
                Chem.BondType.SINGLE: "single",
                Chem.BondType.DOUBLE: "double",
                Chem.BondType.TRIPLE: "triple",
                Chem.BondType.AROMATIC: "aromatic",
            }
            for rd_bond in rd_mol.GetBonds():
                bt: BondType = bond_map.get(rd_bond.GetBondType(), "single")  # type: ignore[assignment]
                mol.add_bond(rd_bond.GetBeginAtomIdx(), rd_bond.GetEndAtomIdx(), bt)
            mol.normalize_bond_length(bond_length)
            mol.center_at_origin()
            return mol
        except ImportError:
            return _parse_smiles_fallback(
                smiles,
                name=name,
                mode=mode,
                bond_length=bond_length,
                annotation=annotation,
                annotation_pos=annotation_pos,
                annotation_color=annotation_color,
            )


# ---------------------------------------------------------------------------
# Pure-Python SMILES Parser & 2D Coordinate Generator (RDKit-free fallback)
# ---------------------------------------------------------------------------

_SMILES_TOKEN_RE = re.compile(
    r"(\[[^\]]+\]|Br|Cl|Si|Se|[BCNOPSFIbcnops]|[=#\-/\\().]|%\d\d|\d)"
)


_VALID_ELEMENTS: frozenset[str] = frozenset({
    "H", "D", "He", "Li", "Be", "B", "C", "N", "O", "F", "Ne",
    "Na", "Mg", "Al", "Si", "P", "S", "Cl", "Ar", "K", "Ca",
    "Sc", "Ti", "V", "Cr", "Mn", "Fe", "Co", "Ni", "Cu", "Zn",
    "Ga", "Ge", "As", "Se", "Br", "Kr", "Rb", "Sr", "Y", "Zr",
    "Nb", "Mo", "Tc", "Ru", "Rh", "Pd", "Ag", "Cd", "In", "Sn",
    "Sb", "Te", "I", "Xe", "Cs", "Ba", "La", "Ce", "Pr", "Nd",
    "Pm", "Sm", "Eu", "Gd", "Tb", "Dy", "Ho", "Er", "Tm", "Yb",
    "Lu", "Hf", "Ta", "W", "Re", "Os", "Ir", "Pt", "Au", "Hg",
    "Tl", "Pb", "Bi", "Po", "At", "Rn", "Fr", "Ra", "Ac", "Th",
    "Pa", "U", "Np", "Pu", "Am", "Cm", "Bk", "Cf", "Es", "Fm",
    "Md", "No", "Lr", "Rf", "Db", "Sg", "Bh", "Hs", "Mt", "Ds",
    "Rg", "Cn", "Nh", "Fl", "Mc", "Lv", "Ts", "Og",
})


def _parse_bracket_atom(token: str) -> tuple[str, int, int]:
    """Parse ``[NH3+]`` or ``[O-]`` into ``(symbol, charge, explicit_h)``."""
    inner = token[1:-1]
    sym_match = re.match(r"\d*([A-Z][a-z]?|[a-z])", inner)
    if not sym_match:
        raise ValueError(f"Invalid bracket atom {token!r}: missing element symbol.")
    symbol = sym_match.group(1).capitalize()
    if symbol not in _VALID_ELEMENTS:
        raise ValueError(f"Unknown element symbol {symbol!r} in bracket atom {token!r}.")
    rest = inner[sym_match.end() :] if sym_match else ""
    h_match = re.search(r"H(\d*)", rest)
    explicit_h = 0
    if h_match:
        explicit_h = int(h_match.group(1)) if h_match.group(1) else 1
    charge = 0
    q_match = re.search(r"([+-])(\d*)", rest)
    if q_match:
        sign = 1 if q_match.group(1) == "+" else -1
        mag = int(q_match.group(2)) if q_match.group(2) else 1
        charge = sign * mag
    return (symbol, charge, explicit_h)


def _parse_smiles_fallback(
    smiles: str,
    *,
    name: str,
    mode: StructureMode,
    bond_length: float,
    annotation: str | None,
    annotation_pos: Literal["below", "above"],
    annotation_color: str | None,
) -> Molecule:
    """Lightweight pure-Python SMILES parser + deterministic 2D coordinate layout."""
    cleaned = smiles.strip()
    if not cleaned:
        raise ValueError(f"Empty SMILES string: {smiles!r}")
    tokens = _SMILES_TOKEN_RE.findall(cleaned)
    if not tokens or "".join(tokens) != cleaned:
        raise ValueError(f"Invalid or unsupported syntax in SMILES string: {smiles!r}")

    atoms_meta: list[tuple[str, int, int, bool]] = []  # (symbol, charge, explicit_h, is_bracketed)
    bonds_meta: list[tuple[int, int, BondType]] = []
    stack: list[int] = []
    ring_open: dict[str, tuple[int, BondType | None]] = {}
    prev_atom: int | None = None
    pending_bond: BondType | None = None
    aromatic_flags: list[bool] = []

    for tok in tokens:
        if tok == ".":
            if pending_bond is not None:
                raise ValueError(f"Dangling bond before '.' in SMILES: {smiles!r}")
            prev_atom = None
            pending_bond = None
        elif tok == "(":
            if prev_atom is None:
                raise ValueError(f"Branch '(' without preceding atom in SMILES: {smiles!r}")
            stack.append(prev_atom)
        elif tok == ")":
            if not stack:
                raise ValueError(f"Unmatched closing ')' in SMILES: {smiles!r}")
            if pending_bond is not None:
                raise ValueError(f"Dangling bond before ')' in SMILES: {smiles!r}")
            prev_atom = stack.pop()
        elif tok in ("=", "#", "-", "/", "\\"):
            if prev_atom is None or pending_bond is not None:
                raise ValueError(f"Unexpected bond symbol {tok!r} in SMILES: {smiles!r}")
            if tok == "=":
                pending_bond = "double"
            elif tok == "#":
                pending_bond = "triple"
            else:
                pending_bond = "single"
        elif tok.isdigit() or tok.startswith("%"):
            if prev_atom is None:
                raise ValueError(f"Ring closure {tok!r} without preceding atom in SMILES: {smiles!r}")
            if tok in ring_open:
                other_idx, open_bt = ring_open.pop(tok)
                if other_idx == prev_atom:
                    raise ValueError(f"Self-loop ring closure {tok!r} in SMILES: {smiles!r}")
                if pending_bond is not None:
                    bt = pending_bond
                elif open_bt is not None:
                    bt = open_bt
                elif aromatic_flags[other_idx] and aromatic_flags[prev_atom]:
                    bt = "aromatic"
                else:
                    bt = "single"
                bonds_meta.append((other_idx, prev_atom, bt))
                pending_bond = None
            else:
                ring_open[tok] = (prev_atom, pending_bond)
                pending_bond = None
        else:
            is_bracketed = tok.startswith("[")
            if is_bracketed:
                inner = tok[1:-1]
                if not inner or not re.match(r"^\d*(?:[A-Z][a-z]?|[a-z])", inner):
                    raise ValueError(f"Invalid bracket atom {tok!r} in SMILES: {smiles!r}")
                is_arom = bool(re.match(r"^\d*[a-z]", inner))
                sym, q, eh = _parse_bracket_atom(tok)
            else:
                is_arom = tok.islower()
                sym, q, eh = tok.capitalize(), 0, 0
            idx = len(atoms_meta)
            atoms_meta.append((sym, q, eh, is_bracketed))
            aromatic_flags.append(is_arom)
            if prev_atom is not None:
                if pending_bond is not None:
                    bt = pending_bond
                elif is_arom and aromatic_flags[prev_atom]:
                    bt = "aromatic"
                else:
                    bt = "single"
                bonds_meta.append((prev_atom, idx, bt))
            prev_atom = idx
            pending_bond = None

    if stack:
        raise ValueError(f"Unclosed parenthesis '(' in SMILES: {smiles!r}")
    if ring_open:
        raise ValueError(
            f"Unclosed ring closure(s) {sorted(ring_open.keys())} in SMILES: {smiles!r}"
        )
    if pending_bond is not None:
        raise ValueError(f"Trailing bond symbol at end of SMILES: {smiles!r}")
    if not atoms_meta:
        raise ValueError(f"No atoms found in SMILES: {smiles!r}")



    # Lay out 2D coordinates cleanly: detect ring cycles first, then BFS branches
    n = len(atoms_meta)
    adj: dict[int, list[int]] = {i: [] for i in range(n)}
    for u, v, _ in bonds_meta:
        adj[u].append(v)
        adj[v].append(u)

    # Issue 2: Count connected components and cyclomatic ring count (E - V + C).
    # Multi-ring systems (fused rings like naphthalene, linked rings like biphenyl)
    # require RDKit's 2D coordinate solver rather than a single-polygon fallback.
    comp_seen: set[int] = set()
    n_components = 0
    for i in range(n):
        if i not in comp_seen:
            n_components += 1
            q_c: deque[int] = deque([i])
            comp_seen.add(i)
            while q_c:
                cur = q_c.popleft()
                for nb in adj[cur]:
                    if nb not in comp_seen:
                        comp_seen.add(nb)
                        q_c.append(nb)
    n_rings = len(bonds_meta) - n + n_components
    if n_rings > 1:
        raise ValueError(
            f"Multi-ring SMILES ({n_rings} rings, e.g. fused or linked rings) cannot be laid out "
            f"reliably without RDKit: {smiles!r}. Install RDKit with: pip install 'nvkchem[rdkit]'."
        )

    # Issue 3: Kekulize aromatic rings (benzene, pyridine, pyrrole, furan, imidazole, etc.)
    # Heteroatoms contributing a lone pair to the aromatic sextet (o, s, [nH], [c-])
    # take two single bonds; remaining sp2 aromatic ring atoms receive alternating
    # double/single Kekule bonds via maximum matching on the aromatic subgraph.
    arom_edges = [idx for idx, (_, _, bt) in enumerate(bonds_meta) if bt == "aromatic"]
    if arom_edges:
        # Determine which aromatic atoms can participate in an aromatic double bond
        can_double: set[int] = set()
        for idx, (sym, q, eh, _is_b) in enumerate(atoms_meta):
            if not aromatic_flags[idx]:
                continue
            if sym in ("O", "S") and q == 0:
                continue  # furan/thiophene: lone-pair donor, 2 single bonds only
            if sym == "N" and eh >= 1 and q == 0:
                continue  # pyrrole / imidazole [nH]: lone-pair donor, 2 single bonds only
            if sym == "C" and q == -1:
                continue  # cyclopentadienyl-type anion
            # Skip atoms that already have an exocyclic double bond (e.g. pyridone)
            has_exo_double = any(
                bt == "double" and (u == idx or v == idx) for u, v, bt in bonds_meta
            )
            if not has_exo_double:
                can_double.add(idx)

        # Build adjacency of eligible aromatic edges and find alternating matching
        elig_edges = [
            e_idx for e_idx in arom_edges
            if bonds_meta[e_idx][0] in can_double and bonds_meta[e_idx][1] in can_double
        ]
        # Backtracking maximum matching on the small single-ring aromatic subgraph
        best_match: list[int] = []

        def _match_bt(pos: int, used: set[int], chosen: list[int]) -> None:
            nonlocal best_match
            if len(chosen) > len(best_match):
                best_match = list(chosen)
            if pos >= len(elig_edges) or len(chosen) + (len(elig_edges) - pos) <= len(best_match):
                return
            e_i = elig_edges[pos]
            u, v, _ = bonds_meta[e_i]
            if u not in used and v not in used:
                used.add(u)
                used.add(v)
                chosen.append(e_i)
                _match_bt(pos + 1, used, chosen)
                chosen.pop()
                used.remove(u)
                used.remove(v)
            _match_bt(pos + 1, used, chosen)

        _match_bt(0, set(), [])
        if best_match and len(best_match) * 2 == len(can_double):
            double_set = set(best_match)
            for e_idx in arom_edges:
                u, v, _ = bonds_meta[e_idx]
                bonds_meta[e_idx] = (u, v, "double" if e_idx in double_set else "single")

    coords: dict[int, Vec2] = {}
    # Check for a primary ring (e.g., 5- or 6-membered) to lay out as regular polygon
    ring_nodes: list[int] = []
    if len(bonds_meta) >= n and n >= 3:
        # Find shortest cycle
        visited_edge: set[tuple[int, int]] = set()
        for u, v, _ in bonds_meta:
            q_bfs: deque[tuple[int, list[int]]] = deque([(u, [u])])
            seen = {u}
            while q_bfs:
                curr, path = q_bfs.popleft()
                if len(path) > 8:
                    continue
                for nxt in adj[curr]:
                    if curr == u and nxt == v:
                        continue
                    if nxt == v:
                        ring_nodes = path + [nxt]
                        break
                    if nxt not in seen:
                        seen.add(nxt)
                        q_bfs.append((nxt, path + [nxt]))
                if ring_nodes:
                    break
            if ring_nodes:
                break
            visited_edge.add((u, v))

    if ring_nodes:
        k = len(ring_nodes)
        radius = bond_length / (2.0 * math.sin(math.pi / k))
        for i, node in enumerate(ring_nodes):
            ang = -math.pi / 2.0 + i * (2.0 * math.pi / k)
            coords[node] = Vec2(radius * math.cos(ang), radius * math.sin(ang))
    elif n > 0:
        coords[0] = Vec2(0.0, 0.0)

    # BFS place remaining unplaced atoms at 120-degree zig-zag or open angles
    bfs_queue: deque[int] = deque(coords.keys())
    step_parity: dict[int, int] = {k: 1 for k in coords}
    while len(coords) < n:
        if not bfs_queue:
            unplaced = next(i for i in range(n) if i not in coords)
            max_x = max((p.x for p in coords.values()), default=0.0)
            coords[unplaced] = Vec2(max_x + bond_length * 2.2, 0.0)
            bfs_queue.append(unplaced)
            step_parity[unplaced] = 1
        curr = bfs_queue.popleft()
        unplaced_nbrs = [nb for nb in adj[curr] if nb not in coords]
        if not unplaced_nbrs:
            continue
        placed_angles = [(coords[nb] - coords[curr]).angle() for nb in adj[curr] if nb in coords]
        if not placed_angles:
            # First atom: place children symmetrically
            base_angles = [
                -math.pi / 6.0 + i * (2.0 * math.pi / max(len(unplaced_nbrs), 3))
                for i in range(len(unplaced_nbrs))
            ]
        elif len(unplaced_nbrs) == 1:
            in_ang = placed_angles[0]
            # Alternate +/- 120 deg for clean zig-zag chain
            par = step_parity.get(curr, 1)
            base_angles = [in_ang + par * (2.0 * math.pi / 3.0)]
            step_parity[unplaced_nbrs[0]] = -par
        else:
            base_angles = find_widest_angular_slots(placed_angles, count=len(unplaced_nbrs))

        for nb, ang in zip(unplaced_nbrs, base_angles):
            coords[nb] = coords[curr] + Vec2.from_polar(bond_length, ang)
            step_parity.setdefault(nb, -step_parity.get(curr, 1))
            bfs_queue.append(nb)

    # Populate Molecule with automatic implicit H on unbracketed organic heteroatoms
    valence_defaults = {"O": 2.0, "N": 3.0, "S": 2.0, "P": 3.0, "F": 1.0, "Cl": 1.0, "Br": 1.0, "I": 1.0}
    bond_order_sum: dict[int, float] = {i: 0.0 for i in range(n)}
    order_val = {"single": 1.0, "double": 2.0, "triple": 3.0, "aromatic": 1.5}
    for u, v, bt in bonds_meta:
        val = order_val.get(bt, 1.0)
        bond_order_sum[u] += val
        bond_order_sum[v] += val

    mol = Molecule(
        name=name,
        mode=mode,
        annotation=annotation,
        annotation_pos=annotation_pos,
        annotation_color=annotation_color,
    )
    for idx, (sym, q, eh, is_bracketed) in enumerate(atoms_meta):
        if not is_bracketed and eh == 0 and sym in valence_defaults and q == 0:
            rem = valence_defaults[sym] - bond_order_sum[idx]
            if rem > 0.5:
                eh = int(round(rem))
        p = coords[idx]
        mol.add_atom(sym, p.x, p.y, charge=q, explicit_h=eh)
    for u, v, bt in bonds_meta:
        mol.add_bond(u, v, bt)
    mol.center_at_origin()
    return mol
