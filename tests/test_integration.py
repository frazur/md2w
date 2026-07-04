"""End-to-end integration tests.

These run the real pandoc + mmdc pipeline and are skipped automatically when
either tool is unavailable. Run explicitly with: ``pytest -m integration``.
"""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest
from docx import Document

from md2w.converter import Converter

pytestmark = pytest.mark.integration

_TOOLS_AVAILABLE = shutil.which("pandoc") is not None and shutil.which("mmdc") is not None

requires_tools = pytest.mark.skipif(
    not _TOOLS_AVAILABLE,
    reason="pandoc and mmdc must be installed for integration tests",
)

EXAMPLE = Path(__file__).resolve().parent.parent / "examples" / "sample.md"


@requires_tools
def test_end_to_end_embeds_diagram(tmp_path: Path) -> None:
    output = tmp_path / "out.docx"
    Converter().convert_file(EXAMPLE, output)

    assert output.exists()
    document = Document(str(output))
    # The Mermaid diagram was rendered and embedded as an image.
    assert len(document.inline_shapes) == 1
    # No placeholder tokens leaked into the final document.
    full_text = "\n".join(p.text for p in document.paragraphs)
    assert "MD2WPLACEHOLDER" not in full_text
