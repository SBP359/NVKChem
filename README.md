<div align="center">

<img src="https://raw.githubusercontent.com/SBP359/NVKChem/main/assets/nvkchem-logo.png" alt="NVKChem — Notation &amp; Visualization Kit for Chemistry" width="460" />

<h3>Notation &amp; Visualization Kit for Chemistry — ACS 1996-Styled Vector Mechanisms in Code</h3>

<p>
  <strong><em>Deterministic, zero-coordinate vector chemistry for research figures, lecture material, and AI-powered PDF pipelines.</em></strong>
</p>

<p>
  <a href="https://pypi.org/project/nvkchem/">PyPi</a> •
  <a href="#-why-nvkchem">Why NVKChem?</a> •
  <a href="#-rendered-showcase">Showcase</a> •
  <a href="#-quickstart-zero-coordinate-api">Quickstart</a> •
  <a href="#-built-for-ai-pdf-generation">AI-PDF Pipelines</a> •
  <a href="#-yaml--one-line-dsl">YAML DSL</a> •
  <a href="#-structural-validation--scientific-scope">Validation &amp; Scope</a> •
  <a href="https://github.com/SBP359/NVKChem/blob/main/docs/nvkchem_documentation.pdf">Full PDF Docs</a> •
  <a href="#-support-the-project">Support</a>
</p>

<p>
  <img src="https://img.shields.io/badge/Version-1.0.7-0A2240?style=flat-square" alt="Version 1.0.7" />
  <img src="https://img.shields.io/badge/Python-3.10%2B-0A2240?style=flat-square&logo=python&logoColor=white" alt="Python 3.10+" />
  <img src="https://img.shields.io/badge/Standard-ACS%201996-EA580C?style=flat-square" alt="ACS 1996 Standard" />
  <img src="https://img.shields.io/badge/Output-SVG%20%7C%20PDF%20%7C%20PNG-0F172A?style=flat-square" alt="SVG PDF PNG" />
  <img src="https://img.shields.io/badge/Tests-43%20Unit%20Tests-16A34A?style=flat-square" alt="43 Unit Tests" />
  <img src="https://img.shields.io/badge/License-MIT-2563EB?style=flat-square" alt="MIT License" />
  <a href="https://pypi.org/project/nvkchem/">
  <img src="https://img.shields.io/pypi/v/nvkchem?style=flat-square&color=0A2240&logo=pypi&logoColor=white" alt="PyPI Version" />
  </a>
</p>

</div>

---

## 🎯 Why NVKChem?

*Picture this:* you are building an **AI-powered study guide generator**, a supplementary reaction scheme pipeline, or a LaTeX/HTML-to-PDF research notebook covering *Hydroboration–Oxidation*, *Aza-Michael Cyclizations*, *Electrophilic Aromatic Substitution*, and *Transition-Metal Catalytic Cycles*—complete with curved electron-pushing arrows.

**Every existing tool hits a brick wall:**

| Approach | What Actually Happens | Verdict |
| :--- | :--- | :--- |
| **AI Image Generators** *(DALL·E, Imagen, Midjourney)* | *Hallucinated pentavalent carbons*, mangled arrows pointing into thin air, gibberish subscripts, and blurry raster pixels that fail at 300 DPI print. | ❌ Chemically broken |
| **RDKit / SMILES Renderers** | Great for static single molecules, but *cannot draw curved electron-pushing arrows, forming dashed bonds, transition-state brackets, or catalytic cycles*. | ⚠️ Static only |
| **ChemDraw / MarvinSketch** | Industry-standard GUI output, but manual point-and-click workflows—*difficult for an AI agent, Python script, or CI pipeline to generate programmatically*. | ⚠️ Not programmable |
| **NVKChem (`nvkchem`)** | **Declarative Python + YAML → Structurally validated, infinitely scalable ACS 1996-styled SVG / PDF / PNG.** Deterministic geometry, zero manual `(x, y)` math, and reproducible code. | ✅ **Programmatic vector workflow** |

> *Note on Scientific Publication:* NVKChem's SVG-first architecture (with optional vector PDF and high-DPI PNG export) is designed for research figures, supplementary schemes, lecture material, and scientific documentation. **Vector output alone does not replace peer review:** bond geometry, stereochemical conventions, typography, arrow placement, and chemical accuracy should always be independently reviewed by a chemist before journal submission.

---

## ✨ Rendered Showcase

*Every diagram below was generated directly by **NVKChem** from pure Python scripts in [examples/](https://github.com/SBP359/NVKChem/tree/main/examples)—checked by `validate_scene()` with zero manual post-editing.*

### 1. Hydroboration–Oxidation of 1-Methylcyclohexene *(Default Pure-White ACS Mode)*
*Clean, box-free journal canvas featuring ACS 1996 bond proportions, sculpted concave crimson electron-pushing arrows with white knockout halos, progressive 7-bar hashed wedges, floating `δ+`/`δ−` dipoles, and auto-italicized stereochemical descriptors (`syn`-addition, `trans`-2-methylcyclohexanol).*

<p align="center">
  <img src="https://raw.githubusercontent.com/SBP359/NVKChem/main/assets/04_hydroboration_oxidation.svg" alt="Hydroboration-Oxidation pure white ACS mechanism" width="100%" />
</p>

### 2. Optional Editorial Artboard Mode (`PhaseScheme`)
*Need textbook or presentation flair? Flip a single class from `Scheme` to `PhaseScheme` to unlock soft phase bands, numbered step badges, translucent transition-state halos, and editorial typography—while keeping pure-white journal output as the untouched default.*

<p align="center">
  <img src="https://raw.githubusercontent.com/SBP359/NVKChem/main/assets/05_hydroboration_editorial.svg" alt="Hydroboration-Oxidation optional editorial artboard" width="100%" />
</p>

### 3. Aza-Michael Cyclization *(Multi-Row Linear Flow)*
*Automatic multi-row wrapping with centered row alignment, widest-gap lone-pair placement, circled formal charges (`⊕`, `⊖`), forming dashed bonds, and equilibrium harpoons.*

<p align="center">
  <img src="https://raw.githubusercontent.com/SBP359/NVKChem/main/assets/01_aza_michael_cyclization.svg" alt="Aza-Michael cyclization multi-row mechanism" width="100%" />
</p>

### 4. SiCl₄ Catalytic Cycle *(Circular Layout + Tangential Branches)*
*Circular intermediate placement with curved arc reaction arrows, non-inflecting tangential substrate-entry and product-exit branches, square brackets, and 3D wedges.*

<p align="center">
  <img src="https://raw.githubusercontent.com/SBP359/NVKChem/main/assets/02_catalytic_cycle_sicl4.svg" alt="SiCl4 catalytic cycle with tangential arrows" width="92%" />
</p>

### 5. Sₙ1 Mechanistic Box *(2D Thermodynamic Grid)*
*Matrix `(row, col)` placement with synchronized horizontal and vertical equilibrium arrows, Lewis lone pairs, and semantic color coding.*

<p align="center">
  <img src="https://raw.githubusercontent.com/SBP359/NVKChem/main/assets/03_sn1_mechanistic_box.svg" alt="SN1 mechanistic box 2D grid" width="92%" />
</p>

---

## 🚀 Quickstart: Zero-Coordinate Fluent API

*Forget calculating trigonometric coordinates by hand.* Build 1-indexed rings (`c1`–`c6`), attach substituents at natural bond angles, dock reagents parallel to π-bonds, and push electrons between named atom handles (`"c1"`, `"B"`, `"pi"`)—**NVKChem** solves all geometry, lone-pair gaps, and collision-free Bézier curves automatically.

```python
from nvkchem import Mol, Scheme, export_svg, validate_scene

# 1. Build 1-methylcyclohexene without writing a single (x, y) coordinate
alkene = (
    Mol.ring(6, name="alkene", double=[(1, 2)], tag_prefix="c")
    .attach("c1", "CH3", angle_deg=-30, tag="Me")
)

# 2. Dock BH3 parallel to the c1=c2 double bond for concerted syn-addition
ts = (
    Mol.ring(6, name="ts", tag_prefix="c")
    .attach("c1", "CH3", angle_deg=-30, tag="Me")
    .dock_parallel("c1", "c2", "H", "BH2", distance=42.0, tags=("H", "B"))
    .bond("c1", "c2", bond="dotted")
    .bond("c1", "H", bond="dotted")
    .bond("c2", "B", bond="dotted")
    .bond("H", "B", bond="dotted")
    .partial_charge("c1", "δ+")
    .partial_charge("B", "δ-")
)

# 3. Compose, run structural/valence validation, and export a pure-white ACS SVG
scheme = (
    Scheme("Hydroboration Transition State")
    .step(alkene, note="1-methylcyclohexene")
    .to(ts, above="BH3 · THF", below="concerted syn-addition", bracket="‡", note="4-center TS")
)

scene = scheme.build()
assert validate_scene(scene).valid
export_svg(scene, "hydroboration_ts.svg")
```

### Pure-White Default vs. Optional Editorial Mode

| Feature | `Scheme` *(Default)* | `PhaseScheme` *(Optional)* |
| :--- | :--- | :--- |
| **Canvas & Background** | Pure `#FFFFFF` canvas, zero boxes or frames | Soft artboard card with subtle drop shadow & header bar |
| **Best Used For** | *Research figures, supplementary schemes, exams, black-and-white print PDFs, LaTeX* | *Textbooks, lecture slides, visual study guides, posters* |
| **Partial Charges (`δ+`/`δ−`)** | Crisp unboxed floating labels | Optional high-contrast tinted pills |
| **Step Grouping** | Clean centered multi-row wrapping | Color-coded Phase I / Phase II bands & numbered badges |

---

## 🤖 Built for AI PDF Generation

*Why is **NVKChem** useful for automated PDF workflows?*

When an LLM generates a chemistry revision PDF (via **WeasyPrint**, **Chromium HTML-to-PDF**, **ReportLab**, or **Typst/LaTeX**), it cannot safely invoke an image diffusion model for every reaction step—the chemistry will be wrong. With `nvkchem`, your pipeline generates **pure inline `<svg>` strings** directly in Python with zero external binaries required:

```python
from nvkchem import parse_reaction_line, render_svg, validate_scene

# 1. Generate and check a balanced one-line SMILES equation (including aromatic rings & ions)
scene = parse_reaction_line("c1ccccc1 + [N+](=O)=O -> c1ccccc1[N+](=O)[O-] + [H+] [HNO3 / H2SO4 | 50 °C]")
assert validate_scene(scene, check_balance=True).valid
svg_markup = render_svg(scene)

# 2. Drop directly into an HTML-to-PDF / WeasyPrint / Markdown report
html_section = f"""
<figure class="mechanism-card">
  {svg_markup}
  <figcaption>Figure 1. Electrophilic nitration of benzene.</figcaption>
</figure>
"""
```

---

## 📝 YAML & One-Line DSL

Prefer configuration files or ultra-compact notation? **NVKChem** includes a built-in declarative YAML parser (`parse_dsl`, `load_dsl_file`) and a bracket-aware one-line reaction shorthand (`parse_reaction_line`):

```yaml
layout: linear
theme: acs
title: Acyl Chloride Hydrolysis
molecules:
  acyl:
    smiles: "CC(=O)Cl"
    annotation: "acyl chloride"
    lone_pairs:
      - { atom: 2, count: 2 }
  acid:
    smiles: "CC(=O)O"
    annotation: "carboxylic acid"
steps:
  - id: s1
    molecules: [acyl]
  - id: s2
    arrow: { type: forward, above: "H2O, pyridine", below: "0 °C, 30 min" }
    molecules: [acid]
```

```python
from nvkchem import load_dsl_file, export_svg

scene = load_dsl_file("mechanism.yaml")
export_svg(scene, "acyl_hydrolysis.svg")
```

---

## 🧪 Structural Validation & Scientific Scope

Every molecule and compiled reaction `Scene` can be checked programmatically before export using `validate_molecule()`, `validate_scene()`, and `check_reaction_balance()`:

- **Charge-Aware Valence & Octet Checks:** Flags impossible neutral hypervalent atoms (e.g., pentavalent neutral carbon, **neutral trivalent oxygen even without lone pairs**, neutral tetravalent nitrogen/boron, divalent hydrogen) and first-row octet violations, while supporting valid charged species (`H3O+`, `NH4+`, `BH4-`, `R-NO2`), IUPAC neutral dative coordination bonds, hypercoordinate `Si(V/VI)` intermediates, aromatic bonds (`bond_order = 1.5`), and fractional `‡` transition-state bonds.
- **Aromatic Bond Handling:** RDKit SMILES parsing cleanly Kekulizes standard aromatic rings (benzene, nitrobenzene, phenol, pyridine) and maps any remaining non-kekulizable aromatic edge to the dedicated `"aromatic"` bond type (solid outer + ring-inward dashed inner bond) rather than `"double"`.
- **Electron-Flow Anchor & Geometry Integrity:** Verifies every `CurvedArrow` references valid molecules, atoms, bonds, and existing lone-pair slots with non-degenerate endpoints, and detects duplicate bonds, zero-length bonds, and colliding atom coordinates.
- **Optional Atom & Charge Conservation (`check_balance=True`):** Compares element counts (explicit + inferred implicit H) and net formal charge across reactants and products via `check_reaction_balance()` or `validate_scene(scene, check_balance=True)`.

> **What NVKChem Does *Not* Guarantee:** `validate_scene()` checks structural, valence, octet, anchor, and optional stoichiometric consistency on the graph it receives. It does **not** independently establish that a proposed reaction is chemically feasible, that the selected mechanism is scientifically correct, that proposed intermediates are appropriate, or that stereochemical outcomes are valid.

---

## 📦 Installation & Testing

```bash
# Install from PyPI
pip install nvkchem

# Or clone and install editable with optional RDKit + CairoSVG/Pillow extras
git clone https://github.com/SBP359/NVKChem.git
cd NVKChem
pip install -e ".[all]"

# Run the full automated test suite (43 unit tests, including aromatic & fallback coverage)
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

---

## 🗂️ Package Architecture

```text
nvkchem/
├── pyproject.toml                   # PEP 621 package metadata (v1.0.7) & optional extras
├── README.md                        # Project guide & visual showcase
├── docs/
│   └── nvkchem_documentation.pdf    # Documentary Technical Reference Manual (v1.0.7)
├── assets/                          # NVKChem logo & rendered showcase SVGs
├── .github/workflows/               # CI test matrix, version-sync guard & PyPI OIDC workflow
├── src/nvkchem/
│   ├── __init__.py                  # Synchronized public API exports (43 symbols)
│   ├── _version.py                  # Single-source runtime version resolution
│   ├── fluent.py                    # Zero-coordinate Mol, Scheme & PhaseScheme builders
│   ├── core/
│   │   ├── geometry.py              # Vec2, BBox, widest-slot finder & Bézier collision router
│   │   ├── molecule.py              # Atom, Bond, LonePair, Kekulized RDKit + aromatic fallback
│   │   ├── primitives.py            # CurvedArrow, ReactionArrow, Bracket, StyleTheme, Scene
│   │   └── validation.py            # Charge-aware valence, octet, anchor & balance checks
│   ├── layout/
│   │   ├── linear.py                # Centered multi-row wrapping reaction flow
│   │   ├── grid.py                  # 2D mechanistic box with horizontal & vertical arrows
│   │   └── cycle.py                 # Circular catalytic cycle + tangential branch arrows
│   ├── dsl/
│   │   └── parser.py                # YAML DSL (parse_dsl, load_dsl_file) & parse_reaction_line
│   └── render/
│       ├── svg_backend.py           # Pure-Python ACS 1996 SVG renderer (incl. aromatic bonds)
│       └── exporters.py             # SVG, high-DPI PNG & PDF export utilities
├── examples/                        # 5 runnable mechanism scripts
└── tests/                           # 43 unit tests (geometry, layouts, fluent, API, validation, fallback)
```

---

## 💖 Support the Project

*If **NVKChem** saved you hours of dragging arrows in ChemDraw or powered your chemistry PDFs, consider supporting its development!*

<div align="center">

<a href="https://ko-fi.com/sbp359" target="_blank">
  <img src="https://ko-fi.com/img/githubbutton_sm.svg" alt="Support me on Ko-fi" />
</a>

<br /><br />

<details>
  <summary><strong>🇮🇳 Support via UPI (India)</strong></summary>
  <br />
  <p>You can support directly via any UPI app (GPay, PhonePe, Paytm, BHIM):</p>
  <p><strong>UPI ID:</strong> <code>sivasachin022@oksbi</code></p>
</details>

</div>

---

<div align="center">
  <p>Made with ❤️ by <a href="https://github.com/SBP359"><strong>SBP359</strong></a></p>
  <p><em>Released under the <a href="https://github.com/SBP359/NVKChem/blob/main/LICENSE">MIT License</a>.</em></p>
</div>
