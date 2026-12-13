"""Core geometry, molecular graph, and visual primitive modules for nvkchem."""

from nvkchem.core.geometry import (
    BBox,
    CubicBezier,
    QuadraticBezier,
    Vec2,
    find_widest_angular_slots,
    point_to_segment_distance,
    route_curved_arrow,
)
from nvkchem.core.molecule import Atom, Bond, BondType, LonePair, Molecule, StructureMode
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

__all__ = [
    "AnchorRef",
    "Annotation",
    "Atom",
    "BBox",
    "Bond",
    "BondType",
    "Bracket",
    "CubicBezier",
    "CurvedArrow",
    "LonePair",
    "Molecule",
    "QuadraticBezier",
    "ReactionArrow",
    "Scene",
    "SpeciesGroup",
    "StructureMode",
    "StyleTheme",
    "Vec2",
    "find_widest_angular_slots",
    "point_to_segment_distance",
    "route_curved_arrow",
]

from nvkchem.core.validation import (
    ValidationIssue,
    ValidationReport,
    validate_molecule,
    validate_scene,
)
