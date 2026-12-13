"""Catalytic cycle layout engine with elliptical arcs and tangential branches.

Places catalytic intermediates around an ellipse (with automatic radius
expansion to guarantee zero overlap between node bounding boxes), connects
consecutive intermediates with smooth curved cycle arrows, and supports
tangential entry/exit branch arrows for entering substrates and departing
products.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Literal

from nvkchem.core.geometry import BBox, CubicBezier, Vec2
from nvkchem.core.molecule import Molecule, estimate_formula_dimensions
from nvkchem.core.primitives import (
    Annotation,
    ReactionArrow,
    RenderedReactionArrow,
    Scene,
    SpeciesGroup,
    StyleTheme,
)
from nvkchem.layout.linear import PlacedSpeciesGroup, layout_species_group


@dataclass
class CycleBranch:
    """A tangential entry (substrate) or exit (product) arrow along a cycle arc.

    Args:
        kind: ``"entry"`` (arrow curves inward to merge into the cycle) or
            ``"exit"`` (arrow departs tangentially outward from the cycle).
        label: Optional chemical formula/text label at the exterior tip.
        species: Optional full :class:`Molecule` or :class:`SpeciesGroup` placed
            at the exterior tip of the branch arrow.
        t_pos: Normalized position along the arc in ``(0.15, 0.85)`` where the
            branch merges or departs (default ``0.5``).
        branch_length: Outward radial reach of the branch arrow.
        tangential_span: Tangential lead-in / lead-out span along the ellipse.
        color: Optional stroke and label color.
    """

    kind: Literal["entry", "exit"]
    label: str = ""
    species: SpeciesGroup | Molecule | None = None
    t_pos: float = 0.5
    branch_length: float = 54.0
    tangential_span: float = 42.0
    color: str = "#111111"


@dataclass
class _CycleEdge:
    src_idx: int
    dst_idx: int
    arrow: ReactionArrow
    branches: list[CycleBranch]


def _ellipse_point(rx: float, ry: float, theta: float) -> Vec2:
    """Point on ellipse centered at origin in SVG coordinates (y down)."""
    return Vec2(rx * math.cos(theta), ry * math.sin(theta))


def _ellipse_tangent(rx: float, ry: float, theta: float, direction: float = 1.0) -> Vec2:
    """Unit tangent vector on ellipse in direction ``+1`` (clockwise in SVG) or ``-1``."""
    return Vec2(-rx * math.sin(theta) * direction, ry * math.cos(theta) * direction).normalized()


def _ellipse_outward_normal(rx: float, ry: float, theta: float) -> Vec2:
    """Unit outward normal vector on ellipse at parametric angle ``theta``."""
    return Vec2(math.cos(theta) / max(rx, 1e-6), math.sin(theta) / max(ry, 1e-6)).normalized()


def _ellipse_arc_bezier(rx: float, ry: float, theta1: float, theta2: float) -> CubicBezier:
    """Exact cubic Bézier approximation of an elliptical arc from ``theta1`` to ``theta2``."""
    dtheta = theta2 - theta1
    alpha = (4.0 / 3.0) * math.tan(dtheta * 0.25)
    p0 = _ellipse_point(rx, ry, theta1)
    p3 = _ellipse_point(rx, ry, theta2)
    dp0 = Vec2(-rx * math.sin(theta1), ry * math.cos(theta1))
    dp3 = Vec2(-rx * math.sin(theta2), ry * math.cos(theta2))
    return CubicBezier(p0, p0 + dp0 * alpha, p3 - dp3 * alpha, p3)


class CycleLayout:
    """Circular or elliptical catalytic cycle layout with tangential branches.

    Args:
        theme: Active :class:`StyleTheme`.
        radius_x: Initial horizontal semi-axis of the cycle ellipse.
        radius_y: Initial vertical semi-axis of the cycle ellipse.
        clockwise: Traverse intermediates clockwise (default True, starting at top).
        start_angle_deg: Starting angle in SVG degrees (``-90`` = 12 o'clock).
        auto_radius: Automatically expand ``(radius_x, radius_y)`` if needed so
            adjacent intermediate bounding boxes never collide.
        center_label: Optional label placed in the center of the catalytic cycle
            (e.g., ``"Catalytic Cycle"``).
        title: Optional title above the entire figure.

    Example:
        >>> cycle = CycleLayout(radius_x=230, radius_y=190, center_label="Lewis Base Catalysis")
        >>> i0 = cycle.add_node(catalyst)
        >>> i1 = cycle.add_node(adduct)
        >>> cycle.add_step(i0, i1, branches=[CycleBranch("entry", label="SiCl4")])
        >>> scene = cycle.build()
    """

    def __init__(
        self,
        *,
        theme: StyleTheme | None = None,
        radius_x: float = 220.0,
        radius_y: float = 185.0,
        clockwise: bool = True,
        start_angle_deg: float = -90.0,
        auto_radius: bool = True,
        center_label: str | None = None,
        title: str | None = None,
    ) -> None:
        self.theme: StyleTheme = theme or StyleTheme()
        self.radius_x: float = radius_x
        self.radius_y: float = radius_y
        self.clockwise: bool = clockwise
        self.start_angle_deg: float = start_angle_deg
        self.auto_radius: bool = auto_radius
        self.center_label: str | None = center_label
        self.title: str | None = title
        self._nodes: list[tuple[SpeciesGroup, float | None]] = []
        self._edges: list[_CycleEdge] = []

    def add_node(
        self,
        species: SpeciesGroup | Molecule,
        *,
        angle_deg: float | None = None,
    ) -> int:
        """Add an intermediate node around the cycle and return its zero-based index."""
        group = SpeciesGroup(id=species.name, molecules=[species]) if isinstance(species, Molecule) else species
        idx = len(self._nodes)
        self._nodes.append((group, angle_deg))
        return idx

    def add_step(
        self,
        src_idx: int,
        dst_idx: int,
        *,
        arrow: ReactionArrow | None = None,
        branches: list[CycleBranch] | None = None,
    ) -> CycleLayout:
        """Connect cycle node ``src_idx`` to ``dst_idx`` with a curved cycle arrow and branches."""
        arr = arrow or ReactionArrow("curved")
        if arr.arrow_type == "forward":
            arr = ReactionArrow(
                "curved",
                above=arr.above,
                below=arr.below,
                color=arr.color,
                length=arr.length,
            )
        self._edges.append(_CycleEdge(src_idx, dst_idx, arr, branches or []))
        return self

    def build(self) -> Scene:
        """Compile the catalytic cycle into a collision-free :class:`Scene`."""
        scene = Scene(theme=self.theme, title=self.title)
        n = len(self._nodes)
        if n == 0:
            return scene

        placed_nodes: list[PlacedSpeciesGroup] = [
            layout_species_group(grp, self.theme) for grp, _ in self._nodes
        ]

        direction = 1.0 if self.clockwise else -1.0
        start_rad = math.radians(self.start_angle_deg)
        angles: list[float] = []
        for idx, (_, explicit_deg) in enumerate(self._nodes):
            if explicit_deg is not None:
                angles.append(math.radians(explicit_deg))
            else:
                angles.append(start_rad + direction * idx * (2.0 * math.pi / n))

        # Auto-expand ellipse radii until all node bounding boxes have comfortable clearance
        rx, ry = self.radius_x, self.radius_y
        if self.auto_radius and n >= 2:
            for _ in range(25):
                boxes = [
                    placed_nodes[i].bbox.translate(
                        _ellipse_point(rx, ry, angles[i]) - placed_nodes[i].bbox.center
                    )
                    for i in range(n)
                ]
                collision = False
                for i in range(n):
                    for j in range(i + 1, n):
                        if boxes[i].intersects(boxes[j], margin=48.0):
                            collision = True
                            break
                    if collision:
                        break
                if not collision:
                    break
                rx *= 1.12
                ry *= 1.12

        # Position nodes on the ellipse
        node_boxes: list[BBox] = []
        for i, placed in enumerate(placed_nodes):
            target = _ellipse_point(rx, ry, angles[i])
            placed.translate(target - placed.bbox.center)
            placed.emit_into(scene)
            node_boxes.append(placed.bbox)

        if self.center_label:
            for line_idx, line in enumerate(self.center_label.splitlines()):
                y_off = (line_idx - (len(self.center_label.splitlines()) - 1) * 0.5) * 16.0
                scene.annotations.append(
                    Annotation(
                        text=line.strip(),
                        pos=Vec2(0.0, y_off),
                        color="#444444",
                        font_size=self.theme.annotation_font_size + 0.5,
                        bold=(line_idx == 0),
                    )
                )

        # Default cycle edges if user added nodes without explicit add_step calls
        edges = self._edges
        if not edges and n >= 2:
            edges = [
                _CycleEdge(i, (i + 1) % n, ReactionArrow("curved"), []) for i in range(n)
            ]

        # Render curved cycle arrows & tangential entry/exit branches
        for edge in edges:
            a1 = angles[edge.src_idx]
            a2 = angles[edge.dst_idx]
            # Normalize sweep along cycle direction
            dtheta = (a2 - a1) * direction
            while dtheta <= 0.0:
                dtheta += 2.0 * math.pi
            theta_end = a1 + direction * dtheta

            # Trim arc endpoints cleanly outside padded source & destination bounding boxes
            b_src = node_boxes[edge.src_idx].pad(14.0)
            b_dst = node_boxes[edge.dst_idx].pad(14.0)

            t_start = 0.05
            while t_start < 0.45 and b_src.contains_point(
                _ellipse_point(rx, ry, a1 + direction * dtheta * t_start)
            ):
                t_start += 0.02

            t_stop = 0.95
            while t_stop > 0.55 and b_dst.contains_point(
                _ellipse_point(rx, ry, a1 + direction * dtheta * t_stop)
            ):
                t_stop -= 0.02

            th_s = a1 + direction * dtheta * t_start
            th_e = a1 + direction * dtheta * t_stop
            arc_curve = _ellipse_arc_bezier(rx, ry, th_s, th_e)

            th_mid = 0.5 * (th_s + th_e)
            p_mid = _ellipse_point(rx, ry, th_mid)
            n_out = _ellipse_outward_normal(rx, ry, th_mid)

            lbl_align = "end" if n_out.x < -0.35 else ("start" if n_out.x > 0.35 else "middle")
            scene.reaction_arrows.append(
                RenderedReactionArrow(
                    arrow=edge.arrow,
                    start=arc_curve.p0,
                    end=arc_curve.p3,
                    curve=arc_curve,
                    label_above_pos=p_mid + n_out * 22.0 if edge.arrow.above else None,
                    label_below_pos=p_mid - n_out * 22.0 if edge.arrow.below else None,
                    label_align=lbl_align,
                )
            )

            # Tangential entry / exit branch arrows
            for br in edge.branches:
                th_b = th_s + (th_e - th_s) * br.t_pos
                p_join = _ellipse_point(rx, ry, th_b)
                t_hat = _ellipse_tangent(rx, ry, th_b, direction=direction)
                n_hat = _ellipse_outward_normal(rx, ry, th_b)

                if br.kind == "entry":
                    # Substrate enters from exterior along a smooth single-bend curve merging tangentially into p_join
                    p_ext = p_join - t_hat * br.tangential_span + n_hat * br.branch_length
                    c1 = p_join - t_hat * (br.tangential_span * 0.85) + n_hat * (br.branch_length * 0.45)
                    c2 = p_join - t_hat * (br.tangential_span * 0.45) + n_hat * (br.branch_length * 0.05)
                    br_curve = CubicBezier(p_ext, c1, c2, p_join)
                    tip_pos = p_ext
                    tip_out = (-t_hat * 0.35 + n_hat).normalized()
                    br_arrow = ReactionArrow("curved", color=br.color)
                else:
                    # Product departs tangentially from p_join along a smooth single-bend curve to p_ext
                    p_ext = p_join + t_hat * br.tangential_span + n_hat * br.branch_length
                    c1 = p_join + t_hat * (br.tangential_span * 0.45) + n_hat * (br.branch_length * 0.05)
                    c2 = p_join + t_hat * (br.tangential_span * 0.85) + n_hat * (br.branch_length * 0.45)
                    br_curve = CubicBezier(p_join, c1, c2, p_ext)
                    tip_pos = p_ext
                    tip_out = (t_hat * 0.35 + n_hat).normalized()
                    br_arrow = ReactionArrow("curved", color=br.color)

                scene.reaction_arrows.append(
                    RenderedReactionArrow(
                        arrow=br_arrow,
                        start=br_curve.p0,
                        end=br_curve.p3,
                        curve=br_curve,
                    )
                )

                # Place attached branch species or text label cleanly beyond the exterior tip
                if br.species is not None:
                    grp = (
                        SpeciesGroup(id=br.species.name, molecules=[br.species])
                        if isinstance(br.species, Molecule)
                        else br.species
                    )
                    placed_br = layout_species_group(grp, self.theme)
                    # Offset bounding box outside tip_pos along tip_out
                    clearance_r = max(placed_br.bbox.width * abs(tip_out.x), placed_br.bbox.height * abs(tip_out.y)) * 0.5 + 14.0
                    target_center = tip_pos + tip_out * clearance_r
                    placed_br.translate(target_center - placed_br.bbox.center)
                    placed_br.emit_into(scene)
                elif br.label:
                    lw, lh = estimate_formula_dimensions(br.label, self.theme.reagent_font_size)
                    lbl_pos = tip_pos + tip_out * (max(lw * abs(tip_out.x), lh * abs(tip_out.y)) * 0.5 + 12.0)
                    scene.annotations.append(
                        Annotation(
                            text=br.label,
                            pos=lbl_pos,
                            color=br.color,
                            font_size=self.theme.reagent_font_size,
                        )
                    )

        return scene
