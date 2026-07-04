"""Tests for the python-docx image inserter."""

from __future__ import annotations

from pathlib import Path

from docx import Document

from md2w.docx.image_inserter import insert_images


def _make_docx(paragraphs: list[str], path: Path) -> Path:
    document = Document()
    for text in paragraphs:
        document.add_paragraph(text)
    document.save(str(path))
    return path


def test_replaces_placeholder_with_image(tmp_path: Path, fake_image: Path) -> None:
    token = "MD2WPLACEHOLDERabc123"
    docx_path = _make_docx(["Intro", token, "Outro"], tmp_path / "in.docx")

    out = insert_images(
        docx_path,
        {token: fake_image},
        width_inches=6.0,
        output_path=tmp_path / "out.docx",
    )

    document = Document(str(out))
    # The placeholder text is gone.
    texts = [p.text for p in document.paragraphs]
    assert token not in texts
    assert "Intro" in texts
    assert "Outro" in texts
    # Exactly one inline image is present.
    assert len(document.inline_shapes) == 1


def test_ignores_unknown_paragraphs(tmp_path: Path, fake_image: Path) -> None:
    docx_path = _make_docx(["Just text"], tmp_path / "in.docx")
    out = insert_images(docx_path, {"MD2WPLACEHOLDERnope": fake_image})
    document = Document(str(out))
    assert len(document.inline_shapes) == 0
    assert document.paragraphs[0].text == "Just text"


def test_defaults_to_overwriting_input(tmp_path: Path, fake_image: Path) -> None:
    token = "MD2WPLACEHOLDERxyz"
    docx_path = _make_docx([token], tmp_path / "in.docx")
    out = insert_images(docx_path, {token: fake_image})
    assert out == docx_path
    document = Document(str(out))
    assert len(document.inline_shapes) == 1
