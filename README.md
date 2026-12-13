<div align="center">

<img src="https://raw.githubusercontent.com/SBP359/NVKChem/main/assets/nvkchem-logo.png" alt="NVKChem — Notation & Visualization Kit for Chemistry" width="461" />

<h3>Notation &amp; Visualization Kit for Chemistry — ACS 1996 / ChemDraw-Grade Mechanisms in Code</h3>

<p>
  <strong><em>Deterministic, zero-coordinate vector chemistry for researchers, educators, and AI-powered PDF pipelines.</em></strong>
</p>

<p>
  <a href="#-why-nvkchem">Why NVKChem?</a> •
  <a href="#-rendered-showcase">Showcase</a> •
  <a href="#-quickstart-zero-coordinate-api">Quickstart</a> •
  <a href="#-built-for-ai-pdf-generation">AI-PDF Pipelines</a> •
  <a href="#-yaml--one-line-dsl">YAML DSL</a> •
  <a href="https://github.com/SBP359/NVKChem/blob/main/docs/nvkchem_documentation.pdf">Full PDF Docs</a> •
  <a href="#-support-the-project">Support</a>
</p>

<p>
  <img src="https://img.shields.io/badge/Python-3.10%2B-0A2240?style=flat-square&logo=python&logoColor=white" alt="Python 3.10+" />
  <img src="https://img.shields.io/badge/Standard-ACS%201996-EA580C?style=flat-square" alt="ACS 1996 Standard" />
  <img src="https://img.shields.io/badge/Output-SVG%20%7C%20PDF%20%7C%20PNG-0F172A?style=flat-square" alt="SVG PDF PNG" />
  <img src="https://img.shields.io/badge/Tests-16%2F16%20Passing-16A34A?style=flat-square" alt="16/16 Tests Passing" />
  <img src="https://img.shields.io/badge/License-MIT-2563EB?style=flat-square" alt="MIT License" />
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
| **NVKChem (`nvkchem`)** | **Declarative Python + YAML → Pure, infinitely scalable ACS 1996 SVG / PDF / PNG.** Zero hallucination, zero manual `(x, y)` math, and 100% reproducible. | ✅ **Production-ready** |

> *In short:* **NVKChem (*Notation & Visualization Kit for Chemistry*) gives AI agents and chemists a deterministic vector drawing board.** Instead of gambling on generative pixels for every mechanism in a PDF, an AI model simply emits 15 lines of clean `nvkchem` Python or YAML—and gets *ChemDraw-grade vector graphics* every single time.

---

## ✨ Rendered Showcase

*Every diagram below was generated directly by **NVKChem** from pure Python scripts in [`examples/`](https://github.com/SBP359/NVKChem/tree/main/examples/)—with zero manual post-editing in Illustrator or ChemDraw.*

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

*Forget calculating trigonometric coordinates by hand.* Build rings, attach substituents at natural bond angles, dock reagents parallel to π-bonds, and push electrons between named atom handles (`"C1"`, `"B"`, `"pi"`)—**NVKChem** solves all geometry, lone-pair gaps, and collision-free Bézier curves automatically.

```python
from nvkchem import Mol, Scheme, export_svg

# 1. Build 1-methylcyclohexene without writing a single (x, y) coordinate
alkene = (
    Mol.ring(6, double=[(0, 1)], tags={0: "C1", 1: "C2"})
    .attach("C1", "Me", angle=60)
)

# 2. Dock BH3 parallel to the C1=C2 double bond for concerted syn-addition
ts = (
    Mol.ring(6, tags={0: "C1", 1: "C2"})
    .attach("C1", "Me", angle=60)
    .dock_parallel("C1", "C2", "H", "BH2", distance=1.35, offset=0.15)
    .bond("C1", "C2", order=1.5)
    .bond("C2", "BH2", style="dashed")
    .bond("C1", "H", style="dashed")
    .bond("H", "BH2", style="dashed")
    .partial_charge("C1", "δ+")
    .partial_charge("BH2", "δ-")
)

# 3. Compose a pure-white ACS mechanism with curved electron-pushing arrows
scheme = (
    Scheme()
    .step(alkene, label="1-methylcyclohexene")
    .arrow(above="BH3 · THF", below="concerted syn-addition")
    .step(ts, bracket="‡", label="4-center TS")
)

export_svg(scheme.build(), "hydroboration_ts.svg")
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
from nvkchem import render_reaction_line, render_svg

# 1. Generate crisp, deterministic vector SVG from a single line or Python builder
scene = render_reaction_line("R-CH=CH2 + BH3 -> [R-CH2-CH2-BH2] => R-CH2-CH2-OH")
svg_markup = render_svg(scene)

# 2. Drop directly into an HTML-to-PDF / WeasyPrint / Markdown report
html_section = f"""
<figure class="mechanism-card">
  {svg_markup}
  <figcaption>Figure 1. Anti-Markovnikov hydroboration–oxidation pathway.</figcaption>
</figure>
"""
```

- **Zero External Runtime Dependencies for SVG:** Core SVG rendering uses pure Python—no LaTeX installation, no Java, no headless browser required to generate the vector file.
- **Infinitely Sharp at Any Zoom:** Never pixelates in 300–600 DPI printouts or zoomed tablet study PDFs.
- **100% Ink-Friendly:** Default pure-white ACS mode prints cleanly on both color and monochrome laser printers.

---

## 📝 YAML & One-Line DSL

Prefer configuration files or ultra-compact notation? **NVKChem** includes a built-in declarative YAML parser and a one-line reaction shorthand:

```yaml
layout: linear
theme: acs
steps:
  - id: s1
    smiles: "CC(=O)Cl"
    label: "acyl chloride"
    lone_pairs: { 2: 2 }
  - id: s2
    smiles: "CC(=O)O"
    label: "carboxylic acid"
reactions:
  - from: s1
    to: s2
    type: forward
    above: "H2O, pyridine"
    below: "0 °C, 30 min"
```

```python
from nvkchem import parse_yaml_dsl, export_svg

scene = parse_yaml_dsl(open("mechanism.yaml").read())
export_svg(scene, "acyl_hydrolysis.svg")
```

---

## 🔬 Craftsmanship & Engineering Highlights

- **Exact ACS Document 1996 Proportions:** Fixed bond length with `24:1` bond-to-stroke ratio, `18%` double-bond offset inside rings, `1.6 pt` atom-label knockout margins, and `10 pt` Helvetica/Arial chemistry typography.
- **Sculpted Concave Arrowheads & Knockout Halos:** Curved electron-pushing arrows use authentic ChemDraw-style concave barbs with subtle white background halos so crossing bonds stays razor-sharp.
- **Collision-Free Bézier Router:** Automatically evaluates quadratic and cubic candidate arcs against bounding boxes of all nearby atoms, bonds, and labels, curving arrows cleanly outward along the maximum-clearance side.
- **Automatic Angular Slot-Finder:** Places 1, 2, or 3 lone pairs and formal charges (`⊕`, `⊖`, `+`, `−`) inside the widest collision-free angular gap around any heteroatom.
- **Progressive 7-Bar Hashed Wedges & Solid Wedges:** True tapered 3D stereochemical bonds, plus automatic italicization of stereochemical prefixes (*syn*-, *anti*-, *cis*-, *trans*-, *tert*-, *sec*-, *o*-, *m*-, *p*-).
- **Three First-Class Layout Engines:** Multi-row centered `LinearLayout`, 2D matrix `GridLayout` (horizontal + vertical equilibria), and `CycleLayout` with non-inflecting tangential entry/exit branches.

---

## 📦 Installation & Testing

```bash
# Clone the repository
git clone https://github.com/SBP359/NVKChem.git
cd NVKChem

# Core installation (pure SVG + YAML DSL)
pip install -e .

# Optional: RDKit SMILES 2D layout + CairoSVG/Pillow PNG & PDF export
pip install -e ".[all]"

# Run the full test suite (16 unit tests)
PYTHONPATH=src python3 -m unittest discover -s tests -v

# Regenerate all 5 showcase SVGs
PYTHONPATH=src python3 examples/04_hydroboration_oxidation.py
```

---

## 🗂️ Package Architecture

```text
nvkchem/
├── pyproject.toml                   # PEP 621 package metadata & optional extras
├── README.md                        # Project guide & visual showcase
├── docs/
│   └── nvkchem_documentation.pdf    # Complete technical manual & API reference
├── assets/                          # NVKChem logo & rendered showcase SVGs
├── src/nvkchem/
│   ├── __init__.py                  # Public API exports
│   ├── fluent.py                    # Zero-coordinate Mol, Scheme & PhaseScheme builders
│   ├── core/
│   │   ├── geometry.py              # Vec2, BBox, widest-slot finder & Bézier collision router
│   │   ├── molecule.py              # Atom, Bond, LonePair, Charge, RDKit + fallback SMILES bridge
│   │   └── primitives.py            # CurvedArrow, ReactionArrow, Bracket, StyleTheme, Scene
│   ├── layout/
│   │   ├── linear.py                # Centered multi-row wrapping reaction flow
│   │   ├── grid.py                  # 2D mechanistic box with horizontal & vertical arrows
│   │   └── cycle.py                 # Circular catalytic cycle + tangential branch arrows
│   ├── dsl/
│   │   └── parser.py                # YAML DSL & one-line reaction parser
│   └── render/
│       ├── svg_backend.py           # Pure-Python ACS 1996 SVG renderer
│       └── exporters.py             # SVG, high-DPI PNG & PDF export utilities
├── examples/                        # 5 runnable publication-grade mechanism scripts
└── tests/                           # 16 unit tests covering geometry, layouts, fluent API & SVG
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