"""Tests for the Typer CLI."""

from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from md2w import __version__
from md2w.cli import app
from md2w.errors import ToolNotFoundError

runner = CliRunner()


def test_version() -> None:
    result = runner.invoke(app, ["--version"])
    assert result.exit_code == 0
    assert __version__ in result.stdout


def test_convert_invokes_converter(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    src = tmp_path / "in.md"
    src.write_text("# Hi\n", encoding="utf-8")
    out = tmp_path / "out.docx"

    captured: dict[str, object] = {}

    def fake_convert_file(self, input_path, output_path):  # noqa: ANN001
        captured["input"] = Path(input_path)
        captured["output"] = Path(output_path)
        Path(output_path).write_bytes(b"DOCX")
        return Path(output_path)

    monkeypatch.setattr("md2w.cli.Converter.convert_file", fake_convert_file)

    result = runner.invoke(app, [str(src), str(out)])
    assert result.exit_code == 0, result.stdout
    assert captured["input"] == src
    assert captured["output"] == out


def test_convert_passes_options(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    src = tmp_path / "in.md"
    src.write_text("# Hi\n", encoding="utf-8")
    out = tmp_path / "out.docx"

    captured: dict[str, object] = {}

    def fake_init(self, options=None, *, discover_plugins=True):  # noqa: ANN001
        captured["options"] = options

    monkeypatch.setattr("md2w.cli.Converter.__init__", fake_init)
    monkeypatch.setattr(
        "md2w.cli.Converter.convert_file",
        lambda self, i, o: Path(o).write_bytes(b"x"),
    )

    result = runner.invoke(
        app,
        [str(src), str(out), "--theme", "dark", "--format", "svg", "--scale", "3"],
    )
    assert result.exit_code == 0, result.stdout
    options = captured["options"]
    assert options.mermaid_theme == "dark"
    assert options.image_format == "svg"
    assert options.mermaid_scale == 3.0


def test_config_file_supplies_tool_paths_and_defaults(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    src = tmp_path / "in.md"
    src.write_text("# Hi\n", encoding="utf-8")
    out = tmp_path / "out.docx"
    cfg = tmp_path / "md2w.toml"
    cfg.write_text(
        '[tools]\nmmdc = "C:/tools/mmdc.CMD"\npandoc = "C:/tools/pandoc.exe"\n'
        '[defaults]\ntheme = "forest"\n',
        encoding="utf-8",
    )

    captured: dict[str, object] = {}

    def fake_init(self, options=None, *, discover_plugins=True):  # noqa: ANN001
        captured["options"] = options

    monkeypatch.setattr("md2w.cli.Converter.__init__", fake_init)
    monkeypatch.setattr(
        "md2w.cli.Converter.convert_file",
        lambda self, i, o: Path(o).write_bytes(b"x"),
    )

    result = runner.invoke(app, [str(src), str(out), "--config", str(cfg)])
    assert result.exit_code == 0, result.stdout
    options = captured["options"]
    assert options.mmdc_path == "C:/tools/mmdc.CMD"
    assert options.pandoc_path == "C:/tools/pandoc.exe"
    assert options.mermaid_theme == "forest"


def test_cli_option_overrides_config_default(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    src = tmp_path / "in.md"
    src.write_text("# Hi\n", encoding="utf-8")
    out = tmp_path / "out.docx"
    cfg = tmp_path / "md2w.toml"
    cfg.write_text('[defaults]\ntheme = "forest"\n', encoding="utf-8")

    captured: dict[str, object] = {}

    def fake_init(self, options=None, *, discover_plugins=True):  # noqa: ANN001
        captured["options"] = options

    monkeypatch.setattr("md2w.cli.Converter.__init__", fake_init)
    monkeypatch.setattr(
        "md2w.cli.Converter.convert_file",
        lambda self, i, o: Path(o).write_bytes(b"x"),
    )

    result = runner.invoke(
        app, [str(src), str(out), "--config", str(cfg), "--theme", "dark", "--mmdc", "X"]
    )
    assert result.exit_code == 0, result.stdout
    options = captured["options"]
    assert options.mermaid_theme == "dark"
    assert options.mmdc_path == "X"


def test_convert_reports_tool_error(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    src = tmp_path / "in.md"
    src.write_text("# Hi\n", encoding="utf-8")
    out = tmp_path / "out.docx"

    def fake_convert_file(self, i, o):  # noqa: ANN001
        raise ToolNotFoundError("pandoc", "install pandoc")

    monkeypatch.setattr("md2w.cli.Converter.convert_file", fake_convert_file)

    result = runner.invoke(app, [str(src), str(out)])
    assert result.exit_code == 1
    assert "pandoc" in (result.stderr + result.stdout)


def test_missing_input_file_errors(tmp_path: Path) -> None:
    result = runner.invoke(app, [str(tmp_path / "nope.md"), str(tmp_path / "o.docx")])
    assert result.exit_code != 0

