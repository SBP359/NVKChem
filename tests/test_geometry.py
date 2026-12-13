"""Unit tests for core 2D geometry, slot-finding, and Bézier arrow routing."""

from __future__ import annotations

import math
import unittest

from nvkchem.core.geometry import (
    BBox,
    CubicBezier,
    QuadraticBezier,
    Vec2,
    find_widest_angular_slots,
    point_to_segment_distance,
    route_curved_arrow,
)


class TestGeometry(unittest.TestCase):
    def test_vec2_operations(self) -> None:
        a = Vec2(3.0, 4.0)
        b = Vec2(-4.0, 3.0)
        self.assertAlmostEqual(a.norm(), 5.0)
        self.assertAlmostEqual(a.dot(b), 0.0)
        self.assertAlmostEqual(a.cross(b), 25.0)
        self.assertAlmostEqual(a.normalized().norm(), 1.0)
        rot = Vec2(1.0, 0.0).rotate(math.pi / 2.0)
        self.assertAlmostEqual(rot.x, 0.0, places=6)
        self.assertAlmostEqual(rot.y, 1.0, places=6)

    def test_bbox_operations(self) -> None:
        b1 = BBox(0.0, 0.0, 10.0, 10.0)
        b2 = BBox(12.0, 0.0, 20.0, 10.0)
        self.assertFalse(b1.intersects(b2))
        self.assertTrue(b1.intersects(b2, margin=3.0))
        self.assertAlmostEqual(b1.distance_to_point(Vec2(13.0, 4.0)), 3.0)
        self.assertAlmostEqual(b1.distance_to_point(Vec2(5.0, 5.0)), 0.0)

    def test_point_to_segment_distance(self) -> None:
        d = point_to_segment_distance(Vec2(5.0, 3.0), Vec2(0.0, 0.0), Vec2(10.0, 0.0))
        self.assertAlmostEqual(d, 3.0)

    def test_bezier_elevation_and_evaluation(self) -> None:
        q = QuadraticBezier(Vec2(0.0, 0.0), Vec2(10.0, 20.0), Vec2(20.0, 0.0))
        c = q.to_cubic()
        for t in (0.0, 0.25, 0.5, 0.75, 1.0):
            pq = q.evaluate(t)
            pc = c.evaluate(t)
            self.assertAlmostEqual(pq.x, pc.x, places=6)
            self.assertAlmostEqual(pq.y, pc.y, places=6)
        self.assertIn("C ", c.to_svg_path())

    def test_widest_angular_slots_single_and_double(self) -> None:
        # Two bonds pointing down-left (120 deg) and down-right (60 deg) -> widest gap is upward (-90 deg = 270 deg)
        occ = [math.radians(60.0), math.radians(120.0)]
        slot = find_widest_angular_slots(occ, count=1)[0]
        self.assertAlmostEqual(slot, math.radians(270.0), places=3)

        # Two lone pairs on divalent oxygen -> symmetrically split the 300-deg gap
        slots2 = find_widest_angular_slots(occ, count=2)
        self.assertEqual(len(slots2), 2)
        for s in slots2:
            # Neither slot should fall inside the narrow 60-120 deg bond cone
            self.assertFalse(math.radians(60.0) < s < math.radians(120.0))

    def test_curved_arrow_avoids_blocking_obstacle(self) -> None:
        start = Vec2(0.0, 0.0)
        end = Vec2(80.0, 0.0)
        # Place a large obstacle on the +y ("left" in SVG) side of the chord
        blocker = BBox(20.0, 6.0, 60.0, 48.0)
        curve = route_curved_arrow(start, end, obstacles=[blocker], side="auto")
        mid = curve.evaluate(0.5)
        # Router must deflect to the unobstructed -y side
        self.assertLess(mid.y, 0.0)
        # Verify no interior sample intersects the blocker
        for pt in curve.sample(20)[2:-2]:
            self.assertFalse(blocker.contains_point(pt))


if __name__ == "__main__":
    unittest.main()
