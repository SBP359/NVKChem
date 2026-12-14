"""Single-source runtime version resolution for ``nvkchem``."""

from __future__ import annotations

from importlib.metadata import PackageNotFoundError, version as _pkg_version

_FALLBACK_VERSION = "1.0.7"


def get_version() -> str:
    """Return the installed ``nvkchem`` package version synchronized with ``pyproject.toml``."""
    try:
        return _pkg_version("nvkchem")
    except PackageNotFoundError:
        return _FALLBACK_VERSION


__version__ = get_version()
