"""Tests for the renderer registry and the Mermaid renderer."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from md2w.config import ConversionOptions
from md2w.errors import RenderError, ToolNotFoundError
from md2w.renderers import base
from md2w.renderers.base import DiagramRenderer, get_renderer, register_renderer
from md2w.renderers.mermaid import MermaidRenderer


class DummyRenderer(DiagramRenderer):
    language = "dummy"

    def render(self, code: str, out_dir: Path) -> Path:  # pragma: no cover - unused
        return out_dir / "x.png"


def test_register_and_get_renderer() -> None:
    register_renderer(DummyRenderer)
    renderer = get_renderer("dummy")
    assert isinstance(renderer, DummyRenderer)


def test_get_renderer_case_insensitive() -> None:
    register_renderer(DummyRenderer)
    assert get_renderer("DUMMY") is not None


def test_register_requires_language() -> None:
    class NoLang(DiagramRenderer):
        language = ""

        def render(self, code: str, out_dir: Path) -> Path:  # pragma: no cover
            return out_dir

    with pytest.raises(ValueError):
        register_renderer(NoLang)


def test_mermaid_is_registered_by_default() -> None:
    assert get_renderer("mermaid") is not None


def test_mermaid_with_options_returns_configured_instance() -> None:
    options = ConversionOptions(mermaid_theme="dark", image_format="svg")
    renderer = MermaidRenderer().with_options(options)
    assert isinstance(renderer, MermaidRenderer)
    assert renderer.options.mermaid_theme == "dark"


def test_mermaid_render_success(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(
        "md2w.renderers.mermaid.find_tool", lambda name, override=None: "/usr/bin/mmdc"
    )

    def fake_run(command, capture_output, text, check):  # noqa: ANN001
        # Simulate mmdc writing the output file.
        out_index = command.index("--output") + 1
        Path(command[out_index]).write_bytes(b"PNGDATA")
        return subprocess.CompletedProcess(command, 0, stdout="", stderr="")

    monkeypatch.setattr("md2w.renderers.mermaid.subprocess.run", fake_run)

    renderer = MermaidRenderer(ConversionOptions())
    result = renderer.render("graph TD; A-->B;", tmp_path / "d")
    assert result.exists()
    assert result.suffix == ".png"


def test_mermaid_render_failure_raises(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(
        "md2w.renderers.mermaid.find_tool", lambda name, override=None: "/usr/bin/mmdc"
    )

    def fake_run(command, capture_output, text, check):  # noqa: ANN001
        return subprocess.CompletedProcess(command, 1, stdout="", stderr="boom")

    monkeypatch.setattr("md2w.renderers.mermaid.subprocess.run", fake_run)

    renderer = MermaidRenderer(ConversionOptions())
    with pytest.raises(RenderError, match="boom"):
        renderer.render("bad", tmp_path / "d")


def test_mermaid_render_missing_output_raises(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(
        "md2w.renderers.mermaid.find_tool", lambda name, override=None: "/usr/bin/mmdc"
    )

    def fake_run(command, capture_output, text, check):  # noqa: ANN001
        return subprocess.CompletedProcess(command, 0, stdout="", stderr="")

    monkeypatch.setattr("md2w.renderers.mermaid.subprocess.run", fake_run)

    renderer = MermaidRenderer(ConversionOptions())
    with pytest.raises(RenderError, match="no output file"):
        renderer.render("graph", tmp_path / "d")


def test_mermaid_render_missing_tool_raises(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    def fake_find(name: str, override: str | None = None) -> str:
        raise ToolNotFoundError(name, "install mmdc")

    monkeypatch.setattr("md2w.renderers.mermaid.find_tool", fake_find)
    renderer = MermaidRenderer(ConversionOptions())
    with pytest.raises(ToolNotFoundError):
        renderer.render("graph", tmp_path / "d")


def test_clear_registry_empties() -> None:
    register_renderer(DummyRenderer)
    base.clear_registry()
    assert get_renderer("dummy") is None
    assert get_renderer("mermaid") is None
