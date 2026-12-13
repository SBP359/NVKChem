"""nvkchem — Programmatic ACS / ChemDraw-grade chemical reaction mechanism renderer.

Public API for constructing molecules, electron-pushing arrows, brackets,
multi-row linear flows, 2D mechanistic grids, and catalytic cycles, and
exporting crisp publication-ready SVG, PDF, and high-DPI PNG figures.
"""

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
from nvkchem.dsl.parser import load_dsl_file, parse_dsl, parse_reaction_line
from nvkchem.fluent import Mol, PhaseScheme, Scheme
from nvkchem.layout.cycle import CycleBranch, CycleLayout
from nvkchem.layout.grid import GridLayout
from nvkchem.layout.linear import LinearLayout
from nvkchem.render.exporters import export_pdf, export_png, export_svg
from nvkchem.render.svg_backend import SVGBackend, render_svg

__version__ = "1.0.0"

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
    "QuadraticBezier",
    "ReactionArrow",
    "SVGBackend",
    "Scene",
    "PhaseScheme",
    "Scheme",
    "SpeciesGroup",
    "StructureMode",
    "StyleTheme",
    "Vec2",
    "__version__",
    "export_pdf",
    "export_png",
    "export_svg",
    "find_widest_angular_slots",
    "load_dsl_file",
    "parse_dsl",
    "parse_reaction_line",
    "render_svg",
    "route_curved_arrow",
]
