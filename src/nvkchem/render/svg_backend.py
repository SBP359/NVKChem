"""Pure, zero-dependency ACS / Nature Chemistry-grade SVG vector renderer.

Serializes a compiled :class:`~nvkchem.core.primitives.Scene` into crisp,
publication-ready SVG with exact ``<marker>`` definitions, chemical
subscript/superscript ``<tspan>`` typography, white knockout halos behind atom
labels and curved arrows, ray-box bond trimming, ring-interior double-bond
alignment, 3D stereo wedges/hashes, mechanistic forming/dative bonds, lone
pairs, circled formal charges, partial-charge pills, phase panels, reaction
center glows, brackets, and collision-free curved electron-pushing arrows.
"""

from __future__ import annotations

import math
import re
from xml.sax.saxutils import escape

from nvkchem.core.geometry import BBox, CubicBezier, Vec2, find_widest_angular_slots
from nvkchem.core.molecule import Bond, Molecule, estimate_formula_dimensions
from nvkchem.core.primitives import (
    HighlightPanel,
    PolygonGlow,
    RenderedBracket,
    RenderedCurvedArrow,
    RenderedReactionArrow,
    Scene,
    StepBadge,
    StyleTheme,
)

# Regex matching backtick literals (`E1cB`), explicit ^sup / _sub,
# multi-charge ions (Fe3+, Cu2+, O2-), standard kinetic labels (E1cB, E1, E2),
# chemical digit subscripts, or trailing single charges / double-dagger.
_CHEM_TOKEN_RE = re.compile(
    r"(`[^`]+`|\^\{[^}]+\}|\^[\d+\-‡]+|_\{[^}]+\}|_\d+"
    r"|(?<=[A-Za-z)\]])\d+[+\-](?=$|\s|[.,;)])"
    r"|\bE[12](?:cB)?\b"
    r"|(?<=[A-Za-z)\]])\d+"
    r"|(?<=[A-Za-z0-9)\]δ])[+\-‡](?=$|\s|[.,;)])|‡)"
)

_STEREO_ITALIC_RE = re.compile(r"\b(syn|anti|trans|cis|tert|sec)(?=-)")


def _parse_chem_runs(text: str) -> list[tuple[str, str]]:
    """Parse chemical text into flat styled runs ``[(content, kind), ...]``.

    ``kind`` is one of ``"normal"``, ``"sub"``, ``"sup"``, or ``"italic"``.
    Backtick-wrapped segments (e.g. ``"`E1cB`"``) render verbatim as normal text.
    Trailing multi-charge ions (e.g. ``"Fe3+"``, ``"Cu2+"``) render as superscripts.
    """
    if not text:
        return []
    raw_runs: list[tuple[str, str]] = []
    pos = 0
    for m in _CHEM_TOKEN_RE.finditer(text):
        start, end = m.span()
        if start > pos:
            raw_runs.append((text[pos:start], "normal"))
        tok = m.group(0)
        if tok.startswith("`") and tok.endswith("`"):
            raw_runs.append((tok[1:-1], "literal"))
        elif tok.startswith("^"):
            content = (tok[2:-1] if tok.startswith("^{") else tok[1:]).replace("-", "−")
            raw_runs.append((content, "sup"))
        elif tok.startswith("_"):
            content = tok[2:-1] if tok.startswith("_{") else tok[1:]
            raw_runs.append((content, "sub"))
        elif re.match(r"^E[12](?:cB)?$", tok):
            raw_runs.append((tok, "literal"))
        elif len(tok) >= 2 and tok[-1] in ("+", "-") and tok[:-1].isdigit():
            content = tok[:-1] + ("−" if tok[-1] == "-" else "+")
            raw_runs.append((content, "sup"))
        elif tok in ("+", "-", "‡"):
            content = "−" if tok == "-" else tok
            raw_runs.append((content, "sup"))
        else:
            raw_runs.append((tok, "sub"))
        pos = end
    if pos < len(text):
        raw_runs.append((text[pos:], "normal"))

    # Split italic stereodescriptors (syn-, anti-, trans-, cis-, tert-, sec-) in normal runs
    final_runs: list[tuple[str, str]] = []
    for seg, kind in raw_runs:
        if kind == "literal":
            final_runs.append((seg, "normal"))
            continue
        if kind != "normal":
            final_runs.append((seg, kind))
            continue
        p2 = 0
        for sm in _STEREO_ITALIC_RE.finditer(seg):
            if sm.start() > p2:
                final_runs.append((seg[p2 : sm.start()], "normal"))
            final_runs.append((sm.group(1), "italic"))
            p2 = sm.end()
        if p2 < len(seg):
            final_runs.append((seg[p2:], "normal"))
    return [(s, k) for s, k in final_runs if s]


def _estimate_run_width(text: str, font_size: float, bold: bool = False) -> float:
    """Estimate horizontal advance width of a single SVG text run in px."""
    w = 0.0
    scale = 1.05 if bold else 1.0
    for ch in text:
        if ch == " ":
            w += font_size * 0.28
        elif ch in "ilIj1.,:;!|":
            w += font_size * 0.28
        elif ch in "()[]{}tfJr":
            w += font_size * 0.35
        elif ch in "+−-–—=":
            w += font_size * 0.56
        elif ch.isdigit():
            w += font_size * 0.55
        elif ch in "MWmw":
            w += font_size * 0.84
        elif ch in "CGODQ":
            w += font_size * 0.74
        elif ch.isupper():
            w += font_size * 0.68
        elif ch in "δΔ‡·°":
            w += font_size * 0.56
        else:
            w += font_size * 0.54
    return w * scale


def format_chemical_tspans(text: str, base_font_size: float) -> str:
    """Convert chemical formula text into SVG ``<tspan>`` runs with sub/superscripts.

    Automatically formats stoichiometric digits after elements or parentheses
    (e.g., ``H2O``, ``SiCl4``, ``(R2N)3P=O``) as subscripts, multi-charge ions
    (``Fe3+``, ``Cu2+``) and trailing charges (``H+``, ``Cl-``, ``δ+``, ``‡``)
    as superscripts, preserves kinetic labels like ``E1cB``, and treats
    backtick-wrapped spans (``"`E1cB`"``) as literal text.
    """
    if not text:
        return ""
    sub_size = base_font_size * 0.72
    sub_dy = base_font_size * 0.25
    sup_dy = -base_font_size * 0.33
    runs = _parse_chem_runs(text)
    parts: list[str] = []
    pending_dy = 0.0
    for seg, kind in runs:
        esc = escape(seg)
        if kind == "sub":
            shift = sub_dy + pending_dy
            parts.append(f'<tspan dy="{shift:.2f}" font-size="{sub_size:.2f}">{esc}</tspan>')
            pending_dy = -sub_dy
        elif kind == "sup":
            shift = sup_dy + pending_dy
            parts.append(f'<tspan dy="{shift:.2f}" font-size="{sub_size:.2f}">{esc}</tspan>')
            pending_dy = -sup_dy
        elif kind == "italic":
            if abs(pending_dy) > 1e-6:
                parts.append(f'<tspan dy="{pending_dy:.2f}" font-style="italic">{esc}</tspan>')
                pending_dy = 0.0
            else:
                parts.append(f'<tspan font-style="italic">{esc}</tspan>')
        else:
            if abs(pending_dy) > 1e-6:
                parts.append(f'<tspan dy="{pending_dy:.2f}">{esc}</tspan>')
                pending_dy = 0.0
            else:
                parts.append(esc)
    return "".join(parts)


def _clip_segment_to_box(p_inside: Vec2, p_outside: Vec2, box: BBox) -> Vec2:
    """Return the point where the ray ``p_inside -> p_outside`` exits ``box``."""
    dx = p_outside.x - p_inside.x
    dy = p_outside.y - p_inside.y
    t_candidates: list[float] = []
    if abs(dx) > 1e-9:
        for edge_x in (box.xmin, box.xmax):
            t = (edge_x - p_inside.x) / dx
            if 0.0 <= t <= 1.0:
                y_hit = p_inside.y + t * dy
                if box.ymin - 1e-6 <= y_hit <= box.ymax + 1e-6:
                    t_candidates.append(t)
    if abs(dy) > 1e-9:
        for edge_y in (box.ymin, box.ymax):
            t = (edge_y - p_inside.y) / dy
            if 0.0 <= t <= 1.0:
                x_hit = p_inside.x + t * dx
                if box.xmin - 1e-6 <= x_hit <= box.xmax + 1e-6:
                    t_candidates.append(t)
    if not t_candidates:
        return p_inside
    t_exit = min(t_candidates)
    return p_inside + (p_outside - p_inside) * min(t_exit, 0.45)


class SVGBackend:
    """Pure-Python SVG serializer for :class:`~nvkchem.core.primitives.Scene`."""

    def __init__(self, scene: Scene) -> None:
        self.scene: Scene = scene
        self.theme: StyleTheme = scene.theme
        self._markers: dict[str, str] = {}

    def _color_key(self, color: str) -> str:
        return re.sub(r"[^a-zA-Z0-9]", "", color) or "ink"

    def _ensure_marker(self, kind: str, color: str) -> str:
        """Register and return the SVG ``id`` of a color-keyed arrow marker."""
        mid = f"md-{kind}-{self._color_key(color)}"
        if mid in self._markers:
            return mid
        c = escape(color)
        if kind == "rxn-full":
            self._markers[mid] = (
                f'<marker id="{mid}" viewBox="0 0 12 7" refX="10.4" refY="3.5" '
                f'markerWidth="10.8" markerHeight="6.6" orient="auto" markerUnits="userSpaceOnUse">'
                f'<path d="M 0.2,0.5 L 11.2,3.5 L 0.2,6.5 L 2.9,3.5 Z" fill="{c}"/>'
                f"</marker>"
            )
        elif kind == "rxn-start":
            self._markers[mid] = (
                f'<marker id="{mid}" viewBox="0 0 11 7" refX="1.6" refY="3.5" '
                f'markerWidth="9.5" markerHeight="6.4" orient="auto" markerUnits="userSpaceOnUse">'
                f'<path d="M 11,0.4 L 0.8,3.5 L 11,6.6 L 8.5,3.5 Z" fill="{c}"/>'
                f"</marker>"
            )
        elif kind == "curved-full":
            self._markers[mid] = (
                f'<marker id="{mid}" viewBox="0 0 11 7" refX="9.4" refY="3.5" '
                f'markerWidth="9.2" markerHeight="6.0" orient="auto" markerUnits="userSpaceOnUse">'
                f'<path d="M 0.2,0.6 L 10.2,3.5 L 0.2,6.4 L 2.7,3.5 Z" fill="{c}"/>'
                f"</marker>"
            )
        elif kind == "curved-fishhook":
            self._markers[mid] = (
                f'<marker id="{mid}" viewBox="0 0 11 7" refX="9.4" refY="3.5" '
                f'markerWidth="9.2" markerHeight="6.0" orient="auto" markerUnits="userSpaceOnUse">'
                f'<path d="M 0.5,3.5 L 9.6,3.5 L 1.2,0.4 L 2.8,3.5 Z" fill="{c}"/>'
                f"</marker>"
            )
        return mid

    def _render_text(
        self,
        pos: Vec2,
        text: str,
        *,
        font_size: float,
        color: str,
        anchor: str = "middle",
        bold: bool = False,
        medium: bool = False,
        italic: bool = False,
        letter_spacing: float = 0.0,
        halo: bool = False,
        dominant_baseline: str = "central",
    ) -> str:
        weight = ' font-weight="700"' if bold else (' font-weight="500"' if medium else "")
        base_style = ' font-style="italic"' if italic else ""
        ls = f' letter-spacing="{letter_spacing:.2f}"' if letter_spacing else ""
        runs = _parse_chem_runs(text)
        if not runs:
            return ""
        y_base = pos.y + font_size * 0.35 if dominant_baseline == "central" else pos.y
        db_attr = "" if dominant_baseline == "central" else f' dominant-baseline="{dominant_baseline}"'
        ff = escape(self.theme.font_family)
        c_esc = escape(color)

        # Fast path for single normal/italic run (no sub/sup): single <text> element
        if len(runs) == 1 and runs[0][1] in ("normal", "italic"):
            seg, kind = runs[0]
            st = ' font-style="italic"' if (italic or kind == "italic") else ""
            common = (
                f'x="{pos.x:.2f}" y="{y_base:.2f}" font-family="{ff}" '
                f'font-size="{font_size:.2f}" text-anchor="{anchor}"'
                f"{db_attr}{weight}{st}{ls}"
            )
            esc = escape(seg)
            fg = f'<text {common} fill="{c_esc}">{esc}</text>'
            if not halo:
                return fg
            bg = (
                f'<text {common} fill="none" stroke="#FFFFFF" '
                f'stroke-width="3.6" stroke-linejoin="round" stroke-linecap="round">{esc}</text>'
            )
            return f"{bg}{fg}"

        # Multi-run formula (subscripts/superscripts/italics): emit start-anchored
        # individual <text> elements with precomputed x/y coordinates so CairoSVG
        # PDF/PNG export never scrambles <tspan dy> inside centered text.
        sub_size = font_size * 0.72
        run_specs: list[tuple[str, float, float, str, float]] = []  # (seg, fs, y, style, w)
        total_w = 0.0
        for seg, kind in runs:
            if kind == "sub":
                fs = sub_size
                ry = y_base + font_size * 0.26
                st = base_style
            elif kind == "sup":
                fs = sub_size
                ry = y_base - font_size * 0.34
                st = base_style
            elif kind == "italic":
                fs = font_size
                ry = y_base
                st = ' font-style="italic"'
            else:
                fs = font_size
                ry = y_base
                st = base_style
            rw = _estimate_run_width(seg, fs, bold=bold)
            run_specs.append((seg, fs, ry, st, rw))
            total_w += rw

        if anchor == "middle":
            cur_x = pos.x - total_w * 0.5
        elif anchor == "end":
            cur_x = pos.x - total_w
        else:
            cur_x = pos.x

        bg_elems: list[str] = []
        fg_elems: list[str] = []
        for seg, fs, ry, st, rw in run_specs:
            common = (
                f'x="{cur_x:.2f}" y="{ry:.2f}" font-family="{ff}" '
                f'font-size="{fs:.2f}" text-anchor="start"{db_attr}{weight}{st}{ls}'
            )
            esc = escape(seg)
            if halo:
                bg_elems.append(
                    f'<text {common} fill="none" stroke="#FFFFFF" '
                    f'stroke-width="3.6" stroke-linejoin="round" stroke-linecap="round">{esc}</text>'
                )
            fg_elems.append(f'<text {common} fill="{c_esc}">{esc}</text>')
            cur_x += rw

        return "".join(bg_elems) + "".join(fg_elems)

    def _render_bond(
        self,
        mol: Molecule,
        bond: Bond,
        ring_centers: dict[tuple[int, int], Vec2],
    ) -> list[str]:
        elems: list[str] = []
        a1 = mol.atoms[bond.a1]
        a2 = mol.atoms[bond.a2]
        p1 = a1.pos
        p2 = a2.pos

        if mol.atom_display_label(bond.a1):
            p1 = _clip_segment_to_box(p1, p2, mol.atom_label_bbox(bond.a1, self.theme.font_size).pad(3.0))
        if mol.atom_display_label(bond.a2):
            p2 = _clip_segment_to_box(p2, p1, mol.atom_label_bbox(bond.a2, self.theme.font_size).pad(3.0))

        vec = p2 - p1
        length = vec.norm()
        if length < 1e-3:
            return elems

        unit = vec / length
        perp = unit.perp_left()
        color = escape(bond.color or self.theme.ink_color)
        sw = self.theme.bond_width

        bt = bond.bond_type
        if bt == "single":
            elems.append(
                f'<line x1="{p1.x:.2f}" y1="{p1.y:.2f}" x2="{p2.x:.2f}" y2="{p2.y:.2f}" '
                f'stroke="{color}" stroke-width="{sw:.2f}" stroke-linecap="round"/>'
            )
        elif bt == "double":
            key = (min(bond.a1, bond.a2), max(bond.a1, bond.a2))
            rc = ring_centers.get(key)
            gap = self.theme.double_bond_gap
            if bond.double_side == "center" or (bond.double_side == "auto" and rc is None):
                off = perp * (gap * 0.5)
                for sgn in (1.0, -1.0):
                    q1 = p1 + off * sgn
                    q2 = p2 + off * sgn
                    elems.append(
                        f'<line x1="{q1.x:.2f}" y1="{q1.y:.2f}" x2="{q2.x:.2f}" y2="{q2.y:.2f}" '
                        f'stroke="{color}" stroke-width="{sw:.2f}" stroke-linecap="round"/>'
                    )
            else:
                if bond.double_side == "left":
                    side_sign = 1.0
                elif bond.double_side == "right":
                    side_sign = -1.0
                else:
                    assert rc is not None
                    mid = p1.lerp(p2, 0.5)
                    side_sign = 1.0 if (rc - mid).dot(perp) >= 0.0 else -1.0
                elems.append(
                    f'<line x1="{p1.x:.2f}" y1="{p1.y:.2f}" x2="{p2.x:.2f}" y2="{p2.y:.2f}" '
                    f'stroke="{color}" stroke-width="{sw:.2f}" stroke-linecap="round"/>'
                )
                inset = min(length * 0.14, 5.5)
                off = perp * (gap * side_sign)
                q1 = p1 + unit * inset + off
                q2 = p2 - unit * inset + off
                elems.append(
                    f'<line x1="{q1.x:.2f}" y1="{q1.y:.2f}" x2="{q2.x:.2f}" y2="{q2.y:.2f}" '
                    f'stroke="{color}" stroke-width="{sw * 0.92:.2f}" stroke-linecap="round"/>'
                )
        elif bt == "aromatic":
            # Solid outer bond + ring-inward dashed inner bond (ACS delocalized representation)
            gap = self.theme.double_bond_gap * 0.88
            rc = ring_centers.get((bond.a1, bond.a2))
            if bond.double_side == "left":
                side_sign = 1.0
            elif bond.double_side == "right":
                side_sign = -1.0
            elif rc is not None:
                mid = p1.lerp(p2, 0.5)
                side_sign = 1.0 if (rc - mid).dot(perp) >= 0.0 else -1.0
            else:
                side_sign = 1.0
            elems.append(
                f'<line x1="{p1.x:.2f}" y1="{p1.y:.2f}" x2="{p2.x:.2f}" y2="{p2.y:.2f}" '
                f'stroke="{color}" stroke-width="{sw:.2f}" stroke-linecap="round"/>'
            )
            inset = min(length * 0.16, 6.0)
            off = perp * (gap * side_sign)
            q1 = p1 + unit * inset + off
            q2 = p2 - unit * inset + off
            elems.append(
                f'<line x1="{q1.x:.2f}" y1="{q1.y:.2f}" x2="{q2.x:.2f}" y2="{q2.y:.2f}" '
                f'stroke="{color}" stroke-width="{sw * 0.88:.2f}" stroke-dasharray="3.6,2.8" stroke-linecap="round"/>'
            )
        elif bt == "triple":
            gap = self.theme.double_bond_gap * 0.82
            for sgn in (-1.0, 0.0, 1.0):
                inset = min(length * 0.08, 3.0) if sgn != 0.0 else 0.0
                q1 = p1 + unit * inset + perp * (gap * sgn)
                q2 = p2 - unit * inset + perp * (gap * sgn)
                elems.append(
                    f'<line x1="{q1.x:.2f}" y1="{q1.y:.2f}" x2="{q2.x:.2f}" y2="{q2.y:.2f}" '
                    f'stroke="{color}" stroke-width="{sw:.2f}" stroke-linecap="round"/>'
                )
        elif bt == "wedge":
            hw = self.theme.wedge_width
            c1 = p2 + perp * hw
            c2 = p2 - perp * hw
            tip1 = p1 + perp * 0.55
            tip2 = p1 - perp * 0.55
            pts = (
                f"{tip1.x:.2f},{tip1.y:.2f} {c1.x:.2f},{c1.y:.2f} "
                f"{c2.x:.2f},{c2.y:.2f} {tip2.x:.2f},{tip2.y:.2f}"
            )
            elems.append(
                f'<polygon points="{pts}" fill="{color}" stroke="{color}" '
                f'stroke-width="0.4" stroke-linejoin="round"/>'
            )
        elif bt == "hash":
            n_bars = max(7, int(length / 4.2))
            hw = self.theme.wedge_width
            for i in range(1, n_bars + 1):
                frac = i / (n_bars + 0.5)
                center = p1.lerp(p2, frac)
                bar_hw = 0.75 + (hw - 0.75) * frac
                b1 = center + perp * bar_hw
                b2 = center - perp * bar_hw
                elems.append(
                    f'<line x1="{b1.x:.2f}" y1="{b1.y:.2f}" x2="{b2.x:.2f}" y2="{b2.y:.2f}" '
                    f'stroke="{color}" stroke-width="{sw * 0.72:.2f}" stroke-linecap="round"/>'
                )
        elif bt == "wavy":
            n_waves = max(4, int(length / 6.0))
            amp = 2.8
            d_parts = [f"M {p1.x:.2f},{p1.y:.2f}"]
            for i in range(n_waves):
                t0 = i / n_waves
                t1 = (i + 1) / n_waves
                tm = 0.5 * (t0 + t1)
                sgn = 1.0 if i % 2 == 0 else -1.0
                ctrl = p1.lerp(p2, tm) + perp * (amp * sgn)
                end_pt = p1.lerp(p2, t1)
                d_parts.append(f"Q {ctrl.x:.2f},{ctrl.y:.2f} {end_pt.x:.2f},{end_pt.y:.2f}")
            elems.append(
                f'<path d="{" ".join(d_parts)}" fill="none" stroke="{color}" '
                f'stroke-width="{sw:.2f}" stroke-linecap="round"/>'
            )
        elif bt == "dashed":
            elems.append(
                f'<line x1="{p1.x:.2f}" y1="{p1.y:.2f}" x2="{p2.x:.2f}" y2="{p2.y:.2f}" '
                f'stroke="{color}" stroke-width="{sw:.2f}" stroke-dasharray="4.5,3.2" stroke-linecap="round"/>'
            )
        elif bt in ("dotted", "hydrogen"):
            elems.append(
                f'<line x1="{p1.x:.2f}" y1="{p1.y:.2f}" x2="{p2.x:.2f}" y2="{p2.y:.2f}" '
                f'stroke="{color}" stroke-width="{sw * 1.15:.2f}" stroke-dasharray="1.6,4.0" stroke-linecap="round"/>'
            )
        elif bt == "dative":
            elems.append(
                f'<line x1="{p1.x:.2f}" y1="{p1.y:.2f}" x2="{p2.x:.2f}" y2="{p2.y:.2f}" '
                f'stroke="{color}" stroke-width="{sw:.2f}" stroke-dasharray="3.4,2.8" stroke-linecap="round"/>'
            )

        if bond.label:
            mid = p1.lerp(p2, 0.5) + perp * 10.0
            elems.append(
                self._render_text(
                    mid,
                    bond.label,
                    font_size=self.theme.reagent_font_size * 0.9,
                    color=bond.color or self.theme.ink_color,
                )
            )
        return elems

    def _render_molecule(self, mol: Molecule) -> list[str]:
        elems: list[str] = [f'<g class="md-molecule" data-name="{escape(mol.name)}">']
        ring_centers = mol.compute_ring_centers()

        # 1. Bonds
        for bond in mol.bonds:
            elems.extend(self._render_bond(mol, bond, ring_centers))

        # 2. Atom labels, radical dots, and partial-charge pills
        for atom in mol.atoms:
            lbl = mol.atom_display_label(atom.index)
            color = atom.color or self.theme.ink_color
            if lbl:
                elems.append(
                    self._render_text(
                        atom.pos,
                        lbl,
                        font_size=self.theme.font_size,
                        color=color,
                        anchor="middle",
                        medium=True,
                        halo=self.theme.text_halo,
                    )
                )
            if atom.radical:
                rad_pos = atom.pos + Vec2(9.0, -9.0)
                elems.append(
                    f'<circle cx="{rad_pos.x:.2f}" cy="{rad_pos.y:.2f}" r="1.9" fill="{escape(color)}"/>'
                )
            if atom.partial_charge:
                if atom.partial_charge_angle_deg is not None:
                    pang = math.radians(atom.partial_charge_angle_deg)
                else:
                    occ = mol.neighbor_angles(atom.index)
                    pang = find_widest_angular_slots(occ, count=1, preferred_angle=-math.pi / 4.0)[0]
                p_pos = atom.pos + Vec2.from_polar(18.0, pang)
                is_pos = "+" in atom.partial_charge
                pill_text = "#C41E3A" if is_pos else "#1D4ED8"
                if self.theme.partial_charge_pills:
                    pill_fill = "#FEE2E2" if is_pos else "#DBEAFE"
                    pill_stroke = "#FCA5A5" if is_pos else "#93C5FD"
                    elems.append(
                        f'<rect x="{p_pos.x - 11.5:.2f}" y="{p_pos.y - 8.0:.2f}" width="23.0" height="16.0" '
                        f'rx="8.0" fill="{pill_fill}" stroke="{pill_stroke}" stroke-width="0.9"/>'
                    )
                    elems.append(
                        self._render_text(
                            p_pos + Vec2(0.0, 0.5),
                            atom.partial_charge,
                            font_size=self.theme.font_size * 0.72,
                            color=pill_text,
                            bold=True,
                        )
                    )
                else:
                    elems.append(
                        self._render_text(
                            p_pos,
                            atom.partial_charge,
                            font_size=self.theme.font_size * 0.80,
                            color=pill_text,
                            medium=True,
                            halo=True,
                        )
                    )

        # 3. Lone pairs
        for lp in mol.resolve_lone_pairs(
            offset=self.theme.lone_pair_offset,
            dot_spacing=self.theme.lone_pair_spacing,
            font_size=self.theme.font_size,
        ):
            c = escape(lp.color or self.theme.ink_color)
            r = self.theme.lone_pair_radius
            elems.append(
                f'<circle cx="{lp.dot1.x:.2f}" cy="{lp.dot1.y:.2f}" r="{r:.2f}" fill="{c}"/>'
            )
            elems.append(
                f'<circle cx="{lp.dot2.x:.2f}" cy="{lp.dot2.y:.2f}" r="{r:.2f}" fill="{c}"/>'
            )

        # 4. Formal charges
        for ch in mol.resolve_charges(font_size=self.theme.font_size):
            c = escape(ch.color or self.theme.ink_color)
            sign_str = "+" if ch.charge > 0 else "−"
            mag_str = f"{abs(ch.charge)}{sign_str}" if abs(ch.charge) > 1 else sign_str
            if ch.style == "circled" and abs(ch.charge) == 1:
                r = self.theme.charge_radius
                bg = "#FFFFFF" if self.theme.background == "none" else self.theme.background
                elems.append(
                    f'<circle cx="{ch.center.x:.2f}" cy="{ch.center.y:.2f}" r="{r:.2f}" '
                    f'fill="{escape(bg)}" stroke="{c}" stroke-width="1.25"/>'
                )
                arm = r * 0.55
                elems.append(
                    f'<line x1="{ch.center.x - arm:.2f}" y1="{ch.center.y:.2f}" '
                    f'x2="{ch.center.x + arm:.2f}" y2="{ch.center.y:.2f}" '
                    f'stroke="{c}" stroke-width="1.35" stroke-linecap="round"/>'
                )
                if ch.charge > 0:
                    elems.append(
                        f'<line x1="{ch.center.x:.2f}" y1="{ch.center.y - arm:.2f}" '
                        f'x2="{ch.center.x:.2f}" y2="{ch.center.y + arm:.2f}" '
                        f'stroke="{c}" stroke-width="1.35" stroke-linecap="round"/>'
                    )
            else:
                elems.append(
                    self._render_text(
                        ch.center,
                        mag_str,
                        font_size=self.theme.font_size * 0.88,
                        color=ch.color or self.theme.ink_color,
                        bold=True,
                    )
                )

        # 5. Per-molecule aligned annotation
        if mol.annotation:
            core_bb = mol.bounding_box(include_annotations=False, font_size=self.theme.font_size)
            ay = (
                core_bb.ymax + 15.0
                if mol.annotation_pos == "below"
                else core_bb.ymin - 12.0
            )
            elems.append(
                self._render_text(
                    Vec2(core_bb.center.x, ay),
                    mol.annotation,
                    font_size=self.theme.annotation_font_size,
                    color=mol.annotation_color or "#334155",
                    italic=True,
                )
            )

        elems.append("</g>")
        return elems

    def _render_reaction_arrow(self, ra: RenderedReactionArrow) -> list[str]:
        elems: list[str] = ['<g class="md-reaction-arrow">']
        arr = ra.arrow
        color = arr.color or self.theme.ink_color
        c_esc = escape(color)
        sw = self.theme.bond_width

        if ra.curve is not None:
            mid = self._ensure_marker("rxn-full", color)
            elems.append(
                f'<path d="{ra.curve.to_svg_path()}" fill="none" stroke="{c_esc}" '
                f'stroke-width="{sw:.2f}" stroke-linecap="round" marker-end="url(#{mid})"/>'
            )
        else:
            p1, p2 = ra.start, ra.end
            vec = p2 - p1
            length = vec.norm()
            unit = vec.normalized()
            perp = unit.perp_left()

            if arr.arrow_type == "forward":
                mid = self._ensure_marker("rxn-full", color)
                elems.append(
                    f'<line x1="{p1.x:.2f}" y1="{p1.y:.2f}" x2="{p2.x:.2f}" y2="{p2.y:.2f}" '
                    f'stroke="{c_esc}" stroke-width="{sw:.2f}" stroke-linecap="round" '
                    f'marker-end="url(#{mid})"/>'
                )
            elif arr.arrow_type == "resonance":
                m_end = self._ensure_marker("rxn-full", color)
                m_start = self._ensure_marker("rxn-start", color)
                elems.append(
                    f'<line x1="{p1.x:.2f}" y1="{p1.y:.2f}" x2="{p2.x:.2f}" y2="{p2.y:.2f}" '
                    f'stroke="{c_esc}" stroke-width="{sw:.2f}" stroke-linecap="round" '
                    f'marker-start="url(#{m_start})" marker-end="url(#{m_end})"/>'
                )
            elif arr.arrow_type == "equilibrium":
                sep = 2.7
                barb_len = 7.8
                barb_h = 3.8
                fwd_trim = 0.0 if arr.equilibrium_bias != "reverse" else length * 0.14
                rev_trim = 0.0 if arr.equilibrium_bias != "forward" else length * 0.14

                f1 = p1 + perp * (-sep) + unit * fwd_trim
                f2 = p2 + perp * (-sep)
                f_barb = f2 - unit * barb_len + perp * (-barb_h)
                elems.append(
                    f'<path d="M {f1.x:.2f},{f1.y:.2f} L {f2.x:.2f},{f2.y:.2f} '
                    f'L {f_barb.x:.2f},{f_barb.y:.2f}" fill="none" stroke="{c_esc}" '
                    f'stroke-width="{sw * 0.95:.2f}" stroke-linecap="round" stroke-linejoin="round"/>'
                )
                r1 = p2 + perp * sep - unit * rev_trim
                r2 = p1 + perp * sep
                r_barb = r2 + unit * barb_len + perp * barb_h
                elems.append(
                    f'<path d="M {r1.x:.2f},{r1.y:.2f} L {r2.x:.2f},{r2.y:.2f} '
                    f'L {r_barb.x:.2f},{r_barb.y:.2f}" fill="none" stroke="{c_esc}" '
                    f'stroke-width="{sw * 0.95:.2f}" stroke-linecap="round" stroke-linejoin="round"/>'
                )
            elif arr.arrow_type == "retrosynthetic":
                sep = 2.7
                head_len = 8.5
                shaft_end = p2 - unit * (head_len * 0.65)
                for sgn in (-1.0, 1.0):
                    s1 = p1 + perp * (sep * sgn)
                    s2 = shaft_end + perp * (sep * sgn)
                    elems.append(
                        f'<line x1="{s1.x:.2f}" y1="{s1.y:.2f}" x2="{s2.x:.2f}" y2="{s2.y:.2f}" '
                        f'stroke="{c_esc}" stroke-width="{sw:.2f}" stroke-linecap="round"/>'
                    )
                w1 = p2 - unit * head_len + perp * (sep + 4.5)
                w2 = p2 - unit * head_len - perp * (sep + 4.5)
                elems.append(
                    f'<path d="M {w1.x:.2f},{w1.y:.2f} L {p2.x:.2f},{p2.y:.2f} L {w2.x:.2f},{w2.y:.2f}" '
                    f'fill="none" stroke="{c_esc}" stroke-width="{sw:.2f}" '
                    f'stroke-linecap="round" stroke-linejoin="round"/>'
                )

        if arr.above and ra.label_above_pos is not None:
            elems.append(
                self._render_text(
                    ra.label_above_pos,
                    arr.above,
                    font_size=self.theme.reagent_font_size,
                    color=color,
                    anchor=ra.label_align,
                    medium=True,
                )
            )
        if arr.below and ra.label_below_pos is not None:
            below_align = "end" if ra.label_align == "start" else ra.label_align
            elems.append(
                self._render_text(
                    ra.label_below_pos,
                    arr.below,
                    font_size=self.theme.reagent_font_size * 0.94,
                    color="#475569" if color == self.theme.ink_color else color,
                    anchor=below_align,
                )
            )

        elems.append("</g>")
        return elems

    def _trim_curved_arrow_for_label(self, rca: RenderedCurvedArrow) -> CubicBezier:
        """Trim a curved arrow's end so its arrowhead stops outside the target atom's label box."""
        curve = rca.curve
        tgt = rca.arrow.target
        if tgt.kind != "atom":
            return curve
        mol = next((m for m in self.scene.molecules if m.name == tgt.molecule), None)
        if mol is None or not (0 <= tgt.index < len(mol.atoms)):
            return curve
        if not mol.atom_display_label(tgt.index):
            return curve
        box = mol.atom_label_bbox(tgt.index, self.theme.font_size).pad(4.5)
        if not (box.xmin <= curve.p3.x <= box.xmax and box.ymin <= curve.p3.y <= box.ymax):
            return curve
        # Walk backward from t=1.0 to find the outer boundary of the label box
        t_out = 1.0
        for step in range(1, 41):
            t_cand = 1.0 - step * 0.02
            pt = curve.evaluate(t_cand)
            if not (box.xmin <= pt.x <= box.xmax and box.ymin <= pt.y <= box.ymax):
                t_out = t_cand
                break
        if t_out >= 0.99 or t_out <= 0.2:
            return curve
        # De Casteljau split on [0, t_out]
        t = t_out
        q0 = curve.p0.lerp(curve.p1, t)
        q1 = curve.p1.lerp(curve.p2, t)
        q2 = curve.p2.lerp(curve.p3, t)
        r0 = q0.lerp(q1, t)
        r1 = q1.lerp(q2, t)
        s0 = r0.lerp(r1, t)
        return CubicBezier(curve.p0, q0, r0, s0)

    def _render_curved_arrow(self, rca: RenderedCurvedArrow) -> list[str]:
        kind = "curved-fishhook" if rca.arrow.arrow_type == "fishhook" else "curved-full"
        mid = self._ensure_marker(kind, rca.color)
        curve = self._trim_curved_arrow_for_label(rca)
        d = curve.to_svg_path()
        out: list[str] = []
        if self.theme.arrow_halo:
            out.append(
                f'<path d="{d}" fill="none" stroke="#FFFFFF" stroke-width="4.0" '
                f'stroke-linecap="round" opacity="0.82"/>'
            )
        out.append(
            f'<path class="md-curved-arrow" d="{d}" '
            f'fill="none" stroke="{escape(rca.color)}" stroke-width="1.60" '
            f'stroke-linecap="round" marker-end="url(#{mid})"/>'
        )
        return out

    def _render_bracket(self, rb: RenderedBracket) -> list[str]:
        b = rb.bbox
        hw = self.theme.bracket_width
        color = escape(rb.bracket.color)
        sw = self.theme.bond_width * 0.80
        elems = ['<g class="md-bracket">']
        elems.append(
            f'<path d="M {b.xmin + hw:.2f},{b.ymin:.2f} L {b.xmin:.2f},{b.ymin:.2f} '
            f'L {b.xmin:.2f},{b.ymax:.2f} L {b.xmin + hw:.2f},{b.ymax:.2f}" '
            f'fill="none" stroke="{color}" stroke-width="{sw:.2f}" stroke-linecap="square"/>'
        )
        elems.append(
            f'<path d="M {b.xmax - hw:.2f},{b.ymin:.2f} L {b.xmax:.2f},{b.ymin:.2f} '
            f'L {b.xmax:.2f},{b.ymax:.2f} L {b.xmax - hw:.2f},{b.ymax:.2f}" '
            f'fill="none" stroke="{color}" stroke-width="{sw:.2f}" stroke-linecap="square"/>'
        )
        if rb.bracket.charge:
            ch_pos = Vec2(b.xmax + 9.0, b.ymin + 2.0)
            if rb.bracket.charge_circled and rb.bracket.charge in ("+", "-"):
                r = self.theme.charge_radius
                bg = "#FFFFFF" if self.theme.background == "none" else self.theme.background
                elems.append(
                    f'<circle cx="{ch_pos.x:.2f}" cy="{ch_pos.y:.2f}" r="{r:.2f}" '
                    f'fill="{escape(bg)}" stroke="{color}" stroke-width="1.2"/>'
                )
                arm = r * 0.55
                elems.append(
                    f'<line x1="{ch_pos.x - arm:.2f}" y1="{ch_pos.y:.2f}" '
                    f'x2="{ch_pos.x + arm:.2f}" y2="{ch_pos.y:.2f}" '
                    f'stroke="{color}" stroke-width="1.3" stroke-linecap="round"/>'
                )
                if rb.bracket.charge == "+":
                    elems.append(
                        f'<line x1="{ch_pos.x:.2f}" y1="{ch_pos.y - arm:.2f}" '
                        f'x2="{ch_pos.x:.2f}" y2="{ch_pos.y + arm:.2f}" '
                        f'stroke="{color}" stroke-width="1.3" stroke-linecap="round"/>'
                    )
            else:
                elems.append(
                    self._render_text(
                        ch_pos,
                        rb.bracket.charge.replace("-", "−"),
                        font_size=self.theme.font_size * 0.96,
                        color=rb.bracket.color,
                        anchor="start",
                        bold=True,
                    )
                )
        elems.append("</g>")
        return elems

    def _render_panel(self, pnl: HighlightPanel) -> list[str]:
        b = pnl.bbox
        elems = [
            f'<rect x="{b.xmin:.2f}" y="{b.ymin:.2f}" width="{b.width:.2f}" height="{b.height:.2f}" '
            f'rx="{pnl.radius:.1f}" fill="{escape(pnl.fill)}" stroke="{escape(pnl.stroke)}" stroke-width="1.1"/>'
        ]
        if pnl.accent_left:
            elems.append(
                f'<rect x="{b.xmin:.2f}" y="{b.ymin + 10.0:.2f}" width="4.5" height="{max(b.height - 20.0, 12.0):.2f}" '
                f'rx="2.2" fill="{escape(pnl.accent_left)}"/>'
            )
        if pnl.label:
            elems.append(
                self._render_text(
                    Vec2(b.xmin + 16.0, b.ymin + 16.0),
                    pnl.label,
                    font_size=10.0,
                    color=pnl.label_color,
                    anchor="start",
                    bold=True,
                    letter_spacing=0.9,
                )
            )
        return elems

    def _render_glow(self, glow: PolygonGlow) -> str:
        pts = " ".join(f"{p.x:.2f},{p.y:.2f}" for p in glow.points)
        return (
            f'<polygon points="{pts}" fill="{escape(glow.fill)}" '
            f'stroke="{escape(glow.stroke)}" stroke-width="1.0" '
            f'stroke-linejoin="round" opacity="{glow.opacity:.2f}"/>'
        )

    def _render_step_badge(self, badge: StepBadge) -> list[str]:
        return [
            f'<circle cx="{badge.pos.x:.2f}" cy="{badge.pos.y:.2f}" r="{badge.radius:.2f}" '
            f'fill="{escape(badge.fill)}"/>',
            self._render_text(
                badge.pos + Vec2(0.0, 0.4),
                badge.number,
                font_size=10.5,
                color=badge.text_color,
                bold=True,
            ),
        ]

    def render(self) -> str:
        """Render the complete :class:`Scene` to a standalone SVG string."""
        bb = self.scene.bounding_box()
        pad = self.theme.canvas_padding
        has_header = bool(self.scene.title)
        has_subtitle = bool(self.scene.subtitle or self.scene.header_pills)
        header_h = (64.0 if has_subtitle else 36.0) if has_header else 0.0
        footer_h = 54.0 if self.scene.footer_items else 0.0
        outer_margin = 18.0 if self.scene.artboard_frame else 0.0

        ax = bb.xmin - pad
        ay = bb.ymin - pad - header_h
        aw = max(bb.width + 2.0 * pad, 120.0)
        ah = max(bb.height + 2.0 * pad + header_h + footer_h, 80.0)

        vx = ax - outer_margin
        vy = ay - outer_margin
        vw = aw + 2.0 * outer_margin
        vh = ah + 2.0 * outer_margin

        body: list[str] = []

        # Backdrop & optional elevated publication artboard frame
        if self.scene.artboard_frame:
            body.append(
                f'<rect x="{vx:.2f}" y="{vy:.2f}" width="{vw:.2f}" height="{vh:.2f}" '
                f'fill="{escape(self.theme.canvas_backdrop)}"/>'
            )
            body.append(
                f'<rect x="{ax:.2f}" y="{ay:.2f}" width="{aw:.2f}" height="{ah:.2f}" '
                f'rx="16" fill="{escape(self.theme.card_background)}" '
                f'stroke="#E2E8F0" stroke-width="1.2" filter="url(#md-card-shadow)"/>'
            )
            # Subtle top accent bar clipped to rounded artboard
            body.append(
                f'<rect x="{ax + 24:.2f}" y="{ay:.2f}" width="{aw - 48:.2f}" height="4.0" '
                f'rx="2" fill="{escape(self.theme.accent_color)}"/>'
            )
        elif self.theme.background and self.theme.background.lower() != "none":
            body.append(
                f'<rect x="{vx:.2f}" y="{vy:.2f}" width="{vw:.2f}" height="{vh:.2f}" '
                f'fill="{escape(self.theme.background)}"/>'
            )

        # Header: title, subtitle, and pill badges
        if self.scene.title:
            if self.scene.artboard_frame:
                title_x = ax + pad
                title_y = ay + 28.0
                body.append(
                    self._render_text(
                        Vec2(title_x, title_y),
                        self.scene.title,
                        font_size=self.theme.font_size + 5.0,
                        color=self.theme.ink_color,
                        anchor="start",
                        bold=True,
                    )
                )
                if self.scene.subtitle:
                    body.append(
                        self._render_text(
                            Vec2(title_x, title_y + 22.0),
                            self.scene.subtitle,
                            font_size=11.5,
                            color="#475569",
                            anchor="start",
                        )
                    )
                if self.scene.header_pills:
                    # Place pills neatly right-aligned on header row
                    cursor_r = ax + aw - pad
                    pill_y = title_y + 4.0
                    for label, fill, stroke, txt_c in reversed(self.scene.header_pills):
                        pw = estimate_formula_dimensions(label, 10.5)[0] + 20.0
                        px = cursor_r - pw
                        body.append(
                            f'<rect x="{px:.2f}" y="{pill_y - 11.5:.2f}" width="{pw:.2f}" height="23.0" '
                            f'rx="11.5" fill="{escape(fill)}" stroke="{escape(stroke)}" stroke-width="1.0"/>'
                        )
                        body.append(
                            self._render_text(
                                Vec2(px + pw * 0.5, pill_y + 0.3),
                                label,
                                font_size=10.5,
                                color=txt_c,
                                bold=True,
                            )
                        )
                        cursor_r = px - 8.0
                # Hairline divider under header
                div_y = ay + header_h + 4.0
                body.append(
                    f'<line x1="{ax + pad:.2f}" y1="{div_y:.2f}" x2="{ax + aw - pad:.2f}" y2="{div_y:.2f}" '
                    f'stroke="#E2E8F0" stroke-width="1.0"/>'
                )
            else:
                body.append(
                    self._render_text(
                        Vec2(vx + vw * 0.5, vy + pad * 0.75 + 8.0),
                        self.scene.title,
                        font_size=self.theme.font_size + 2.5,
                        color=self.theme.ink_color,
                        bold=True,
                    )
                )

        # Background panels & reaction-center glows (drawn behind molecules)
        for pnl in self.scene.panels:
            body.extend(self._render_panel(pnl))

        for glow in self.scene.glows:
            body.append(self._render_glow(glow))

        for rb in self.scene.brackets:
            body.extend(self._render_bracket(rb))

        for mol in self.scene.molecules:
            body.extend(self._render_molecule(mol))

        for ps in self.scene.plus_signs:
            body.append(
                self._render_text(
                    ps.pos,
                    "+",
                    font_size=self.theme.font_size + 1.5,
                    color=ps.color,
                    medium=True,
                )
            )

        for ra in self.scene.reaction_arrows:
            body.extend(self._render_reaction_arrow(ra))

        for rca in self.scene.curved_arrows:
            body.extend(self._render_curved_arrow(rca))

        for badge in self.scene.badges:
            body.extend(self._render_step_badge(badge))

        for ann in self.scene.annotations:
            body.append(
                self._render_text(
                    ann.pos,
                    ann.text,
                    font_size=ann.font_size or self.theme.annotation_font_size,
                    color=ann.color,
                    anchor=ann.align,
                    bold=ann.bold,
                    italic=ann.italic,
                )
            )

        # Optional publication footer key-takeaway bar
        if self.scene.footer_items:
            fy = ay + ah - footer_h + 6.0
            body.append(
                f'<line x1="{ax + pad:.2f}" y1="{fy:.2f}" x2="{ax + aw - pad:.2f}" y2="{fy:.2f}" '
                f'stroke="#E2E8F0" stroke-width="1.0"/>'
            )
            n_items = len(self.scene.footer_items)
            col_w = (aw - 2.0 * pad) / n_items
            for idx, (k_title, k_desc, k_color) in enumerate(self.scene.footer_items):
                cx = ax + pad + idx * col_w
                body.append(
                    f'<circle cx="{cx + 5.0:.2f}" cy="{fy + 18.0:.2f}" r="4.0" fill="{escape(k_color)}"/>'
                )
                body.append(
                    self._render_text(
                        Vec2(cx + 15.0, fy + 18.0),
                        k_title,
                        font_size=10.8,
                        color="#0F172A",
                        anchor="start",
                        bold=True,
                    )
                )
                body.append(
                    self._render_text(
                        Vec2(cx + 15.0, fy + 34.0),
                        k_desc,
                        font_size=10.2,
                        color="#475569",
                        anchor="start",
                    )
                )

        defs_parts: list[str] = []
        if self.scene.artboard_frame:
            defs_parts.append(
                '<filter id="md-card-shadow" x="-4%" y="-4%" width="108%" height="112%">'
                '<feDropShadow dx="0" dy="4" stdDeviation="8" flood-color="#0F172A" flood-opacity="0.08"/>'
                "</filter>"
            )
        defs_parts.extend(self._markers.values())

        defs_block = ""
        if defs_parts:
            defs_block = "<defs>\n  " + "\n  ".join(defs_parts) + "\n</defs>"

        svg_lines = [
            '<?xml version="1.0" encoding="UTF-8"?>',
            (
                f'<svg xmlns="http://www.w3.org/2000/svg" '
                f'width="{vw:.1f}" height="{vh:.1f}" '
                f'viewBox="{vx:.2f} {vy:.2f} {vw:.2f} {vh:.2f}">'
            ),
        ]
        if defs_block:
            svg_lines.append(defs_block)
        svg_lines.extend(body)
        svg_lines.append("</svg>")
        return "\n".join(svg_lines)


def render_svg(scene: Scene) -> str:
    """Convenience function to render a :class:`Scene` directly to an SVG string."""
    return SVGBackend(scene).render()
