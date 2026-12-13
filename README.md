<div align="center">

<img src="https://raw.githubusercontent.com/SBP359/NVKChem/main/assets/nvkchem-logo.png" alt="NVKChem — Notation &amp; Visualization Kit for Chemistry" width="460" />

<h3>Notation &amp; Visualization Kit for Chemistry — ACS 1996 / ChemDraw-Grade Mechanisms in Code</h3>

<p>
  <strong><em>Deterministic, zero-coordinate vector chemistry for researchers, educators, and AI-powered PDF pipelines.</em></strong>
</p>

<p>
  <a href="https://pypi.org/project/nvkchem/">PyPi</a> •
  <a href="#-why-nvkchem">Why NVKChem?</a> •
  <a href="#-rendered-showcase">Showcase</a> •
  <a href="#-quickstart-zero-coordinate-api">Quickstart</a> •
  <a href="#-built-for-ai-pdf-generation">AI-PDF Pipelines</a> •
  <a href="#-yaml--one-line-dsl">YAML DSL</a> •
  <a href="#-chemical-fidelity-validation">Validation</a> •
  <a href="https://github.com/SBP359/NVKChem/blob/main/docs/nvkchem_documentation.pdf">Full PDF Docs</a> •
  <a href="#-support-the-project">Support</a>
</p>

<p>
  <img src="https://img.shields.io/badge/Version-1.0.6-0A2240?style=flat-square" alt="Version 1.0.6" />
  <img src="https://img.shields.io/badge/Python-3.10%2B-0A2240?style=flat-square&logo=python&logoColor=white" alt="Python 3.10+" />
  <img src="https://img.shields.io/badge/Standard-ACS%201996-EA580C?style=flat-square" alt="ACS 1996 Standard" />
  <img src="https://img.shields.io/badge/Output-SVG%20%7C%20PDF%20%7C%20PNG-0F172A?style=flat-square" alt="SVG PDF PNG" />
  <img src="https://img.shields.io/badge/Tests-30%2F30%20Passing-16A34A?style=flat-square" alt="30/30 Tests Passing" />
  <img src="https://img.shields.io/badge/License-MIT-2563EB?style=flat-square" alt="MIT License" />
  <a href="https://pypi.org/project/nvkchem/">
  <img src="https://img.shields.io/pypi/v/nvkchem?style=flat-square&color=0A2240&logo=pypi&logoColor=white" alt="PyPI Version" />
  </a>
</p>

</div>

---

## 🎯 Why NVKChem?

*Picture this:* you are building an **AI-powered study guide generator**, an automated chemistry textbook compiler, or a LaTeX/HTML-to-PDF research pipeline. You ask an LLM to generate a crisp 12-page PDF explaining *Hydroboration–Oxidation*, *Aza-Michael Cyclizations*, and *Transition-Metal Catalytic Cycles*—complete with publication-ready electron-pushing arrows.

**Every existing tool hits a brick wall:**

| Approach | What Actually Happens | Verdict |
| :--- | :--- | :--- |
| **AI Image Generators** *(DALL·E, Imagen, Midjourney)* | *Hallucinated pentavalent carbons*, mangled arrows pointing into thin air, gibberish subscripts, and blurry raster pixels that fail at 300 DPI print. | ❌ Chemically broken |
| **RDKit / SMILES Renderers** | Great for static single molecules, but *cannot draw curved electron-pushing arrows, forming dashed bonds, transition-state brackets, or catalytic cycles*. | ⚠️ Static only |
| **ChemDraw / MarvinSketch** | Beautiful output, but trapped behind manual point-and-click GUIs—*impossible for an AI agent, Python script, or CI pipeline to generate dynamically*. | ⚠️ Not programmable |
| **NVKChem (`nvkchem`)** | **Declarative Python + YAML → Validated, infinitely scalable ACS 1996 SVG / PDF / PNG.** Zero hallucination, zero manual `(x, y)` math, and 100% reproducible. | ✅ **Production-ready** |

> *In short:* **NVKChem (*Notation & Visualization Kit for Chemistry*) gives AI agents and chemists a deterministic, chemically validated vector drawing board.** Instead of gambling on generative pixels for every mechanism in a PDF, an AI model simply emits clean `nvkchem` Python or YAML—and gets *ChemDraw-grade vector graphics* every single time.

---

## ✨ Rendered Showcase

*Every diagram below was generated directly by **NVKChem** from pure Python scripts in [examples/](https://www.google.com/search?q=https%3A%2F%2Fgithub.com%2FSBP359%2FNVKChem%2Ftree%2Fmain%2Fexamples)—verified by `validate_scene()` with zero manual post-editing.*

### 1. Hydroboration–Oxidation of 1-Methylcyclohexene *(Default Pure-White ACS Mode)*
*Clean, box-free journal canvas featuring exact ACS 1996 bond ratios, sculpted concave crimson electron-pushing arrows with white knockout halos, progressive 7-bar hashed wedges, floating `δ+`/`δ−` dipoles, and auto-italicized stereochemical descriptors (`syn`-addition, `trans`-2-methylcyclohexanol).*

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

# 3. Compose, validate chemical fidelity, and export a pure-white ACS SVG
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
| **Canvas & Background** | Pure `#FFFFFF` journal canvas, zero boxes or frames | Soft artboard card with subtle drop shadow & header bar |
| **Best Used For** | *JACS / ACS manuscripts, exams, black-and-white print PDFs, LaTeX* | *Textbooks, lecture slides, visual study guides, posters* |
| **Partial Charges (`δ+`/`δ−`)** | Crisp unboxed floating labels | Optional high-contrast tinted pills |
| **Step Grouping** | Clean centered multi-row wrapping | Color-coded Phase I / Phase II bands & numbered badges |

---

## 🤖 Built for AI PDF Generation

*Why is **NVKChem** a game-changer for automated PDF workflows?*

When an LLM generates a chemistry revision PDF (via **WeasyPrint**, **Chromium HTML-to-PDF**, **ReportLab**, or **Typst/LaTeX**), it cannot safely invoke an image diffusion model for every reaction step—the chemistry will be wrong. With `nvkchem`, your pipeline generates **pure inline `<svg>` strings** directly in Python with zero external binaries required:

```python
from nvkchem import parse_reaction_line, render_svg, validate_scene

# 1. Generate and validate a deterministic vector SVG from a one-line SMILES equation
scene = parse_reaction_line("CC(=O)Cl + O -> CC(=O)O + Cl [pyridine | 0 °C]")
assert validate_scene(scene).valid
svg_markup = render_svg(scene)

# 2. Drop directly into an HTML-to-PDF / WeasyPrint / Markdown report
html_section = f"""
<figure class="mechanism-card">
  {svg_markup}
  <figcaption>Figure 1. Acyl chloride hydrolysis in pyridine.</figcaption>
</figure>
"""
```

---

## 📝 YAML & One-Line DSL

Prefer configuration files or ultra-compact notation? **NVKChem** includes a built-in declarative YAML parser (`parse_dsl`, `load_dsl_file`) and a one-line reaction shorthand (`parse_reaction_line`):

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

## 🧪 Chemical Fidelity Validation

Every molecule and compiled reaction `Scene` can be verified programmatically before export using `validate_molecule()` and `validate_scene()`:

- **Valence & Octet Checks:** Flags impossible pentavalent carbons, divalent hydrogens, and first-row octet violations while supporting hypercoordinate main-group intermediates (e.g., `Si(V)` silicates) and fractional forming/cleaving transition-state bonds inside `‡` brackets.
- **Formal Charge & Lone-Pair Sanity:** Validates plausible integer formal charges and lone-pair counts.
- **Electron-Flow Integrity:** Verifies every `CurvedArrow` references valid molecules, atoms, bonds, and existing lone-pair slots with non-degenerate endpoints.
- **Intermediate Geometry:** Detects duplicate bonds, zero-length bonds, and colliding atom coordinates.

---

## 📦 Installation & Testing

```bash
# Install from PyPI
pip install nvkchem

# Or clone and install editable with optional RDKit + CairoSVG/Pillow extras
git clone https://github.com/SBP359/NVKChem.git
cd NVKChem
pip install -e ".[all]"

# Run the full automated test suite (30 unit tests)
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

---

## 🗂️ Package Architecture

```text
nvkchem/
├── pyproject.toml                   # PEP 621 package metadata (v1.0.6) & optional extras
├── README.md                        # Project guide & visual showcase
├── docs/
│   └── nvkchem_documentation.pdf    # Documentary Technical Reference Manual (v1.0.6)
├── assets/                          # NVKChem logo & rendered showcase SVGs
├── .github/workflows/               # CI test matrix & PyPI Trusted Publisher OIDC workflow
├── src/nvkchem/
│   ├── __init__.py                  # Synchronized public API exports
│   ├── _version.py                  # Single-source runtime version resolution
│   ├── fluent.py                    # Zero-coordinate Mol, Scheme & PhaseScheme builders
│   ├── core/
│   │   ├── geometry.py              # Vec2, BBox, widest-slot finder & Bézier collision router
│   │   ├── molecule.py              # Atom, Bond, LonePair, RDKit + fallback SMILES bridge
│   │   ├── primitives.py            # CurvedArrow, ReactionArrow, Bracket, StyleTheme, Scene
│   │   └── validation.py            # Chemical fidelity validator (valence, octet, electron flow)
│   ├── layout/
│   │   ├── linear.py                # Centered multi-row wrapping reaction flow
│   │   ├── grid.py                  # 2D mechanistic box with horizontal & vertical arrows
│   │   └── cycle.py                 # Circular catalytic cycle + tangential branch arrows
│   ├── dsl/
│   │   └── parser.py                # YAML DSL (parse_dsl, load_dsl_file) & parse_reaction_line
│   └── render/
│       ├── svg_backend.py           # Pure-Python ACS 1996 SVG renderer
│       └── exporters.py             # SVG, high-DPI PNG & PDF export utilities
├── examples/                        # 5 runnable publication-grade mechanism scripts
└── tests/                           # 30 unit tests (geometry, layouts, fluent, API, validation)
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
