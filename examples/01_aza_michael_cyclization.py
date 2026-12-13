"""Example 01: Intramolecular Aza-Michael Cyclization (Multi-Row Linear Flow).

Demonstrates:
* Multi-row wrapping :class:`LinearLayout` with exact bounding-box clearance.
* Lone pairs with automatic widest-gap angular slot placement.
* Circled formal charges (``⊕``, ``⊖``) and semantic atom/arrow color-coding.
* Forming mechanistic dotted bonds inside a bracketed transition state (``‡``).
* Equilibrium double-harpoon (``<=>``) and forward reaction arrows.
* Collision-free curved electron-pushing arrows from lone pairs and pi-bonds.
"""

from __future__ import annotations

import math
from pathlib import Path

from nvkchem import (
    AnchorRef,
    Bracket,
    CurvedArrow,
    LinearLayout,
    Molecule,
    ReactionArrow,
    SpeciesGroup,
    StyleTheme,
    export_svg,
)

RED = "#C62828"
PURPLE = "#6A1B9A"
BLUE = "#1565C0"
GREEN = "#2E7D32"


def _step1_substrate() -> SpeciesGroup:
    """Open-chain amino-enone with nucleophilic N lone pair attacking beta-carbon."""
    mol = Molecule("amino_enone", annotation="amino-enone (nucleophile + Michael acceptor)", annotation_color=PURPLE)
    b = 36.0
    # 6-atom chain coiled toward cyclization geometry
    n0 = mol.add_atom("N", 0.0, 42.0, color=PURPLE, explicit_h=2, lone_pairs=1, lone_pair_color=PURPLE)
    c1 = mol.add_atom("C", -30.0, 22.0)
    c2 = mol.add_atom("C", -30.0, -14.0)
    c3 = mol.add_atom("C", 0.0, -32.0)
    c4 = mol.add_atom("C", 32.0, -14.0)  # beta-carbon (electrophile)
    c5 = mol.add_atom("C", 32.0, 22.0)   # alpha-carbon
    c6 = mol.add_atom("C", 64.0, 40.0)   # carbonyl carbon
    o7 = mol.add_atom("O", 94.0, 22.0, color=RED, lone_pairs=2, lone_pair_color=RED)
    r8 = mol.add_atom("R", 64.0, 76.0)

    mol.add_bond(n0, c1)
    mol.add_bond(c1, c2)
    mol.add_bond(c2, c3)
    mol.add_bond(c3, c4)
    b_pi = mol.add_bond(c4, c5, "double", double_side="left")
    mol.add_bond(c5, c6)
    b_co = mol.add_bond(c6, o7, "double")
    mol.add_bond(c6, r8)

    arrows = [
        CurvedArrow(AnchorRef.lone_pair("amino_enone", n0, 0), AnchorRef.atom("amino_enone", c4), color=RED, side="right"),
        CurvedArrow(AnchorRef.bond("amino_enone", b_pi), AnchorRef.atom("amino_enone", c5), color=RED, side="left"),
        CurvedArrow(AnchorRef.bond("amino_enone", b_co), AnchorRef.atom("amino_enone", o7), color=RED, side="left"),
    ]
    return SpeciesGroup(id="step1", molecules=[mol], curved_arrows=arrows)


def _step2_transition_state() -> SpeciesGroup:
    """Bracketed transition state with forming C---N dotted bond."""
    mol = Molecule("ts_cyclization")
    n0 = mol.add_atom("N", 0.0, 36.0, color=PURPLE, explicit_h=2)
    c1 = mol.add_atom("C", -31.0, 18.0)
    c2 = mol.add_atom("C", -31.0, -18.0)
    c3 = mol.add_atom("C", 0.0, -36.0)
    c4 = mol.add_atom("C", 31.0, -18.0)
    c5 = mol.add_atom("C", 31.0, 18.0)
    c6 = mol.add_atom("C", 64.0, 34.0)
    o7 = mol.add_atom("O", 94.0, 16.0, color=RED, lone_pairs=2, lone_pair_color=RED)
    r8 = mol.add_atom("R", 64.0, 68.0)

    mol.add_bond(n0, c1)
    mol.add_bond(c1, c2)
    mol.add_bond(c2, c3)
    mol.add_bond(c3, c4)
    mol.add_bond(c4, c5, "dashed", color=BLUE)
    mol.add_bond(n0, c4, "dotted", color=RED)
    mol.add_bond(c5, c6, "dashed", color=BLUE)
    mol.add_bond(c6, o7, "double")
    mol.add_bond(c6, r8)

    return SpeciesGroup(
        id="step2",
        molecules=[mol],
        bracket=Bracket(
            molecule_names=["ts_cyclization"],
            charge="‡",
            color="#333333",
            annotation="forming C–N transition state",
            annotation_color="#444444",
        ),
    )


def _step3_zwitterion() -> SpeciesGroup:
    """Zwitterionic enolate intermediate undergoing proton transfer."""
    mol = Molecule("zwitterion", annotation="zwitterionic enolate", annotation_color=BLUE)
    n0 = mol.add_atom("N", 0.0, 36.0, color=PURPLE, charge=+1, charge_color=PURPLE, explicit_h=2)
    c1 = mol.add_atom("C", -31.0, 18.0)
    c2 = mol.add_atom("C", -31.0, -18.0)
    c3 = mol.add_atom("C", 0.0, -36.0)
    c4 = mol.add_atom("C", 31.0, -18.0)
    c5 = mol.add_atom("C", 31.0, 18.0)
    c6 = mol.add_atom("C", 64.0, 34.0)
    o7 = mol.add_atom("O", 94.0, 16.0, color=RED, charge=-1, charge_color=RED, lone_pairs=3, lone_pair_color=RED)
    r8 = mol.add_atom("R", 64.0, 68.0)

    mol.add_bond(n0, c1)
    mol.add_bond(c1, c2)
    mol.add_bond(c2, c3)
    mol.add_bond(c3, c4)
    mol.add_bond(c4, n0, color=PURPLE)
    mol.add_bond(c4, c5)
    b_enolate = mol.add_bond(c5, c6, "double")
    mol.add_bond(c6, o7)
    mol.add_bond(c6, r8)

    arrows = [
        CurvedArrow(AnchorRef.lone_pair("zwitterion", o7, 0), AnchorRef.bond("zwitterion", b_enolate), color=RED),
        CurvedArrow(AnchorRef.bond("zwitterion", b_enolate), AnchorRef.atom("zwitterion", c5), color=RED, side="right"),
    ]
    return SpeciesGroup(id="step3", molecules=[mol], curved_arrows=arrows)


def _step4_product() -> SpeciesGroup:
    """Neutral cyclized piperidine ketone product."""
    mol = Molecule("product", annotation="cyclized product (aza-Michael adduct)", annotation_color=GREEN)
    n0 = mol.add_atom("N", 0.0, 36.0, color=PURPLE, explicit_h=1, lone_pairs=1, lone_pair_color=PURPLE)
    c1 = mol.add_atom("C", -31.0, 18.0)
    c2 = mol.add_atom("C", -31.0, -18.0)
    c3 = mol.add_atom("C", 0.0, -36.0)
    c4 = mol.add_atom("C", 31.0, -18.0)
    c5 = mol.add_atom("C", 31.0, 18.0)
    c6 = mol.add_atom("C", 64.0, 34.0)
    o7 = mol.add_atom("O", 94.0, 16.0, color=RED, lone_pairs=2, lone_pair_color=RED)
    r8 = mol.add_atom("R", 64.0, 68.0)

    mol.add_bond(n0, c1)
    mol.add_bond(c1, c2)
    mol.add_bond(c2, c3)
    mol.add_bond(c3, c4)
    mol.add_bond(c4, n0, color=GREEN)
    mol.add_bond(c4, c5)
    mol.add_bond(c5, c6)
    mol.add_bond(c6, o7, "double")
    mol.add_bond(c6, r8)

    return SpeciesGroup(id="step4", molecules=[mol])


def build_scene():
    """Construct and compile the multi-row Aza-Michael cyclization scene."""
    theme = StyleTheme(curved_arrow_color=RED)
    layout = LinearLayout(
        theme=theme,
        max_width=700.0,
        row_gap=48.0,
        title="Intramolecular Aza-Michael Cyclization Mechanism",
    )
    layout.add_step(_step1_substrate())
    layout.add_step(
        _step2_transition_state(),
        arrow=ReactionArrow("equilibrium", above="cat. base", below="MeOH"),
    )
    layout.add_step(
        _step3_zwitterion(),
        arrow=ReactionArrow("equilibrium", above="6-exo-trig"),
    )
    layout.add_step(
        _step4_product(),
        arrow=ReactionArrow("forward", above="H+ transfer", below="fast"),
    )
    return layout.build()


if __name__ == "__main__":
    out_path = Path(__file__).parent / "out" / "01_aza_michael_cyclization.svg"
    saved = export_svg(build_scene(), out_path)
    print(f"Rendered: {saved}")
