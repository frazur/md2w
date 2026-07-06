"""Wrapper around pandoc (via pypandoc) for Markdown-to-docx conversion."""

from __future__ import annotations

import os
from pathlib import Path

import pypandoc

from md2w.config import ConversionOptions
from md2w.errors import ConversionError
from md2w.tools import find_tool

PANDOC = "pandoc"

# Pandoc's default markdown requires a blank line before a list. Enabling
# ``lists_without_preceding_blankline`` lets a list that immediately follows a
# paragraph (e.g. a bold "heading" line) still render as a real list.
MARKDOWN_FORMAT = "markdown+lists_without_preceding_blankline"

# Output flavor used when converting docx back to Markdown. GitHub-Flavored
# Markdown produces clean, portable tables and lists.
MARKDOWN_OUTPUT_FORMAT = "gfm"


def convert_markdown_to_docx(
    markdown: str,
    output_path: Path,
    options: ConversionOptions | None = None,
) -> Path:
    """Convert Markdown text to a ``.docx`` file using pandoc.

    Args:
        markdown: The Markdown source text.
        output_path: Where to write the resulting ``.docx``.
        options: Conversion options; ``reference_doc`` and ``pandoc_path`` are used here.

    Returns:
        The path to the written ``.docx`` file.

    Raises:
        ToolNotFoundError: If pandoc cannot be resolved.
        ConversionError: If pandoc fails.
    """
    options = options or ConversionOptions()
    pandoc_exe = find_tool(PANDOC, options.pandoc_path)
    # pypandoc discovers pandoc via the PYPANDOC_PANDOC env var; point it at the
    # resolved executable so an out-of-PATH pandoc (from a config file) is honored.
    os.environ["PYPANDOC_PANDOC"] = pandoc_exe
    output_path.parent.mkdir(parents=True, exist_ok=True)

    extra_args: list[str] = []
    if options.reference_doc is not None:
        extra_args.append(f"--reference-doc={options.reference_doc}")

    try:
        pypandoc.convert_text(
            markdown,
            to="docx",
            format=MARKDOWN_FORMAT,
            outputfile=str(output_path),
            extra_args=extra_args,
        )
    except (RuntimeError, OSError) as exc:
        raise ConversionError(f"pandoc failed to convert Markdown to docx: {exc}") from exc

    if not output_path.exists():
        raise ConversionError(
            f"pandoc reported success but no output file was produced at {output_path}."
        )
    return output_path


def convert_docx_to_markdown(
    input_path: Path,
    output_path: Path,
    options: ConversionOptions | None = None,
) -> Path:
    """Convert a ``.docx`` file to Markdown text using pandoc.

    Embedded images are extracted next to the output file (in a ``media``
    directory) via pandoc's ``--extract-media`` option.

    Args:
        input_path: The source ``.docx`` file.
        output_path: Where to write the resulting Markdown file.
        options: Conversion options; only ``pandoc_path`` is used here.

    Returns:
        The path to the written Markdown file.

    Raises:
        ToolNotFoundError: If pandoc cannot be resolved.
        ConversionError: If pandoc fails.
    """
    options = options or ConversionOptions()
    pandoc_exe = find_tool(PANDOC, options.pandoc_path)
    # pypandoc discovers pandoc via the PYPANDOC_PANDOC env var; point it at the
    # resolved executable so an out-of-PATH pandoc (from a config file) is honored.
    os.environ["PYPANDOC_PANDOC"] = pandoc_exe
    output_path.parent.mkdir(parents=True, exist_ok=True)

    media_dir = output_path.parent / "media"
    extra_args = [f"--extract-media={media_dir}"]

    try:
        pypandoc.convert_file(
            str(input_path),
            to=MARKDOWN_OUTPUT_FORMAT,
            format="docx",
            outputfile=str(output_path),
            extra_args=extra_args,
        )
    except (RuntimeError, OSError) as exc:
        raise ConversionError(f"pandoc failed to convert docx to Markdown: {exc}") from exc

    if not output_path.exists():
        raise ConversionError(
            f"pandoc reported success but no output file was produced at {output_path}."
        )
    return output_path
