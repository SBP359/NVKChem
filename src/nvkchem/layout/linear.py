"""Linear and multi-row wrapping reaction mechanism layout engine.

Provides :func:`layout_species_group` (reused by Grid and Cycle layouts) and
:class:`LinearLayout` for left-to-right multi-step mechanisms that wrap cleanly
onto subsequent rows with exact bounding-box clearance.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Sequence

from nvkchem.core.geometry import BBox, Vec2, route_curved_arrow
from nvkchem.core.molecule import Molecule, estimate_formula_dimensions
from nvkchem.core.primitives import (
    Annotation,
    PlusSign,
    ReactionArrow,
    RenderedBracket,
    RenderedCurvedArrow,
    RenderedReactionArrow,
    Scene,
    SpeciesGroup,
    StyleTheme,
)


@dataclass
class PlacedSpeciesGroup:
    """A :class:`SpeciesGroup` materialized in local coordinates centered around y=0."""

    group: SpeciesGroup
    molecules: list[Molecule]
    plus_signs: list[PlusSign] = field(default_factory=list)
    brackets: list[RenderedBracket] = field(default_factory=list)
    curved_arrows: list[RenderedCurvedArrow] = field(default_factory=list)
    annotations: list[Annotation] = field(default_factory=list)
    bbox: BBox = field(default_factory=lambda: BBox(0.0, 0.0, 0.0, 0.0))

    def translate(self, offset: Vec2) -> PlacedSpeciesGroup:
        """Translate all elements of this placed group by ``offset`` in place."""
        for mol in self.molecules:
            mol.translate(offset.x, offset.y)
        for ps in self.plus_signs:
            ps.pos = ps.pos + offset
        for rb in self.brackets:
            rb.bbox = rb.bbox.translate(offset)
        for ca in self.curved_arrows:
            c = ca.curve
            ca.curve = type(c)(c.p0 + offset, c.p1 + offset, c.p2 + offset, c.p3 + offset)
        for ann in self.annotations:
            ann.pos = ann.pos + offset
        self.bbox = self.bbox.translate(offset)
        return self

    def emit_into(self, scene: Scene) -> None:
        """Append all materialized elements into ``scene``."""
        scene.molecules.extend(self.molecules)
        scene.plus_signs.extend(self.plus_signs)
        scene.brackets.extend(self.brackets)
        scene.curved_arrows.extend(self.curved_arrows)
        scene.annotations.extend(self.annotations)


def layout_species_group(group: SpeciesGroup, theme: StyleTheme) -> PlacedSpeciesGroup:
    """Lay out a :class:`SpeciesGroup` cleanly centered at ``(0, 0)``.

    Positions co-reactant molecules side-by-side along a shared horizontal axis,
    inserts ``+`` signs when ``group.show_plus`` is True, computes square
    brackets, routes all intra- and inter-molecular electron-pushing curved
    arrows with collision avoidance, and places species-level annotations.

    Args:
        group: Declarative :class:`SpeciesGroup` to materialize.
        theme: Active :class:`StyleTheme`.

    Returns:
        A :class:`PlacedSpeciesGroup` whose ``bbox`` encloses every visual element.
    """
    mols = [m.copy() for m in group.molecules]
    plus_signs: list[PlusSign] = []
    mol_boxes: dict[str, BBox] = {}

    cursor_x = 0.0
    for idx, mol in enumerate(mols):
        bb = mol.bounding_box(
            include_annotations=False,
            font_size=theme.font_size,
            annotation_font_size=theme.annotation_font_size,
        )
        # Align core molecular center to y = 0 and left edge to cursor_x
        mol.translate(cursor_x - bb.xmin, -bb.center.y)
        placed_bb = mol.bounding_box(
            include_annotations=True,
            font_size=theme.font_size,
            annotation_font_size=theme.annotation_font_size,
        )
        mol_boxes[mol.name] = placed_bb
        if idx < len(mols) - 1:
            if group.show_plus:
                plus_x = placed_bb.xmax + group.molecule_gap * 0.5
                plus_signs.append(PlusSign(pos=Vec2(plus_x, 0.0), color=theme.ink_color))
            cursor_x = placed_bb.xmax + group.molecule_gap

    mol_by_name = {m.name: m for m in mols}

    # Route curved arrows across all molecules in this group
    all_obstacles: list[BBox] = []
    for m in mols:
        all_obstacles.extend(m.obstacle_boxes(font_size=theme.font_size))

    routed_arrows: list[RenderedCurvedArrow] = []
    for ca in group.curved_arrows:
        src_mol = mol_by_name.get(ca.source.molecule)
        dst_mol = mol_by_name.get(ca.target.molecule)
        if src_mol is None or dst_mol is None:
            raise KeyError(
                f"CurvedArrow references unknown molecule(s): "
                f"{ca.source.molecule!r} -> {ca.target.molecule!r} in group {group.id!r}"
            )
        p_start, n_start = src_mol.anchor_point(
            ca.source.kind, ca.source.index, ca.source.lp_index, font_size=theme.font_size
        )
        p_end, n_end = dst_mol.anchor_point(
            ca.target.kind, ca.target.index, ca.target.lp_index, font_size=theme.font_size
        )
        default_start_trim = 3.5 if ca.source.kind == "lone_pair" else 4.5
        default_end_trim = 10.0 if ca.target.kind == "atom" else 5.5
        curve = route_curved_arrow(
            p_start,
            p_end,
            obstacles=all_obstacles,
            side=ca.side,
            curvature=ca.curvature,
            control_offset=ca.control_offset,
            start_normal=n_start,
            end_normal=n_end,
            start_trim=ca.start_trim if ca.start_trim is not None else default_start_trim,
            end_trim=ca.end_trim if ca.end_trim is not None else default_end_trim,
        )
        routed_arrows.append(
            RenderedCurvedArrow(
                arrow=ca,
                curve=curve,
                color=ca.color or theme.curved_arrow_color,
            )
        )

    # Brackets
    rendered_brackets: list[RenderedBracket] = []
    annotations: list[Annotation] = []
    if group.bracket is not None:
        target_names = group.bracket.molecule_names or [m.name for m in mols]
        target_boxes = [
            mol_by_name[n].bounding_box(
                include_annotations=False,
                font_size=theme.font_size,
                annotation_font_size=theme.annotation_font_size,
            )
            for n in target_names
            if n in mol_by_name
        ]
        # Include any curved arrows anchored strictly within bracketed molecules
        for rca in routed_arrows:
            if (
                rca.arrow.source.molecule in target_names
                and rca.arrow.target.molecule in target_names
            ):
                target_boxes.append(rca.curve.bbox())
        if target_boxes:
            br_bb = BBox.merge(target_boxes).pad(group.bracket.padding, group.bracket.padding * 0.85)
            rendered_brackets.append(RenderedBracket(bracket=group.bracket, bbox=br_bb))
            if group.bracket.annotation:
                aw, ah = estimate_formula_dimensions(
                    group.bracket.annotation, theme.annotation_font_size
                )
                ay = (
                    br_bb.ymax + 8.0 + ah * 0.6
                    if group.bracket.annotation_pos == "below"
                    else br_bb.ymin - 8.0 - ah * 0.3
                )
                annotations.append(
                    Annotation(
                        text=group.bracket.annotation,
                        pos=Vec2(br_bb.center.x, ay),
                        color=group.bracket.annotation_color or theme.ink_color,
                        font_size=theme.annotation_font_size,
                    )
                )

    # Compute aggregate bbox before adding group-level annotation
    agg_boxes: list[BBox] = [
        m.bounding_box(
            include_annotations=True,
            font_size=theme.font_size,
            annotation_font_size=theme.annotation_font_size,
        )
        for m in mols
    ]
    for rb in rendered_brackets:
        b = rb.bbox
        if rb.bracket.charge:
            b = BBox(b.xmin, b.ymin - 10.0, b.xmax + 16.0, b.ymax)
        agg_boxes.append(b)
    for rca in routed_arrows:
        agg_boxes.append(rca.curve.bbox().pad(4.0))
    for ann in annotations:
        aw, ah = estimate_formula_dimensions(ann.text, ann.font_size or theme.annotation_font_size)
        agg_boxes.append(BBox.from_center(ann.pos, aw, ah))

    total_bb = BBox.merge(agg_boxes) if agg_boxes else BBox(0.0, 0.0, 20.0, 20.0)

    if group.annotation:
        aw, ah = estimate_formula_dimensions(group.annotation, theme.annotation_font_size)
        ay = (
            total_bb.ymax + 10.0 + ah * 0.6
            if group.annotation_pos == "below"
            else total_bb.ymin - 10.0 - ah * 0.3
        )
        ann = Annotation(
            text=group.annotation,
            pos=Vec2(total_bb.center.x, ay),
            color=group.annotation_color or "#333333",
            font_size=theme.annotation_font_size,
        )
        annotations.append(ann)
        total_bb = total_bb.union(BBox.from_center(ann.pos, aw, ah))

    placed = PlacedSpeciesGroup(
        group=group,
        molecules=mols,
        plus_signs=plus_signs,
        brackets=rendered_brackets,
        curved_arrows=routed_arrows,
        annotations=annotations,
        bbox=total_bb,
    )
    # Center horizontally around x = 0 while preserving vertical molecular baseline
    placed.translate(Vec2(-total_bb.center.x, 0.0))
    return placed


def _arrow_required_length(arrow: ReactionArrow, theme: StyleTheme) -> float:
    """Compute minimum arrow length so reagent labels never collide with adjacent species."""
    w_above = estimate_formula_dimensions(arrow.above, theme.reagent_font_size)[0] if arrow.above else 0.0
    w_below = estimate_formula_dimensions(arrow.below, theme.reagent_font_size)[0] if arrow.below else 0.0
    return max(arrow.length, max(w_above, w_below) + 22.0)


class LinearLayout:
    """Single-row or automatically multi-row wrapping linear reaction layout.

    Places reaction steps left-to-right separated by :class:`ReactionArrow`
    connectors. When a row exceeds ``max_width``, the next step wraps cleanly
    onto a new row below with guaranteed vertical clearance and a leading
    continuation arrow.

    Args:
        theme: Active :class:`StyleTheme`.
        max_width: Maximum horizontal width before wrapping to a new row.
        arrow_padding: Horizontal gap between a species bounding box and arrow tips.
        row_gap: Minimum vertical clearance between consecutive rows.
        title: Optional scheme title rendered above the first row.

    Example:
        >>> layout = LinearLayout(max_width=860.0)
        >>> layout.add_step(step1)
        >>> layout.add_step(step2, arrow=ReactionArrow("equilibrium", above="H+"))
        >>> scene = layout.build()
    """

    def __init__(
        self,
        *,
        theme: StyleTheme | None = None,
        max_width: float = 960.0,
        arrow_padding: float = 16.0,
        row_gap: float = 42.0,
        center_rows: bool = True,
        title: str | None = None,
    ) -> None:
        self.theme: StyleTheme = theme or StyleTheme()
        self.max_width: float = max_width
        self.arrow_padding: float = arrow_padding
        self.row_gap: float = row_gap
        self.center_rows: bool = center_rows
        self.title: str | None = title
        self._steps: list[tuple[ReactionArrow | None, SpeciesGroup]] = []

    def add_step(
        self,
        species: SpeciesGroup | Molecule,
        *,
        arrow: ReactionArrow | None = None,
    ) -> LinearLayout:
        """Append a reaction step (and optional incoming arrow from the previous step)."""
        if isinstance(species, Molecule):
            group = SpeciesGroup(id=species.name, molecules=[species])
        else:
            group = species
        if self._steps and arrow is None:
            arrow = ReactionArrow("forward")
        self._steps.append((arrow if self._steps else None, group))
        return self

    def build(self) -> Scene:
        """Compile all steps into a collision-free :class:`Scene`."""
        scene = Scene(theme=self.theme, title=self.title)
        if not self._steps:
            return scene

        placed_steps: list[tuple[ReactionArrow | None, PlacedSpeciesGroup]] = [
            (arr, layout_species_group(grp, self.theme)) for arr, grp in self._steps
        ]

        # Partition into rows respecting max_width
        rows: list[list[tuple[ReactionArrow | None, PlacedSpeciesGroup]]] = []
        current_row: list[tuple[ReactionArrow | None, PlacedSpeciesGroup]] = []
        current_w = 0.0

        for arr, placed in placed_steps:
            arr_span = (
                _arrow_required_length(arr, self.theme) + 2.0 * self.arrow_padding
                if arr is not None
                else 0.0
            )
            step_w = placed.bbox.width
            if current_row and (current_w + arr_span + step_w > self.max_width):
                rows.append(current_row)
                current_row = [(arr, placed)]
                current_w = arr_span + step_w
            else:
                current_row.append((arr, placed))
                current_w += arr_span + step_w
        if current_row:
            rows.append(current_row)

        # Pre-compute total width of each row so shorter wrapped rows can be centered symmetrically
        row_widths: list[float] = []
        for row_idx, row in enumerate(rows):
            w = 0.0
            for col_idx, (arr, placed) in enumerate(row):
                if arr is not None:
                    arr_len = _arrow_required_length(arr, self.theme)
                    w += arr_len + (self.arrow_padding if (col_idx == 0 and row_idx > 0) else 2.0 * self.arrow_padding)
                w += placed.bbox.width
            row_widths.append(w)
        max_row_width = max(row_widths) if row_widths else 0.0

        # Position each row vertically with exact bounding-box clearance
        cursor_y = 0.0
        for row_idx, row in enumerate(rows):
            # Determine vertical extent above and below y=0 in this row
            min_y = min(p.bbox.ymin for _, p in row)
            max_y = max(p.bbox.ymax for _, p in row)
            # Account for arrow labels above/below y=0
            for arr, _ in row:
                if arr is not None and arr.above:
                    min_y = min(min_y, -26.0)
                if arr is not None and arr.below:
                    max_y = max(max_y, 26.0)

            baseline_y = cursor_y - min_y
            cursor_x = (max_row_width - row_widths[row_idx]) * 0.5 if self.center_rows else 0.0

            for col_idx, (arr, placed) in enumerate(row):
                if arr is not None:
                    arr_len = _arrow_required_length(arr, self.theme)
                    if col_idx == 0 and row_idx > 0:
                        # Leading continuation arrow on wrapped row
                        start = Vec2(cursor_x, baseline_y)
                        end = Vec2(cursor_x + arr_len, baseline_y)
                    else:
                        start = Vec2(cursor_x + self.arrow_padding, baseline_y)
                        end = Vec2(start.x + arr_len, baseline_y)
                    mid_x = (start.x + end.x) * 0.5
                    scene.reaction_arrows.append(
                        RenderedReactionArrow(
                            arrow=arr,
                            start=start,
                            end=end,
                            label_above_pos=Vec2(mid_x, baseline_y - 12.0) if arr.above else None,
                            label_below_pos=Vec2(mid_x, baseline_y + 18.0) if arr.below else None,
                        )
                    )
                    cursor_x = end.x + self.arrow_padding

                dx = cursor_x - placed.bbox.xmin
                placed.translate(Vec2(dx, baseline_y))
                placed.emit_into(scene)
                cursor_x = placed.bbox.xmax

            cursor_y = baseline_y + max_y + self.row_gap

        return scene
