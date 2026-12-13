"""Example 05: Optional Editorial Publication Mode (PhaseScheme).

Demonstrates the optional multi-phase artboard layout (PhaseScheme +
StyleTheme.publication()) alongside the default pure-white Scheme mode.
"""

from pathlib import Path
from nvkchem import Mol, PhaseScheme

RED, BLUE, PURPLE, GREEN = "#DC2626", "#2563EB", "#7C3AED", "#059669"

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
borane_ox = borane.clone("s4")
hoo = Mol.single("HOO", name="hoo", tag="O", charge=-1, lone_pairs=2, color=RED)
borate = (
    Mol.ring(6, name="s5")
    .attach("c2", "CH3", bond="hash", angle_deg=-55)
    .attach("c2", "H", bond="wedge", angle_deg=5, color=BLUE)
    .attach("c3", "BR2", bond="wedge", angle_deg=30, tag="B", bond_tag="cb", charge=-1, color=PURPLE)
    .attach("B", "O", angle_deg=-25, tag="O1", color=RED, lone_pairs=1)
    .attach("O1", "OH", angle_deg=35, tag="O2", bond_tag="oo", color=RED)
)
product = (
    Mol.ring(6, name="s6")
    .attach("c2", "CH3", bond="hash", angle_deg=-55)
    .attach("c2", "H", bond="wedge", angle_deg=5, color=BLUE)
    .attach("c3", "OH", bond="wedge", angle_deg=30, color=RED, bond_color=GREEN, lone_pairs=2)
)

scheme = (
    PhaseScheme(
        "Hydroboration–Oxidation of 1-Methylcyclohexene",
        subtitle="Concerted four-center syn-hydroboration followed by stereoretentive peroxide oxidation",
        pills=[
            ("Anti-Markovnikov", "#FEF2F2", "#FECACA", "#B91C1C"),
            ("syn-Addition", "#EFF6FF", "#BFDBFE", "#1D4ED8"),
            ("Retention of Config.", "#ECFDF5", "#A7F3D0", "#047857"),
        ],
        footer=[
            ("Regioselectivity", "Boron bonds to less hindered C3; δ+ stabilized at tertiary C2.", RED),
            ("Stereoselectivity", "H and B deliver to the same face (strict syn-addition).", BLUE),
            ("Oxidation Retention", "1,2-Alkyl shift replaces C–B with C–OH with 100% retention.", GREEN),
        ],
    )
    .phase("PHASE I  ·  CONCERTED HYDROBORATION", accent="#2563EB", fill="#F8FAFC", stroke="#E2E8F0")
    .step(alkene, arrows=[("pi -> B", "left", 0.42), ("bh -> c2", "right", 0.42)], note="1-methylcyclohexene + BH3")
    .step(ts, above="THF", below="concerted", bracket="‡", glow_atoms=["c2", "c3", "B", "H"], note="4-center cyclic TS")
    .step(borane, above="syn-addition", below="no carbocation", note="syn-alkylborane (→ R3B)")
    .phase("PHASE II  ·  ALKALINE PEROXIDE OXIDATION", accent="#059669", fill="#F8FAFC", stroke="#E2E8F0")
    .step([borane_ox, hoo], arrows=[("hoo:O.lp0 -> s4:B", "left", 0.45)], note="peroxide attack on boron")
    .step(borate, above="H2O2, NaOH", arrows=[("cb -> O1", "right", 0.48), ("oo -> O2", "right", 0.48)], note="1,2-alkyl shift (retention)")
    .step(
        product,
        above="H2O, OH-",
        below="−B(OH)3",
        note="trans-2-methylcyclohexanol (±)",
        note_color=GREEN,
        card_fill="#ECFDF5",
        card_stroke="#6EE7B7",
    )
)

if __name__ == "__main__":
    out = Path(__file__).parent / "out" / "05_hydroboration_editorial.svg"
    saved = scheme.save(str(out))
    print(f"Rendered: {saved}")
