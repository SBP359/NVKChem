"""Visual primitives, style themes, arrows, brackets, and compiled Scene model.

This module defines the high-level declarative objects used across all layout
engines and the SVG renderer:

* :class:`StyleTheme` — ACS 1996 typographic and geometric parameters.
* :class:`AnchorRef` — Declarative pointer to an atom, lone pair, or bond midpoint.
* :class:`CurvedArrow` — 2-electron (full) or 1-electron (fishhook) curved arrow.
* :class:`ReactionArrow` — Forward, equilibrium, resonance, retrosynthetic, or curved arrow.
* :class:`Bracket` — Square bracket enclosure with optional external charge/transition state ``‡``.
* :class:`Annotation` — Aligned species or mechanism callout text.
* :class:`SpeciesGroup` — Composite reaction node (one or more molecules, brackets, curved arrows).
* :class:`Scene` — Fully laid-out, collision-free intermediate representation ready for rendering.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

from nvkchem.core.geometry import BBox, CubicBezier, Vec2
from nvkchem.core.molecule import ACS_BOND_LENGTH, Molecule

CurvedArrowType = Literal["full", "fishhook"]
ReactionArrowType = Literal["forward", "equilibrium", "resonance", "retrosynthetic", "curved"]


@dataclass
class StyleTheme:
    """ACS 1996 publication-grade visual styling parameters.

    Args:
        bond_length: Uniform standard bond length in SVG units (default 36.0).
        bond_width: Stroke width for standard covalent bonds.
        double_bond_gap: Center-to-center spacing for double/triple bonds.
        wedge_width: Maximum half-width at the wide end of solid/hashed wedges.
        font_family: Clean sans-serif stack matching ACS Helvetica/Arial standard.
        font_size: Base atom symbol font size.
        sub_font_size: Subscript and superscript font size.
        reagent_font_size: Font size for reagent/condition labels above/below arrows.
        annotation_font_size: Font size for aligned species annotations.
        ink_color: Primary bond and atom ink color.
        curved_arrow_color: Default color for electron-pushing arrows.
        background: Canvas background color (``"none"`` for transparent).
        lone_pair_radius: Radius of each lone-pair electron dot.
        lone_pair_spacing: Distance between the two dots of a lone pair.
        lone_pair_offset: Radial clearance from atom center to lone pair center.
        charge_radius: Radius of circled formal charge rings (``⊕``, ``⊖``).
        bracket_width: Width of horizontal hooks on square brackets.
        canvas_padding: Outer whitespace margin around the rendered scheme.
    """

    bond_length: float = ACS_BOND_LENGTH
    bond_width: float = 1.7
    double_bond_gap: float = 6.2
    wedge_width: float = 3.1
    font_family: str = "'Helvetica Neue', Helvetica, Arial, 'DejaVu Sans', sans-serif"
    font_size: float = 14.0
    sub_font_size: float = 9.8
    reagent_font_size: float = 12.0
    annotation_font_size: float = 12.0
    ink_color: str = "#141414"
    curved_arrow_color: str = "#C41E3A"
    background: str = "#FFFFFF"
    lone_pair_radius: float = 1.65
    lone_pair_spacing: float = 4.4
    lone_pair_offset: float = 13.0
    charge_radius: float = 6.2
    bracket_width: float = 8.0
    canvas_padding: float = 28.0
    text_halo: bool = True
    arrow_halo: bool = True
    partial_charge_pills: bool = False
    card_background: str = "#FFFFFF"
    canvas_backdrop: str = "#FFFFFF"
    accent_color: str = "#1D4ED8"

    @classmethod
    def publication(cls) -> "StyleTheme":
        """High-craft Nature Chemistry / JACS editorial publication theme."""
        return cls(
            bond_length=38.0,
            bond_width=1.8,
            double_bond_gap=6.6,
            wedge_width=3.2,
            font_family="'Inter', 'Helvetica Neue', Helvetica, Arial, 'DejaVu Sans', sans-serif",
            font_size=14.5,
            sub_font_size=10.2,
            reagent_font_size=12.0,
            annotation_font_size=12.0,
            ink_color="#0F172A",
            curved_arrow_color="#DC2626",
            background="#FFFFFF",
            canvas_backdrop="#F1F5F9",
            card_background="#FFFFFF",
            accent_color="#1D4ED8",
            lone_pair_radius=1.75,
            lone_pair_spacing=4.6,
            lone_pair_offset=13.5,
            charge_radius=6.6,
            bracket_width=8.5,
            canvas_padding=32.0,
            text_halo=True,
            arrow_halo=True,
            partial_charge_pills=True,
        )


@dataclass(frozen=True, slots=True)
class AnchorRef:
    """Declarative reference to an electron-pushing arrow endpoint.

    Args:
        molecule: Name (ID) of the target :class:`Molecule`.
        kind: ``"atom"``, ``"lone_pair"``, or ``"bond"``.
        index: Zero-based atom index (for ``"atom"`` or ``"lone_pair"``) or bond index.
        lp_index: Zero-based lone-pair index on the atom (only for ``"lone_pair"``).

    Example:
        >>> src = AnchorRef.lone_pair("amine", atom=0, lp=0)
        >>> dst = AnchorRef.atom("enone", atom=2)
    """

    molecule: str
    kind: Literal["atom", "lone_pair", "bond"]
    index: int
    lp_index: int = 0

    @classmethod
    def atom(cls, molecule: str, atom: int) -> AnchorRef:
        """Create an anchor targeting an atom center/perimeter."""
        return cls(molecule=molecule, kind="atom", index=atom)

    @classmethod
    def lone_pair(cls, molecule: str, atom: int, lp: int = 0) -> AnchorRef:
        """Create an anchor targeting a specific lone pair on ``atom``."""
        return cls(molecule=molecule, kind="lone_pair", index=atom, lp_index=lp)

    @classmethod
    def bond(cls, molecule: str, bond: int) -> AnchorRef:
        """Create an anchor targeting the midpoint of ``bond``."""
        return cls(molecule=molecule, kind="bond", index=bond)


@dataclass
class CurvedArrow:
    """Electron-pushing curved arrow (2-electron full or 1-electron fishhook).

    Args:
        source: Starting :class:`AnchorRef` (lone pair, bond midpoint, or atom).
        target: Ending :class:`AnchorRef` (atom or bond midpoint; may be on another molecule).
        arrow_type: ``"full"`` (2e⁻) or ``"fishhook"`` (1e⁻ radical).
        color: Optional color override (defaults to ``theme.curved_arrow_color``).
        side: Forced deflection side (``"auto"``, ``"left"``, or ``"right"``).
        curvature: Optional explicit bulge ratio for manual tuning.
        control_offset: Optional 2D offset added to Bézier control points.
        start_trim: Optional custom start trim distance.
        end_trim: Optional custom end trim distance.
    """

    source: AnchorRef
    target: AnchorRef
    arrow_type: CurvedArrowType = "full"
    color: str | None = None
    side: Literal["auto", "left", "right"] = "auto"
    curvature: float | None = None
    control_offset: Vec2 | None = None
    start_trim: float | None = None
    end_trim: float | None = None


@dataclass
class ReactionArrow:
    """Reaction arrow connecting species in a linear, grid, or cycle layout.

    Args:
        arrow_type: ``"forward"``, ``"equilibrium"``, ``"resonance"``,
            ``"retrosynthetic"``, or ``"curved"``.
        above: Reagent/condition label placed above (or left of vertical) arrow.
        below: Reagent/condition label placed below (or right of vertical) arrow.
        color: Stroke and label color.
        length: Preferred minimum shaft length in SVG units.
        equilibrium_bias: Relative lengths for equilibrium harpoons
            (``"equal"``, ``"forward"``, or ``"reverse"``).
    """

    arrow_type: ReactionArrowType = "forward"
    above: str = ""
    below: str = ""
    color: str = "#111111"
    length: float = 68.0
    equilibrium_bias: Literal["equal", "forward", "reverse"] = "equal"


@dataclass
class Bracket:
    """Square bracket enclosure wrapping one or more molecules.

    Args:
        molecule_names: Names of molecules enclosed by the bracket.
        charge: External top-right superscript string (e.g., ``"+"``, ``"-"``, ``"‡"``).
        charge_circled: Whether to circle ``"+"`` or ``"-"`` on the bracket.
        color: Stroke and charge color.
        padding: Inner clearance between bracket walls and enclosed species.
        annotation: Optional label aligned below or above the bracket.
        annotation_pos: ``"below"`` or ``"above"``.
        annotation_color: Optional annotation text color.
    """

    molecule_names: list[str]
    charge: str = ""
    charge_circled: bool = False
    color: str = "#111111"
    padding: float = 10.0
    annotation: str | None = None
    annotation_pos: Literal["below", "above"] = "below"
    annotation_color: str | None = None


@dataclass
class Annotation:
    """Aligned text annotation placed relative to a species or absolute point.

    Args:
        text: Annotation text (supports chemical subscripts/superscripts).
        pos: Absolute world-space position (populated by layout engine if ``None``).
        color: Text fill color.
        font_size: Optional font size override.
        bold: Render in bold weight.
        italic: Render in italic style.
        align: Horizontal SVG ``text-anchor`` (``"middle"``, ``"start"``, ``"end"``).
    """

    text: str
    pos: Vec2 = field(default_factory=lambda: Vec2(0.0, 0.0))
    color: str = "#333333"
    font_size: float | None = None
    bold: bool = False
    italic: bool = False
    align: Literal["middle", "start", "end"] = "middle"


@dataclass
class SpeciesGroup:
    """A logical reaction state (step, grid cell, or catalytic cycle node).

    May contain one molecule or multiple co-reactants (separated by ``+`` signs
    or grouped tightly inside a shared ion-pair bracket), plus electron-pushing
    arrows and annotations.

    Args:
        id: Unique identifier for this reaction node.
        molecules: Ordered list of :class:`Molecule` objects in this state.
        show_plus: Insert ``+`` signs between multiple molecules.
        molecule_gap: Horizontal spacing between adjacent molecules in the group.
        bracket: Optional :class:`Bracket` wrapping all or a subset of molecules.
        curved_arrows: Electron-pushing arrows anchored within/between these molecules.
        annotation: Optional species-level caption aligned below/above the entire group.
        annotation_pos: ``"below"`` or ``"above"``.
        annotation_color: Optional color for the species-level annotation.
    """

    id: str
    molecules: list[Molecule]
    show_plus: bool = True
    molecule_gap: float = 34.0
    bracket: Bracket | None = None
    curved_arrows: list[CurvedArrow] = field(default_factory=list)
    annotation: str | None = None
    annotation_pos: Literal["below", "above"] = "below"
    annotation_color: str | None = None

    def __post_init__(self) -> None:
        seen: set[str] = set()
        for mol in self.molecules:
            if mol.name in seen:
                raise ValueError(
                    f"Duplicate molecule name {mol.name!r} within SpeciesGroup {self.id!r}; "
                    "each molecule in a step must have a unique name."
                )
            seen.add(mol.name)


# ---------------------------------------------------------------------------
# Compiled World-Space Scene Elements (output of Layout Engines)
# ---------------------------------------------------------------------------


@dataclass
class RenderedReactionArrow:
    """Laid-out reaction arrow with exact world-space endpoints or Bézier curve."""

    arrow: ReactionArrow
    start: Vec2
    end: Vec2
    curve: CubicBezier | None = None
    label_above_pos: Vec2 | None = None
    label_below_pos: Vec2 | None = None
    label_align: Literal["middle", "start", "end"] = "middle"


@dataclass
class RenderedCurvedArrow:
    """Laid-out electron-pushing arrow with its routed collision-free Bézier curve."""

    arrow: CurvedArrow
    curve: CubicBezier
    color: str


@dataclass
class RenderedBracket:
    """Laid-out square bracket with exact world-space bounding box."""

    bracket: Bracket
    bbox: BBox


@dataclass
class PlusSign:
    """A ``+`` separator placed between co-reactants."""

    pos: Vec2
    color: str = "#111111"




@dataclass
class HighlightPanel:
    """Rounded shaded background panel (for phase bands, TS cards, or product callouts)."""

    bbox: BBox
    fill: str = "#F8FAFC"
    stroke: str = "#E2E8F0"
    accent_left: str | None = None
    radius: float = 12.0
    label: str | None = None
    label_color: str = "#475569"


@dataclass
class PolygonGlow:
    """Soft translucent polygon highlight behind a concerted reaction center (e.g. 4-center TS)."""

    points: list[Vec2]
    fill: str = "#FEF2F2"
    stroke: str = "#FCA5A5"
    opacity: float = 0.72


@dataclass
class StepBadge:
    """Numbered circular step badge placed cleanly at the top-left of a step."""

    pos: Vec2
    number: str
    fill: str = "#0F172A"
    text_color: str = "#FFFFFF"
    radius: float = 10.5


@dataclass
class PillBadge:
    """Editorial pill badge (used in header metadata or key-property callouts)."""

    pos: Vec2
    text: str
    fill: str = "#EFF6FF"
    stroke: str = "#BFDBFE"
    text_color: str = "#1D4ED8"


@dataclass
class Scene:
    """Complete, world-space positioned chemical scheme ready for vector rendering.

    Args:
        theme: Active :class:`StyleTheme`.
        title: Optional scheme title placed cleanly at the top.
        molecules: All positioned :class:`Molecule` instances.
        reaction_arrows: All positioned :class:`RenderedReactionArrow` instances.
        curved_arrows: All routed :class:`RenderedCurvedArrow` instances.
        brackets: All positioned :class:`RenderedBracket` instances.
        plus_signs: All ``+`` co-reactant signs.
        annotations: All positioned :class:`Annotation` instances.
    """

    theme: StyleTheme = field(default_factory=StyleTheme)
    title: str | None = None
    subtitle: str | None = None
    header_pills: list[tuple[str, str, str, str]] = field(default_factory=list)
    footer_items: list[tuple[str, str, str]] = field(default_factory=list)
    panels: list[HighlightPanel] = field(default_factory=list)
    glows: list[PolygonGlow] = field(default_factory=list)
    badges: list[StepBadge] = field(default_factory=list)
    pills: list[PillBadge] = field(default_factory=list)
    artboard_frame: bool = False
    molecules: list[Molecule] = field(default_factory=list)
    reaction_arrows: list[RenderedReactionArrow] = field(default_factory=list)
    curved_arrows: list[RenderedCurvedArrow] = field(default_factory=list)
    brackets: list[RenderedBracket] = field(default_factory=list)
    plus_signs: list[PlusSign] = field(default_factory=list)
    annotations: list[Annotation] = field(default_factory=list)

    def bounding_box(self) -> BBox:
        """Compute the exact enclosing bounding box of every element in the scene."""
        boxes: list[BBox] = []
        for mol in self.molecules:
            boxes.append(
                mol.bounding_box(
                    include_annotations=True,
                    font_size=self.theme.font_size,
                    annotation_font_size=self.theme.annotation_font_size,
                )
            )
        for rb in self.brackets:
            b = rb.bbox
            if rb.bracket.charge:
                b = BBox(b.xmin, b.ymin - 10.0, b.xmax + 18.0, b.ymax)
            boxes.append(b)
        for ra in self.reaction_arrows:
            if ra.curve is not None:
                boxes.append(ra.curve.bbox().pad(6.0))
            else:
                boxes.append(BBox.from_points([ra.start, ra.end], padding=6.0))
            if ra.arrow.above and ra.label_above_pos is not None:
                boxes.append(BBox.from_center(ra.label_above_pos, len(ra.arrow.above) * 7.5 + 10.0, 18.0))
            if ra.arrow.below and ra.label_below_pos is not None:
                boxes.append(BBox.from_center(ra.label_below_pos, len(ra.arrow.below) * 7.5 + 10.0, 18.0))
        for ca in self.curved_arrows:
            boxes.append(ca.curve.bbox().pad(6.0))
        for ps in self.plus_signs:
            boxes.append(BBox.from_center(ps.pos, 14.0, 14.0))
        for pnl in self.panels:
            boxes.append(pnl.bbox)
        for bdg in self.badges:
            boxes.append(BBox.from_center(bdg.pos, bdg.radius * 2.2, bdg.radius * 2.2))
        for ann in self.annotations:
            fs = ann.font_size or self.theme.annotation_font_size
            w = max(len(ann.text) * fs * 0.58, 20.0)
            if ann.align == "middle":
                boxes.append(BBox.from_center(ann.pos, w, fs * 1.3))
            elif ann.align == "start":
                boxes.append(BBox(ann.pos.x, ann.pos.y - fs * 0.8, ann.pos.x + w, ann.pos.y + fs * 0.5))
            else:
                boxes.append(BBox(ann.pos.x - w, ann.pos.y - fs * 0.8, ann.pos.x, ann.pos.y + fs * 0.5))
        if not boxes:
            return BBox(0.0, 0.0, 200.0, 100.0)
        return BBox.merge(boxes)
