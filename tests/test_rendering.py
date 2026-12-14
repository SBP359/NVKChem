"""Unit tests for SVG rendering, chemical typography, DSL parsing, and examples."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET

from nvkchem import (
    AnchorRef,
    CurvedArrow,
    LinearLayout,
    Molecule,
    ReactionArrow,
    SpeciesGroup,
    parse_dsl,
    parse_reaction_line,
    render_svg,
)
from nvkchem.render.svg_backend import format_chemical_tspans


class TestRenderingAndDSL(unittest.TestCase):
    def test_chemical_tspan_formatting(self) -> None:
        out = format_chemical_tspans("(R2N)3P=O", 14.0)
        self.assertIn("<tspan", out)
        self.assertIn(">2</tspan>", out)
        self.assertIn(">3</tspan>", out)

        ion = format_chemical_tspans("H3O+", 14.0)
        self.assertIn(">3</tspan>", ion)
        self.assertIn(">+</tspan>", ion)

    def test_svg_is_valid_xml_with_markers(self) -> None:
        mol = Molecule.from_smiles("CC(=O)Cl", name="acyl")
        mol.add_lone_pair(2, count=2)
        grp = SpeciesGroup(
            id="s1",
            molecules=[mol],
            curved_arrows=[
                CurvedArrow(AnchorRef.lone_pair("acyl", 2, 0), AnchorRef.atom("acyl", 1), arrow_type="fishhook")
            ],
        )
        scene = LinearLayout().add_step(grp).build()
        svg = render_svg(scene)
        root = ET.fromstring(svg)
        self.assertTrue(root.tag.endswith("svg"))
        self.assertIn("md-curved-fishhook", svg)

    def test_yaml_dsl_and_reaction_line(self) -> None:
        yaml_src = """
layout: linear
title: Quick Test
molecules:
  a: { smiles: "CC(=O)O", atom_colors: { 2: "#C62828" } }
  b: { smiles: "CCO" }
steps:
  - id: s1
    molecules: [a]
  - id: s2
    arrow: { type: "<=>", above: "LiAlH4", below: "THF" }
    molecules: [b]
"""
        scene = parse_dsl(yaml_src)
        svg = render_svg(scene)
        ET.fromstring(svg)
        self.assertIn("LiAlH", svg)

        line_scene = parse_reaction_line("CC(=O)Cl + O -> CC(=O)O + Cl [H2O | 25 °C]")
        ET.fromstring(render_svg(line_scene))

    def test_all_three_showcase_examples_render_valid_svg(self) -> None:
        examples_dir = Path(__file__).resolve().parent.parent / "examples"
        for filename in (
            "01_aza_michael_cyclization.py",
            "02_catalytic_cycle_sicl4.py",
            "03_sn1_mechanistic_box.py",
        ):
            script_path = examples_dir / filename
            spec = importlib.util.spec_from_file_location(script_path.stem, script_path)
            assert spec is not None and spec.loader is not None
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            scene = mod.build_scene()
            svg = render_svg(scene)
            root = ET.fromstring(svg)
            self.assertTrue(root.tag.endswith("svg"), msg=f"{filename} did not produce valid SVG")



    def test_svg_uses_cairosvg_safe_two_pass_halo_without_paint_order(self) -> None:
        """PDF/PNG export safety: never emit SVG2 paint-order or dominant-baseline=central."""
        scene = parse_reaction_line("CC(=O)Cl + O -> CC(=O)O + Cl")
        svg = render_svg(scene)
        ET.fromstring(svg)
        self.assertNotIn("paint-order", svg)
        self.assertNotIn('dominant-baseline="central"', svg)
        self.assertIn('fill="none" stroke="#FFFFFF"', svg)


if __name__ == "__main__":
    unittest.main()
