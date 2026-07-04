"""Loading of md2w settings from a TOML config file.

A config file lets users pin the location of external tools (``pandoc``, ``mmdc``)
and default conversion options, which is especially useful when a tool was
installed to a directory that is not on ``PATH`` (e.g. a pnpm/npm global bin).

Example ``md2w.toml``::

    [tools]
    mmdc = "C:/Users/me/AppData/Local/pnpm/bin/mmdc.CMD"
    pandoc = "C:/Program Files/Pandoc/pandoc.exe"

    [defaults]
    theme = "forest"
    scale = 3.0
    format = "png"
    background = "white"
    image_width_inches = 6.0
    reference_doc = "template.docx"

Discovery order (first match wins):

1. An explicit path passed to :func:`load_settings` (e.g. from ``--config``).
2. The ``MD2W_CONFIG`` environment variable.
3. ``md2w.toml`` or ``.md2w.toml`` in the current working directory.
4. A per-user config file:
   ``%APPDATA%/md2w/config.toml`` on Windows, otherwise
   ``~/.config/md2w/config.toml``.
"""

from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

ENV_VAR = "MD2W_CONFIG"
CWD_FILENAMES = ("md2w.toml", ".md2w.toml")
USER_CONFIG_FILENAME = "config.toml"
APP_DIR_NAME = "md2w"

_KNOWN_TOOLS = ("pandoc", "mmdc")


@dataclass(frozen=True, slots=True)
class Settings:
    """Resolved settings loaded from a config file.

    Attributes:
        tool_paths: Mapping of tool name -> configured path (only known tools).
        defaults: Default conversion options declared in the file.
        source: The config file that was loaded, or ``None`` if none was found.
    """

    tool_paths: dict[str, str] = field(default_factory=dict)
    defaults: dict[str, Any] = field(default_factory=dict)
    source: Path | None = None


def _user_config_path() -> Path:
    """Return the per-user config file path for the current platform."""
    if os.name == "nt":
        base = os.environ.get("APPDATA")
        root = Path(base) if base else Path.home() / "AppData" / "Roaming"
    else:
        base = os.environ.get("XDG_CONFIG_HOME")
        root = Path(base) if base else Path.home() / ".config"
    return root / APP_DIR_NAME / USER_CONFIG_FILENAME


def discover_config_path(
    explicit: Path | None = None,
    *,
    start_dir: Path | None = None,
) -> Path | None:
    """Locate a config file using the documented discovery order.

    Args:
        explicit: A path provided directly by the caller (e.g. ``--config``).
        start_dir: Directory to search for project-local config files.
            Defaults to the current working directory.

    Returns:
        The first existing config file found, or ``None``.
    """
    if explicit is not None:
        return explicit

    env_value = os.environ.get(ENV_VAR)
    if env_value:
        candidate = Path(env_value).expanduser()
        if candidate.is_file():
            return candidate

    search_dir = start_dir or Path.cwd()
    for name in CWD_FILENAMES:
        candidate = search_dir / name
        if candidate.is_file():
            return candidate

    user_config = _user_config_path()
    if user_config.is_file():
        return user_config

    return None


def load_settings(
    explicit: Path | None = None,
    *,
    start_dir: Path | None = None,
) -> Settings:
    """Discover and parse a config file into :class:`Settings`.

    Args:
        explicit: A config path provided directly by the caller.
        start_dir: Directory to search for project-local config files.

    Returns:
        A :class:`Settings` instance. If no config file is found, an empty
        :class:`Settings` (with ``source=None``) is returned.

    Raises:
        FileNotFoundError: If ``explicit`` is given but does not exist.
        ValueError: If the config file is not valid TOML or has the wrong shape.
    """
    path = discover_config_path(explicit, start_dir=start_dir)
    if path is None:
        return Settings()
    if not path.is_file():
        raise FileNotFoundError(f"Config file not found: {path}")

    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as exc:
        raise ValueError(f"Invalid TOML in config file {path}: {exc}") from exc

    tools_section = data.get("tools", {})
    if not isinstance(tools_section, dict):
        raise ValueError(f"[tools] in {path} must be a table.")
    tool_paths = {
        name: str(tools_section[name])
        for name in _KNOWN_TOOLS
        if name in tools_section and tools_section[name]
    }

    defaults_section = data.get("defaults", {})
    if not isinstance(defaults_section, dict):
        raise ValueError(f"[defaults] in {path} must be a table.")

    return Settings(tool_paths=tool_paths, defaults=dict(defaults_section), source=path)
