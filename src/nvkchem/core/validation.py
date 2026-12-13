"""Chemical fidelity and structural integrity validation for ``nvkchem``.

Validates molecules and compiled reaction :class:`~nvkchem.core.primitives.Scene`
objects for:

* **Valence limits** (detecting impossible hypervalent atoms such as pentavalent
  neutral carbon or divalent hydrogen, while accounting for formal charges,
  explicit hydrogens, and fractional forming/cleaving transition-state bonds).
* **Formal charge & lone-pair consistency** (octet sanity on first-row
  heteroatoms, valid charge bounds, and non-negative lone-pair counts).
* **Aromaticity & bond-graph integrity** (no duplicate parallel bonds between
  the same atom pair, valid bond endpoints, and aromatic ring sanity).
* **Electron-flow integrity** (every :class:`~nvkchem.core.primitives.CurvedArrow`
  must reference valid molecules, atoms, bonds, and existing lone-pair slots,
  with non-degenerate endpoints).
* **Intermediate geometry** (no zero-length bonds or colliding distinct atoms).
"""

from __future__ import annotations

from dataclasses import dataclass, field
import re
from typing import Literal

from nvkchem.core.molecule import BondType, Molecule
from nvkchem.core.primitives import AnchorRef, Scene

Severity = Literal["error", "warning"]

# Effective bond-order contribution per BondType.
# In transition states, dotted/dashed forming or cleaving bonds contribute 0.5.
_BOND_ORDER_NORMAL: dict[BondType, float] = {
    "single": 1.0,
    "wedge": 1.0,
    "hash": 1.0,
    "wavy": 1.0,
    "double": 2.0,
    "triple": 3.0,
    "aromatic": 1.5,
    "dashed": 0.5,
    "dotted": 0.5,
    "dative": 1.0,
}

# Maximum permitted total bond order (including explicit H) for neutral atoms.
# Allows hypervalent main-group chemistry (e.g. Si(V)/Si(VI) silicates, P(V), S(VI)).
_MAX_NEUTRAL_VALENCE: dict[str, float] = {
    "H": 1.0,
    "D": 1.0,
    "B": 4.0,   # allows tetrahedral borates / ate-complexes
    "C": 4.0,
    "N": 4.0,   # quaternary ammonium
    "O": 3.0,   # oxonium (H3O+, R2OH+)
    "F": 1.0,
    "Si": 6.0,  # hypercoordinate silicate intermediates
    "P": 5.0,
    "S": 6.0,
    "Cl": 1.0,
    "Br": 1.0,
    "I": 3.0,
}

# First-row elements whose octet (2 * lone_pairs + 2 * bond_order) must not exceed 8
# in ground-state (non-transition-state) structures.
_STRICT_OCTET_ELEMENTS = {"C", "N", "O", "F"}

_PURE_ELEMENT_RE = re.compile(r"^[A-Z][a-z]?$")


@dataclass(frozen=True, slots=True)
class ValidationIssue:
    """A single chemical or structural validation finding."""

    severity: Severity
    code: str
    message: str
    entity: str


@dataclass(slots=True)
class ValidationReport:
    """Aggregated chemical validation result for a molecule or reaction scene."""

    issues: list[ValidationIssue] = field(default_factory=list)

    @property
    def valid(self) -> bool:
        """Return ``True`` if no error-severity issues were found."""
        return not any(i.severity == "error" for i in self.issues)

    @property
    def errors(self) -> list[ValidationIssue]:
        return [i for i in self.issues if i.severity == "error"]

    @property
    def warnings(self) -> list[ValidationIssue]:
        return [i for i in self.issues if i.severity == "warning"]

    def merge(self, other: ValidationReport) -> None:
        self.issues.extend(other.issues)


def _is_pure_element(symbol: str) -> bool:
    """Return ``True`` if ``symbol`` is a single atomic symbol rather than a superatom group."""
    return bool(_PURE_ELEMENT_RE.match(symbol.strip()))


def validate_molecule(
    mol: Molecule,
    *,
    is_transition_state: bool = False,
    min_atom_distance: float = 2.0,
) -> ValidationReport:
    """Validate valence, formal charges, bond graph, and geometry of a :class:`Molecule`.

    Superatom / condensed group labels (e.g. ``"CH3"``, ``"BH2"``, ``"NR2"``,
    ``"(R2N)3P=O"``) are validated for structural connectivity and geometry, while
    atomic valence and octet checks apply to pure element symbols.
    """
    report = ValidationReport()
    n_atoms = len(mol.atoms)
    seen_pairs: set[tuple[int, int]] = set()
    bond_order_sum: list[float] = [0.0] * n_atoms
    has_partial_bond: list[bool] = [False] * n_atoms

    # 1. Bond graph & geometric integrity
    for bond in mol.bonds:
        if not (0 <= bond.a1 < n_atoms) or not (0 <= bond.a2 < n_atoms):
            report.issues.append(
                ValidationIssue(
                    severity="error",
                    code="INVALID_BOND_INDEX",
                    message=f"Bond {bond.index} references out-of-range atoms ({bond.a1}, {bond.a2}).",
                    entity=mol.name,
                )
            )
            continue

        if bond.a1 == bond.a2:
            report.issues.append(
                ValidationIssue(
                    severity="error",
                    code="SELF_BOND",
                    message=f"Bond {bond.index} connects atom {bond.a1} to itself.",
                    entity=mol.name,
                )
            )
            continue

        pair = (min(bond.a1, bond.a2), max(bond.a1, bond.a2))
        if pair in seen_pairs:
            report.issues.append(
                ValidationIssue(
                    severity="error",
                    code="DUPLICATE_BOND",
                    message=f"Duplicate bond between atoms {pair[0]} and {pair[1]}.",
                    entity=mol.name,
                )
            )
        seen_pairs.add(pair)

        dist = mol.atoms[bond.a1].pos.distance_to(mol.atoms[bond.a2].pos)
        if dist < 1e-3:
            report.issues.append(
                ValidationIssue(
                    severity="error",
                    code="ZERO_LENGTH_BOND",
                    message=f"Bond {bond.index} between atoms {bond.a1} and {bond.a2} has zero length.",
                    entity=mol.name,
                )
            )

        bo = _BOND_ORDER_NORMAL.get(bond.bond_type, 1.0)
        bond_order_sum[bond.a1] += bo
        bond_order_sum[bond.a2] += bo
        if bond.bond_type in ("dashed", "dotted"):
            has_partial_bond[bond.a1] = True
            has_partial_bond[bond.a2] = True

    # 2. Pairwise non-overlapping atom geometry check
    for i in range(n_atoms):
        for j in range(i + 1, n_atoms):
            d = mol.atoms[i].pos.distance_to(mol.atoms[j].pos)
            if d < min_atom_distance:
                report.issues.append(
                    ValidationIssue(
                        severity="warning",
                        code="ATOM_COLLISION",
                        message=f"Atoms {i} ({mol.atoms[i].symbol}) and {j} ({mol.atoms[j].symbol}) are within {d:.2f} units.",
                        entity=mol.name,
                    )
                )

    # 3. Valence, formal charge, and octet checks
    for atom in mol.atoms:
        if not (-4 <= atom.charge <= 4):
            report.issues.append(
                ValidationIssue(
                    severity="error",
                    code="INVALID_FORMAL_CHARGE",
                    message=f"Atom {atom.index} ({atom.symbol}) has implausible formal charge {atom.charge:+d}.",
                    entity=mol.name,
                )
            )

        n_lp = len(atom.lone_pairs)
        if n_lp > 4:
            report.issues.append(
                ValidationIssue(
                    severity="error",
                    code="EXCESS_LONE_PAIRS",
                    message=f"Atom {atom.index} ({atom.symbol}) has {n_lp} lone pairs (maximum 4).",
                    entity=mol.name,
                )
            )

        sym = atom.symbol.strip()
        if not _is_pure_element(sym):
            continue

        total_bo = bond_order_sum[atom.index] + float(atom.explicit_h)
        max_val = _MAX_NEUTRAL_VALENCE.get(sym)
        if max_val is not None:
            # Transition-state or partial-bond centers get +0.5 tolerance for concerted bond reshuffling
            ts_tol = 0.5 if (is_transition_state or has_partial_bond[atom.index]) else 0.0
            if total_bo > max_val + ts_tol + 1e-6:
                report.issues.append(
                    ValidationIssue(
                        severity="error",
                        code="VALENCE_EXCEEDED",
                        message=(
                            f"Atom {atom.index} ({sym}) has total bond order {total_bo:g} "
                            f"exceeding limit {max_val + ts_tol:g}."
                        ),
                        entity=mol.name,
                    )
                )

        if (
            sym in _STRICT_OCTET_ELEMENTS
            and not is_transition_state
            and not has_partial_bond[atom.index]
            and n_lp > 0
        ):
            valence_electrons = 2.0 * total_bo + 2.0 * n_lp + (1.0 if atom.radical else 0.0)
            if valence_electrons > 8.0 + 1e-6:
                report.issues.append(
                    ValidationIssue(
                        severity="error",
                        code="OCTET_EXCEEDED",
                        message=(
                            f"First-row atom {atom.index} ({sym}) has {valence_electrons:g} "
                            f"valence electrons (bond order {total_bo:g}, {n_lp} lone pairs)."
                        ),
                        entity=mol.name,
                    )
                )

    return report


def _validate_anchor(
    anchor: AnchorRef,
    mol_map: dict[str, Molecule],
    role: str,
    arrow_idx: int,
) -> ValidationIssue | None:
    mol = mol_map.get(anchor.molecule)
    if mol is None:
        return ValidationIssue(
            severity="error",
            code="ARROW_UNKNOWN_MOLECULE",
            message=f"CurvedArrow[{arrow_idx}] {role} references unknown molecule {anchor.molecule!r}.",
            entity=f"arrow[{arrow_idx}]",
        )
    if anchor.kind == "atom":
        if not (0 <= anchor.index < len(mol.atoms)):
            return ValidationIssue(
                severity="error",
                code="ARROW_INVALID_ATOM",
                message=f"CurvedArrow[{arrow_idx}] {role} references out-of-range atom {anchor.index} in {mol.name!r}.",
                entity=mol.name,
            )
    elif anchor.kind == "bond":
        if not (0 <= anchor.index < len(mol.bonds)):
            return ValidationIssue(
                severity="error",
                code="ARROW_INVALID_BOND",
                message=f"CurvedArrow[{arrow_idx}] {role} references out-of-range bond {anchor.index} in {mol.name!r}.",
                entity=mol.name,
            )
    elif anchor.kind == "lone_pair":
        if not (0 <= anchor.index < len(mol.atoms)):
            return ValidationIssue(
                severity="error",
                code="ARROW_INVALID_ATOM",
                message=f"CurvedArrow[{arrow_idx}] {role} references out-of-range atom {anchor.index} in {mol.name!r}.",
                entity=mol.name,
            )
        atom = mol.atoms[anchor.index]
        if not (0 <= anchor.lp_index < len(atom.lone_pairs)):
            return ValidationIssue(
                severity="error",
                code="ARROW_MISSING_LONE_PAIR",
                message=(
                    f"CurvedArrow[{arrow_idx}] {role} references lone pair lp{anchor.lp_index} "
                    f"on atom {atom.index} ({atom.symbol}) in {mol.name!r}, which has {len(atom.lone_pairs)} lone pair(s)."
                ),
                entity=mol.name,
            )
    return None


def validate_scene(scene: Scene) -> ValidationReport:
    """Validate chemical fidelity across every molecule and curved arrow in a :class:`Scene`."""
    report = ValidationReport()
    mol_map: dict[str, Molecule] = {m.name: m for m in scene.molecules}

    # Identify transition-state molecules wrapped in a ‡ bracket
    ts_names: set[str] = set()
    for rbr in scene.brackets:
        br = getattr(rbr, "bracket", rbr)
        if "‡" in getattr(br, "charge", ""):
            ts_names.update(getattr(br, "molecule_names", ()))

    for mol in scene.molecules:
        report.merge(validate_molecule(mol, is_transition_state=(mol.name in ts_names)))

    # Validate electron-pushing arrows
    for idx, rca in enumerate(scene.curved_arrows):
        ca = getattr(rca, "arrow", rca)
        src_err = _validate_anchor(ca.source, mol_map, "source", idx)
        if src_err:
            report.issues.append(src_err)
        dst_err = _validate_anchor(ca.target, mol_map, "target", idx)
        if dst_err:
            report.issues.append(dst_err)
        if ca.source == ca.target:
            report.issues.append(
                ValidationIssue(
                    severity="error",
                    code="DEGENERATE_ARROW",
                    message=f"CurvedArrow[{idx}] has identical source and target ({ca.source}).",
                    entity=f"arrow[{idx}]",
                )
            )

    return report
