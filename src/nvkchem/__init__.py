"""nvkchem — Notation & Visualization Kit for Chemistry.

Public API for constructing molecules, electron-pushing arrows, brackets,
multi-row linear flows, 2D mechanistic grids, and catalytic cycles, running
structural, charge-aware valence, and optional atom/charge conservation checks,
and exporting crisp ACS 1996-styled SVG, PDF, and PNG.
"""

from nvkchem._version import __version__
from nvkchem.core.geometry import (
    BBox,
    CubicBezier,
    QuadraticBezier,
    Vec2,
    find_widest_angular_slots,
    route_curved_arrow,
)
from nvkchem.core.molecule import ACS_BOND_LENGTH, Atom, Bond, BondType, LonePair, Molecule, StructureMode
from nvkchem.core.primitives import (
    AnchorRef,
    Annotation,
    Bracket,
    CurvedArrow,
    ReactionArrow,
    Scene,
    SpeciesGroup,
    StyleTheme,
)
from nvkchem.core.validation import (
    ValidationIssue,
    ValidationReport,
    check_reaction_balance,
    molecule_formula_counts,
    validate_molecule,
    validate_scene,
)
from nvkchem.dsl.parser import load_dsl_file, parse_dsl, parse_reaction_line
from nvkchem.fluent import Mol, PhaseScheme, Scheme
from nvkchem.layout.cycle import CycleBranch, CycleLayout
from nvkchem.layout.grid import GridLayout
from nvkchem.layout.linear import LinearLayout
from nvkchem.render.exporters import export_pdf, export_png, export_svg
from nvkchem.render.svg_backend import SVGBackend, render_svg

__all__ = [
    "ACS_BOND_LENGTH",
    "AnchorRef",
    "Annotation",
    "Atom",
    "BBox",
    "Bond",
    "BondType",
    "Bracket",
    "CubicBezier",
    "CurvedArrow",
    "CycleBranch",
    "CycleLayout",
    "GridLayout",
    "LinearLayout",
    "LonePair",
    "Mol",
    "Molecule",
    "PhaseScheme",
    "QuadraticBezier",
    "ReactionArrow",
    "SVGBackend",
    "Scene",
    "Scheme",
    "SpeciesGroup",
    "StructureMode",
    "StyleTheme",
    "ValidationIssue",
    "ValidationReport",
    "Vec2",
    "__version__",
    "check_reaction_balance",
    "export_pdf",
    "export_png",
    "export_svg",
    "find_widest_angular_slots",
    "load_dsl_file",
    "molecule_formula_counts",
    "parse_dsl",
    "parse_reaction_line",
    "render_svg",
    "route_curved_arrow",
    "validate_molecule",
    "validate_scene",
]
