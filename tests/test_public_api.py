"""Comprehensive public API, version sync, DSL, and documentation-snippet tests."""

from __future__ import annotations

from pathlib import Path
import re
import tempfile
import unittest
import xml.etree.ElementTree as ET

import nvkchem
from nvkchem import (
    Mol,
    PhaseScheme,
    Scheme,
    check_reaction_balance,
    export_svg,
    load_dsl_file,
    molecule_formula_counts,
    parse_dsl,
    parse_reaction_line,
    render_svg,
    validate_scene,
)


class TestPublicAPIAndVersionSync(unittest.TestCase):
    def test_version_matches_pyproject_toml(self) -> None:
        pyproject = Path(__file__).resolve().parents[1] / "pyproject.toml"
        text = pyproject.read_text(encoding="utf-8")
        m = re.search(r'^version\s*=\s*"([^"]+)"', text, re.MULTILINE)
        self.assertIsNotNone(m, "version not found in pyproject.toml")
        assert m is not None
        self.assertEqual(nvkchem.__version__, m.group(1))
        self.assertEqual(nvkchem.__version__, "1.0.8")

    def test_all_exports_are_importable(self) -> None:
        for sym in nvkchem.__all__:
            self.assertTrue(hasattr(nvkchem, sym), f"Missing exported symbol: {sym}")
            self.assertIsNotNone(getattr(nvkchem, sym))

    def test_documented_fluent_quickstart_runs_and_validates(self) -> None:
        alkene = (
            Mol.ring(6, name="alkene", double=[(1, 2)], tag_prefix="c")
            .attach("c1", "CH3", angle_deg=-30, tag="Me")
        )
        ts = (
            Mol.ring(6, name="ts", tag_prefix="c")
            .attach("c1", "CH3", angle_deg=-30, tag="Me")
            .dock_parallel("c1", "c2", "H", "BH2", distance=42.0, tags=("H", "B"))
            .bond("c1", "c2", bond="dotted")
            .bond("c1", "H", bond="dotted")
            .bond("c2", "B", bond="dotted")
            .bond("H", "B", bond="dotted")
            .partial_charge("c1", "δ+")
            .partial_charge("B", "δ-")
        )
        scheme = (
            Scheme("Hydroboration TS")
            .step(alkene, note="1-methylcyclohexene")
            .to(ts, above="BH3 · THF", below="concerted syn-addition", bracket="‡", note="4-center TS")
        )
        scene = scheme.build()
        self.assertTrue(validate_scene(scene).valid)
        svg = render_svg(scene)
        root = ET.fromstring(svg)
        self.assertTrue(root.tag.endswith("svg"))
        self.assertIn("syn", svg)

    def test_mol_fluent_aliases_and_helpers(self) -> None:
        m = (
            Mol.from_smiles("CC(=O)O", name="acetic")
            .lone_pairs("a2", 2)
            .charge("a3", -1)
            .partial_charge("a1", "δ+")
            .note("acetate")
        )
        self.assertEqual(len(m.mol.atoms[2].lone_pairs), 2)
        self.assertEqual(m.mol.atoms[3].charge, -1)
        self.assertEqual(m.mol.atoms[1].partial_charge, "δ+")
        self.assertEqual(m.mol.annotation, "acetate")

        cloned = m.clone("acetic_copy", note="copy")
        self.assertEqual(cloned.name, "acetic_copy")
        self.assertEqual(cloned.mol.annotation, "copy")

    def test_dsl_theme_presets_and_file_loading(self) -> None:
        yaml_src = """
layout: linear
theme: acs
title: Acyl Chloride Hydrolysis
molecules:
  acyl:
    smiles: "CC(=O)Cl"
    annotation: "acyl chloride"
    lone_pairs:
      - { atom: 2, count: 2 }
  acid:
    smiles: "CC(=O)O"
    annotation: "carboxylic acid"
steps:
  - id: s1
    molecules: [acyl]
  - id: s2
    arrow: { type: forward, above: "H2O, pyridine", below: "0 °C, 30 min" }
    molecules: [acid]
"""
        scene = parse_dsl(yaml_src)
        self.assertTrue(validate_scene(scene).valid)
        svg = render_svg(scene)
        ET.fromstring(svg)

        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "mech.yaml"
            p.write_text(yaml_src.replace("theme: acs", "theme: publication"), encoding="utf-8")
            scene2 = load_dsl_file(p)
            out_svg = Path(td) / "out.svg"
            export_svg(scene2, out_svg)
            self.assertTrue(out_svg.exists())
            ET.fromstring(out_svg.read_text(encoding="utf-8"))

    def test_parse_reaction_line_with_balance_and_phase_scheme_save(self) -> None:
        scene = parse_reaction_line("CC(=O)Cl + O -> CC(=O)O + Cl [pyridine | 0 °C]")
        self.assertTrue(validate_scene(scene, check_balance=True).valid)
        ET.fromstring(render_svg(scene))

        # Verify formula helper and explicit balance checker are exported
        counts, q = molecule_formula_counts(scene.molecules[0])
        self.assertEqual(counts["C"], 2)
        self.assertEqual(q, 0)
        self.assertTrue(check_reaction_balance(scene.molecules[:2], scene.molecules[2:]).valid)

        m1 = Mol.ring(6, name="r1", double=[(1, 2)])
        m2 = Mol.ring(6, name="r2")
        ps = (
            PhaseScheme("Demo Phase Scheme", subtitle="Editorial mode")
            .phase("PHASE I", accent="#1D4ED8")
            .step(m1, note="start")
            .step(m2, above="H2, Pd/C", note="product")
        )
        with tempfile.TemporaryDirectory() as td:
            out_svg = Path(td) / "phase.svg"
            ps.save(str(out_svg))
            self.assertTrue(out_svg.exists())
            ET.fromstring(out_svg.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
