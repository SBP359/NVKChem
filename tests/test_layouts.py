"""Unit tests for LinearLayout, GridLayout, and CycleLayout engines."""

from __future__ import annotations

import unittest

from nvkchem.core.molecule import Molecule
from nvkchem.core.primitives import ReactionArrow, SpeciesGroup
from nvkchem.layout.cycle import CycleBranch, CycleLayout
from nvkchem.layout.grid import GridLayout
from nvkchem.layout.linear import LinearLayout


def _dummy_mol(name: str) -> Molecule:
    return Molecule.from_smiles("CC(=O)O", name=name)


class TestLayouts(unittest.TestCase):
    def test_linear_multi_row_wrapping(self) -> None:
        layout = LinearLayout(max_width=240.0)
        for i in range(4):
            layout.add_step(_dummy_mol(f"m{i}"), arrow=ReactionArrow("forward", above=f"step {i}"))
        scene = layout.build()
        self.assertEqual(len(scene.molecules), 4)
        self.assertEqual(len(scene.reaction_arrows), 3)
        # Verify wrapped rows have distinct y-centers and zero bounding-box overlap
        boxes = [m.bounding_box() for m in scene.molecules]
        y_centers = {round(b.center.y, 1) for b in boxes}
        self.assertGreaterEqual(len(y_centers), 2)
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                self.assertFalse(boxes[i].intersects(boxes[j]))

    def test_grid_layout_zero_overlap_and_vertical_arrows(self) -> None:
        grid = GridLayout()
        grid.add_species(0, 0, _dummy_mol("a"))
        grid.add_species(0, 1, _dummy_mol("b"))
        grid.add_species(1, 0, _dummy_mol("c"))
        grid.add_species(1, 1, _dummy_mol("d"))
        grid.add_arrow((0, 0), (0, 1), ReactionArrow("equilibrium", above="k1"))
        grid.add_arrow((0, 1), (1, 1), ReactionArrow("forward", above="k2"))
        grid.add_arrow((1, 1), (1, 0), ReactionArrow("equilibrium", above="k3"))
        scene = grid.build()
        self.assertEqual(len(scene.molecules), 4)
        self.assertEqual(len(scene.reaction_arrows), 3)
        boxes = [m.bounding_box() for m in scene.molecules]
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                self.assertFalse(boxes[i].intersects(boxes[j]))

    def test_cycle_layout_tangential_branches(self) -> None:
        cycle = CycleLayout(radius_x=180.0, radius_y=150.0, center_label="Cycle")
        n0 = cycle.add_node(_dummy_mol("cat"))
        n1 = cycle.add_node(_dummy_mol("int1"))
        n2 = cycle.add_node(_dummy_mol("int2"))
        cycle.add_step(n0, n1, branches=[CycleBranch("entry", label="SiCl4")])
        cycle.add_step(n1, n2)
        cycle.add_step(n2, n0, branches=[CycleBranch("exit", label="Product")])
        scene = cycle.build()
        # 3 main cycle arcs + 2 tangential branch arrows = 5 curved reaction arrows
        self.assertEqual(len(scene.reaction_arrows), 5)
        for ra in scene.reaction_arrows:
            self.assertIsNotNone(ra.curve)
        # Ensure all 3 node bounding boxes are strictly disjoint
        boxes = [m.bounding_box() for m in scene.molecules]
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                self.assertFalse(boxes[i].intersects(boxes[j]))


if __name__ == "__main__":
    unittest.main()
