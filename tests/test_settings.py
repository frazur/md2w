"""Tests for the TOML config-file loader."""

from __future__ import annotations

from pathlib import Path

import pytest

from md2w import settings as settings_mod
from md2w.settings import ENV_VAR, discover_config_path, load_settings


def _write(path: Path, text: str) -> Path:
    path.write_text(text, encoding="utf-8")
    return path


def test_load_settings_no_file_returns_empty(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.delenv(ENV_VAR, raising=False)
    # Point the user-config lookup at an empty dir so discovery finds nothing.
    monkeypatch.setattr(settings_mod, "_user_config_path", lambda: tmp_path / "none.toml")
    result = load_settings(start_dir=tmp_path)
    assert result.source is None
    assert result.tool_paths == {}
    assert result.defaults == {}


def test_load_settings_reads_tools_and_defaults(tmp_path: Path) -> None:
    cfg = _write(
        tmp_path / "md2w.toml",
        """
        [tools]
        mmdc = "C:/tools/mmdc.CMD"
        pandoc = "pandoc"

        [defaults]
        theme = "forest"
        scale = 3.0
        format = "svg"
        """,
    )
    result = load_settings(cfg)
    assert result.source == cfg
    assert result.tool_paths == {"mmdc": "C:/tools/mmdc.CMD", "pandoc": "pandoc"}
    assert result.defaults["theme"] == "forest"
    assert result.defaults["scale"] == 3.0
    assert result.defaults["format"] == "svg"


def test_discover_prefers_explicit(tmp_path: Path) -> None:
    explicit = _write(tmp_path / "custom.toml", "[tools]\n")
    assert discover_config_path(explicit, start_dir=tmp_path) == explicit


def test_discover_uses_env_var(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    cfg = _write(tmp_path / "fromenv.toml", "[tools]\n")
    monkeypatch.setenv(ENV_VAR, str(cfg))
    monkeypatch.setattr(settings_mod, "_user_config_path", lambda: tmp_path / "none.toml")
    assert discover_config_path(start_dir=tmp_path / "empty") == cfg


def test_discover_finds_cwd_file(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.delenv(ENV_VAR, raising=False)
    cfg = _write(tmp_path / ".md2w.toml", "[tools]\n")
    monkeypatch.setattr(settings_mod, "_user_config_path", lambda: tmp_path / "none.toml")
    assert discover_config_path(start_dir=tmp_path) == cfg


def test_invalid_toml_raises(tmp_path: Path) -> None:
    cfg = _write(tmp_path / "md2w.toml", "this is = = not toml")
    with pytest.raises(ValueError):
        load_settings(cfg)


def test_tools_section_must_be_table(tmp_path: Path) -> None:
    cfg = _write(tmp_path / "md2w.toml", 'tools = "oops"\n')
    with pytest.raises(ValueError):
        load_settings(cfg)


def test_ignores_unknown_tools(tmp_path: Path) -> None:
    cfg = _write(
        tmp_path / "md2w.toml",
        '[tools]\nplantuml = "puml"\nmmdc = "mmdc"\n',
    )
    result = load_settings(cfg)
    assert result.tool_paths == {"mmdc": "mmdc"}
