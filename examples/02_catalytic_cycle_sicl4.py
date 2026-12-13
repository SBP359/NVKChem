"""Example 02: Lewis-Base-Catalyzed SiCl4 Aldol Catalytic Cycle.

Demonstrates:
* Circular/elliptical :class:`CycleLayout` with automatic anti-collision radius.
* Superatom/R-group typography (``(R2N)3P=O``, ``Cl3SiO``, ``R1``).
* 3D stereochemical solid wedges and hashed wedges around hypervalent silicon.
* Mechanistic dative/coordinate ``O---Si`` bonds.
* Square brackets with external ``+`` and ``‡`` superscripts.
* Tangential entry and exit branch arrows for substrates entering and product leaving.
"""

from __future__ import annotations

from pathlib import Path

from nvkchem import (
    Bracket,
    CycleBranch,
    CycleLayout,
    Molecule,
    ReactionArrow,
    SpeciesGroup,
    StyleTheme,
    export_svg,
)

RED = "#C62828"
BLUE = "#1565C0"
TEAL = "#00695C"
PURPLE = "#6A1B9A"


def _node_catalyst() -> SpeciesGroup:
    """Phosphoramide Lewis base catalyst (R2N)3P=O."""
    mol = Molecule("catalyst", annotation="Lewis base catalyst", annotation_color=PURPLE)
    p0 = mol.add_atom("(R2N)3P", -22.0, 0.0, color=PURPLE)
    o1 = mol.add_atom("O", 34.0, 0.0, color=RED, lone_pairs=2, lone_pair_color=RED)
    mol.add_bond(p0, o1, "double")
    return SpeciesGroup(id="cat", molecules=[mol])


def _node_sicl4_adduct() -> SpeciesGroup:
    """Pentacoordinate silicon adduct [(R2N)3P=O---SiCl3]+ Cl-."""
    mol = Molecule("si_adduct")
    lb = mol.add_atom("(R2N)3P", -68.0, 0.0, color=PURPLE)
    o1 = mol.add_atom("O", -18.0, 0.0, color=RED)
    si = mol.add_atom("Si", 22.0, 0.0, color=BLUE)
    cl1 = mol.add_atom("Cl", 22.0, -34.0, color=TEAL)
    cl2 = mol.add_atom("Cl", 52.0, 16.0, color=TEAL)
    cl3 = mol.add_atom("Cl", 22.0, 34.0, color=TEAL)

    mol.add_bond(lb, o1, "double")
    mol.add_bond(o1, si, "dative", color=RED)
    mol.add_bond(si, cl1, "single")
    mol.add_bond(si, cl2, "wedge")
    mol.add_bond(si, cl3, "hash")

    return SpeciesGroup(
        id="adduct",
        molecules=[mol],
        bracket=Bracket(
            molecule_names=["si_adduct"],
            charge="+",
            charge_circled=True,
            color="#222222",
            annotation="activated Si(V) complex",
            annotation_color=BLUE,
        ),
    )


def _node_chair_ts() -> SpeciesGroup:
    """Closed chair-like hexacoordinate silicon aldol transition state."""
    mol = Molecule("chair_ts")
    si = mol.add_atom("Si", -24.0, 0.0, color=BLUE)
    o_ald = mol.add_atom("O", 10.0, -24.0, color=RED)
    c_ald = mol.add_atom("C", 46.0, -14.0)
    r1 = mol.add_atom("R1", 74.0, -32.0)
    c_nu = mol.add_atom("C", 40.0, 26.0)
    c_en = mol.add_atom("C", 4.0, 32.0)
    o_en = mol.add_atom("O", -26.0, 30.0, color=RED)
    cl_ax = mol.add_atom("Cl", -56.0, -18.0, color=TEAL)

    mol.add_bond(si, o_ald, "dative", color=RED)
    mol.add_bond(o_ald, c_ald, "double")
    mol.add_bond(c_ald, r1, "wedge")
    mol.add_bond(c_ald, c_nu, "dotted", color=RED)
    mol.add_bond(c_nu, c_en, "dashed", color=BLUE)
    mol.add_bond(c_en, o_en, "single")
    mol.add_bond(o_en, si, "single")
    mol.add_bond(si, cl_ax, "hash")

    return SpeciesGroup(
        id="ts",
        molecules=[mol],
        bracket=Bracket(
            molecule_names=["chair_ts"],
            charge="‡",
            color="#222222",
            annotation="chair-like TS",
            annotation_color="#444444",
        ),
    )


def _node_trichlorosilyl_aldol() -> SpeciesGroup:
    """Bound trichlorosilyl aldolate before catalyst turnover."""
    mol = Molecule("aldolate", annotation="silyl aldolate intermediate", annotation_color=TEAL)
    si_grp = mol.add_atom("Cl3SiO", -44.0, 0.0, color=TEAL)
    c1 = mol.add_atom("C", 8.0, 0.0)
    r1 = mol.add_atom("R1", 26.0, -30.0)
    c2 = mol.add_atom("C", 40.0, 18.0)
    c3 = mol.add_atom("C", 72.0, 0.0)
    o_ket = mol.add_atom("O", 72.0, -34.0, color=RED)
    r2 = mol.add_atom("R2", 104.0, 18.0)

    mol.add_bond(si_grp, c1, "single")
    mol.add_bond(c1, r1, "wedge")
    mol.add_bond(c1, c2, "single")
    mol.add_bond(c2, c3, "single")
    mol.add_bond(c3, o_ket, "double")
    mol.add_bond(c3, r2, "single")
    return SpeciesGroup(id="aldolate", molecules=[mol])


def _aldehyde_substrate() -> Molecule:
    """Entering aldehyde R1-CHO."""
    mol = Molecule("aldehyde")
    r1 = mol.add_atom("R1", -28.0, 12.0)
    c = mol.add_atom("C", 0.0, 0.0)
    o = mol.add_atom("O", 28.0, -16.0, color=RED)
    h = mol.add_atom("H", 26.0, 20.0)
    mol.add_bond(r1, c)
    mol.add_bond(c, o, "double")
    mol.add_bond(c, h)
    return mol


def _aldol_product() -> Molecule:
    """Exiting beta-hydroxy ketone product."""
    mol = Molecule("aldol_prod", annotation="aldol product", annotation_color=TEAL)
    oh = mol.add_atom("HO", -38.0, 0.0, color=RED)
    c1 = mol.add_atom("C", -2.0, 0.0)
    r1 = mol.add_atom("R1", 12.0, -30.0)
    c2 = mol.add_atom("C", 28.0, 18.0)
    c3 = mol.add_atom("C", 58.0, 0.0)
    o = mol.add_atom("O", 58.0, -32.0, color=RED)
    mol.add_bond(oh, c1)
    mol.add_bond(c1, r1, "wedge")
    mol.add_bond(c1, c2)
    mol.add_bond(c2, c3)
    mol.add_bond(c3, o, "double")
    return mol


def build_scene():
    """Construct and compile the Lewis-base / SiCl4 catalytic cycle."""
    cycle = CycleLayout(
        theme=StyleTheme(),
        radius_x=235.0,
        radius_y=185.0,
        clockwise=True,
        start_angle_deg=-90.0,
        center_label="Lewis Base\nCatalytic Cycle",
        title="Lewis-Base-Catalyzed Mukaiyama Aldol Reaction (SiCl4 / Phosphoramide)",
    )
    n0 = cycle.add_node(_node_catalyst())
    n1 = cycle.add_node(_node_sicl4_adduct())
    n2 = cycle.add_node(_node_chair_ts())
    n3 = cycle.add_node(_node_trichlorosilyl_aldol())

    cycle.add_step(
        n0,
        n1,
        branches=[CycleBranch("entry", label="SiCl4", color=BLUE, t_pos=0.45)],
    )
    cycle.add_step(
        n1,
        n2,
        branches=[
            CycleBranch("entry", species=_aldehyde_substrate(), color=RED, t_pos=0.52, branch_length=48.0)
        ],
    )
    cycle.add_step(
        n2,
        n3,
        arrow=ReactionArrow("curved", above="C–C bond formation"),
    )
    cycle.add_step(
        n3,
        n0,
        branches=[
            CycleBranch("exit", species=_aldol_product(), color=TEAL, t_pos=0.48, branch_length=52.0)
        ],
    )
    return cycle.build()


if __name__ == "__main__":
    out_path = Path(__file__).parent / "out" / "02_catalytic_cycle_sicl4.svg"
    saved = export_svg(build_scene(), out_path)
    print(f"Rendered: {saved}")
