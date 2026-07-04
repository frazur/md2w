"""Tests for external tool detection."""

from __future__ import annotations

from pathlib import Path

import pytest

from md2w import tools
from md2w.errors import ToolNotFoundError


def test_find_tool_returns_path(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(tools.shutil, "which", lambda name: f"/usr/bin/{name}")
    assert tools.find_tool("pandoc") == "/usr/bin/pandoc"


def test_find_tool_missing_raises_with_hint(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(tools.shutil, "which", lambda name: None)
    with pytest.raises(ToolNotFoundError) as exc_info:
        tools.find_tool("mmdc")
    assert exc_info.value.tool == "mmdc"
    assert "mermaid-cli" in exc_info.value.install_hint


def test_find_tool_override_absolute_path(tmp_path: Path) -> None:
    exe = tmp_path / "mmdc.cmd"
    exe.write_text("echo", encoding="utf-8")
    assert tools.find_tool("mmdc", override=str(exe)) == str(exe)


def test_find_tool_override_command_on_path(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        tools.shutil, "which", lambda name: "/opt/mmdc.CMD" if name == "mmdc.CMD" else None
    )
    assert tools.find_tool("mmdc", override="mmdc.CMD") == "/opt/mmdc.CMD"


def test_find_tool_override_missing_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(tools.shutil, "which", lambda name: None)
    with pytest.raises(ToolNotFoundError) as exc_info:
        tools.find_tool("mmdc", override="/nope/mmdc.cmd")
    assert "/nope/mmdc.cmd" in str(exc_info.value)


def test_ensure_tools_checks_all(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[str] = []

    def fake_which(name: str) -> str | None:
        seen.append(name)
        return None if name == "mmdc" else f"/usr/bin/{name}"

    monkeypatch.setattr(tools.shutil, "which", fake_which)
    with pytest.raises(ToolNotFoundError):
        tools.ensure_tools("pandoc", "mmdc")
    assert "pandoc" in seen
