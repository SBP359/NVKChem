# Changelog

All notable changes to **NVKChem** (*Notation & Visualization Kit for Chemistry*) are documented in this file.

## [1.0.8] - 2026-12-14

### Fixed
- **CairoSVG PDF/PNG Subscript Layout (`nvkchem.render.svg_backend`)**: Replaced `<tspan dy>` inside centered text with pre-measured, start-anchored individual `<text>` runs so `CH3CH=CHCHO`, `H2SO4`, and `H2O` export cleanly to PNG and PDF without scrambled or overlapping characters.
- **Multi-Ring SMILES Guard (`nvkchem.core.molecule`)**: Pure-Python fallback now detects polycyclic/fused/linked SMILES (e.g., naphthalene, biphenyl) and raises a clear `ValueError` advising `pip install "nvkchem[rdkit]"` rather than rendering collapsed geometry.
- **Aromatic Heterocycle Kekulization Without RDKit (`nvkchem.core.molecule`)**: Added Kekulé bond assignment to `_parse_smiles_fallback()` so pyrrole (`c1cc[nH]c1`), furan (`c1ccoc1`), imidazole (`c1c[nH]cn1`), benzene, pyridine, phenol, and nitrobenzene validate cleanly without RDKit.
- **Curved-Arrow Label Trimming (`nvkchem.render.svg_backend`)**: Curved electron-pushing arrows targeting labeled atoms (`O`, `OH`, etc.) now trim via De Casteljau subdivision to stop cleanly outside the padded label bounding box so arrowheads do not obscure atom letters.
- **Input & Balance Hardening (`nvkchem.core.molecule`, `nvkchem.dsl.parser`, `nvkchem.core.validation`)**: Rejects unknown periodic-table elements in SMILES (`[Xx]`), rejects empty reaction sides (`-> C`, `CC ->`), and fails with `BALANCE_UNAVAILABLE` (error) when `check_balance=True` cannot partition a scene.
- **Chemical Typography (`nvkchem.render.svg_backend`)**: Multi-charge ions (`Fe3+`, `Cu2+`, `O2-`) now format as superscripts (`Fe³⁺`), kinetic labels (`E1cB`, `E1`, `E2`) stay unsubscripted, and backtick-wrapped spans (`` `H2O` ``) render literally.
- **Duplicate Molecule Name Guard (`nvkchem.core.primitives`, `nvkchem.core.validation`)**: `SpeciesGroup` raises `ValueError` on repeated names within a step and `validate_scene()` flags `DUPLICATE_MOLECULE_NAME` across a scene.

### Added
- **Strict Validation Mode**: `validate_scene(scene, strict=True)` promotes visual layout warnings (`LABEL_OVERLAP`, `ARROWHEAD_OVERLAP`, `ATOM_COLLISION`) to errors (`51` total unit tests).

## [1.0.7] - 2026-12-14

### Fixed
- **Aromatic Bond Representation (`nvkchem.core.molecule`, `nvkchem.render.svg_backend`)**:
  - Removed the `Chem.BondType.AROMATIC: "double"` mapping in the RDKit SMILES bridge. RDKit molecules are now cleanly Kekulized (`Chem.Kekulize(rd_mol, clearAromaticFlags=False)`) so benzene, nitrobenzene, phenol, and pyridine receive true alternating single/double bonds, while any remaining non-kekulizable aromatic edge maps to the new first-class `"aromatic"` `BondType` (bond order `1.5`).
  - Updated `_parse_smiles_fallback()` to emit `"aromatic"` bonds across aromatic ring atoms and ring closures (replacing the earlier `idx % 2 == 1` heuristic) and to account for aromatic bond order `1.5` during implicit-H inference.
  - Added ACS delocalized `"aromatic"` bond rendering (solid outer bond + ring-inward dashed inner bond) in `SVGBackend`.
  - Fixed `parse_reaction_line()` to split co-reactants with bracket awareness so charged SMILES such as `[N+](=O)=O`, `[NH4+]`, and `[H+]` are preserved cleanly.
- **Charge-Aware Valence & Octet Validation (`nvkchem.core.validation`)**:
  - Replaced simplified neutral valence limits with charge-aware `_max_valence(symbol, charge)` rules—neutral trivalent oxygen (`O`, charge `0`) is now strictly rejected even when zero lone pairs are supplied, while valid charged species (`H3O+`, `NH4+`, `BH4-`, `R-NO2`) and IUPAC neutral dative coordination bonds pass cleanly.
- **CairoSVG / PDF Export Compatibility (`nvkchem.render.svg_backend`)**: Replaced SVG2 `paint-order="stroke"` with a universal SVG 1.1 two-pass knockout halo and explicit baseline offsets (removing `dominant-baseline="central"`) so `export_pdf()` and `export_png()` preserve dark atom labels and crisp subscripts across CairoSVG, librsvg, and Inkscape.
- **Strict Pure-Python SMILES Fallback (`nvkchem.core.molecule`)**: Now raises `ValueError` on unclosed rings (e.g., `C1CC`), unmatched parentheses, dangling/consecutive bond symbols, and invalid tokens; added disconnected `.` fragment support (e.g., `CC=O.CC=O`) with non-overlapping side-by-side layout.
- **Visual Overlap Warnings (`nvkchem.core.validation`)**: `validate_scene()` now reports `LABEL_OVERLAP` and `ARROWHEAD_OVERLAP` warnings when visible atom labels collide or a curved arrow lands inside an unrelated label.
- **Version Synchronization & CI Guard**:
  - Synchronized `pyproject.toml`, `src/nvkchem/_version.py`, `README.md`, `CHANGELOG.md`, `tests/test_public_api.py`, and `docs/nvkchem_documentation.pdf` to `1.0.7`, and added an explicit `pyproject.toml` vs. `nvkchem.__version__` verification step to `.github/workflows/ci.yml`.

### Added
- **Optional Atom & Formal-Charge Conservation Checks**: Added `molecule_formula_counts()`, `check_reaction_balance()`, and `validate_scene(scene, check_balance=True)` to detect reactant-vs-product atom-count (`ATOM_IMBALANCE`) and net formal-charge (`CHARGE_IMBALANCE`) mismatches in reaction equations.
- **Aromatic & SMILES Fallback Test Suite (`tests/test_smiles_fallback.py`)**: Added dedicated tests for benzene, nitrobenzene, phenol, pyridine, electrophilic aromatic substitution (`c1ccccc1 + [N+](=O)=O -> c1ccccc1[N+](=O)[O-] + [H+]`), ring closures, charged brackets, stereochemical markers, and optional RDKit differential parity checks (`43` total unit tests).
- **Explicit Validation & Publication Scope Documentation**: Clarified in docstrings, `README.md`, and the Technical Reference PDF what NVKChem validates (structure, charge-aware valence, octet, arrow anchors, and optional atom/charge conservation) versus what requires independent scientific and visual review (chemical feasibility, mechanism selection, intermediate appropriateness, stereochemical conventions, and journal typography).

## [1.0.6] - 2026-12-13

- Bumped the package release to publish distributions that do not reuse the existing PyPI 1.0.5 filenames.

## [1.0.5] - 2026-12-13

- Bumped the package release so it can publish a new distribution to PyPI.

## [1.0.4] - 2026-12-13

### Added
- **Chemical Fidelity Validation Engine (`nvkchem.core.validation`)**: Added `validate_molecule()`, `validate_scene()`, `ValidationReport`, and `ValidationIssue` to verify atomic valence limits, first-row octet consistency, formal charge bounds, lone-pair counts, duplicate/zero-length bonds, atom-collision geometry, and curved electron-pushing arrow integrity (including `‡` transition-state tolerance).
- **Single-Source Version Resolution (`nvkchem._version`)**: Synchronized runtime `nvkchem.__version__` with `pyproject.toml` via `importlib.metadata` and automated verification.
- **Fluent API Ergonomic Helpers**: Added `Mol.from_smiles()`, `Mol.bond()`, `Mol.charge()`, `Mol.partial_charge()`, and `Mol.lone_pairs()` alongside canonical `Mol.smiles()`, `Mol.connect()`, and `Mol.set_atom()`.
- **YAML DSL Theme Presets**: `parse_dsl()` now accepts `theme: "acs"` and `theme: "publication"` string presets in addition to custom theme mappings.
- **Expanded Automated Test Suite**: Added `tests/test_validation.py` and `tests/test_public_api.py` covering all public APIs, rendering pathways, version synchronization, documentation snippets, and chemical validation across all 5 showcase examples.

### Fixed
- **Public API & Documentation Consistency**: Aligned every code snippet, YAML schema, and API reference signature in `README.md` and `docs/nvkchem_documentation.pdf` directly with the verified Python implementation.

## [1.0.3] - 2026-12-13

### Added
- Rebranded package to **NVKChem** (`nvkchem`) with official logo, GitHub Actions CI & PyPI Trusted Publisher OIDC workflow, and documentary-style technical reference manual.

## [1.0.0] - 2026-12-13

### Added
- Initial release of core ACS Document 1996 SVG renderer, zero-coordinate fluent API (`Mol`, `Scheme`, `PhaseScheme`), collision-free Bézier curved-arrow router, widest angular slot-finder, `LinearLayout`, `GridLayout`, `CycleLayout`, and YAML/text DSL.
