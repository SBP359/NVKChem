"""2D vector math, bounding boxes, angular slot-finding, and Bézier arrow routing.

This module provides the geometric foundation for ``nvkchem``:

* Immutable 2D vector arithmetic (:class:`Vec2`) and axis-aligned bounding
  boxes (:class:`BBox`).
* Quadratic and cubic Bézier curves (:class:`QuadraticBezier`,
  :class:`CubicBezier`) with exact tangent evaluation and SVG path serialization.
* Automatic widest-gap angular slot finding (:func:`find_widest_angular_slots`)
  for collision-free placement of lone pairs and formal charges around atoms.
* Collision-free curved electron-pushing arrow routing
  (:func:`route_curved_arrow`) via obstacle-penalized cubic Bézier optimization.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Iterable, Literal, Sequence


@dataclass(frozen=True, slots=True)
class Vec2:
    """Immutable 2D Euclidean vector in SVG coordinates (x right, y down).

    Args:
        x: Horizontal coordinate in SVG units.
        y: Vertical coordinate in SVG units.

    Example:
        >>> a = Vec2(3.0, 4.0)
        >>> a.norm()
        5.0
        >>> (a + Vec2(1.0, -1.0))
        Vec2(x=4.0, y=3.0)
    """

    x: float
    y: float

    def __add__(self, other: Vec2) -> Vec2:
        return Vec2(self.x + other.x, self.y + other.y)

    def __sub__(self, other: Vec2) -> Vec2:
        return Vec2(self.x - other.x, self.y - other.y)

    def __mul__(self, scalar: float) -> Vec2:
        return Vec2(self.x * scalar, self.y * scalar)

    def __rmul__(self, scalar: float) -> Vec2:
        return Vec2(self.x * scalar, self.y * scalar)

    def __truediv__(self, scalar: float) -> Vec2:
        return Vec2(self.x / scalar, self.y / scalar)

    def __neg__(self) -> Vec2:
        return Vec2(-self.x, -self.y)

    def dot(self, other: Vec2) -> float:
        """Return the Euclidean dot product with ``other``."""
        return self.x * other.x + self.y * other.y

    def cross(self, other: Vec2) -> float:
        """Return the 2D scalar cross product (z-component of 3D cross)."""
        return self.x * other.y - self.y * other.x

    def norm_sq(self) -> float:
        """Return the squared Euclidean length."""
        return self.x * self.x + self.y * self.y

    def norm(self) -> float:
        """Return the Euclidean length."""
        return math.hypot(self.x, self.y)

    def normalized(self) -> Vec2:
        """Return a unit vector in the same direction, or ``Vec2(1, 0)`` if zero."""
        length = self.norm()
        if length < 1e-12:
            return Vec2(1.0, 0.0)
        return Vec2(self.x / length, self.y / length)

    def perp_left(self) -> Vec2:
        """Return the vector rotated 90 degrees counter-clockwise in standard math coords."""
        return Vec2(-self.y, self.x)

    def perp_right(self) -> Vec2:
        """Return the vector rotated 90 degrees clockwise in standard math coords."""
        return Vec2(self.y, -self.x)

    def rotate(self, angle_rad: float) -> Vec2:
        """Rotate this vector by ``angle_rad`` radians."""
        c = math.cos(angle_rad)
        s = math.sin(angle_rad)
        return Vec2(self.x * c - self.y * s, self.x * s + self.y * c)

    def angle(self) -> float:
        """Return the polar angle in radians in ``(-pi, pi]``."""
        return math.atan2(self.y, self.x)

    def distance_to(self, other: Vec2) -> float:
        """Return the Euclidean distance to ``other``."""
        return math.hypot(self.x - other.x, self.y - other.y)

    def lerp(self, other: Vec2, t: float) -> Vec2:
        """Linearly interpolate between ``self`` (t=0) and ``other`` (t=1)."""
        return Vec2(self.x + (other.x - self.x) * t, self.y + (other.y - self.y) * t)

    @classmethod
    def from_polar(cls, radius: float, angle_rad: float) -> Vec2:
        """Construct a vector from polar coordinates ``(radius, angle_rad)``."""
        return cls(radius * math.cos(angle_rad), radius * math.sin(angle_rad))


@dataclass(frozen=True, slots=True)
class BBox:
    """Immutable axis-aligned 2D bounding box.

    Args:
        xmin: Minimum x coordinate.
        ymin: Minimum y coordinate.
        xmax: Maximum x coordinate.
        ymax: Maximum y coordinate.
    """

    xmin: float
    ymin: float
    xmax: float
    ymax: float

    @property
    def width(self) -> float:
        """Horizontal span of the box."""
        return max(0.0, self.xmax - self.xmin)

    @property
    def height(self) -> float:
        """Vertical span of the box."""
        return max(0.0, self.ymax - self.ymin)

    @property
    def center(self) -> Vec2:
        """Geometric center of the box."""
        return Vec2((self.xmin + self.xmax) * 0.5, (self.ymin + self.ymax) * 0.5)

    def pad(self, margin: float, margin_y: float | None = None) -> BBox:
        """Return a new box expanded outward by ``margin`` on all sides."""
        my = margin if margin_y is None else margin_y
        return BBox(self.xmin - margin, self.ymin - my, self.xmax + margin, self.ymax + my)

    def translate(self, offset: Vec2) -> BBox:
        """Return a translated copy of this box."""
        return BBox(
            self.xmin + offset.x,
            self.ymin + offset.y,
            self.xmax + offset.x,
            self.ymax + offset.y,
        )

    def union(self, other: BBox) -> BBox:
        """Return the smallest bounding box enclosing both ``self`` and ``other``."""
        return BBox(
            min(self.xmin, other.xmin),
            min(self.ymin, other.ymin),
            max(self.xmax, other.xmax),
            max(self.ymax, other.ymax),
        )

    def intersects(self, other: BBox, margin: float = 0.0) -> bool:
        """Return True if this box overlaps ``other`` (with optional ``margin``)."""
        return not (
            self.xmax + margin < other.xmin
            or self.xmin - margin > other.xmax
            or self.ymax + margin < other.ymin
            or self.ymin - margin > other.ymax
        )

    def contains_point(self, p: Vec2, margin: float = 0.0) -> bool:
        """Return True if point ``p`` lies inside this box expanded by ``margin``."""
        return (
            self.xmin - margin <= p.x <= self.xmax + margin
            and self.ymin - margin <= p.y <= self.ymax + margin
        )

    def distance_to_point(self, p: Vec2) -> float:
        """Return Euclidean distance from ``p`` to the box (0.0 if inside)."""
        dx = max(self.xmin - p.x, 0.0, p.x - self.xmax)
        dy = max(self.ymin - p.y, 0.0, p.y - self.ymax)
        return math.hypot(dx, dy)

    @classmethod
    def from_points(cls, points: Iterable[Vec2], padding: float = 0.0) -> BBox:
        """Construct the tight bounding box of a sequence of points."""
        pts = list(points)
        if not pts:
            return cls(0.0, 0.0, 0.0, 0.0)
        xs = [p.x for p in pts]
        ys = [p.y for p in pts]
        return cls(min(xs) - padding, min(ys) - padding, max(xs) + padding, max(ys) + padding)

    @classmethod
    def from_center(cls, center: Vec2, width: float, height: float) -> BBox:
        """Construct a box centered at ``center`` with given ``width`` and ``height``."""
        hw = width * 0.5
        hh = height * 0.5
        return cls(center.x - hw, center.y - hh, center.x + hw, center.y + hh)

    @classmethod
    def merge(cls, boxes: Iterable[BBox]) -> BBox:
        """Merge an iterable of bounding boxes into one enclosing box."""
        box_list = list(boxes)
        if not box_list:
            return cls(0.0, 0.0, 0.0, 0.0)
        acc = box_list[0]
        for b in box_list[1:]:
            acc = acc.union(b)
        return acc


def point_to_segment_distance(p: Vec2, a: Vec2, b: Vec2) -> float:
    """Compute the shortest Euclidean distance from point ``p`` to segment ``a-b``."""
    ab = b - a
    len_sq = ab.norm_sq()
    if len_sq < 1e-12:
        return p.distance_to(a)
    t = max(0.0, min(1.0, (p - a).dot(ab) / len_sq))
    proj = a + ab * t
    return p.distance_to(proj)


@dataclass(frozen=True, slots=True)
class QuadraticBezier:
    """Quadratic Bézier curve defined by endpoints ``p0``, ``p2`` and control ``p1``."""

    p0: Vec2
    p1: Vec2
    p2: Vec2

    def evaluate(self, t: float) -> Vec2:
        """Evaluate the curve at parameter ``t`` in ``[0, 1]``."""
        u = 1.0 - t
        return self.p0 * (u * u) + self.p1 * (2.0 * u * t) + self.p2 * (t * t)

    def tangent(self, t: float) -> Vec2:
        """Return the unnormalized derivative vector at parameter ``t``."""
        return (self.p1 - self.p0) * (2.0 * (1.0 - t)) + (self.p2 - self.p1) * (2.0 * t)

    def sample(self, steps: int = 24) -> list[Vec2]:
        """Sample ``steps + 1`` points uniformly in parameter ``t``."""
        return [self.evaluate(i / steps) for i in range(steps + 1)]

    def bbox(self, steps: int = 24) -> BBox:
        """Return a tight bounding box of the curve."""
        return BBox.from_points(self.sample(steps))

    def to_cubic(self) -> CubicBezier:
        """Elevate this quadratic Bézier curve to an exact equivalent cubic Bézier."""
        c1 = self.p0 + (self.p1 - self.p0) * (2.0 / 3.0)
        c2 = self.p2 + (self.p1 - self.p2) * (2.0 / 3.0)
        return CubicBezier(self.p0, c1, c2, self.p2)

    def to_svg_path(self) -> str:
        """Serialize to an SVG path ``d`` string."""
        return (
            f"M {self.p0.x:.2f},{self.p0.y:.2f} "
            f"Q {self.p1.x:.2f},{self.p1.y:.2f} {self.p2.x:.2f},{self.p2.y:.2f}"
        )


@dataclass(frozen=True, slots=True)
class CubicBezier:
    """Cubic Bézier curve defined by endpoints ``p0``, ``p3`` and controls ``p1``, ``p2``."""

    p0: Vec2
    p1: Vec2
    p2: Vec2
    p3: Vec2

    def evaluate(self, t: float) -> Vec2:
        """Evaluate the curve at parameter ``t`` in ``[0, 1]``."""
        u = 1.0 - t
        return (
            self.p0 * (u * u * u)
            + self.p1 * (3.0 * u * u * t)
            + self.p2 * (3.0 * u * t * t)
            + self.p3 * (t * t * t)
        )

    def tangent(self, t: float) -> Vec2:
        """Return the derivative vector ``dB/dt`` at parameter ``t``."""
        u = 1.0 - t
        return (
            (self.p1 - self.p0) * (3.0 * u * u)
            + (self.p2 - self.p1) * (6.0 * u * t)
            + (self.p3 - self.p2) * (3.0 * t * t)
        )

    def sample(self, steps: int = 28) -> list[Vec2]:
        """Sample ``steps + 1`` points uniformly in ``t``."""
        return [self.evaluate(i / steps) for i in range(steps + 1)]

    def arc_length(self, steps: int = 32) -> float:
        """Approximate the curve arc length by polygonal integration."""
        pts = self.sample(steps)
        return sum(pts[i].distance_to(pts[i + 1]) for i in range(len(pts) - 1))

    def bbox(self, steps: int = 28) -> BBox:
        """Return a tight bounding box of the curve."""
        return BBox.from_points(self.sample(steps))

    def to_svg_path(self) -> str:
        """Serialize to an SVG path ``d`` string."""
        return (
            f"M {self.p0.x:.2f},{self.p0.y:.2f} "
            f"C {self.p1.x:.2f},{self.p1.y:.2f} "
            f"{self.p2.x:.2f},{self.p2.y:.2f} "
            f"{self.p3.x:.2f},{self.p3.y:.2f}"
        )


def find_widest_angular_slots(
    occupied_angles: Sequence[float],
    count: int = 1,
    preferred_angle: float = -math.pi / 2.0,
) -> list[float]:
    """Find ``count`` collision-free angles in the widest open angular gaps.

    Given the angles of existing bonds (and optionally already-placed lone pairs)
    around an atom, this solver computes all circular gaps between consecutive
    sorted angles and distributes ``count`` slots proportionally across the
    largest gap(s).

    Args:
        occupied_angles: Angles in radians of occupied directions around the atom.
        count: Number of angular slots to allocate (e.g., 1, 2, or 3 lone pairs).
        preferred_angle: Default starting angle when ``occupied_angles`` is empty.

    Returns:
        List of ``count`` angles in radians in ``[0, 2*pi)``.

    Example:
        >>> slots = find_widest_angular_slots([0.0, math.pi / 2], count=1)
        >>> len(slots)
        1
    """
    if count <= 0:
        return []
    two_pi = 2.0 * math.pi
    if not occupied_angles:
        base = preferred_angle % two_pi
        if count == 1:
            return [base]
        return [(base + i * (two_pi / count)) % two_pi for i in range(count)]

    norm_angles = sorted(a % two_pi for a in occupied_angles)
    # Deduplicate nearly identical angles
    deduped: list[float] = [norm_angles[0]]
    for ang in norm_angles[1:]:
        if ang - deduped[-1] > 1e-4:
            deduped.append(ang)
    if len(deduped) > 1 and (two_pi - deduped[-1] + deduped[0]) <= 1e-4:
        deduped.pop()

    # Build list of (gap_size, start_angle)
    gaps: list[tuple[float, float]] = []
    n = len(deduped)
    for i in range(n):
        a_start = deduped[i]
        a_end = deduped[(i + 1) % n]
        gap = (a_end - a_start) % two_pi
        if gap < 1e-6:
            gap = two_pi
        gaps.append((gap, a_start))

    # Allocate each slot greedily to the gap that yields the largest per-slot spacing
    slot_counts = [0] * len(gaps)
    for _ in range(count):
        best_idx = max(
            range(len(gaps)),
            key=lambda idx: gaps[idx][0] / (slot_counts[idx] + 1),
        )
        slot_counts[best_idx] += 1

    result: list[float] = []
    for (gap, start), k in zip(gaps, slot_counts):
        if k == 0:
            continue
        step = gap / (k + 1)
        for j in range(1, k + 1):
            result.append((start + j * step) % two_pi)
    return result


def route_curved_arrow(
    start: Vec2,
    end: Vec2,
    obstacles: Sequence[BBox] = (),
    *,
    side: Literal["auto", "left", "right"] = "auto",
    curvature: float | None = None,
    control_offset: Vec2 | None = None,
    start_normal: Vec2 | None = None,
    end_normal: Vec2 | None = None,
    start_trim: float = 4.0,
    end_trim: float = 8.0,
    clearance: float = 7.0,
) -> CubicBezier:
    """Compute a collision-free cubic Bézier curve for an electron-pushing arrow.

    Evaluates a family of candidate curves parameterized by deflection side
    ``s in {+1, -1}`` and bulge ratio ``kappa`` against a clearance-penalized
    objective over nearby obstacle bounding boxes (atoms, bonds, labels), then
    trims the start and end endpoints so arrowheads terminate cleanly outside
    atom symbols.

    Args:
        start: Raw world-space start anchor (lone pair, bond midpoint, or atom).
        end: Raw world-space target anchor (atom or bond midpoint).
        obstacles: Bounding boxes of atoms, bonds, and labels to avoid.
        side: Forced deflection side (``"left"`` or ``"right"`` relative to
            ``start -> end``) or ``"auto"`` to pick the clearest side.
        curvature: Optional explicit bulge ratio (e.g., ``0.35`` to ``0.9``).
            When provided, locks the magnitude while still respecting ``side``.
        control_offset: Optional explicit displacement vector added to both
            interior control points for manual fine-tuning.
        start_normal: Optional outward departure normal (e.g., lone pair radial).
        end_normal: Optional outward arrival normal at the target.
        start_trim: Distance in SVG units to trim from ``start`` along departure.
        end_trim: Distance in SVG units to trim from ``end`` before arrival.
        clearance: Minimum desired distance in SVG units from obstacles.

    Returns:
        A :class:`CubicBezier` ready for rendering with an SVG arrow marker.
    """
    chord = end - start
    dist = chord.norm()
    if dist < 1e-4:
        # Degenerate self-loop fallback
        loop_r = 18.0
        n = start_normal.normalized() if start_normal is not None else Vec2(0.0, -1.0)
        t = n.perp_left()
        return CubicBezier(
            start + n * 4.0,
            start + n * loop_r + t * loop_r,
            start + n * loop_r - t * loop_r,
            start + n * 6.0,
        )

    t_hat = chord / dist
    n_left = t_hat.perp_left()

    # Filter out obstacles that directly enclose the start or end anchor points
    active_obstacles = [
        obs
        for obs in obstacles
        if not obs.contains_point(start, margin=2.0) and not obs.contains_point(end, margin=2.0)
    ]

    def _build_candidate(s: float, kappa: float) -> CubicBezier:
        bulge = max(14.0, min(95.0, kappa * dist))
        normal = n_left * s
        c1 = start + chord * 0.28 + normal * bulge
        c2 = start + chord * 0.72 + normal * bulge

        # Blend departure control point gently toward start_normal if aligned with side
        if start_normal is not None and start_normal.norm() > 1e-6:
            sn = start_normal.normalized()
            if sn.dot(normal) > -0.25:
                c1 = c1.lerp(start + sn * (bulge * 0.95) + chord * 0.18, 0.35)

        if end_normal is not None and end_normal.norm() > 1e-6:
            en = end_normal.normalized()
            if en.dot(normal) > -0.25:
                c2 = c2.lerp(end + en * (bulge * 0.95) - chord * 0.18, 0.30)

        if control_offset is not None:
            c1 = c1 + control_offset
            c2 = c2 + control_offset

        # Trim endpoints cleanly along initial/final tangents
        tan0 = (c1 - start).normalized()
        tan1 = (end - c2).normalized()
        p0 = start + tan0 * min(start_trim, dist * 0.22)
        p3 = end - tan1 * min(end_trim, dist * 0.28)
        return CubicBezier(p0, c1, c2, p3)

    def _score_candidate(curve: CubicBezier, kappa: float, preferred_kappa: float) -> float:
        score = 0.0
        n_samples = 22
        for i in range(2, n_samples - 1):
            pt = curve.evaluate(i / n_samples)
            for obs in active_obstacles:
                d = obs.distance_to_point(pt)
                if d <= 0.0:
                    score += 180.0
                elif d < clearance:
                    diff = clearance - d
                    score += 4.5 * diff * diff
        # Gentle preference for compact, aesthetically balanced arcs
        score += 18.0 * ((kappa - preferred_kappa) ** 2)
        # Prefer curving outward in the direction of start_normal if available
        if start_normal is not None and start_normal.norm() > 1e-6:
            mid = curve.evaluate(0.5) - start.lerp(end, 0.5)
            if mid.dot(start_normal.normalized()) < 0.0:
                score += 6.0
        return score

    if side == "left":
        sides = [1.0]
    elif side == "right":
        sides = [-1.0]
    else:
        sides = [1.0, -1.0]

    preferred_kappa = 0.42 if dist < 90.0 else 0.34
    if curvature is not None:
        kappas = [curvature]
        preferred_kappa = curvature
    else:
        kappas = [0.32, 0.44, 0.58, 0.74, 0.92]

    best_curve: CubicBezier | None = None
    best_score = float("inf")
    for s in sides:
        for k in kappas:
            cand = _build_candidate(s, k)
            sc = _score_candidate(cand, k, preferred_kappa)
            if sc < best_score:
                best_score = sc
                best_curve = cand

    assert best_curve is not None
    return best_curve
