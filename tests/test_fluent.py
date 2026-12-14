"""Unit tests for the zero-coordinate fluent API (Mol, Scheme, PhaseScheme)."""

from __future__ import annotations

import unittest
import xml.etree.ElementTree as ET

from nvkchem import Mol, PhaseScheme, Scheme, render_svg


class TestFluentAPI(unittest.TestCase):
    def test_mol_ring_attach_and_dock_parallel(self) -> None:
        m = (
            Mol.ring(6, name="alkene", double=[(2, 3)])
            .attach("c2", "CH3", angle_deg=-55)
            .dock_parallel("c2", "c3", "H", "BH2", tags=("H", "B"), bond_tag="bh")
        )
        self.assertIn("pi", m.bond_tags)
        self.assertIn("bh", m.bond_tags)
        self.assertIn("H", m.atom_tags)
        self.assertIn("B", m.atom_tags)
        self.assertEqual(len(m.mol.atoms), 9)

    def test_scheme_renders_pure_white_svg_with_italic_stereo(self) -> None:
        m1 = Mol.ring(6, name="s1", double=[(2, 3)]).dock_parallel("c2", "c3", "H", "BH2", tags=("H", "B"), bond_tag="bh")
        m2 = Mol.ring(6, name="s2").attach("c2", "H", bond="wedge").attach("c3", "OH", bond="wedge")
        scene = (
            Scheme("Test Pure White")
            .step(m1, arrows=[("pi -> B", "left"), ("bh -> c2", "right")])
            .to(m2, above="syn-addition", note="trans-2-methylcyclohexanol")
            .build()
        )
        svg = render_svg(scene)
        ET.fromstring(svg)
        self.assertIn('font-style="italic"', svg)
        self.assertIn('>syn</text>', svg)
        self.assertIn('>trans</text>', svg)

    def test_phase_scheme_optional_editorial_mode(self) -> None:
        m1 = Mol.ring(6, name="a", double=[(1, 2)])
        m2 = Mol.ring(6, name="b").attach("c1", "OH", bond="wedge")
        scene = (
            PhaseScheme("Editorial Test", subtitle="Sub", pills=[("Tag", "#EFF6FF", "#BFDBFE", "#1D4ED8")])
            .phase("PHASE I")
            .step(m1)
            .step(m2, above="H2O", card_fill="#ECFDF5")
            .build()
        )
        svg = render_svg(scene)
        ET.fromstring(svg)
        self.assertIn("md-card-shadow", svg)


if __name__ == "__main__":
    unittest.main()
