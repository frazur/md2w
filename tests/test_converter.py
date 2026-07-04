"""Tests for the Converter pipeline orchestrator."""

from __future__ import annotations

from pathlib import Path

import pytest

from md2w.config import ConversionOptions
from md2w.converter import Converter


@pytest.fixture
def patched_pipeline(monkeypatch: pytest.MonkeyPatch):
    """Patch pandoc, mmdc and docx insertion; record what the pipeline does."""
    calls: dict[str, object] = {}

    def fake_render(self, code, out_dir):  # noqa: ANN001
        out_dir.mkdir(parents=True, exist_ok=True)
        image = out_dir / "diagram.png"
        image.write_bytes(b"PNG")
        calls.setdefault("rendered", []).append(code.strip())  # type: ignore[union-attr]
        return image

    def fake_pandoc(markdown, output_path, options):  # noqa: ANN001
        output_path.write_bytes(b"DOCX")
        calls["pandoc_markdown"] = markdown
        return output_path

    def fake_insert(docx_path, mapping, width_inches, output_path):  # noqa: ANN001
        calls["inserted"] = dict(mapping)
        calls["width"] = width_inches
        Path(output_path).write_bytes(b"FINAL")
        return output_path

    monkeypatch.setattr(
        "md2w.renderers.mermaid.MermaidRenderer.render", fake_render
    )
    monkeypatch.setattr("md2w.converter.convert_markdown_to_docx", fake_pandoc)
    monkeypatch.setattr("md2w.converter.insert_images", fake_insert)
    return calls


def test_convert_text_with_mermaid(
    patched_pipeline, sample_markdown: str, tmp_path: Path
) -> None:
    output = tmp_path / "out.docx"
    Converter(ConversionOptions(), discover_plugins=False).convert_text(
        sample_markdown, output
    )

    # A diagram was rendered.
    assert patched_pipeline["rendered"] == ["graph TD; A-->B;"]
    # The mermaid source was stripped before pandoc.
    assert "graph TD; A-->B;" not in patched_pipeline["pandoc_markdown"]
    # An image was inserted and the file written.
    assert len(patched_pipeline["inserted"]) == 1
    assert output.read_bytes() == b"FINAL"


def test_convert_text_without_diagrams(patched_pipeline, tmp_path: Path) -> None:
    output = tmp_path / "out.docx"
    Converter(ConversionOptions(), discover_plugins=False).convert_text(
        "# Just text\n\nNo diagrams here.\n", output
    )

    # No insertion path taken; pandoc output copied straight through.
    assert "inserted" not in patched_pipeline
    assert output.read_bytes() == b"DOCX"


def test_convert_file_reads_input(
    patched_pipeline, sample_markdown: str, tmp_path: Path
) -> None:
    src = tmp_path / "in.md"
    src.write_text(sample_markdown, encoding="utf-8")
    output = tmp_path / "out.docx"

    result = Converter(discover_plugins=False).convert_file(src, output)
    assert result == output
    assert output.exists()


def test_convert_file_missing_input_raises(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        Converter(discover_plugins=False).convert_file(
            tmp_path / "nope.md", tmp_path / "out.docx"
        )


def test_options_propagate_to_inserter(
    patched_pipeline, sample_markdown: str, tmp_path: Path
) -> None:
    options = ConversionOptions(image_width_inches=4.5)
    Converter(options, discover_plugins=False).convert_text(
        sample_markdown, tmp_path / "out.docx"
    )
    assert patched_pipeline["width"] == 4.5
