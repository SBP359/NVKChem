"""Aromatic chemistry, pure-Python SMILES fallback, and optional RDKit parity tests."""

from __future__ import annotations

import unittest
import xml.etree.ElementTree as ET

from nvkchem import (
    Molecule,
    LinearLayout,
    SpeciesGroup,
    parse_reaction_line,
    render_svg,
    validate_molecule,
    validate_scene,
)
from nvkchem.core.molecule import _parse_smiles_fallback

try:
    from rdkit import Chem as _RDKitChem  # type: ignore[import-not-found]

    HAS_RDKIT = True
except ImportError:
    HAS_RDKIT = False


class TestAromaticChemistryAndSMILESFallback(unittest.TestCase):
    def _fallback(self, smiles: str, name: str = "mol") -> Molecule:
        return _parse_smiles_fallback(
            smiles,
            name=name,
            mode="skeletal",
            bond_length=36.0,
            annotation=None,
            annotation_pos="below",
            annotation_color=None,
        )

    def test_benzene_aromatic_bonds_not_all_double(self) -> None:
        """Scenario C: Benzene must use aromatic bonds (not all double) and pass validation."""
        benz = self._fallback("c1ccccc1", name="benzene")
        self.assertEqual(len(benz.atoms), 6)
        self.assertEqual(len(benz.bonds), 6)
        double_ct = sum(1 for b in benz.bonds if b.bond_type == "double")
        single_ct = sum(1 for b in benz.bonds if b.bond_type == "single")
        self.assertEqual((double_ct, single_ct), (3, 3))
        self.assertTrue(validate_molecule(benz).valid)

        scene = LinearLayout().add_step(SpeciesGroup(id="s1", molecules=[benz])).build()
        svg = render_svg(scene)
        ET.fromstring(svg)

    def test_nitrobenzene_aromatic_and_charged_nitro_group(self) -> None:
        """Scenario C: Nitrobenzene c1ccccc1[N+](=O)[O-] parses, validates, and renders."""
        nb = self._fallback("c1ccccc1[N+](=O)[O-]", name="nitrobenzene")
        self.assertEqual(len(nb.atoms), 9)
        ring_doubles = sum(1 for b in nb.bonds if b.a1 < 6 and b.a2 < 6 and b.bond_type == "double")
        self.assertEqual(ring_doubles, 3)
        charges = {a.symbol: a.charge for a in nb.atoms if a.charge != 0}
        self.assertEqual(charges, {"N": 1, "O": -1})
        self.assertTrue(validate_molecule(nb).valid)

    def test_phenol_aromatic_ring_and_hydroxyl_hydrogen(self) -> None:
        """Scenario C: Phenol c1ccccc1O infers OH hydrogen and passes validation."""
        phenol = self._fallback("c1ccccc1O", name="phenol")
        self.assertEqual(len(phenol.atoms), 7)
        o_atom = next(a for a in phenol.atoms if a.symbol == "O")
        self.assertEqual(o_atom.explicit_h, 1)
        self.assertIn(phenol.atom_display_label(o_atom.index), ("OH", "HO"))
        self.assertTrue(validate_molecule(phenol).valid)

    def test_electrophilic_aromatic_substitution_reaction_line_and_balance(self) -> None:
        """Scenario C: Nitration of benzene parses bracketed [NO2+]/[H+], validates, and balances."""
        rxn = "c1ccccc1 + [N+](=O)=O -> c1ccccc1[N+](=O)[O-] + [H+] [HNO3 / H2SO4 | 50 °C]"
        scene = parse_reaction_line(rxn)
        self.assertEqual(len(scene.molecules), 4)
        rep = validate_scene(scene, check_balance=True)
        self.assertTrue(rep.valid, f"EAS nitration validation failed: {rep.errors}")
        svg = render_svg(scene)
        ET.fromstring(svg)

    def test_ring_closures_charged_brackets_and_stereo_markers(self) -> None:
        """Finding 3: Fallback handles ring closures, charged brackets, and E/Z slashes."""
        cases = [
            ("C1CCCCC1", 6, 6),
            ("C1=CCCCC1", 6, 6),
            ("c1ccncc1", 6, 6),
            ("CC(=O)[O-]", 4, 3),
            ("[NH4+]", 1, 0),
            ("[H]Br", 2, 1),
            ("C/C=C/C", 4, 3),
        ]
        for smi, expected_atoms, expected_bonds in cases:
            mol = self._fallback(smi, name="case")
            self.assertEqual(len(mol.atoms), expected_atoms, f"Atom count mismatch for {smi}")
            self.assertEqual(len(mol.bonds), expected_bonds, f"Bond count mismatch for {smi}")
            rep = validate_molecule(mol)
            self.assertTrue(rep.valid, f"Validation failed for {smi}: {rep.errors}")

    @unittest.skipUnless(HAS_RDKIT, "RDKit not installed; skipping differential parity tests")
    def test_rdkit_vs_fallback_differential_parity(self) -> None:
        """Differential check when RDKit is available: atom counts, charges, and validity match."""
        smiles_suite = [
            "c1ccccc1",
            "c1ccccc1[N+](=O)[O-]",
            "c1ccccc1O",
            "c1ccncc1",
            "C1=CCCCC1",
            "CC(=O)[O-]",
            "C/C=C/C",
        ]
        for smi in smiles_suite:
            rd_m = Molecule.from_smiles(smi, name="rdkit")
            fb_m = self._fallback(smi, name="fallback")
            self.assertEqual(len(rd_m.atoms), len(fb_m.atoms), f"Atom count diff for {smi}")
            self.assertEqual(len(rd_m.bonds), len(fb_m.bonds), f"Bond count diff for {smi}")
            self.assertEqual(
                sum(a.charge for a in rd_m.atoms),
                sum(a.charge for a in fb_m.atoms),
                f"Net charge diff for {smi}",
            )
            # Ensure RDKit never mapped all 6 benzene bonds to double
            if smi == "c1ccccc1":
                double_count = sum(1 for b in rd_m.bonds if b.bond_type == "double")
                self.assertLessEqual(double_count, 3)
            self.assertTrue(validate_molecule(rd_m).valid, f"RDKit invalid for {smi}")
            self.assertTrue(validate_molecule(fb_m).valid, f"Fallback invalid for {smi}")



    def test_rejects_malformed_smiles_in_fallback(self) -> None:
        """Unclosed rings, unmatched parentheses, dangling bonds, and invalid tokens must fail."""
        invalid_cases = [
            "C1CC",        # unclosed ring 1
            "C(C",         # unclosed branch
            "CC)",         # unmatched closing paren
            "C==C",        # consecutive bonds
            "CC=",         # trailing bond
            "=CC",         # leading bond
            "C$C",         # invalid character
            "[]",          # empty bracket atom
            "",            # empty string
        ]
        for bad in invalid_cases:
            with self.assertRaises(ValueError, msg=f"Expected ValueError for {bad!r}"):
                self._fallback(bad, name="bad")

    def test_disconnected_dot_fragments_and_aldol_balance(self) -> None:
        """Disconnected '.' fragments (e.g. CC=O.CC=O) stay separate and conserve atoms."""
        pair = self._fallback("CC=O.CC=O", name="two_acetaldehydes")
        self.assertEqual(len(pair.atoms), 6)
        self.assertEqual(len(pair.bonds), 4)  # 2 bonds per acetaldehyde, NO bogus bond across '.'
        self.assertTrue(validate_molecule(pair).valid)

        # Reaction balance on CC=O.CC=O -> CC(O)CC=O (balanced) vs CCO -> CCCCCC (unbalanced)
        aldol = parse_reaction_line("CC=O.CC=O -> CC(O)CC=O")
        self.assertTrue(validate_scene(aldol, check_balance=True).valid)

        unbal1 = parse_reaction_line("CCO -> CCCCCC")
        self.assertFalse(validate_scene(unbal1, check_balance=True).valid)

        unbal2 = parse_reaction_line("c1ccccc1 -> Clc1ccccc1")
        self.assertFalse(validate_scene(unbal2, check_balance=True).valid)



    def test_aromatic_heterocycles_pyrrole_furan_imidazole_without_rdkit(self) -> None:
        """Issue 3: Pyrrole, furan, and imidazole Kekulize cleanly and pass validation without RDKit."""
        for name, smi in [
            ("pyrrole", "c1cc[nH]c1"),
            ("furan", "c1ccoc1"),
            ("imidazole", "c1c[nH]cn1"),
        ]:
            mol = self._fallback(smi, name=name)
            rep = validate_molecule(mol)
            self.assertTrue(rep.valid, f"{name} ({smi}) failed validation: {rep.errors}")
            self.assertEqual(sum(1 for b in mol.bonds if b.bond_type == "double"), 2)

    def test_rejects_multi_ring_smiles_without_rdkit(self) -> None:
        """Issue 2: Fused (naphthalene) and linked (biphenyl) rings raise clear ValueError without RDKit."""
        for smi in ("c1ccc2ccccc2c1", "c1ccccc1-c2ccccc2"):
            with self.assertRaises(ValueError, msg=f"Expected ValueError for multi-ring {smi}"):
                self._fallback(smi, name="poly")

    def test_rejects_unknown_elements_and_empty_reaction_sides(self) -> None:
        """Issue 6: [Xx] and empty LHS/RHS reaction lines must raise ValueError."""
        with self.assertRaises(ValueError):
            self._fallback("[Xx]", name="unknown")
        for bad_rxn in ("[Xx] -> C", "-> C", "CC ->"):
            with self.assertRaises(ValueError, msg=f"Expected ValueError for {bad_rxn!r}"):
                parse_reaction_line(bad_rxn)


if __name__ == "__main__":
    unittest.main()
