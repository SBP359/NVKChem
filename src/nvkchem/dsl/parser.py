"""Lightweight YAML and concise text DSL parser for ``nvkchem``.

Supports two declarative authoring workflows:

1. **Structured YAML DSL** (:func:`parse_dsl` / :func:`load_dsl_file`) for
   multi-step linear mechanisms, 2D grids, and catalytic cycles with SMILES or
   explicit coordinates, lone pairs, charges, curved arrows, and brackets.
2. **Concise Reaction Text Shorthand** (:func:`parse_reaction_line`), e.g.::

       CC(=O)Cl + O -> CC(=O)O + Cl [Et3N | CH2Cl2]
"""

from __future__ import annotations

from pathlib import Path
import re
from typing import Any

import yaml

from nvkchem.core.geometry import Vec2
from nvkchem.core.molecule import Molecule
from nvkchem.core.primitives import (
    AnchorRef,
    Bracket,
    CurvedArrow,
    ReactionArrow,
    Scene,
    SpeciesGroup,
    StyleTheme,
)
from nvkchem.layout.cycle import CycleBranch, CycleLayout
from nvkchem.layout.grid import GridLayout
from nvkchem.layout.linear import LinearLayout

_ARROW_TOKEN_MAP = {
    "->": "forward",
    "<=>": "equilibrium",
    "<->": "resonance",
    "=>": "retrosynthetic",
}


def _parse_anchor(expr: str) -> AnchorRef:
    """Parse an anchor expression such as ``mol.a0``, ``mol.a0.lp1``, or ``mol.b2``."""
    parts = expr.strip().split(".")
    if len(parts) < 2:
        raise ValueError(f"Invalid anchor expression {expr!r}; expected 'mol.a0', 'mol.a0.lp0', or 'mol.b0'.")
    mol_name = parts[0]
    target = parts[1]
    if target.startswith("b"):
        return AnchorRef.bond(mol_name, int(target[1:]))
    if target.startswith("a"):
        atom_idx = int(target[1:])
        if len(parts) >= 3 and parts[2].startswith("lp"):
            return AnchorRef.lone_pair(mol_name, atom_idx, int(parts[2][2:]))
        return AnchorRef.atom(mol_name, atom_idx)
    raise ValueError(f"Unrecognized anchor target {target!r} in {expr!r}.")


def _build_molecule_from_spec(name: str, spec: dict[str, Any]) -> Molecule:
    """Instantiate a :class:`Molecule` from a YAML DSL dictionary specification."""
    mode = spec.get("mode", "skeletal")
    ann = spec.get("annotation")
    ann_pos = spec.get("annotation_pos", "below")
    ann_color = spec.get("annotation_color")

    if "smiles" in spec:
        mol = Molecule.from_smiles(
            spec["smiles"],
            name=name,
            mode=mode,
            annotation=ann,
            annotation_pos=ann_pos,
            annotation_color=ann_color,
        )
    else:
        mol = Molecule(
            name=name,
            mode=mode,
            annotation=ann,
            annotation_pos=ann_pos,
            annotation_color=ann_color,
        )
        for atom_spec in spec.get("atoms", []):
            mol.add_atom(
                atom_spec["symbol"],
                float(atom_spec.get("x", 0.0)),
                float(atom_spec.get("y", 0.0)),
                charge=int(atom_spec.get("charge", 0)),
                charge_style=atom_spec.get("charge_style", "circled"),
                charge_angle_deg=atom_spec.get("charge_angle_deg"),
                charge_color=atom_spec.get("charge_color"),
                color=atom_spec.get("color"),
                show_label=atom_spec.get("show_label"),
                explicit_h=int(atom_spec.get("explicit_h", 0)),
                radical=bool(atom_spec.get("radical", False)),
                lone_pairs=int(atom_spec.get("lone_pairs", 0)),
                lone_pair_color=atom_spec.get("lone_pair_color"),
            )
        for bond_spec in spec.get("bonds", []):
            mol.add_bond(
                int(bond_spec["a1"]),
                int(bond_spec["a2"]),
                bond_spec.get("type", "single"),
                double_side=bond_spec.get("double_side", "auto"),
                color=bond_spec.get("color"),
                label=bond_spec.get("label"),
            )

    # Apply optional post-SMILES overrides
    for idx_str, col in spec.get("atom_colors", {}).items():
        mol.set_atom_color(int(idx_str), str(col))
    for idx_str, col in spec.get("bond_colors", {}).items():
        mol.set_bond_color(int(idx_str), str(col))
    for lp_spec in spec.get("lone_pairs", []):
        mol.add_lone_pair(
            int(lp_spec["atom"]),
            count=int(lp_spec.get("count", 1)),
            angle_deg=lp_spec.get("angle_deg"),
            color=lp_spec.get("color"),
        )
    if "rotate" in spec:
        mol.rotate(float(spec["rotate"]))
    if spec.get("mirror_x"):
        mol.mirror_x()
    if spec.get("mirror_y"):
        mol.mirror_y()
    return mol


def _build_species_group(
    group_id: str,
    spec: dict[str, Any],
    mol_registry: dict[str, Molecule],
) -> SpeciesGroup:
    mol_names: list[str] = spec.get("molecules", [])
    mols = [mol_registry[m].copy() for m in mol_names]

    curved: list[CurvedArrow] = []
    for ca_spec in spec.get("curved_arrows", []):
        offset = ca_spec.get("control_offset")
        curved.append(
            CurvedArrow(
                source=_parse_anchor(ca_spec["from"]),
                target=_parse_anchor(ca_spec["to"]),
                arrow_type=ca_spec.get("type", "full"),
                color=ca_spec.get("color"),
                side=ca_spec.get("side", "auto"),
                curvature=ca_spec.get("curvature"),
                control_offset=Vec2(float(offset[0]), float(offset[1])) if offset else None,
            )
        )

    bracket: Bracket | None = None
    if "bracket" in spec and spec["bracket"]:
        br = spec["bracket"]
        bracket = Bracket(
            molecule_names=br.get("molecules", mol_names),
            charge=str(br.get("charge", "")),
            charge_circled=bool(br.get("charge_circled", False)),
            color=br.get("color", "#111111"),
            padding=float(br.get("padding", 10.0)),
            annotation=br.get("annotation"),
            annotation_pos=br.get("annotation_pos", "below"),
            annotation_color=br.get("annotation_color"),
        )

    return SpeciesGroup(
        id=group_id,
        molecules=mols,
        show_plus=bool(spec.get("show_plus", True)),
        molecule_gap=float(spec.get("molecule_gap", 34.0)),
        bracket=bracket,
        curved_arrows=curved,
        annotation=spec.get("annotation"),
        annotation_pos=spec.get("annotation_pos", "below"),
        annotation_color=spec.get("annotation_color"),
    )


def _parse_reaction_arrow(spec: dict[str, Any] | str | None) -> ReactionArrow:
    if spec is None:
        return ReactionArrow("forward")
    if isinstance(spec, str):
        atype = _ARROW_TOKEN_MAP.get(spec.strip(), spec.strip())
        return ReactionArrow(atype)  # type: ignore[arg-type]
    raw_type = str(spec.get("type", "forward"))
    atype = _ARROW_TOKEN_MAP.get(raw_type, raw_type)
    return ReactionArrow(
        arrow_type=atype,  # type: ignore[arg-type]
        above=str(spec.get("above", "")),
        below=str(spec.get("below", "")),
        color=str(spec.get("color", "#111111")),
        length=float(spec.get("length", 68.0)),
        equilibrium_bias=spec.get("equilibrium_bias", "equal"),
    )


def parse_dsl(dsl_text: str) -> Scene:
    """Parse a YAML mechanism DSL document into a compiled :class:`Scene`.

    Args:
        dsl_text: YAML-formatted mechanism definition.

    Returns:
        Compiled :class:`Scene` ready for SVG/PNG/PDF export.

    Example:
        >>> yaml_src = '''
        ... layout: linear
        ... title: Ester Hydrolysis
        ... molecules:
        ...   ester: { smiles: "CC(=O)OC" }
        ...   acid:  { smiles: "CC(=O)O" }
        ... steps:
        ...   - id: s1
        ...     molecules: [ester]
        ...   - id: s2
        ...     arrow: { type: "<=>", above: "H3O+" }
        ...     molecules: [acid]
        ... '''
        >>> scene = parse_dsl(yaml_src)
        >>> len(scene.molecules)
        2
    """
    data = yaml.safe_load(dsl_text)
    if not isinstance(data, dict):
        raise ValueError("DSL root must be a YAML mapping.")

    raw_theme = data.get("theme")
    if isinstance(raw_theme, str):
        preset = raw_theme.strip().lower()
        if preset == "publication":
            theme = StyleTheme.publication()
        elif preset in ("acs", "default"):
            theme = StyleTheme()
        else:
            raise ValueError(f"Unknown theme preset {raw_theme!r}; expected 'acs' or 'publication'.")
    elif isinstance(raw_theme, dict):
        theme = StyleTheme(**raw_theme)
    else:
        theme = StyleTheme()
    title = data.get("title")
    layout_kind = str(data.get("layout", "linear")).lower()

    mol_registry: dict[str, Molecule] = {}
    for mol_name, mol_spec in (data.get("molecules", {}) or {}).items():
        mol_registry[str(mol_name)] = _build_molecule_from_spec(str(mol_name), mol_spec)

    if layout_kind == "linear":
        layout = LinearLayout(
            theme=theme,
            max_width=float(data.get("max_width", 960.0)),
            title=title,
        )
        for idx, step in enumerate(data.get("steps", [])):
            grp = _build_species_group(step.get("id", f"step_{idx}"), step, mol_registry)
            arr = _parse_reaction_arrow(step.get("arrow")) if "arrow" in step else None
            layout.add_step(grp, arrow=arr)
        return layout.build()

    if layout_kind == "grid":
        grid = GridLayout(
            theme=theme,
            col_gap=float(data.get("col_gap", 96.0)),
            row_gap=float(data.get("row_gap", 84.0)),
            title=title,
        )
        for idx, cell in enumerate(data.get("cells", [])):
            grp = _build_species_group(cell.get("id", f"cell_{idx}"), cell, mol_registry)
            grid.add_species(int(cell["row"]), int(cell["col"]), grp)
        for arr_spec in data.get("arrows", []):
            src = (int(arr_spec["from"][0]), int(arr_spec["from"][1]))
            dst = (int(arr_spec["to"][0]), int(arr_spec["to"][1]))
            grid.add_arrow(src, dst, _parse_reaction_arrow(arr_spec))
        return grid.build()

    if layout_kind == "cycle":
        cycle = CycleLayout(
            theme=theme,
            radius_x=float(data.get("radius_x", 220.0)),
            radius_y=float(data.get("radius_y", 185.0)),
            clockwise=bool(data.get("clockwise", True)),
            center_label=data.get("center_label"),
            title=title,
        )
        node_index_map: dict[str, int] = {}
        for idx, node in enumerate(data.get("nodes", [])):
            nid = str(node.get("id", f"node_{idx}"))
            grp = _build_species_group(nid, node, mol_registry)
            node_index_map[nid] = cycle.add_node(grp, angle_deg=node.get("angle_deg"))
        for edge in data.get("edges", []):
            src_i = node_index_map[str(edge["from"])]
            dst_i = node_index_map[str(edge["to"])]
            branches: list[CycleBranch] = []
            for br in edge.get("branches", []):
                sp = mol_registry[br["molecule"]].copy() if "molecule" in br else None
                branches.append(
                    CycleBranch(
                        kind=br["kind"],
                        label=str(br.get("label", "")),
                        species=sp,
                        t_pos=float(br.get("t_pos", 0.5)),
                        color=str(br.get("color", "#111111")),
                    )
                )
            cycle.add_step(src_i, dst_i, arrow=_parse_reaction_arrow(edge.get("arrow")), branches=branches)
        return cycle.build()

    raise ValueError(f"Unsupported layout type in DSL: {layout_kind!r}")


def load_dsl_file(path: str | Path) -> Scene:
    """Load and compile a YAML DSL file from disk into a :class:`Scene`."""
    return parse_dsl(Path(path).read_text(encoding="utf-8"))


def parse_reaction_line(
    line: str,
    *,
    theme: StyleTheme | None = None,
    title: str | None = None,
) -> Scene:
    """Parse a concise one-line SMILES reaction equation into a :class:`Scene`.

    Syntax::

        <SMILES1> + <SMILES2> -> <SMILES3> + <SMILES4> [reagent_above | reagent_below]

    Supports ``->``, ``<=>``, ``<->``, and ``=>`` arrows.

    Args:
        line: Single-line reaction equation string.
        theme: Optional :class:`StyleTheme`.
        title: Optional scheme title.

    Returns:
        Compiled :class:`Scene`.
    """
    above = ""
    below = ""
    cond_match = re.search(r"\[([^\]]+)\]\s*$", line)
    body = line
    if cond_match:
        body = line[: cond_match.start()].strip()
        cond_parts = [p.strip() for p in cond_match.group(1).split("|")]
        above = cond_parts[0] if len(cond_parts) >= 1 else ""
        below = cond_parts[1] if len(cond_parts) >= 2 else ""

    arrow_match = re.search(r"\s*(<=>|<->|=>|->)\s*", body)
    if not arrow_match:
        raise ValueError(f"No reaction arrow ('->', '<=>', '<->', '=>') found in {line!r}")

    arrow_tok = arrow_match.group(1)
    lhs_str = body[: arrow_match.start()].strip()
    rhs_str = body[arrow_match.end() :].strip()

    def _split_species(side: str) -> list[str]:
        parts: list[str] = []
        buf: list[str] = []
        depth = 0
        for ch in side:
            if ch == "[":
                depth += 1
                buf.append(ch)
            elif ch == "]":
                depth = max(0, depth - 1)
                buf.append(ch)
            elif ch == "+" and depth == 0:
                part = "".join(buf).strip()
                if part:
                    parts.append(part)
                buf = []
            else:
                buf.append(ch)
        tail = "".join(buf).strip()
        if tail:
            parts.append(tail)
        return parts

    lhs_parts = _split_species(lhs_str)
    rhs_parts = _split_species(rhs_str)
    if not lhs_parts or not rhs_parts:
        raise ValueError(
            f"Reaction line must contain at least one reactant and one product: {line!r}"
        )
    lhs_mols = [
        Molecule.from_smiles(s, name=f"r{i}")
        for i, s in enumerate(lhs_parts)
    ]
    rhs_mols = [
        Molecule.from_smiles(s, name=f"p{i}")
        for i, s in enumerate(rhs_parts)
    ]

    layout = LinearLayout(theme=theme, title=title)
    layout.add_step(SpeciesGroup(id="reactants", molecules=lhs_mols))
    layout.add_step(
        SpeciesGroup(id="products", molecules=rhs_mols),
        arrow=ReactionArrow(_ARROW_TOKEN_MAP[arrow_tok], above=above, below=below),  # type: ignore[arg-type]
    )
    return layout.build()
