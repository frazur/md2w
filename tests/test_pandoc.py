"""Tests for the pandoc runner wrapper."""

from __future__ import annotations

from pathlib import Path

import pytest

from md2w import pandoc
from md2w.config import ConversionOptions
from md2w.errors import ConversionError, ToolNotFoundError
from md2w.pandoc import runner


def test_convert_success(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(runner, "find_tool", lambda name, override=None: "/usr/bin/pandoc")

    captured: dict[str, object] = {}

    def fake_convert_text(text, to, format, outputfile, extra_args):  # noqa: ANN001, A002
        captured["extra_args"] = extra_args
        Path(outputfile).write_bytes(b"DOCX")

    monkeypatch.setattr(runner.pypandoc, "convert_text", fake_convert_text)

    out = tmp_path / "out.docx"
    result = pandoc.convert_markdown_to_docx("# Hi\n", out, ConversionOptions())
    assert result == out
    assert out.read_bytes() == b"DOCX"
    assert captured["extra_args"] == []


def test_input_format_allows_lists_without_blankline(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(runner, "find_tool", lambda name, override=None: "/usr/bin/pandoc")

    captured: dict[str, object] = {}

    def fake_convert_text(text, to, format, outputfile, extra_args):  # noqa: ANN001, A002
        captured["format"] = format
        Path(outputfile).write_bytes(b"DOCX")

    monkeypatch.setattr(runner.pypandoc, "convert_text", fake_convert_text)

    pandoc.convert_markdown_to_docx("# Hi\n", tmp_path / "out.docx", ConversionOptions())
    assert captured["format"] == "markdown+lists_without_preceding_blankline"


def test_reference_doc_added(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(runner, "find_tool", lambda name, override=None: "/usr/bin/pandoc")
    ref = tmp_path / "ref.docx"
    ref.write_bytes(b"ref")

    captured: dict[str, object] = {}

    def fake_convert_text(text, to, format, outputfile, extra_args):  # noqa: ANN001, A002
        captured["extra_args"] = extra_args
        Path(outputfile).write_bytes(b"DOCX")

    monkeypatch.setattr(runner.pypandoc, "convert_text", fake_convert_text)

    options = ConversionOptions(reference_doc=ref)
    pandoc.convert_markdown_to_docx("# Hi\n", tmp_path / "out.docx", options)
    assert any("--reference-doc=" in arg for arg in captured["extra_args"])  # type: ignore[arg-type]


def test_missing_tool_propagates(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    def fake_find(name: str, override: str | None = None) -> str:
        raise ToolNotFoundError("pandoc", "install pandoc")

    monkeypatch.setattr(runner, "find_tool", fake_find)
    with pytest.raises(ToolNotFoundError):
        pandoc.convert_markdown_to_docx("# Hi\n", tmp_path / "out.docx")


def test_pandoc_failure_wrapped(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(runner, "find_tool", lambda name, override=None: "/usr/bin/pandoc")

    def fake_convert_text(*args, **kwargs):  # noqa: ANN002, ANN003
        raise RuntimeError("pandoc exploded")

    monkeypatch.setattr(runner.pypandoc, "convert_text", fake_convert_text)
    with pytest.raises(ConversionError, match="pandoc exploded"):
        pandoc.convert_markdown_to_docx("# Hi\n", tmp_path / "out.docx")


def test_missing_output_raises(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(runner, "find_tool", lambda name, override=None: "/usr/bin/pandoc")
    monkeypatch.setattr(
        runner.pypandoc, "convert_text", lambda *a, **k: None
    )
    with pytest.raises(ConversionError, match="no output file"):
        pandoc.convert_markdown_to_docx("# Hi\n", tmp_path / "out.docx")


def test_reverse_convert_success(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(runner, "find_tool", lambda name, override=None: "/usr/bin/pandoc")

    captured: dict[str, object] = {}

    def fake_convert_file(source, to, format, outputfile, extra_args):  # noqa: ANN001, A002
        captured["to"] = to
        captured["format"] = format
        captured["extra_args"] = extra_args
        Path(outputfile).write_text("# Hi\n", encoding="utf-8")

    monkeypatch.setattr(runner.pypandoc, "convert_file", fake_convert_file)

    src = tmp_path / "in.docx"
    src.write_bytes(b"DOCX")
    out = tmp_path / "out.md"
    result = pandoc.convert_docx_to_markdown(src, out, ConversionOptions())
    assert result == out
    assert out.read_text(encoding="utf-8") == "# Hi\n"
    assert captured["to"] == "gfm"
    assert captured["format"] == "docx"


def test_reverse_extract_media_added(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(runner, "find_tool", lambda name, override=None: "/usr/bin/pandoc")

    captured: dict[str, object] = {}

    def fake_convert_file(source, to, format, outputfile, extra_args):  # noqa: ANN001, A002
        captured["extra_args"] = extra_args
        Path(outputfile).write_text("# Hi\n", encoding="utf-8")

    monkeypatch.setattr(runner.pypandoc, "convert_file", fake_convert_file)

    src = tmp_path / "in.docx"
    src.write_bytes(b"DOCX")
    pandoc.convert_docx_to_markdown(src, tmp_path / "out.md")
    assert any("--extract-media=" in arg for arg in captured["extra_args"])  # type: ignore[arg-type]


def test_reverse_missing_tool_propagates(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    def fake_find(name: str, override: str | None = None) -> str:
        raise ToolNotFoundError("pandoc", "install pandoc")

    monkeypatch.setattr(runner, "find_tool", fake_find)
    src = tmp_path / "in.docx"
    src.write_bytes(b"DOCX")
    with pytest.raises(ToolNotFoundError):
        pandoc.convert_docx_to_markdown(src, tmp_path / "out.md")


def test_reverse_pandoc_failure_wrapped(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(runner, "find_tool", lambda name, override=None: "/usr/bin/pandoc")

    def fake_convert_file(*args, **kwargs):  # noqa: ANN002, ANN003
        raise RuntimeError("pandoc exploded")

    monkeypatch.setattr(runner.pypandoc, "convert_file", fake_convert_file)
    src = tmp_path / "in.docx"
    src.write_bytes(b"DOCX")
    with pytest.raises(ConversionError, match="pandoc exploded"):
        pandoc.convert_docx_to_markdown(src, tmp_path / "out.md")


def test_reverse_missing_output_raises(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(runner, "find_tool", lambda name, override=None: "/usr/bin/pandoc")
    monkeypatch.setattr(runner.pypandoc, "convert_file", lambda *a, **k: None)
    src = tmp_path / "in.docx"
    src.write_bytes(b"DOCX")
    with pytest.raises(ConversionError, match="no output file"):
        pandoc.convert_docx_to_markdown(src, tmp_path / "out.md")
