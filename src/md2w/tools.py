"""Detection of external command-line tools required by md2w."""

from __future__ import annotations

import shutil
from pathlib import Path

from md2w.errors import ToolNotFoundError

# Human-readable install instructions per known tool.
INSTALL_HINTS: dict[str, str] = {
    "pandoc": "Install pandoc from https://pandoc.org/installing.html",
    "mmdc": (
        "Install mermaid-cli with: npm install -g @mermaid-js/mermaid-cli"
    ),
}


def find_tool(name: str, override: str | None = None) -> str:
    """Return the absolute path to an executable.

    Resolution order:

    1. ``override`` if provided: treated first as an absolute/relative path to an
       existing file, then as a command name resolved on PATH.
    2. ``name`` resolved on PATH.

    Args:
        name: The default executable name (e.g. "pandoc").
        override: An explicit path or command name that takes precedence, e.g.
            one supplied via a config file. ``None`` falls back to PATH lookup.

    Returns:
        The resolved path to the executable.

    Raises:
        ToolNotFoundError: If the executable cannot be resolved.
    """
    hint = INSTALL_HINTS.get(name, "Please install it and ensure it is on your PATH.")

    if override:
        candidate = Path(override).expanduser()
        if candidate.is_file():
            return str(candidate)
        resolved = shutil.which(override)
        if resolved is not None:
            return resolved
        raise ToolNotFoundError(
            name,
            f"Configured path for {name!r} ({override!r}) does not exist "
            f"and is not on PATH. {hint}",
        )

    path = shutil.which(name)
    if path is None:
        raise ToolNotFoundError(name, hint)
    return path


def ensure_tools(*names: str) -> None:
    """Verify that all given executables are available on PATH.

    Args:
        *names: Executable names to check.

    Raises:
        ToolNotFoundError: For the first tool that is missing.
    """
    for name in names:
        find_tool(name)
