"""Automated structural, charge-aware valence, and reaction-balance tests for ``nvkchem``."""

from __future__ import annotations

import glob
import importlib.util
from pathlib import Path
import unittest

from nvkchem import (
    AnchorRef,
    CurvedArrow,
    LinearLayout,
    Mol,
    Molecule,
    Scheme,
    SpeciesGroup,
    check_reaction_balance,
    parse_reaction_line,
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

    def test_rejects_neutral_trivalent_oxygen_even_without_lone_pairs(self) -> None:
        """Finding 2: neutral trivalent O with 0 lone pairs must be rejected."""
        mol = Molecule(name="bad_neutral_o")
        o = mol.add_atom("O", 0.0, 0.0, charge=0, lone_pairs=0)
        for i in range(3):
            h = mol.add_atom("H", 40.0 * (i + 1), 20.0 * i)
            mol.add_bond(o, h, "single")
        rep = validate_molecule(mol)
        self.assertFalse(rep.valid)
        self.assertTrue(any(iss.code == "VALENCE_EXCEEDED" for iss in rep.errors))

    def test_allows_charged_oxonium_ammonium_and_borohydride(self) -> None:
        """Charge-aware valence permits H3O+, NH4+, and BH4- while rejecting neutral analogs."""
        # H3O+ valid
        oxonium = Molecule(name="h3o_plus")
        o = oxonium.add_atom("O", 0.0, 0.0, charge=+1, lone_pairs=1)
        for i in range(3):
            h = oxonium.add_atom("H", 40.0 * (i + 1), 15.0 * i)
            oxonium.add_bond(o, h, "single")
        self.assertTrue(validate_molecule(oxonium).valid)

        # NH4+ valid, neutral NH4 rejected
        ammonium = Molecule(name="nh4_plus")
        n = ammonium.add_atom("N", 0.0, 0.0, charge=+1)
        for i in range(4):
            h = ammonium.add_atom("H", 40.0 * (i + 1), 15.0 * i)
            ammonium.add_bond(n, h, "single")
        self.assertTrue(validate_molecule(ammonium).valid)

        bad_n = Molecule(name="neutral_nh4")
        n0 = bad_n.add_atom("N", 0.0, 0.0, charge=0)
        for i in range(4):
            h = bad_n.add_atom("H", 40.0 * (i + 1), 15.0 * i)
            bad_n.add_bond(n0, h, "single")
        self.assertFalse(validate_molecule(bad_n).valid)

        # BH4- valid, neutral BH4 rejected
        borohydride = Molecule(name="bh4_minus")
        b = borohydride.add_atom("B", 0.0, 0.0, charge=-1)
        for i in range(4):
            h = borohydride.add_atom("H", 40.0 * (i + 1), 15.0 * i)
            borohydride.add_bond(b, h, "single")
        self.assertTrue(validate_molecule(borohydride).valid)

        bad_b = Molecule(name="neutral_bh4")
        b0 = bad_b.add_atom("B", 0.0, 0.0, charge=0)
        for i in range(4):
            h = bad_b.add_atom("H", 40.0 * (i + 1), 15.0 * i)
            bad_b.add_bond(b0, h, "single")
        self.assertFalse(validate_molecule(bad_b).valid)

    def test_rejects_first_row_octet_violation(self) -> None:
        mol = Molecule(name="bad_oxygen")
        o = mol.add_atom("O", 0.0, 0.0, charge=+1, lone_pairs=2)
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

    def test_reaction_balance_conservation_checks(self) -> None:
        # Balanced: CH3COCl + H2O -> CH3COOH + HCl
        balanced = parse_reaction_line("CC(=O)Cl + O -> CC(=O)O + Cl")
        self.assertTrue(validate_scene(balanced, check_balance=True).valid)

        # Unbalanced atoms: missing HCl product
        unbalanced_atoms = parse_reaction_line("CC(=O)Cl + O -> CC(=O)O")
        rep_a = validate_scene(unbalanced_atoms, check_balance=True)
        self.assertFalse(rep_a.valid)
        self.assertTrue(any(i.code == "ATOM_IMBALANCE" for i in rep_a.errors))

        # Unbalanced charge: neutral reactant -> anionic product without counterion
        r = Molecule.from_smiles("CC(=O)O", name="r0")
        p = Molecule.from_smiles("CC(=O)[O-]", name="p0")
        rep_q = check_reaction_balance([r], [p])
        self.assertFalse(rep_q.valid)
        codes = {i.code for i in rep_q.errors}
        self.assertIn("CHARGE_IMBALANCE", codes)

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



    def test_detects_overlapping_visible_labels_as_warning(self) -> None:
        mol = Molecule(name="crowded")
        mol.add_atom("OH", 0.0, 0.0)
        mol.add_atom("NH2", 4.0, 0.0)
        scene = LinearLayout().add_step(SpeciesGroup(id="s1", molecules=[mol])).build()
        rep = validate_scene(scene)
        self.assertTrue(any(w.code == "LABEL_OVERLAP" for w in rep.warnings))



    def test_strict_mode_fails_on_label_overlap(self) -> None:
        """Issue 4: strict=True promotes LABEL_OVERLAP warnings to errors."""
        mol = Molecule(name="crowded_strict")
        mol.add_atom("OH", 0.0, 0.0)
        mol.add_atom("NH2", 4.0, 0.0)
        scene = LinearLayout().add_step(SpeciesGroup(id="s1", molecules=[mol])).build()
        self.assertTrue(validate_scene(scene, strict=False).valid)
        rep_strict = validate_scene(scene, strict=True)
        self.assertFalse(rep_strict.valid)
        self.assertTrue(any(e.code == "LABEL_OVERLAP" for e in rep_strict.errors))

    def test_balance_unavailable_fails_when_check_balance_requested(self) -> None:
        """Issue 6: check_balance=True on a single-species scene fails with BALANCE_UNAVAILABLE."""
        mol = Molecule.from_smiles("CCO", name="only_one")
        scene = LinearLayout().add_step(SpeciesGroup(id="s1", molecules=[mol])).build()
        rep = validate_scene(scene, check_balance=True)
        self.assertFalse(rep.valid)
        self.assertTrue(any(e.code == "BALANCE_UNAVAILABLE" for e in rep.errors))

    def test_rejects_duplicate_molecule_names(self) -> None:
        """Issue 8: Duplicate molecule names raise in SpeciesGroup and fail validate_scene."""
        m1 = Molecule.from_smiles("CC", name="m")
        m2 = Molecule.from_smiles("CCO", name="m")
        with self.assertRaises(ValueError):
            SpeciesGroup(id="dup", molecules=[m1, m2])
        # Also test across steps in a Scene
        layout = LinearLayout()
        layout.add_step(SpeciesGroup(id="s1", molecules=[m1]))
        layout.add_step(SpeciesGroup(id="s2", molecules=[m2]))
        rep = validate_scene(layout.build())
        self.assertFalse(rep.valid)
        self.assertTrue(any(e.code == "DUPLICATE_MOLECULE_NAME" for e in rep.errors))


if __name__ == "__main__":
    unittest.main()
