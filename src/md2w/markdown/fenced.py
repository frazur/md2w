"""Extraction of fenced diagram code blocks and placeholder substitution."""

from __future__ import annotations

import re
import uuid
from dataclasses import dataclass

# The unique token prefix pandoc will carry through untouched into the docx.
# It contains only characters pandoc treats as a plain paragraph of text.
PLACEHOLDER_PREFIX = "MD2WPLACEHOLDER"


@dataclass(frozen=True, slots=True)
class DiagramBlock:
    """A single extracted fenced diagram block.

    Attributes:
        placeholder: The unique token that replaces the block in the Markdown.
        language: The info string of the fence (e.g. "mermaid").
        code: The raw source inside the fence.
    """

    placeholder: str
    language: str
    code: str


# Matches a fenced code block. Captures the indentation, fence characters,
# the info string (language), and the body. Supports ``` and ~~~ fences.
_FENCE_RE = re.compile(
    r"^(?P<indent>[ \t]*)"
    r"(?P<fence>`{3,}|~{3,})"
    r"[ \t]*(?P<info>[^\n`]*?)[ \t]*\n"
    r"(?P<body>.*?)"
    r"^(?P=indent)(?P=fence)[ \t]*$",
    re.DOTALL | re.MULTILINE,
)


def _new_placeholder() -> str:
    """Return a fresh, collision-resistant placeholder token."""
    return f"{PLACEHOLDER_PREFIX}{uuid.uuid4().hex}"


def _first_word(info: str) -> str:
    """Return the language token (first word) from a fence info string."""
    return info.strip().split()[0].lower() if info.strip() else ""


def extract_diagram_blocks(
    markdown: str,
    languages: set[str],
) -> tuple[str, list[DiagramBlock]]:
    """Replace fenced blocks of the given languages with placeholder paragraphs.

    Each matching fenced block is replaced by a standalone paragraph containing
    only a unique placeholder token, surrounded by blank lines so pandoc emits
    it as its own paragraph.

    Args:
        markdown: The Markdown source text.
        languages: Set of lower-case fence languages to extract (e.g. {"mermaid"}).

    Returns:
        A tuple of (transformed_markdown, blocks) where ``blocks`` preserves
        document order.
    """
    normalized_languages = {lang.lower() for lang in languages}
    blocks: list[DiagramBlock] = []

    def _replace(match: re.Match[str]) -> str:
        language = _first_word(match.group("info"))
        if language not in normalized_languages:
            return match.group(0)
        placeholder = _new_placeholder()
        blocks.append(
            DiagramBlock(
                placeholder=placeholder,
                language=language,
                code=match.group("body"),
            )
        )
        # Blank lines guarantee the token becomes its own paragraph in pandoc.
        return f"\n{placeholder}\n"

    transformed = _FENCE_RE.sub(_replace, markdown)
    return transformed, blocks
