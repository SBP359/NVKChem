# Contributing to nvkchem

Contributions, bug reports, new mechanism examples, and layout enhancements are always welcome!

## Development Setup

```bash
git clone https://github.com/SBP359/nvkchem.git
cd nvkchem
pip install -e ".[all,dev]"
```

## Running Tests & Examples

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v

# Regenerate all showcase SVGs
for script in examples/*.py; do
    PYTHONPATH=src python3 "$script"
done
```

## Guidelines

- Maintain strict Python 3.10+ type hints (`from __future__ import annotations`, `dataclasses`, `Literal`).
- Keep the SVG backend zero-dependency and purely vector (never rasterize text or paths inside SVG).
- Include unit tests for any new geometric, layout, or rendering primitive.
- Write clear Google-style docstrings on all public classes and methods.
