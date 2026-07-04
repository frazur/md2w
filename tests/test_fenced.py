"""Tests for fenced diagram-block extraction."""

from __future__ import annotations

from md2w.markdown.fenced import (
    PLACEHOLDER_PREFIX,
    extract_diagram_blocks,
)


def test_extracts_mermaid_block(sample_markdown: str) -> None:
    transformed, blocks = extract_diagram_blocks(sample_markdown, {"mermaid"})

    assert len(blocks) == 1
    block = blocks[0]
    assert block.language == "mermaid"
    assert "graph TD; A-->B;" in block.code
    assert block.placeholder.startswith(PLACEHOLDER_PREFIX)
    # The mermaid source is gone; the placeholder is present.
    assert "graph TD; A-->B;" not in transformed
    assert block.placeholder in transformed


def test_leaves_other_languages_untouched(sample_markdown: str) -> None:
    transformed, _ = extract_diagram_blocks(sample_markdown, {"mermaid"})
    # The python block must remain verbatim.
    assert "print('not a diagram')" in transformed
    assert "```python" in transformed


def test_no_matching_language_returns_original() -> None:
    md = "```python\nx = 1\n```\n"
    transformed, blocks = extract_diagram_blocks(md, {"mermaid"})
    assert blocks == []
    assert transformed == md


def test_multiple_blocks_preserve_order() -> None:
    md = (
        "```mermaid\nfirst\n```\n\n"
        "text\n\n"
        "```mermaid\nsecond\n```\n"
    )
    transformed, blocks = extract_diagram_blocks(md, {"mermaid"})

    assert [b.code.strip() for b in blocks] == ["first", "second"]
    # Placeholders are unique.
    assert blocks[0].placeholder != blocks[1].placeholder
    # Both placeholders appear in order.
    idx0 = transformed.index(blocks[0].placeholder)
    idx1 = transformed.index(blocks[1].placeholder)
    assert idx0 < idx1


def test_language_matching_is_case_insensitive() -> None:
    md = "```Mermaid\ngraph TD; A-->B;\n```\n"
    _, blocks = extract_diagram_blocks(md, {"mermaid"})
    assert len(blocks) == 1
    assert blocks[0].language == "mermaid"


def test_tilde_fences_supported() -> None:
    md = "~~~mermaid\ngraph TD; A-->B;\n~~~\n"
    _, blocks = extract_diagram_blocks(md, {"mermaid"})
    assert len(blocks) == 1


def test_info_string_with_attributes() -> None:
    md = "```mermaid {.foo}\ngraph TD; A-->B;\n```\n"
    _, blocks = extract_diagram_blocks(md, {"mermaid"})
    assert len(blocks) == 1
    assert blocks[0].language == "mermaid"
