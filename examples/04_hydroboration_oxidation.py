"""Hydroboration–Oxidation of 1-Methylcyclohexene (Pure-White ACS / JACS Style).

Clean, box-free publication mechanism rendered on a pure white canvas using
nvkchem's zero-coordinate Mol + Scheme API (PhaseScheme remains available as
an optional boxed/editorial mode).
"""

from pathlib import Path
from nvkchem import Mol, Scheme, StyleTheme

RED, BLUE, PURPLE, GREEN = "#C41E3A", "#1D4ED8", "#6D28D9", "#047857"

alkene = (
    Mol.ring(6, name="s1", double=[(2, 3)])
    .attach("c2", "CH3", angle_deg=-55)
    .dock_parallel("c2", "c3", "H", "BH2", distance=46, tags=("H", "B"), bond_tag="bh", colors=(BLUE, PURPLE))
)

ts = (
    alkene.clone("s2")
    .connect("c2", "c3", "dashed", color="#475569")
    .connect("H", "B", "dashed", color=BLUE)
    .connect("c2", "H", "dotted", color=RED)
    .connect("c3", "B", "dotted", color=RED)
    .set_atom("c2", partial_charge="δ+", partial_charge_angle_deg=180)
    .set_atom("B", partial_charge="δ-", partial_charge_angle_deg=65)
)

borane = (
    Mol.ring(6, name="s3")
    .attach("c2", "CH3", bond="hash", angle_deg=-55)
    .attach("c2", "H", bond="wedge", angle_deg=5, color=BLUE)
    .attach("c3", "BR2", bond="wedge", angle_deg=30, tag="B", bond_tag="cb", color=PURPLE)
)
hoo = Mol.single("HOO", name="hoo", tag="O", charge=-1, lone_pairs=2, color=RED)

borate = (
    Mol.ring(6, name="s4")
    .attach("c2", "CH3", bond="hash", angle_deg=-55)
    .attach("c2", "H", bond="wedge", angle_deg=5, color=BLUE)
    .attach("c3", "BR2", bond="wedge", angle_deg=30, tag="B", bond_tag="cb", charge=-1, color=PURPLE)
    .attach("B", "O", angle_deg=-25, tag="O1", color=RED, lone_pairs=1)
    .attach("O1", "OH", angle_deg=35, tag="O2", bond_tag="oo", color=RED)
)

product = (
    Mol.ring(6, name="s5")
    .attach("c2", "CH3", bond="hash", angle_deg=-55)
    .attach("c2", "H", bond="wedge", angle_deg=5, color=BLUE)
    .attach("c3", "OH", bond="wedge", angle_deg=30, color=RED, bond_color=GREEN, lone_pairs=2)
)

scheme = (
    Scheme(
        "Hydroboration–Oxidation of 1-Methylcyclohexene",
        theme=StyleTheme(bond_length=38.0, bond_width=1.75, double_bond_gap=6.5, curved_arrow_color=RED),
        max_width=920,
        row_gap=58,
    )
    .step(alkene, arrows=[("pi -> B", "left", 0.42), ("bh -> c2", "right", 0.42)], note="1-methylcyclohexene + BH3")
    .to(ts, above="THF", below="concerted", bracket="‡", note="4-center cyclic TS")
    .to([borane, hoo], above="syn-addition", arrows=[("hoo:O.lp0 -> s3:B", "left", 0.45)], note="syn-alkylborane + HOO-")
    .to(borate, above="H2O2, NaOH", arrows=[("cb -> O1", "right", 0.48), ("oo -> O2", "right", 0.48)], note="1,2-alkyl shift (retention)")
    .to(product, above="H2O, OH-", below="−B(OH)3", note="trans-2-methylcyclohexanol (±)", note_color=GREEN)
)

if __name__ == "__main__":
    out = Path(__file__).parent / "out" / "04_hydroboration_oxidation.svg"
    saved = scheme.save(str(out))
    print(f"Rendered: {saved}")
