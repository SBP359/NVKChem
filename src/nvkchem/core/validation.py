"""Structural, charge-aware valence, electron-flow, and optional balance checks for ``nvkchem``.

Validates molecules and compiled reaction :class:`~nvkchem.core.primitives.Scene`
objects for:

* **Charge-aware valence limits** (detecting impossible hypervalent atoms such as
  pentavalent neutral carbon, neutral trivalent oxygen, or divalent hydrogen, while
  accounting for formal charges—e.g. ``H3O+``, ``NH4+``, ``BH4-``, ``R-NO2``—
  explicit hydrogens, aromatic bonds, and fractional transition-state bonds).
* **Formal charge & lone-pair consistency** (octet sanity on first-row
  heteroatoms, valid charge bounds, and non-negative lone-pair counts).
* **Bond-graph & geometry integrity** (no duplicate parallel bonds, no self-bonds,
  no zero-length bonds, valid endpoints, and pairwise atom-collision warnings).
* **Electron-flow anchor integrity** (every :class:`~nvkchem.core.primitives.CurvedArrow`
  must reference valid molecules, atoms, bonds, and existing lone-pair slots,
  with non-degenerate endpoints).
* **Optional atom & formal-charge conservation** (:func:`check_reaction_balance`
  and ``validate_scene(scene, check_balance=True)`` compare total element counts
  and net formal charge between reactants and products).

.. important::
   **Validation Scope & Limitations:** ``validate_molecule()``, ``validate_scene()``,
   and ``check_reaction_balance()`` perform structural, valence, octet, anchor, and
   optional stoichiometric sanity checks on the input graph. They do **not**
   independently establish that a proposed reaction is thermodynamically or
   kinetically feasible, that the selected mechanism pathway is scientifically
   correct, that proposed intermediates are energetically appropriate, or that
   stereochemical outcomes are valid. Independent scientific review is required
   before publication.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
import re
from typing import Literal, Sequence

from nvkchem.core.molecule import BondType, Molecule
from nvkchem.core.primitives import AnchorRef, Scene

Severity = Literal["error", "warning"]

# Effective bond-order contribution per BondType.
# Aromatic bonds contribute 1.5; transition-state dashed/dotted bonds contribute 0.5.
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
    "dative": 0.0,
    "hydrogen": 0.5,
}

# Charge-aware maximum permitted total bond order (including explicit H).
# Prevents neutral trivalent O, neutral tetravalent N, neutral tetravalent B,
# and neutral pentavalent C while permitting valid charged/hypercoordinate species
# such as H3O+, NH4+, BH4-, R-NO2 ([N+](=O)[O-]), Si(V/VI), P(V), and S(VI).
_CHARGE_VALENCE_MAP: dict[str, dict[int, float]] = {
    "H": {-1: 0.0, 0: 1.0, 1: 0.0},
    "D": {-1: 0.0, 0: 1.0, 1: 0.0},
    "B": {-1: 4.0, 0: 3.0, 1: 2.0},
    "C": {-1: 3.0, 0: 4.0, 1: 3.0},
    "N": {-2: 1.0, -1: 2.0, 0: 3.0, 1: 4.0},
    "O": {-1: 1.0, 0: 2.0, 1: 3.0},
    "F": {-1: 0.0, 0: 1.0, 1: 2.0},
    "Si": {-2: 6.0, -1: 6.0, 0: 6.0, 1: 4.0},
    "P": {-1: 2.0, 0: 5.0, 1: 4.0},
    "S": {-1: 1.0, 0: 6.0, 1: 5.0},
    "Cl": {-1: 0.0, 0: 1.0, 1: 2.0},
    "Br": {-1: 0.0, 0: 1.0, 1: 2.0},
    "I": {-1: 0.0, 0: 3.0, 1: 2.0},
}

# Neutral organic valence used for implicit-H inference in formula/balance checks.
_IMPLICIT_H_VALENCE: dict[str, dict[int, float]] = {
    "B": {-1: 4.0, 0: 3.0},
    "C": {-1: 3.0, 0: 4.0, 1: 3.0},
    "N": {-1: 2.0, 0: 3.0, 1: 4.0},
    "O": {-1: 1.0, 0: 2.0, 1: 3.0},
    "F": {-1: 0.0, 0: 1.0},
    "Si": {0: 4.0},
    "P": {0: 3.0, 1: 4.0},
    "S": {-1: 1.0, 0: 2.0},
    "Cl": {-1: 0.0, 0: 1.0},
    "Br": {-1: 0.0, 0: 1.0},
    "I": {-1: 0.0, 0: 1.0},
}

# First-row elements whose octet (2 * lone_pairs + 2 * bond_order + radical) must not exceed 8
# in ground-state (non-transition-state) structures.
_STRICT_OCTET_ELEMENTS = {"C", "N", "O", "F"}

_PURE_ELEMENT_RE = re.compile(r"^[A-Z][a-z]?$")


def _max_valence(symbol: str, charge: int) -> float | None:
    """Return the charge-aware maximum total bond order for ``symbol`` at formal ``charge``."""
    table = _CHARGE_VALENCE_MAP.get(symbol)
    if table is None:
        return None
    if charge in table:
        return table[charge]
    return table.get(0)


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


def molecule_formula_counts(mol: Molecule) -> tuple[dict[str, int], int]:
    """Compute approximate ``(element_counts, net_formal_charge)`` for a :class:`Molecule`.

    Counts every pure-element atom, its ``explicit_h``, and inferred implicit
    hydrogens on skeletal carbon/heteroatom centers using standard charge-aware
    organic valence (treating aromatic bonds as bond order 1.5). Superatom
    labels (e.g. ``"CH3"``, ``"R"``) are counted verbatim under their label key.
    """
    counts: Counter[str] = Counter()
    net_charge = 0
    n_atoms = len(mol.atoms)
    bond_order_sum: list[float] = [0.0] * n_atoms

    for bond in mol.bonds:
        if 0 <= bond.a1 < n_atoms and 0 <= bond.a2 < n_atoms:
            bo = _BOND_ORDER_NORMAL.get(bond.bond_type, 1.0)
            bond_order_sum[bond.a1] += bo
            bond_order_sum[bond.a2] += bo

    for atom in mol.atoms:
        sym = atom.symbol.strip()
        counts[sym] += 1
        net_charge += atom.charge
        if atom.explicit_h > 0:
            counts["H"] += atom.explicit_h
        elif _is_pure_element(sym) and sym != "H":
            target = _IMPLICIT_H_VALENCE.get(sym, {}).get(atom.charge)
            if target is not None and not atom.radical:
                # Only infer implicit H for skeletal carbon (explicit_h == 0) or
                # unlabelled heteroatoms whose bond order is below standard valence
                rem = target - bond_order_sum[atom.index]
                if sym == "C" and rem > 0.5:
                    counts["H"] += int(round(rem))
    return (dict(counts), net_charge)


def check_reaction_balance(
    reactants: Sequence[Molecule],
    products: Sequence[Molecule],
) -> ValidationReport:
    """Check atom-count and net formal-charge conservation between reactants and products.

    Returns a :class:`ValidationReport` containing ``ATOM_IMBALANCE`` and/or
    ``CHARGE_IMBALANCE`` error issues whenever the two sides do not match.

    Note:
        This is a stoichiometric conservation check on the provided species lists;
        it does not evaluate thermodynamic feasibility or mechanism validity.
    """
    report = ValidationReport()
    lhs_atoms: Counter[str] = Counter()
    rhs_atoms: Counter[str] = Counter()
    lhs_charge = 0
    rhs_charge = 0

    for mol in reactants:
        c, q = molecule_formula_counts(mol)
        lhs_atoms.update(c)
        lhs_charge += q
    for mol in products:
        c, q = molecule_formula_counts(mol)
        rhs_atoms.update(c)
        rhs_charge += q

    all_elems = sorted(set(lhs_atoms.keys()) | set(rhs_atoms.keys()))
    diffs = []
    for elem in all_elems:
        l_cnt = lhs_atoms.get(elem, 0)
        r_cnt = rhs_atoms.get(elem, 0)
        if l_cnt != r_cnt:
            diffs.append(f"{elem}: {l_cnt} -> {r_cnt}")

    if diffs:
        report.issues.append(
            ValidationIssue(
                severity="error",
                code="ATOM_IMBALANCE",
                message=f"Reaction does not conserve atoms ({', '.join(diffs)}).",
                entity="reaction_balance",
            )
        )

    if lhs_charge != rhs_charge:
        report.issues.append(
            ValidationIssue(
                severity="error",
                code="CHARGE_IMBALANCE",
                message=f"Reaction does not conserve net formal charge ({lhs_charge:+d} -> {rhs_charge:+d}).",
                entity="reaction_balance",
            )
        )

    return report


def validate_molecule(
    mol: Molecule,
    *,
    is_transition_state: bool = False,
    min_atom_distance: float = 2.0,
) -> ValidationReport:
    """Validate charge-aware valence, formal charges, octet sanity, bond graph, and geometry.

    Superatom / condensed group labels (e.g. ``"CH3"``, ``"BH2"``, ``"NR2"``,
    ``"(R2N)3P=O"``) are validated for structural connectivity and geometry, while
    atomic valence and octet checks apply to pure element symbols.

    Note:
        This performs structural and valence/octet consistency checks only; it
        does not certify chemical feasibility or stereochemical correctness.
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

    # 3. Charge-aware valence, formal charge, and octet checks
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
        max_val = _max_valence(sym, atom.charge)
        if max_val is not None:
            # Transition-state or partial-bond centers get +0.5 tolerance for concerted bond reshuffling
            ts_tol = 0.5 if (is_transition_state or has_partial_bond[atom.index]) else 0.0
            if total_bo > max_val + ts_tol + 1e-6:
                report.issues.append(
                    ValidationIssue(
                        severity="error",
                        code="VALENCE_EXCEEDED",
                        message=(
                            f"Atom {atom.index} ({sym}, charge {atom.charge:+d}) has total bond order {total_bo:g} "
                            f"exceeding charge-aware limit {max_val + ts_tol:g}."
                        ),
                        entity=mol.name,
                    )
                )

        if (
            sym in _STRICT_OCTET_ELEMENTS
            and not is_transition_state
            and not has_partial_bond[atom.index]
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


def validate_scene(
    scene: Scene,
    *,
    check_balance: bool = False,
    strict: bool = False,
) -> ValidationReport:
    """Validate structural, charge-aware valence, and curved-arrow integrity in a :class:`Scene`.

    Args:
        scene: Compiled :class:`Scene` to validate.
        check_balance: When ``True`` and the scene contains a single reaction arrow
            partitioning reactants (left) and products (right), also verify atom-count
            and net formal-charge conservation via :func:`check_reaction_balance`.

    Note:
        This performs structural, charge-aware valence, octet, anchor, and optional
        stoichiometric conservation checks. It does **not** establish that a reaction
        is chemically feasible, that the mechanism is scientifically correct, or that
        proposed intermediates are appropriate.
    """
    report = ValidationReport()
    mol_map: dict[str, Molecule] = {}
    for m in scene.molecules:
        if m.name in mol_map:
            report.issues.append(
                ValidationIssue(
                    severity="error",
                    code="DUPLICATE_MOLECULE_NAME",
                    message=f"Duplicate molecule name {m.name!r} in scene; curved arrows resolve molecules by name.",
                    entity=m.name,
                )
            )
        mol_map[m.name] = m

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

    # 3. Rendered label-overlap & arrowhead-collision warnings
    label_boxes: list[tuple[str, int, str, object]] = []
    for mol in scene.molecules:
        for atom in mol.atoms:
            lbl = mol.atom_display_label(atom.index)
            if lbl:
                box = mol.atom_label_bbox(atom.index, scene.theme.font_size)
                label_boxes.append((mol.name, atom.index, lbl, box))

    for i in range(len(label_boxes)):
        m1, a1, lbl1, b1 = label_boxes[i]
        for j in range(i + 1, len(label_boxes)):
            m2, a2, lbl2, b2 = label_boxes[j]
            ox = min(b1.xmax, b2.xmax) - max(b1.xmin, b2.xmin)
            oy = min(b1.ymax, b2.ymax) - max(b1.ymin, b2.ymin)
            if ox > 2.0 and oy > 2.0:
                report.issues.append(
                    ValidationIssue(
                        severity="warning",
                        code="LABEL_OVERLAP",
                        message=(
                            f"Visible labels {m1}[{a1}] ({lbl1!r}) and {m2}[{a2}] ({lbl2!r}) "
                            f"overlap by {ox:.1f}x{oy:.1f} units."
                        ),
                        entity=f"{m1}/{m2}",
                    )
                )

    for idx, rca in enumerate(scene.curved_arrows):
        ca = getattr(rca, "arrow", rca)
        curve = getattr(rca, "curve", None)
        if curve is None:
            continue
        tip = curve.p3
        for m_name, a_idx, lbl, box in label_boxes:
            if (ca.target.molecule == m_name and ca.target.kind in ("atom", "lone_pair") and ca.target.index == a_idx):
                continue
            if (ca.source.molecule == m_name and ca.source.kind in ("atom", "lone_pair") and ca.source.index == a_idx):
                continue
            if box.xmin <= tip.x <= box.xmax and box.ymin <= tip.y <= box.ymax:
                report.issues.append(
                    ValidationIssue(
                        severity="warning",
                        code="ARROWHEAD_OVERLAP",
                        message=(
                            f"CurvedArrow[{idx}] arrowhead lands inside unrelated label "
                            f"{m_name}[{a_idx}] ({lbl!r})."
                        ),
                        entity=f"arrow[{idx}]",
                    )
                )

    # Optional reactant-vs-product atom & charge conservation check
    if check_balance:
        reactants = [m for m in scene.molecules if re.match(r"^r\d+$", m.name)]
        products = [m for m in scene.molecules if re.match(r"^p\d+$", m.name)]
        if not (reactants and products) and len(scene.reaction_arrows) == 1:
            arrow_mid_x = 0.5 * (scene.reaction_arrows[0].start.x + scene.reaction_arrows[0].end.x)
            reactants = [m for m in scene.molecules if m.bounding_box().center.x < arrow_mid_x]
            products = [m for m in scene.molecules if m.bounding_box().center.x >= arrow_mid_x]
        if reactants and products:
            report.merge(check_reaction_balance(reactants, products))
        else:
            report.issues.append(
                ValidationIssue(
                    severity="error",
                    code="BALANCE_UNAVAILABLE",
                    message="Requested balance check could not partition scene into a single reactant/product reaction pair.",
                    entity="reaction_balance",
                )
            )

    if strict:
        promoted: list[ValidationIssue] = []
        for iss in report.issues:
            if iss.severity == "warning" and iss.code in ("LABEL_OVERLAP", "ARROWHEAD_OVERLAP", "ATOM_COLLISION"):
                promoted.append(
                    ValidationIssue(
                        severity="error",
                        code=iss.code,
                        message=iss.message,
                        entity=iss.entity,
                    )
                )
            else:
                promoted.append(iss)
        report.issues = promoted

    return report
