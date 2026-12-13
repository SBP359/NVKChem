"""Example 03: SN1 Solvolysis Mechanistic Box (2D Grid Layout).

Demonstrates:
* 2D :class:`GridLayout` matrix with horizontal and vertical equilibrium arrows.
* Full Lewis and condensed structures (``H3C-C(CH3)2-Cl``, ``H2O``).
* Bracketed multi-molecule ion pair (``[t-Bu+  Cl-]``).
* Lone pairs, circled formal charges, collision-free intermolecular curved arrows.
* Semantic color-coding (magenta electrophile, blue nucleophile, green product).
"""

from __future__ import annotations

from pathlib import Path

from nvkchem import (
    AnchorRef,
    Bracket,
    CurvedArrow,
    GridLayout,
    Molecule,
    ReactionArrow,
    SpeciesGroup,
    StyleTheme,
    export_svg,
)

MAGENTA = "#AD1457"
BLUE = "#1565C0"
RED = "#C62828"
GREEN = "#2E7D32"
TEAL = "#00695C"


def _cell_0_0_tbucl() -> SpeciesGroup:
    """tert-Butyl chloride undergoing rate-determining C-Cl heterolysis."""
    mol = Molecule("tbucl", mode="condensed", annotation="electrophile (substrate)", annotation_color=MAGENTA)
    c0 = mol.add_atom("C", 0.0, 0.0, color=MAGENTA)
    me1 = mol.add_atom("H3C", -44.0, 0.0)
    me2 = mol.add_atom("CH3", 0.0, -38.0)
    me3 = mol.add_atom("CH3", 0.0, 38.0)
    cl = mol.add_atom("Cl", 42.0, 0.0, color=TEAL, lone_pairs=3, lone_pair_color=TEAL)

    mol.add_bond(c0, me1)
    mol.add_bond(c0, me2)
    mol.add_bond(c0, me3)
    b_ccl = mol.add_bond(c0, cl, color=TEAL)

    arrows = [
        CurvedArrow(AnchorRef.bond("tbucl", b_ccl), AnchorRef.atom("tbucl", cl), color=RED, side="left")
    ]
    return SpeciesGroup(id="tbucl_cell", molecules=[mol], curved_arrows=arrows)


def _cell_0_1_ion_pair() -> SpeciesGroup:
    """Bracketed intimate ion pair [t-Bu+  Cl-] + nucleophilic H2O attack."""
    cat = Molecule("tbu_cat", mode="condensed")
    c0 = cat.add_atom("C", 0.0, 0.0, color=MAGENTA, charge=+1, charge_color=MAGENTA, charge_angle_deg=-35.0)
    me1 = cat.add_atom("H3C", -42.0, 0.0)
    me2 = cat.add_atom("CH3", 22.0, -34.0)
    me3 = cat.add_atom("CH3", 22.0, 34.0)
    cat.add_bond(c0, me1)
    cat.add_bond(c0, me2)
    cat.add_bond(c0, me3)

    cl_ion = Molecule("cl_anion", mode="lewis")
    cl_ion.add_atom(
        "Cl",
        0.0,
        0.0,
        color=TEAL,
        charge=-1,
        charge_color=TEAL,
        lone_pairs=4,
        lone_pair_color=TEAL,
    )

    water = Molecule("water", mode="lewis", annotation="nucleophile", annotation_color=BLUE)
    o = water.add_atom("O", 0.0, 0.0, color=BLUE, lone_pairs=2, lone_pair_color=BLUE)
    h1 = water.add_atom("H", 26.0, -18.0, color=BLUE)
    h2 = water.add_atom("H", 26.0, 18.0, color=BLUE)
    water.add_bond(o, h1, color=BLUE)
    water.add_bond(o, h2, color=BLUE)

    arrows = [
        CurvedArrow(
            AnchorRef.lone_pair("water", o, 0),
            AnchorRef.atom("tbu_cat", c0),
            color=RED,
            side="left",
            curvature=0.52,
        )
    ]
    return SpeciesGroup(
        id="ion_pair_cell",
        molecules=[cat, cl_ion, water],
        show_plus=False,
        molecule_gap=26.0,
        bracket=Bracket(
            molecule_names=["tbu_cat", "cl_anion"],
            color="#333333",
            annotation="carbocation ion pair",
            annotation_color=MAGENTA,
        ),
        curved_arrows=arrows,
    )


def _cell_1_1_oxonium() -> SpeciesGroup:
    """Protonated tert-butanol (oxonium ion) deprotonated by water."""
    ox = Molecule("oxonium", mode="condensed", annotation="conjugate acid", annotation_color=RED)
    c0 = ox.add_atom("C", 0.0, 0.0)
    me1 = ox.add_atom("H3C", -42.0, 0.0)
    me2 = ox.add_atom("CH3", 0.0, -36.0)
    me3 = ox.add_atom("CH3", 0.0, 36.0)
    o = ox.add_atom("O", 42.0, 0.0, color=BLUE, charge=+1, charge_color=RED, charge_angle_deg=135.0, lone_pairs=1, lone_pair_color=BLUE)
    h1 = ox.add_atom("H", 68.0, -22.0, color=BLUE)
    h2 = ox.add_atom("H", 68.0, 22.0, color=BLUE)

    ox.add_bond(c0, me1)
    ox.add_bond(c0, me2)
    ox.add_bond(c0, me3)
    ox.add_bond(c0, o)
    b_oh = ox.add_bond(o, h1, color=BLUE)
    ox.add_bond(o, h2, color=BLUE)

    arrows = [
        CurvedArrow(AnchorRef.bond("oxonium", b_oh), AnchorRef.atom("oxonium", o), color=RED, side="right")
    ]
    return SpeciesGroup(id="oxonium_cell", molecules=[ox], curved_arrows=arrows)


def _cell_1_0_product() -> SpeciesGroup:
    """Final tert-butanol product + H3O+ byproduct."""
    prod = Molecule("tbuoh", mode="condensed", annotation="solvolysis product", annotation_color=GREEN)
    c0 = prod.add_atom("C", 0.0, 0.0, color=GREEN)
    me1 = prod.add_atom("H3C", -42.0, 0.0)
    me2 = prod.add_atom("CH3", 0.0, -36.0)
    me3 = prod.add_atom("CH3", 0.0, 36.0)
    oh = prod.add_atom("OH", 42.0, 0.0, color=BLUE, lone_pairs=2, lone_pair_color=BLUE)

    prod.add_bond(c0, me1)
    prod.add_bond(c0, me2)
    prod.add_bond(c0, me3)
    prod.add_bond(c0, oh, color=GREEN)

    h3o = Molecule("h3o", mode="condensed")
    h3o.add_atom("H3O", 0.0, 0.0, color=RED, charge=+1, charge_color=RED)

    return SpeciesGroup(id="prod_cell", molecules=[prod, h3o], show_plus=True, molecule_gap=28.0)


def build_scene():
    """Construct and compile the 2D SN1 mechanistic box scene."""
    grid = GridLayout(
        theme=StyleTheme(curved_arrow_color=RED),
        col_gap=104.0,
        row_gap=86.0,
        title="SN1 Solvolysis of tert-Butyl Chloride (2D Mechanistic Box)",
    )
    grid.add_species(0, 0, _cell_0_0_tbucl())
    grid.add_species(0, 1, _cell_0_1_ion_pair())
    grid.add_species(1, 1, _cell_1_1_oxonium())
    grid.add_species(1, 0, _cell_1_0_product())

    grid.add_arrow(
        (0, 0),
        (0, 1),
        ReactionArrow("equilibrium", above="slow (RDS)", below="−Cl-"),
    )
    grid.add_arrow(
        (0, 1),
        (1, 1),
        ReactionArrow("equilibrium", above="+ H2O (fast)"),
    )
    grid.add_arrow(
        (1, 1),
        (1, 0),
        ReactionArrow("equilibrium", above="+ H2O", below="deprotonation"),
    )
    grid.add_arrow(
        (0, 0),
        (1, 0),
        ReactionArrow("forward", above="H2O, 25 °C", below="overall SN1"),
    )
    return grid.build()


if __name__ == "__main__":
    out_path = Path(__file__).parent / "out" / "03_sn1_mechanistic_box.svg"
    saved = export_svg(build_scene(), out_path)
    print(f"Rendered: {saved}")
