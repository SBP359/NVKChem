# Changelog

All notable changes to **NVKChem** (*Notation & Visualization Kit for Chemistry*) are documented in this file.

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
