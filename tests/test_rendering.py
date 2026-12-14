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



    def test_cairosvg_start_anchored_subscripts_and_ion_literal_formatting(self) -> None:
        """Issues 1 & 7: Start-anchored <text> runs (no <tspan dy>), Fe3+ superscript, E1cB & backtick literal."""
        from nvkchem.render.svg_backend import _parse_chem_runs

        self.assertEqual(_parse_chem_runs("Fe3+"), [("Fe", "normal"), ("3+", "sup")])
        self.assertEqual(_parse_chem_runs("E1cB"), [("E1cB", "normal")])
        self.assertEqual(_parse_chem_runs("`H2O`"), [("H2O", "normal")])
        self.assertEqual(_parse_chem_runs("H2SO4"), [("H", "normal"), ("2", "sub"), ("SO", "normal"), ("4", "sub")])

        scene = parse_reaction_line("CC=O -> CC=O [H2SO4 | Fe3+ / E1cB]")
        svg = render_svg(scene)
        ET.fromstring(svg)
        self.assertNotIn("<tspan dy=", svg)
        self.assertIn("E1cB", svg)

    def test_curved_arrow_endpoint_trims_outside_target_atom_label(self) -> None:
        """Issue 5: Curved arrow pointing to labeled atom stops outside its label box."""
        from nvkchem.render.svg_backend import SVGBackend
        mol = Molecule(name="m")
        a0 = mol.add_atom("O", 0.0, 0.0, lone_pairs=1)
        a1 = mol.add_atom("C", 40.0, 0.0)
        a2 = mol.add_atom("O", 80.0, 0.0)
        mol.add_bond(a0, a1, "single")
        mol.add_bond(a1, a2, "double")
        grp = SpeciesGroup(
            id="s1",
            molecules=[mol],
            curved_arrows=[CurvedArrow(AnchorRef.lone_pair("m", 0, 0), AnchorRef.atom("m", 2))],
        )
        scene = LinearLayout().add_step(grp).build()
        backend = SVGBackend(scene)
        trimmed = backend._trim_curved_arrow_for_label(scene.curved_arrows[0])
        box = scene.molecules[0].atom_label_bbox(2, scene.theme.font_size)
        self.assertFalse(box.xmin <= trimmed.p3.x <= box.xmax and box.ymin <= trimmed.p3.y <= box.ymax)


if __name__ == "__main__":
    unittest.main()
