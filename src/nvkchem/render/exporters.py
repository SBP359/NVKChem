"""Export helpers for SVG, high-DPI PNG, and vector PDF output.

Supports ``cairosvg`` as the primary raster/PDF converter when installed, with
automatic CLI fallback to ``rsvg-convert`` or ``inkscape`` when available.
"""

from __future__ import annotations

from pathlib import Path
import shutil
import subprocess
import tempfile

from nvkchem.core.primitives import Scene
from nvkchem.render.svg_backend import render_svg


def export_svg(scene: Scene, path: str | Path) -> Path:
    """Write a :class:`Scene` to a crisp UTF-8 SVG file.

    Args:
        scene: Compiled :class:`Scene`.
        path: Destination ``.svg`` file path.

    Returns:
        Resolved :class:`Path` of the written SVG file.
    """
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render_svg(scene), encoding="utf-8")
    return out.resolve()


def export_png(scene: Scene, path: str | Path, *, dpi: int = 300) -> Path:
    """Export a :class:`Scene` to a high-DPI PNG image.

    Args:
        scene: Compiled :class:`Scene`.
        path: Destination ``.png`` file path.
        dpi: Target resolution in dots per inch (default ``300``).

    Returns:
        Resolved :class:`Path` of the written PNG file.

    Raises:
        RuntimeError: If neither ``cairosvg``, ``rsvg-convert``, nor ``inkscape``
            is installed in the current environment.
    """
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    svg_text = render_svg(scene)
    scale = dpi / 96.0

    try:
        import cairosvg  # type: ignore[import-not-found]

        cairosvg.svg2png(bytestring=svg_text.encode("utf-8"), write_to=str(out), scale=scale)
        return out.resolve()
    except ImportError:
        pass

    rsvg = shutil.which("rsvg-convert")
    if rsvg:
        subprocess.run(
            [rsvg, "--zoom", f"{scale:.3f}", "-f", "png", "-o", str(out)],
            input=svg_text.encode("utf-8"),
            check=True,
        )
        return out.resolve()

    inkscape = shutil.which("inkscape")
    if inkscape:
        with tempfile.NamedTemporaryFile(suffix=".svg", delete=False) as tmp:
            tmp.write(svg_text.encode("utf-8"))
            tmp_path = Path(tmp.name)
        try:
            subprocess.run(
                [inkscape, str(tmp_path), f"--export-dpi={dpi}", f"--export-filename={out}"],
                check=True,
            )
            return out.resolve()
        finally:
            tmp_path.unlink(missing_ok=True)

    raise RuntimeError(
        "PNG export requires 'cairosvg' (pip install nvkchem[export]), "
        "'rsvg-convert', or 'inkscape'."
    )


def export_pdf(scene: Scene, path: str | Path) -> Path:
    """Export a :class:`Scene` to a crisp vector PDF document.

    Args:
        scene: Compiled :class:`Scene`.
        path: Destination ``.pdf`` file path.

    Returns:
        Resolved :class:`Path` of the written PDF file.

    Raises:
        RuntimeError: If no supported SVG-to-PDF backend is installed.
    """
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    svg_text = render_svg(scene)

    try:
        import cairosvg  # type: ignore[import-not-found]

        cairosvg.svg2pdf(bytestring=svg_text.encode("utf-8"), write_to=str(out))
        return out.resolve()
    except ImportError:
        pass

    rsvg = shutil.which("rsvg-convert")
    if rsvg:
        subprocess.run(
            [rsvg, "-f", "pdf", "-o", str(out)],
            input=svg_text.encode("utf-8"),
            check=True,
        )
        return out.resolve()

    inkscape = shutil.which("inkscape")
    if inkscape:
        with tempfile.NamedTemporaryFile(suffix=".svg", delete=False) as tmp:
            tmp.write(svg_text.encode("utf-8"))
            tmp_path = Path(tmp.name)
        try:
            subprocess.run(
                [inkscape, str(tmp_path), f"--export-filename={out}"],
                check=True,
            )
            return out.resolve()
        finally:
            tmp_path.unlink(missing_ok=True)

    raise RuntimeError(
        "PDF export requires 'cairosvg' (pip install nvkchem[export]), "
        "'rsvg-convert', or 'inkscape'."
    )
