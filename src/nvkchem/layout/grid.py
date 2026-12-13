"""2D Grid / Mechanistic Box layout engine.

Places reaction species in a ``(row, col)`` matrix connected by horizontal,
vertical, or diagonal reaction and equilibrium arrows. Column widths and row
heights are computed dynamically from exact species bounding boxes and reagent
label dimensions so no elements ever overlap.
"""

from __future__ import annotations

from nvkchem.core.geometry import Vec2
from nvkchem.core.molecule import Molecule, estimate_formula_dimensions
from nvkchem.core.primitives import (
    ReactionArrow,
    RenderedReactionArrow,
    Scene,
    SpeciesGroup,
    StyleTheme,
)
from nvkchem.layout.linear import PlacedSpeciesGroup, layout_species_group


class GridLayout:
    """2D matrix layout for mechanistic boxes and thermodynamic cycles.

    Args:
        theme: Active :class:`StyleTheme`.
        col_gap: Minimum horizontal space between adjacent columns (for arrows).
        row_gap: Minimum vertical space between adjacent rows (for vertical arrows).
        arrow_padding: Clearance between species bounding box and arrow endpoints.
        title: Optional title placed above the grid.

    Example:
        >>> grid = GridLayout()
        >>> grid.add_species(0, 0, starting_material)
        >>> grid.add_species(0, 1, ion_pair)
        >>> grid.add_species(1, 1, oxonium)
        >>> grid.add_arrow((0, 0), (0, 1), ReactionArrow("equilibrium", above="slow"))
        >>> grid.add_arrow((0, 1), (1, 1), ReactionArrow("forward", above="+ H2O"))
        >>> scene = grid.build()
    """

    def __init__(
        self,
        *,
        theme: StyleTheme | None = None,
        col_gap: float = 96.0,
        row_gap: float = 84.0,
        arrow_padding: float = 16.0,
        title: str | None = None,
    ) -> None:
        self.theme: StyleTheme = theme or StyleTheme()
        self.col_gap: float = col_gap
        self.row_gap: float = row_gap
        self.arrow_padding: float = arrow_padding
        self.title: str | None = title
        self._cells: dict[tuple[int, int], SpeciesGroup] = {}
        self._arrows: list[tuple[tuple[int, int], tuple[int, int], ReactionArrow]] = []

    def add_species(
        self,
        row: int,
        col: int,
        species: SpeciesGroup | Molecule,
    ) -> GridLayout:
        """Place a :class:`SpeciesGroup` or :class:`Molecule` at grid cell ``(row, col)``."""
        group = SpeciesGroup(id=species.name, molecules=[species]) if isinstance(species, Molecule) else species
        self._cells[(row, col)] = group
        return self

    def add_arrow(
        self,
        src: tuple[int, int],
        dst: tuple[int, int],
        arrow: ReactionArrow | None = None,
    ) -> GridLayout:
        """Connect grid cell ``src`` to grid cell ``dst`` with ``arrow``."""
        self._arrows.append((src, dst, arrow or ReactionArrow("forward")))
        return self

    def build(self) -> Scene:
        """Compile the 2D grid into a collision-free :class:`Scene`."""
        scene = Scene(theme=self.theme, title=self.title)
        if not self._cells:
            return scene

        placed: dict[tuple[int, int], PlacedSpeciesGroup] = {
            coord: layout_species_group(grp, self.theme) for coord, grp in self._cells.items()
        }

        rows = sorted({r for r, _ in placed})
        cols = sorted({c for _, c in placed})

        # Compute exact max width per column and max height per row
        col_widths: dict[int, float] = {
            c: max(placed[(r, c)].bbox.width for r in rows if (r, c) in placed) for c in cols
        }
        row_heights: dict[int, float] = {
            r: max(placed[(r, c)].bbox.height for c in cols if (r, c) in placed) for r in rows
        }

        # Expand inter-column gaps if horizontal arrows have wide reagent labels
        col_gaps: dict[tuple[int, int], float] = {}
        for i in range(len(cols) - 1):
            col_gaps[(cols[i], cols[i + 1])] = self.col_gap
        row_gaps: dict[tuple[int, int], float] = {}
        for i in range(len(rows) - 1):
            row_gaps[(rows[i], rows[i + 1])] = self.row_gap

        for (r1, c1), (r2, c2), arr in self._arrows:
            if r1 == r2 and abs(c2 - c1) == 1:
                key = (min(c1, c2), max(c1, c2))
                w_a = estimate_formula_dimensions(arr.above, self.theme.reagent_font_size)[0] if arr.above else 0.0
                w_b = estimate_formula_dimensions(arr.below, self.theme.reagent_font_size)[0] if arr.below else 0.0
                needed = max(arr.length, max(w_a, w_b) + 20.0) + 2.0 * self.arrow_padding
                col_gaps[key] = max(col_gaps.get(key, self.col_gap), needed)
            elif c1 == c2 and abs(r2 - r1) == 1:
                key = (min(r1, r2), max(r1, r2))
                needed = max(arr.length, 54.0) + 2.0 * self.arrow_padding
                row_gaps[key] = max(row_gaps.get(key, self.row_gap), needed)

        # Compute cell center coordinates
        col_center_x: dict[int, float] = {}
        cx = 0.0
        for idx, c in enumerate(cols):
            w = col_widths[c]
            col_center_x[c] = cx + w * 0.5
            cx += w
            if idx < len(cols) - 1:
                cx += col_gaps[(c, cols[idx + 1])]

        row_center_y: dict[int, float] = {}
        cy = 0.0
        for idx, r in enumerate(rows):
            h = row_heights[r]
            row_center_y[r] = cy + h * 0.5
            cy += h
            if idx < len(rows) - 1:
                cy += row_gaps[(r, rows[idx + 1])]

        # Translate each cell to its grid center
        for (r, c), grp in placed.items():
            target_center = Vec2(col_center_x[c], row_center_y[r])
            delta = target_center - grp.bbox.center
            grp.translate(delta)
            grp.emit_into(scene)

        # Route reaction arrows between exact cell bounding-box edges
        for src_coord, dst_coord, arr in self._arrows:
            if src_coord not in placed or dst_coord not in placed:
                raise KeyError(f"Grid arrow references empty cell: {src_coord} -> {dst_coord}")
            b1 = placed[src_coord].bbox
            b2 = placed[dst_coord].bbox
            r1, c1 = src_coord
            r2, c2 = dst_coord

            if r1 == r2:
                # Horizontal arrow
                y = (b1.center.y + b2.center.y) * 0.5
                if c2 > c1:
                    start = Vec2(b1.xmax + self.arrow_padding, y)
                    end = Vec2(b2.xmin - self.arrow_padding, y)
                else:
                    start = Vec2(b1.xmin - self.arrow_padding, y)
                    end = Vec2(b2.xmax + self.arrow_padding, y)
                mid_x = (start.x + end.x) * 0.5
                scene.reaction_arrows.append(
                    RenderedReactionArrow(
                        arrow=arr,
                        start=start,
                        end=end,
                        label_above_pos=Vec2(mid_x, y - 12.0) if arr.above else None,
                        label_below_pos=Vec2(mid_x, y + 18.0) if arr.below else None,
                        label_align="middle",
                    )
                )
            elif c1 == c2:
                # Vertical arrow (place `above` to the right, `below` to the left)
                x = (b1.center.x + b2.center.x) * 0.5
                if r2 > r1:
                    start = Vec2(x, b1.ymax + self.arrow_padding)
                    end = Vec2(x, b2.ymin - self.arrow_padding)
                else:
                    start = Vec2(x, b1.ymin - self.arrow_padding)
                    end = Vec2(x, b2.ymax + self.arrow_padding)
                mid_y = (start.y + end.y) * 0.5
                scene.reaction_arrows.append(
                    RenderedReactionArrow(
                        arrow=arr,
                        start=start,
                        end=end,
                        label_above_pos=Vec2(x + 14.0, mid_y + 4.0) if arr.above else None,
                        label_below_pos=Vec2(x - 14.0, mid_y + 4.0) if arr.below else None,
                        label_align="start",
                    )
                )
            else:
                # Diagonal arrow clipped to bounding box radii
                direction = (b2.center - b1.center).normalized()
                r_src = max(b1.width, b1.height) * 0.5 + self.arrow_padding
                r_dst = max(b2.width, b2.height) * 0.5 + self.arrow_padding
                start = b1.center + direction * r_src
                end = b2.center - direction * r_dst
                mid = start.lerp(end, 0.5)
                normal = direction.perp_left()
                scene.reaction_arrows.append(
                    RenderedReactionArrow(
                        arrow=arr,
                        start=start,
                        end=end,
                        label_above_pos=mid + normal * 14.0 if arr.above else None,
                        label_below_pos=mid - normal * 14.0 if arr.below else None,
                        label_align="middle",
                    )
                )

        return scene
