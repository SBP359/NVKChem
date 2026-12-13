"""Zero-coordinate fluent builder API for concise, readable mechanism authoring.

Eliminates manual ``(x, y)`` coordinate math by providing:

* :class:`Mol` — Ring/chain/SMILES builders with semantic atom & bond tags,
  automatic 120°/geminal substituent attachment, and parallel reagent docking.
* :class:`Scheme` — Chainable reaction mechanism builder supporting shorthand
  electron-pushing arrow strings (e.g. ``"pi -> B"``, ``"O.lp0 -> B"``).

Example:
    >>> alkene = Mol.ring(6, double=[(1, 2)], tag_prefix="c").attach("c1", "CH3")
    >>> borane_complex = alkene.dock_parallel("c1", "c2", "H", "BH2", tags=("H", "B"))
"""

from __future__ import annotations

import math
from typing import Literal, Sequence

from nvkchem.core.geometry import Vec2, find_widest_angular_slots
from nvkchem.core.molecule import ACS_BOND_LENGTH, BondType, ChargeStyle, Molecule, StructureMode
from nvkchem.core.geometry import BBox
from nvkchem.core.primitives import (
    HighlightPanel,
    PolygonGlow,
    StepBadge,
    AnchorRef,
    Bracket,
    CurvedArrow,
    ReactionArrow,
    ReactionArrowType,
    Scene,
    SpeciesGroup,
    StyleTheme,
)
from nvkchem.layout.linear import LinearLayout
from nvkchem.render.exporters import export_pdf, export_png, export_svg


class Mol:
    """Zero-coordinate fluent wrapper around :class:`~nvkchem.core.molecule.Molecule`.

    Maintains a registry of human-readable string tags for atoms and bonds so
    substituents, stereochemistry, partial charges, and curved electron-pushing
    arrows can be declared symbolically without numeric coordinates.
    """

    def __init__(
        self,
        mol: Molecule,
        atom_tags: dict[str, int] | None = None,
        bond_tags: dict[str, int] | None = None,
    ) -> None:
        self.mol: Molecule = mol
        self.atom_tags: dict[str, int] = dict(atom_tags or {})
        self.bond_tags: dict[str, int] = dict(bond_tags or {})

    @property
    def name(self) -> str:
        return self.mol.name

    def clone(self, name: str, *, note: str | None = None, note_color: str | None = None) -> Mol:
        """Create an independent copy preserving all atom and bond tags."""
        copied = self.mol.copy(new_name=name)
        if note is not None:
            copied.annotation = note
        if note_color is not None:
            copied.annotation_color = note_color
        return Mol(copied, self.atom_tags, self.bond_tags)

    def note(
        self,
        text: str,
        *,
        color: str | None = None,
        pos: Literal["below", "above"] = "below",
    ) -> Mol:
        """Attach an aligned species annotation below or above the structure."""
        self.mol.annotation = text
        self.mol.annotation_pos = pos
        if color is not None:
            self.mol.annotation_color = color
        return self

    @classmethod
    def ring(
        cls,
        size: int = 6,
        *,
        name: str = "ring",
        double: Sequence[tuple[int, int]] = (),
        hetero: dict[int, str] | None = None,
        bond_length: float = ACS_BOND_LENGTH,
        start_angle_deg: float = -90.0,
        tag_prefix: str = "c",
    ) -> Mol:
        """Build a regular ``size``-membered skeletal ring with 1-indexed tags.

        Vertices are tagged ``f"{tag_prefix}1"`` .. ``f"{tag_prefix}{size}"``
        clockwise starting from ``start_angle_deg`` (default ``-90°``, 12 o'clock).
        Ring bonds are tagged ``f"{tag_prefix}{i}-{tag_prefix}{j}"`` (and double
        bonds also get ``"pi"`` if there is only one double bond).
        """
        mol = Molecule(name=name, mode="skeletal")
        radius = bond_length / (2.0 * math.sin(math.pi / size))
        atom_tags: dict[str, int] = {}
        bond_tags: dict[str, int] = {}
        hetero = hetero or {}

        for i in range(size):
            ang = math.radians(start_angle_deg) + i * (2.0 * math.pi / size)
            sym = hetero.get(i + 1, "C")
            idx = mol.add_atom(sym, radius * math.cos(ang), radius * math.sin(ang))
            atom_tags[f"{tag_prefix}{i + 1}"] = idx

        double_set = {(min(a, b), max(a, b)) for a, b in double}
        for i in range(size):
            u_num = i + 1
            v_num = (i + 1) % size + 1
            key = (min(u_num, v_num), max(u_num, v_num))
            bt: BondType = "double" if key in double_set else "single"
            b_idx = mol.add_bond(i, (i + 1) % size, bt)
            bond_tags[f"{tag_prefix}{u_num}-{tag_prefix}{v_num}"] = b_idx
            bond_tags[f"{tag_prefix}{v_num}-{tag_prefix}{u_num}"] = b_idx
            if bt == "double" and len(double_set) == 1:
                bond_tags["pi"] = b_idx

        return cls(mol, atom_tags, bond_tags)

    @classmethod
    def smiles(
        cls,
        smiles: str,
        *,
        name: str = "mol",
        mode: StructureMode = "skeletal",
    ) -> Mol:
        """Build a :class:`Mol` from a SMILES string (tagged ``a0``, ``a1``, ...)."""
        mol = Molecule.from_smiles(smiles, name=name, mode=mode)
        atags = {f"a{i}": i for i in range(len(mol.atoms))}
        btags = {f"b{i}": i for i in range(len(mol.bonds))}
        return cls(mol, atags, btags)

    @classmethod
    def from_smiles(
        cls,
        smiles: str,
        *,
        name: str = "mol",
        mode: StructureMode = "skeletal",
    ) -> Mol:
        """Alias for :meth:`smiles` matching :meth:`Molecule.from_smiles`."""
        return cls.smiles(smiles, name=name, mode=mode)

    @classmethod
    def single(
        cls,
        symbol: str,
        *,
        name: str = "ion",
        tag: str | None = None,
        charge: int = 0,
        charge_style: ChargeStyle = "circled",
        lone_pairs: int = 0,
        color: str | None = None,
    ) -> Mol:
        """Build a single-atom or superatom species (e.g. ``HOO-``, ``OH-``)."""
        mol = Molecule(name=name, mode="condensed")
        idx = mol.add_atom(
            symbol,
            0.0,
            0.0,
            charge=charge,
            charge_style=charge_style,
            lone_pairs=lone_pairs,
            color=color,
            lone_pair_color=color,
            charge_color=color,
        )
        return cls(mol, {tag or symbol: idx}, {})

    def _atom_idx(self, tag_or_idx: str | int) -> int:
        if isinstance(tag_or_idx, int):
            return tag_or_idx
        if tag_or_idx not in self.atom_tags:
            raise KeyError(f"Unknown atom tag {tag_or_idx!r} in molecule {self.name!r}")
        return self.atom_tags[tag_or_idx]

    def attach(
        self,
        parent: str | int,
        symbol: str,
        *,
        bond: BondType = "single",
        angle_deg: float | None = None,
        length: float = ACS_BOND_LENGTH,
        tag: str | None = None,
        bond_tag: str | None = None,
        color: str | None = None,
        bond_color: str | None = None,
        charge: int = 0,
        lone_pairs: int = 0,
        explicit_h: int = 0,
        geminal_spread_deg: float = 28.0,
    ) -> Mol:
        """Attach a substituent to ``parent`` automatically along the widest open angle.

        If ``parent`` already has an exocyclic substituent (e.g., attaching both a
        wedge ``H`` and a hash ``CH3`` to the same ring carbon), automatically fans
        them symmetrically like ChemDraw geminal stereocenters when ``angle_deg`` is
        omitted.
        """
        p_idx = self._atom_idx(parent)
        p_pos = self.mol.atoms[p_idx].pos

        if angle_deg is not None:
            ang = math.radians(angle_deg)
        else:
            occ = self.mol.neighbor_angles(p_idx)
            ang = find_widest_angular_slots(occ, count=1)[0]

        pos = p_pos + Vec2.from_polar(length, ang)
        new_idx = self.mol.add_atom(
            symbol,
            pos.x,
            pos.y,
            color=color,
            charge=charge,
            charge_color=color,
            lone_pairs=lone_pairs,
            lone_pair_color=color,
            explicit_h=explicit_h,
        )
        b_idx = self.mol.add_bond(p_idx, new_idx, bond, color=bond_color)
        if tag:
            self.atom_tags[tag] = new_idx
        if bond_tag:
            self.bond_tags[bond_tag] = b_idx
        return self

    def dock_parallel(
        self,
        a1_tag: str,
        a2_tag: str,
        sym1: str,
        sym2: str,
        *,
        distance: float = 42.0,
        side: Literal["outward", "left", "right"] = "outward",
        bond: BondType = "single",
        tags: tuple[str, str] = ("d1", "d2"),
        bond_tag: str = "docked_bond",
        colors: tuple[str | None, str | None] = (None, None),
        bond_color: str | None = None,
        lone_pairs: tuple[int, int] = (0, 0),
    ) -> Mol:
        """Place a 2-atom reagent (e.g. ``H—BH2``) parallel to bond ``a1—a2`` at reaction distance.

        Automatically offsets outward from the molecule's centroid so the docked
        reagent sits cleanly outside a ring or alkene with zero manual coordinates.
        """
        i1 = self._atom_idx(a1_tag)
        i2 = self._atom_idx(a2_tag)
        p1 = self.mol.atoms[i1].pos
        p2 = self.mol.atoms[i2].pos
        mid = p1.lerp(p2, 0.5)
        n_left = (p2 - p1).normalized().perp_left()

        if side == "left":
            normal = n_left
        elif side == "right":
            normal = -n_left
        else:
            centroid = self.mol.bounding_box(include_annotations=False).center
            normal = n_left if (mid - centroid).dot(n_left) >= 0.0 else -n_left

        q1 = p1 + normal * distance
        q2 = p2 + normal * distance
        idx1 = self.mol.add_atom(
            sym1, q1.x, q1.y, color=colors[0], lone_pairs=lone_pairs[0], lone_pair_color=colors[0]
        )
        idx2 = self.mol.add_atom(
            sym2, q2.x, q2.y, color=colors[1], lone_pairs=lone_pairs[1], lone_pair_color=colors[1]
        )
        b_idx = self.mol.add_bond(idx1, idx2, bond, color=bond_color)
        self.atom_tags[tags[0]] = idx1
        self.atom_tags[tags[1]] = idx2
        self.bond_tags[bond_tag] = b_idx
        return self

    def connect(
        self,
        a1_tag: str,
        a2_tag: str,
        bond: BondType = "dotted",
        *,
        color: str | None = None,
        bond_tag: str | None = None,
    ) -> Mol:
        """Add or replace a bond between two tagged atoms (ideal for forming/breaking bonds)."""
        i1 = self._atom_idx(a1_tag)
        i2 = self._atom_idx(a2_tag)
        for b in self.mol.bonds:
            if {b.a1, b.a2} == {i1, i2}:
                b.bond_type = bond
                if color is not None:
                    b.color = color
                if bond_tag:
                    self.bond_tags[bond_tag] = b.index
                return self
        b_idx = self.mol.add_bond(i1, i2, bond, color=color)
        if bond_tag:
            self.bond_tags[bond_tag] = b_idx
        return self

    def set_atom(
        self,
        tag: str,
        *,
        symbol: str | None = None,
        charge: int | None = None,
        charge_angle_deg: float | None = None,
        partial_charge: str | None = None,
        partial_charge_angle_deg: float | None = None,
        color: str | None = None,
        lone_pairs: int | None = None,
    ) -> Mol:
        """Modify properties of an existing tagged atom in place."""
        a = self.mol.atoms[self._atom_idx(tag)]
        if symbol is not None:
            a.symbol = symbol
        if charge is not None:
            a.charge = charge
        if charge_angle_deg is not None:
            a.charge_angle_deg = charge_angle_deg
        if partial_charge is not None:
            a.partial_charge = partial_charge
        if partial_charge_angle_deg is not None:
            a.partial_charge_angle_deg = partial_charge_angle_deg
        if color is not None:
            a.color = color
            a.charge_color = color
        if lone_pairs is not None:
            a.lone_pairs.clear()
            self.mol.add_lone_pair(a.index, count=lone_pairs, color=color or a.color)
        return self

    def bond(
        self,
        a1_tag: str,
        a2_tag: str,
        bond: BondType = "dotted",
        *,
        color: str | None = None,
        bond_tag: str | None = None,
    ) -> Mol:
        """Alias for :meth:`connect` to add or update a bond between two tagged atoms."""
        return self.connect(a1_tag, a2_tag, bond=bond, color=color, bond_tag=bond_tag)

    def charge(
        self,
        tag: str,
        value: int,
        *,
        angle_deg: float | None = None,
        color: str | None = None,
    ) -> Mol:
        """Set the integer formal charge on a tagged atom."""
        return self.set_atom(tag, charge=value, charge_angle_deg=angle_deg, color=color)

    def partial_charge(
        self,
        tag: str,
        value: str,
        *,
        angle_deg: float | None = None,
        color: str | None = None,
    ) -> Mol:
        """Set a partial charge label (e.g. ``"δ+"`` or ``"δ-"``) on a tagged atom."""
        return self.set_atom(tag, partial_charge=value, partial_charge_angle_deg=angle_deg, color=color)

    def lone_pairs(
        self,
        tag: str,
        count: int,
        *,
        color: str | None = None,
    ) -> Mol:
        """Set the number of lone pairs on a tagged atom."""
        return self.set_atom(tag, lone_pairs=count, color=color)

    def resolve_anchor(self, expr: str) -> AnchorRef:
        """Resolve shorthand ``"pi"``, ``"B"``, or ``"O.lp0"`` into an :class:`AnchorRef`."""
        e = expr.strip()
        if ".lp" in e:
            atom_part, lp_part = e.split(".lp", 1)
            return AnchorRef.lone_pair(self.name, self._atom_idx(atom_part), int(lp_part))
        if e in self.bond_tags:
            return AnchorRef.bond(self.name, self.bond_tags[e])
        if e in self.atom_tags:
            return AnchorRef.atom(self.name, self.atom_tags[e])
        raise KeyError(f"Unknown anchor tag {expr!r} in molecule {self.name!r}")


class Scheme:
    """Ultra-concise fluent builder for multi-step linear reaction mechanisms.

    Example:
        >>> scheme = (
        ...     Scheme("Hydroboration–Oxidation", max_width=880)
        ...     .step(start_mol, arrows=[("pi -> B", "left"), ("bh -> c1", "left")])
        ...     .to(ts_mol, above="THF", bracket="‡")
        ...     .to(prod_mol, above="H2O2, NaOH")
        ... )
        >>> scheme.save("mechanism.svg")
    """

    def __init__(
        self,
        title: str | None = None,
        *,
        theme: StyleTheme | None = None,
        max_width: float = 860.0,
        row_gap: float = 48.0,
    ) -> None:
        self.layout = LinearLayout(theme=theme, max_width=max_width, row_gap=row_gap, title=title)
        self._counter = 0

    def _make_group(
        self,
        species: Mol | Sequence[Mol],
        *,
        arrows: Sequence[str | tuple[str, str] | tuple[str, str, float]] = (),
        bracket: str | None = None,
        bracket_circled: bool = False,
        note: str | None = None,
        note_color: str | None = None,
        show_plus: bool = True,
    ) -> SpeciesGroup:
        self._counter += 1
        mols = [species] if isinstance(species, Mol) else list(species)
        by_name = {m.name: m for m in mols}

        def _parse_end(token: str) -> AnchorRef:
            tok = token.strip()
            if ":" in tok:
                m_name, sub = tok.split(":", 1)
                return by_name[m_name.strip()].resolve_anchor(sub)
            return mols[0].resolve_anchor(tok)

        curved: list[CurvedArrow] = []
        for item in arrows:
            if isinstance(item, str):
                expr, side, curv = item, "auto", None
            elif len(item) == 2:
                expr, side, curv = item[0], item[1], None
            else:
                expr, side, curv = item[0], item[1], item[2]
            src_s, dst_s = [p.strip() for p in expr.split("->", 1)]
            curved.append(
                CurvedArrow(
                    source=_parse_end(src_s),
                    target=_parse_end(dst_s),
                    side=side,  # type: ignore[arg-type]
                    curvature=curv,
                )
            )

        br_obj = None
        if bracket is not None:
            br_obj = Bracket(
                molecule_names=[m.name for m in mols],
                charge=bracket,
                charge_circled=bracket_circled,
                color="#222222",
                annotation=note,
                annotation_color=note_color or "#333333",
            )
            note = None

        return SpeciesGroup(
            id=f"s{self._counter}",
            molecules=[m.mol for m in mols],
            show_plus=show_plus,
            bracket=br_obj,
            curved_arrows=curved,
            annotation=note,
            annotation_color=note_color,
        )

    def step(
        self,
        species: Mol | Sequence[Mol],
        *,
        arrows: Sequence[str | tuple[str, str] | tuple[str, str, float]] = (),
        bracket: str | None = None,
        bracket_circled: bool = False,
        note: str | None = None,
        note_color: str | None = None,
        show_plus: bool = True,
    ) -> Scheme:
        """Add the initial reaction state."""
        grp = self._make_group(
            species,
            arrows=arrows,
            bracket=bracket,
            bracket_circled=bracket_circled,
            note=note,
            note_color=note_color,
            show_plus=show_plus,
        )
        self.layout.add_step(grp)
        return self

    def to(
        self,
        species: Mol | Sequence[Mol],
        *,
        arrow: ReactionArrowType = "forward",
        above: str = "",
        below: str = "",
        arrows: Sequence[str | tuple[str, str] | tuple[str, str, float]] = (),
        bracket: str | None = None,
        bracket_circled: bool = False,
        note: str | None = None,
        note_color: str | None = None,
        show_plus: bool = True,
    ) -> Scheme:
        """Transition to the next reaction state with a reaction arrow."""
        grp = self._make_group(
            species,
            arrows=arrows,
            bracket=bracket,
            bracket_circled=bracket_circled,
            note=note,
            note_color=note_color,
            show_plus=show_plus,
        )
        self.layout.add_step(grp, arrow=ReactionArrow(arrow, above=above, below=below))
        return self

    def build(self) -> Scene:
        """Compile the scheme into a collision-free :class:`Scene`."""
        return self.layout.build()

    def save(self, path: str, *, dpi: int = 300):
        """Export directly to ``.svg``, ``.png``, or ``.pdf`` inferred from extension."""
        scene = self.build()
        if path.lower().endswith(".png"):
            return export_png(scene, path, dpi=dpi)
        if path.lower().endswith(".pdf"):
            return export_pdf(scene, path)
        return export_svg(scene, path)


class PhaseScheme:
    """Publication-grade multi-phase reaction scheme builder (Nature Chem / JACS style).

    Organizes a mechanism into clean horizontal phase bands (e.g., Phase I:
    Hydroboration, Phase II: Oxidation), automatically aligning columns, placing
    numbered step badges, rendering optional concerted reaction-center glows and
    product highlight cards, and framing everything in a crisp editorial artboard.
    """

    def __init__(
        self,
        title: str,
        *,
        subtitle: str | None = None,
        pills: Sequence[tuple[str, str, str, str]] = (),
        footer: Sequence[tuple[str, str, str]] = (),
        theme: StyleTheme | None = None,
        arrow_padding: float = 16.0,
        phase_gap: float = 34.0,
    ) -> None:
        self.title = title
        self.subtitle = subtitle
        self.pills = list(pills)
        self.footer = list(footer)
        self.theme = theme or StyleTheme.publication()
        self.arrow_padding = arrow_padding
        self.phase_gap = phase_gap
        self._phases: list[dict] = []
        self._step_num = 0

    def phase(
        self,
        label: str,
        *,
        accent: str = "#1D4ED8",
        fill: str = "#F8FAFC",
        stroke: str = "#E2E8F0",
    ) -> "PhaseScheme":
        """Start a new horizontal phase band."""
        self._phases.append(
            {"label": label, "accent": accent, "fill": fill, "stroke": stroke, "items": []}
        )
        return self

    def step(
        self,
        species: Mol | Sequence[Mol],
        *,
        arrow: ReactionArrowType | None = None,
        above: str = "",
        below: str = "",
        arrows: Sequence[str | tuple[str, str] | tuple[str, str, float]] = (),
        bracket: str | None = None,
        bracket_circled: bool = False,
        note: str | None = None,
        note_color: str | None = None,
        glow_atoms: Sequence[str] = (),
        glow_fill: str = "#FEE2E2",
        glow_stroke: str = "#FCA5A5",
        card_fill: str | None = None,
        card_stroke: str | None = None,
        show_plus: bool = True,
    ) -> "PhaseScheme":
        """Add a numbered step inside the current phase band."""
        if not self._phases:
            self.phase("MECHANISM")
        cur_phase = self._phases[-1]
        self._step_num += 1
        helper = Scheme(theme=self.theme)
        grp = helper._make_group(
            species,
            arrows=arrows,
            bracket=bracket,
            bracket_circled=bracket_circled,
            note=note,
            note_color=note_color,
            show_plus=show_plus,
        )
        mols = [species] if isinstance(species, Mol) else list(species)
        glow_indices = [mols[0]._atom_idx(tag) for tag in glow_atoms] if glow_atoms else []
        rxn_arrow = (
            ReactionArrow(arrow or "forward", above=above, below=below)
            if cur_phase["items"]
            else None
        )
        cur_phase["items"].append(
            {
                "num": str(self._step_num),
                "group": grp,
                "arrow": rxn_arrow,
                "glow_indices": glow_indices,
                "glow_fill": glow_fill,
                "glow_stroke": glow_stroke,
                "card_fill": card_fill,
                "card_stroke": card_stroke,
                "accent": cur_phase["accent"],
            }
        )
        return self

    def build(self) -> Scene:
        """Compile all phases into a balanced, collision-free publication :class:`Scene`."""
        from nvkchem.layout.linear import _arrow_required_length, layout_species_group
        from nvkchem.core.primitives import RenderedReactionArrow

        scene = Scene(
            theme=self.theme,
            title=self.title,
            subtitle=self.subtitle,
            header_pills=self.pills,
            footer_items=self.footer,
            artboard_frame=True,
        )

        # First pass: materialize each step and compute total row widths
        materialized_phases = []
        max_row_w = 0.0
        for ph in self._phases:
            placed_items = []
            row_w = 0.0
            for it in ph["items"]:
                placed = layout_species_group(it["group"], self.theme)
                arr = it["arrow"]
                arr_span = (
                    _arrow_required_length(arr, self.theme) + 2.0 * self.arrow_padding
                    if arr is not None
                    else 0.0
                )
                row_w += arr_span + placed.bbox.width + 24.0
                placed_items.append((it, placed))
            max_row_w = max(max_row_w, row_w)
            materialized_phases.append((ph, placed_items, row_w))

        panel_pad_x = 28.0
        panel_pad_top = 42.0
        panel_pad_bot = 22.0
        panel_w = max_row_w + 2.0 * panel_pad_x

        cursor_y = 0.0
        for ph, placed_items, row_w in materialized_phases:
            if not placed_items:
                continue
            min_y = min(p.bbox.ymin for _, p in placed_items)
            max_y = max(p.bbox.ymax for _, p in placed_items)
            for it, _ in placed_items:
                if it["arrow"] and it["arrow"].above:
                    min_y = min(min_y, -26.0)
                if it["arrow"] and it["arrow"].below:
                    max_y = max(max_y, 26.0)

            band_top = cursor_y
            baseline_y = band_top + panel_pad_top - min_y
            band_bot = baseline_y + max_y + panel_pad_bot

            # Phase band panel
            scene.panels.append(
                HighlightPanel(
                    bbox=BBox(0.0, band_top, panel_w, band_bot),
                    fill=ph["fill"],
                    stroke=ph["stroke"],
                    accent_left=ph["accent"],
                    radius=12.0,
                    label=ph["label"],
                    label_color=ph["accent"],
                )
            )

            # Distribute extra horizontal space evenly across inter-step arrows so rows align cleanly
            extra_w = max(0.0, max_row_w - row_w)
            n_arrows = max(1, sum(1 for it, _ in placed_items if it["arrow"] is not None))
            extra_per_arrow = extra_w / n_arrows if len(placed_items) > 1 else 0.0
            cursor_x = panel_pad_x + (extra_w * 0.5 if len(placed_items) == 1 else 0.0)

            for it, placed in placed_items:
                arr = it["arrow"]
                if arr is not None:
                    arr_len = _arrow_required_length(arr, self.theme) + extra_per_arrow
                    start = Vec2(cursor_x + self.arrow_padding, baseline_y)
                    end = Vec2(start.x + arr_len, baseline_y)
                    mid_x = (start.x + end.x) * 0.5
                    scene.reaction_arrows.append(
                        RenderedReactionArrow(
                            arrow=arr,
                            start=start,
                            end=end,
                            label_above_pos=Vec2(mid_x, baseline_y - 13.0) if arr.above else None,
                            label_below_pos=Vec2(mid_x, baseline_y + 18.0) if arr.below else None,
                        )
                    )
                    cursor_x = end.x + self.arrow_padding

                dx = (cursor_x + 12.0) - placed.bbox.xmin
                placed.translate(Vec2(dx, baseline_y))

                # Optional highlighted card behind key step (e.g. final product)
                if it["card_fill"]:
                    scene.panels.append(
                        HighlightPanel(
                            bbox=placed.bbox.pad(14.0, 12.0),
                            fill=it["card_fill"],
                            stroke=it["card_stroke"] or "#86EFAC",
                            radius=10.0,
                        )
                    )

                # Optional reaction-center polygon glow (e.g. 4-center TS)
                if it["glow_indices"] and placed.molecules:
                    pts = [placed.molecules[0].atoms[idx].pos for idx in it["glow_indices"]]
                    scene.glows.append(
                        PolygonGlow(
                            points=pts,
                            fill=it["glow_fill"],
                            stroke=it["glow_stroke"],
                        )
                    )

                # Numbered step badge cleanly positioned above-left of step
                badge_pos = Vec2(placed.bbox.xmin - 6.0, band_top + panel_pad_top - 4.0)
                scene.badges.append(
                    StepBadge(pos=badge_pos, number=it["num"], fill=it["accent"])
                )

                placed.emit_into(scene)
                cursor_x = placed.bbox.xmax + 12.0

            cursor_y = band_bot + self.phase_gap

        return scene

    def save(self, path: str, *, dpi: int = 300):
        """Export directly to ``.svg``, ``.png``, or ``.pdf`` inferred from extension."""
        scene = self.build()
        if path.lower().endswith(".png"):
            return export_png(scene, path, dpi=dpi)
        if path.lower().endswith(".pdf"):
            return export_pdf(scene, path)
        return export_svg(scene, path)
