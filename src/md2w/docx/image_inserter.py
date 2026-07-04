"""Replace placeholder paragraphs in a .docx with rendered diagram images."""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.document import Document as DocumentType
from docx.shared import Inches
from docx.text.paragraph import Paragraph


def _clear_paragraph(paragraph: Paragraph) -> None:
    """Remove all runs from a paragraph, leaving it empty."""
    for run in list(paragraph.runs):
        run._element.getparent().remove(run._element)


def _insert_image(paragraph: Paragraph, image_path: Path, width_inches: float | None) -> None:
    """Replace a paragraph's content with an image run."""
    _clear_paragraph(paragraph)
    run = paragraph.add_run()
    if width_inches is not None:
        run.add_picture(str(image_path), width=Inches(width_inches))
    else:
        run.add_picture(str(image_path))


def insert_images(
    docx_path: Path,
    placeholder_to_image: dict[str, Path],
    width_inches: float | None = None,
    output_path: Path | None = None,
) -> Path:
    """Swap placeholder paragraphs in a ``.docx`` for their rendered images.

    Every paragraph whose trimmed text exactly equals one of the placeholder
    tokens is cleared and replaced with the corresponding image.

    Args:
        docx_path: Path to the input ``.docx``.
        placeholder_to_image: Mapping of placeholder token to image path.
        width_inches: Optional fixed width for inserted images.
        output_path: Where to save the result. Defaults to ``docx_path``.

    Returns:
        The path the document was saved to.
    """
    document: DocumentType = Document(str(docx_path))

    for paragraph in _iter_paragraphs(document):
        token = paragraph.text.strip()
        image_path = placeholder_to_image.get(token)
        if image_path is not None:
            _insert_image(paragraph, image_path, width_inches)

    destination = output_path or docx_path
    document.save(str(destination))
    return destination


def _iter_paragraphs(document: DocumentType):
    """Yield all paragraphs in the document body, including inside tables."""
    yield from document.paragraphs
    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                yield from cell.paragraphs
