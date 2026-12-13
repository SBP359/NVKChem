# Changelog

All notable changes to **nvkchem** are documented in this file.

## [1.0.3] — 2026-12-13

### Added
- **Core Geometry & Router (`nvkchem.core.geometry`)**: Immutable `Vec2` and `BBox`, cubic/quadratic Bézier primitives, widest-gap angular slot solver for lone pairs and formal charges, and obstacle-penalized collision-free curved arrow router.
- **Molecular Graph (`nvkchem.core.molecule`)**: Skeletal, condensed, and full Lewis structure modes; superatoms/R-groups; 3D solid/hashed/wavy stereo bonds; forming/cleaving/dative mechanistic bonds; RDKit SMILES/SMARTS bridge with pure-Python 2D fallback.
- **Zero-Coordinate Fluent API (`nvkchem.fluent`)**: `Mol.ring()`, `.attach()`, `.dock_parallel()`, `.connect()`, `Scheme` (pure-white ACS/JACS default), and optional `PhaseScheme` (multi-phase editorial artboard).
- **Three Layout Engines (`nvkchem.layout`)**: Multi-row centered `LinearLayout`, 2D `GridLayout` mechanistic box, and elliptical `CycleLayout` with tangential entry/exit branch arrows.
- **Pure-SVG Vector Backend (`nvkchem.render`)**: Exact ACS Document 1996 proportions, sculpted concave arrowheads, progressive 7-bar hashes, white knockout halos, automatic chemical sub/superscript & italic stereochemical prefixes (*syn*, *trans*, *cis*, *tert*), plus PNG/PDF exporters.
- **YAML & Single-Line Text DSL (`nvkchem.dsl`)**: Declarative mechanism authoring via YAML or one-line reaction equations.
- **Five Showcase Examples & Full Test Suite**: Aza-Michael cyclization, SiCl₄ Lewis-base catalytic cycle, SN1 mechanistic box, and Hydroboration–Oxidation (both pure-white and optional editorial modes).
