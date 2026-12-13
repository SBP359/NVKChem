"""Automated chemical fidelity validation tests for ``nvkchem``."""

from __future__ import annotations

import glob
import importlib.util
from pathlib import Path
import unittest

from nvkchem import (
    AnchorRef,
    Bracket,
    CurvedArrow,
    LinearLayout,
    Mol,
    Molecule,
    Scheme,
    SpeciesGroup,
    validate_molecule,
    validate_scene,
)


class TestChemicalValidation(unittest.TestCase):
    def test_rejects_pentavalent_carbon(self) -> None:
        mol = Molecule(name="bad_carbon")
        c = mol.add_atom("C", 0.0, 0.0)
        for i in range(5):
            h = mol.add_atom("H", 40.0 * (i + 1), 10.0 * i)
            mol.add_bond(c, h, "single")
        rep = validate_molecule(mol)
        self.assertFalse(rep.valid)
        self.assertTrue(any(iss.code == "VALENCE_EXCEEDED" for iss in rep.errors))

    def test_rejects_divalent_hydrogen(self) -> None:
        mol = Molecule(name="bad_h")
        h = mol.add_atom("H", 0.0, 0.0)
        c1 = mol.add_atom("C", -40.0, 0.0)
        c2 = mol.add_atom("C", 40.0, 0.0)
        mol.add_bond(h, c1, "single")
        mol.add_bond(h, c2, "single")
        rep = validate_molecule(mol)
        self.assertFalse(rep.valid)
        self.assertTrue(any(iss.code == "VALENCE_EXCEEDED" for iss in rep.errors))

    def test_rejects_first_row_octet_violation(self) -> None:
        mol = Molecule(name="bad_oxygen")
        o = mol.add_atom("O", 0.0, 0.0, lone_pairs=2)
        for i in range(3):
            h = mol.add_atom("H", 40.0 * (i + 1), 20.0 * i)
            mol.add_bond(o, h, "single")
        rep = validate_molecule(mol)
        self.assertFalse(rep.valid)
        self.assertTrue(any(iss.code == "OCTET_EXCEEDED" for iss in rep.errors))

    def test_rejects_duplicate_and_zero_length_bonds(self) -> None:
        mol = Molecule(name="bad_bonds")
        a0 = mol.add_atom("C", 0.0, 0.0)
        a1 = mol.add_atom("C", 0.0, 0.0)
        mol.add_bond(a0, a1, "single")
        mol.add_bond(a0, a1, "single")
        rep = validate_molecule(mol)
        codes = {i.code for i in rep.errors}
        self.assertIn("DUPLICATE_BOND", codes)
        self.assertIn("ZERO_LENGTH_BOND", codes)

    def test_rejects_invalid_formal_charge_and_excess_lone_pairs(self) -> None:
        mol = Molecule(name="bad_charge")
        mol.add_atom("O", 0.0, 0.0, charge=-6, lone_pairs=5)
        rep = validate_molecule(mol)
        codes = {i.code for i in rep.errors}
        self.assertIn("INVALID_FORMAL_CHARGE", codes)
        self.assertIn("EXCESS_LONE_PAIRS", codes)

    def test_allows_hypercoordinate_silicate_and_transition_state(self) -> None:
        si_mol = Molecule(name="silicate")
        si = si_mol.add_atom("Si", 0.0, 0.0, charge=-1)
        for i in range(5):
            cl = si_mol.add_atom("Cl", 42.0 * (i + 1), 15.0 * i)
            si_mol.add_bond(si, cl, "single")
        self.assertTrue(validate_molecule(si_mol).valid)

        ts = (
            Mol.ring(6, name="ts_ring", double=[], tag_prefix="c")
            .attach("c1", "CH3", angle_deg=-30, tag="Me")
            .dock_parallel("c1", "c2", "H", "BH2", tags=("H", "B"))
            .bond("c1", "c2", bond="dotted")
            .bond("c1", "H", bond="dotted")
            .bond("c2", "B", bond="dotted")
            .bond("H", "B", bond="dotted")
        )
        scene = Scheme().step(ts, bracket="‡", note="4-center TS").build()
        self.assertTrue(validate_scene(scene).valid)

    def test_rejects_invalid_curved_arrow_anchors_and_missing_lone_pair(self) -> None:
        mol = Molecule(name="m1")
        mol.add_atom("O", 0.0, 0.0, lone_pairs=0)
        mol.add_atom("H", 42.0, 0.0)
        mol.add_bond(0, 1, "single")

        layout = LinearLayout()
        grp = SpeciesGroup(
            id="s1",
            molecules=[mol],
            curved_arrows=[
                CurvedArrow(
                    source=AnchorRef.lone_pair("m1", 0, 0),
                    target=AnchorRef.atom("m1", 1),
                ),
                CurvedArrow(
                    source=AnchorRef.atom("m1", 0),
                    target=AnchorRef.atom("m1", 0),
                ),
            ],
        )
        layout.add_step(grp)
        scene = layout.build()
        rep = validate_scene(scene)
        codes = {i.code for i in rep.errors}
        self.assertIn("ARROW_MISSING_LONE_PAIR", codes)
        self.assertIn("DEGENERATE_ARROW", codes)

    def test_all_five_showcase_examples_pass_chemical_validation(self) -> None:
        repo_root = Path(__file__).resolve().parents[1]
        example_paths = sorted(glob.glob(str(repo_root / "examples" / "0*.py")))
        self.assertGreaterEqual(len(example_paths), 5)

        for ex_path in example_paths:
            spec = importlib.util.spec_from_file_location("ex_check", ex_path)
            assert spec and spec.loader
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            if hasattr(mod, "scheme"):
                scene = mod.scheme.build()
            else:
                builder = next(
                    getattr(mod, fn)
                    for fn in dir(mod)
                    if fn.startswith("build_") and callable(getattr(mod, fn))
                )
                scene = builder()
            rep = validate_scene(scene)
            self.assertTrue(
                rep.valid,
                f"{Path(ex_path).name} failed validation: {rep.errors}",
            )


if __name__ == "__main__":
    unittest.main()
