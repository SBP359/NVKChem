&lt;div align=&quot;center&quot;&gt;

&lt;img src=&quot;https://raw.githubusercontent.com/SBP359/NVKChem/main/assets/nvkchem-logo.png&quot; alt=&quot;NVKChem — Notation &amp; Visualization Kit for Chemistry&quot; width=&quot;460&quot; /&gt;

&lt;h3&gt;Notation &amp;amp; Visualization Kit for Chemistry — ACS 1996 / ChemDraw-Grade Mechanisms in Code&lt;/h3&gt;

&lt;p&gt;
  &lt;strong&gt;&lt;em&gt;Deterministic, zero-coordinate vector chemistry for researchers, educators, and AI-powered PDF pipelines.&lt;/em&gt;&lt;/strong&gt;
&lt;/p&gt;

&lt;p&gt;
  &lt;a href=&quot;#-why-nvkchem&quot;&gt;Why NVKChem?&lt;/a&gt; •
  &lt;a href=&quot;#-rendered-showcase&quot;&gt;Showcase&lt;/a&gt; •
  &lt;a href=&quot;#-quickstart-zero-coordinate-api&quot;&gt;Quickstart&lt;/a&gt; •
  &lt;a href=&quot;#-built-for-ai-pdf-generation&quot;&gt;AI-PDF Pipelines&lt;/a&gt; •
  &lt;a href=&quot;#-yaml--one-line-dsl&quot;&gt;YAML DSL&lt;/a&gt; •
  &lt;a href=&quot;#-chemical-fidelity-validation&quot;&gt;Validation&lt;/a&gt; •
  &lt;a href=&quot;https://github.com/SBP359/NVKChem/blob/main/docs/nvkchem_documentation.pdf&quot;&gt;Full PDF Docs&lt;/a&gt; •
  &lt;a href=&quot;#-support-the-project&quot;&gt;Support&lt;/a&gt;
&lt;/p&gt;

&lt;p&gt;
  &lt;img src=&quot;https://img.shields.io/badge/Version-1.0.4-0A2240?style=flat-square&quot; alt=&quot;Version 1.0.4&quot; /&gt;
  &lt;img src=&quot;https://img.shields.io/badge/Python-3.10%2B-0A2240?style=flat-square&amp;logo=python&amp;logoColor=white&quot; alt=&quot;Python 3.10+&quot; /&gt;
  &lt;img src=&quot;https://img.shields.io/badge/Standard-ACS%201996-EA580C?style=flat-square&quot; alt=&quot;ACS 1996 Standard&quot; /&gt;
  &lt;img src=&quot;https://img.shields.io/badge/Output-SVG%20%7C%20PDF%20%7C%20PNG-0F172A?style=flat-square&quot; alt=&quot;SVG PDF PNG&quot; /&gt;
  &lt;img src=&quot;https://img.shields.io/badge/Tests-30%2F30%20Passing-16A34A?style=flat-square&quot; alt=&quot;30/30 Tests Passing&quot; /&gt;
  &lt;img src=&quot;https://img.shields.io/badge/License-MIT-2563EB?style=flat-square&quot; alt=&quot;MIT License&quot; /&gt;
&lt;/p&gt;

&lt;/div&gt;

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

&lt;p align=&quot;center&quot;&gt;
  &lt;img src=&quot;https://raw.githubusercontent.com/SBP359/NVKChem/main/assets/04_hydroboration_oxidation.svg&quot; alt=&quot;Hydroboration-Oxidation pure white ACS mechanism&quot; width=&quot;100%&quot; /&gt;
&lt;/p&gt;

### 2. Optional Editorial Artboard Mode (`PhaseScheme`)
*Need textbook or presentation flair? Flip a single class from `Scheme` to `PhaseScheme` to unlock soft phase bands, numbered step badges, translucent transition-state halos, and editorial typography—while keeping pure-white journal output as the untouched default.*

&lt;p align=&quot;center&quot;&gt;
  &lt;img src=&quot;https://raw.githubusercontent.com/SBP359/NVKChem/main/assets/05_hydroboration_editorial.svg&quot; alt=&quot;Hydroboration-Oxidation optional editorial artboard&quot; width=&quot;100%&quot; /&gt;
&lt;/p&gt;

### 3. Aza-Michael Cyclization *(Multi-Row Linear Flow)*
*Automatic multi-row wrapping with centered row alignment, widest-gap lone-pair placement, circled formal charges (`⊕`, `⊖`), forming dashed bonds, and equilibrium harpoons.*

&lt;p align=&quot;center&quot;&gt;
  &lt;img src=&quot;https://raw.githubusercontent.com/SBP359/NVKChem/main/assets/01_aza_michael_cyclization.svg&quot; alt=&quot;Aza-Michael cyclization multi-row mechanism&quot; width=&quot;100%&quot; /&gt;
&lt;/p&gt;

### 4. SiCl₄ Catalytic Cycle *(Circular Layout + Tangential Branches)*
*Circular intermediate placement with curved arc reaction arrows, non-inflecting tangential substrate-entry and product-exit branches, square brackets, and 3D wedges.*

&lt;p align=&quot;center&quot;&gt;
  &lt;img src=&quot;https://raw.githubusercontent.com/SBP359/NVKChem/main/assets/02_catalytic_cycle_sicl4.svg&quot; alt=&quot;SiCl4 catalytic cycle with tangential arrows&quot; width=&quot;92%&quot; /&gt;
&lt;/p&gt;

### 5. Sₙ1 Mechanistic Box *(2D Thermodynamic Grid)*
*Matrix `(row, col)` placement with synchronized horizontal and vertical equilibrium arrows, Lewis lone pairs, and semantic color coding.*

&lt;p align=&quot;center&quot;&gt;
  &lt;img src=&quot;https://raw.githubusercontent.com/SBP359/NVKChem/main/assets/03_sn1_mechanistic_box.svg&quot; alt=&quot;SN1 mechanistic box 2D grid&quot; width=&quot;92%&quot; /&gt;
&lt;/p&gt;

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
├── pyproject.toml                   # PEP 621 package metadata (v1.0.4) & optional extras
├── README.md                        # Project guide & visual showcase
├── docs/
│   └── nvkchem_documentation.pdf    # Documentary Technical Reference Manual (v1.0.4)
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

&lt;div align=&quot;center&quot;&gt;

&lt;a href=&quot;https://ko-fi.com/sbp359&quot; target=&quot;_blank&quot;&gt;
  &lt;img src=&quot;https://ko-fi.com/img/githubbutton_sm.svg&quot; alt=&quot;Support me on Ko-fi&quot; /&gt;
&lt;/a&gt;

&lt;br /&gt;&lt;br /&gt;

&lt;details&gt;
  &lt;summary&gt;&lt;strong&gt;🇮🇳 Support via UPI (India)&lt;/strong&gt;&lt;/summary&gt;
  &lt;br /&gt;
  &lt;p&gt;You can support directly via any UPI app (GPay, PhonePe, Paytm, BHIM):&lt;/p&gt;
  &lt;p&gt;&lt;strong&gt;UPI ID:&lt;/strong&gt; &lt;code&gt;sivasachin022@oksbi&lt;/code&gt;&lt;/p&gt;
&lt;/details&gt;

&lt;/div&gt;

---

&lt;div align=&quot;center&quot;&gt;
  &lt;p&gt;Made with ❤️ by &lt;a href=&quot;https://github.com/SBP359&quot;&gt;&lt;strong&gt;SBP359&lt;/strong&gt;&lt;/a&gt;&lt;/p&gt;
  &lt;p&gt;&lt;em&gt;Released under the &lt;a href=&quot;https://github.com/SBP359/NVKChem/blob/main/LICENSE&quot;&gt;MIT License&lt;/a&gt;.&lt;/em&gt;&lt;/p&gt;
&lt;/div&gt;
