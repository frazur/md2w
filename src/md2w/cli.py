"""Command-line interface for md2w."""

from __future__ import annotations

from enum import Enum
from pathlib import Path
from typing import Any, Optional

import typer

from md2w import __version__
from md2w.config import ConversionOptions
from md2w.converter import Converter
from md2w.errors import Md2wError
from md2w.pandoc.runner import convert_docx_to_markdown
from md2w.settings import Settings, load_settings

app = typer.Typer(
    add_completion=False,
    help="Convert Markdown files to Word (.docx), rendering Mermaid diagrams as images.",
    no_args_is_help=True,
)


class ImageFormat(str, Enum):
    """Supported diagram image formats."""

    png = "png"
    svg = "svg"


def _version_callback(value: bool) -> None:
    if value:
        typer.echo(f"md2w {__version__}")
        raise typer.Exit()


@app.callback()
def main(
    _version: Optional[bool] = typer.Option(
        None,
        "--version",
        callback=_version_callback,
        is_eager=True,
        help="Show the version and exit.",
    ),
) -> None:
    """Convert between Markdown and Word documents."""


def _default_output(source: Path, suffix: str) -> Path:
    """Return ``source`` with its extension swapped for ``suffix``."""
    return source.with_suffix(suffix)


def _check_overwrite(output: Path, force: bool) -> None:
    """Abort if ``output`` already exists and ``force`` was not given."""
    if output.exists() and not force:
        typer.secho(
            f"Error: {output} already exists; pass --force to overwrite.",
            fg=typer.colors.RED,
            err=True,
        )
        raise typer.Exit(code=1)


def _warn_if_ext_mismatch(output: Path, expected: str) -> None:
    """Warn (without failing) when ``output`` does not use the expected extension."""
    if output.suffix.lower() != expected:
        typer.secho(
            f"Warning: output {output.name!r} does not use the expected "
            f"{expected!r} extension.",
            fg=typer.colors.YELLOW,
            err=True,
        )


def _resolve_reference_doc(value: Any, settings: Settings) -> Optional[Path]:
    """Resolve a reference-doc value, making file-config paths relative to the file."""
    if value is None:
        return None
    path = Path(value)
    if not path.is_absolute() and settings.source is not None:
        path = settings.source.parent / path
    return path


def _build_options(
    settings: Settings,
    *,
    reference_doc: Optional[Path],
    theme: Optional[str],
    scale: Optional[float],
    image_format: Optional[ImageFormat],
    background: Optional[str],
    pandoc_path: Optional[str],
    mmdc_path: Optional[str],
) -> ConversionOptions:
    """Merge CLI options over config-file defaults over built-in defaults.

    Precedence (highest first): explicit CLI option, config-file ``[defaults]``,
    hard-coded default. Tool paths merge CLI over config-file ``[tools]``.
    """
    defaults = settings.defaults

    def pick(cli_value: Any, key: str, fallback: Any) -> Any:
        if cli_value is not None:
            return cli_value
        if key in defaults:
            return defaults[key]
        return fallback

    fmt = pick(image_format.value if image_format else None, "format", "png")

    reference = reference_doc
    if reference is None and "reference_doc" in defaults:
        reference = _resolve_reference_doc(defaults["reference_doc"], settings)

    return ConversionOptions(
        image_format=str(fmt),
        mermaid_theme=str(pick(theme, "theme", "default")),
        mermaid_scale=float(pick(scale, "scale", 2.0)),
        mermaid_background=str(pick(background, "background", "white")),
        reference_doc=reference,
        image_width_inches=pick(None, "image_width_inches", 6.0),
        pandoc_path=pandoc_path or settings.tool_paths.get("pandoc"),
        mmdc_path=mmdc_path or settings.tool_paths.get("mmdc"),
    )


@app.command("to-docx")
def to_docx(
    source: Path = typer.Argument(
        ...,
        exists=True,
        dir_okay=False,
        readable=True,
        help="Path to the input Markdown (.md) file.",
    ),
    output: Optional[Path] = typer.Option(
        None,
        "--output",
        "-o",
        dir_okay=False,
        writable=True,
        help="Output Word (.docx) file. [default: source name with .docx]",
    ),
    config: Optional[Path] = typer.Option(
        None,
        "--config",
        "-c",
        exists=True,
        dir_okay=False,
        help="Path to an md2w TOML config file (tool paths and defaults).",
    ),
    reference_doc: Optional[Path] = typer.Option(
        None,
        "--reference-doc",
        exists=True,
        dir_okay=False,
        help="Word template (.docx) used by pandoc to control styles/branding.",
    ),
    theme: Optional[str] = typer.Option(
        None,
        "--theme",
        help="Mermaid theme (default, dark, forest, neutral). [default: default]",
    ),
    scale: Optional[float] = typer.Option(
        None,
        "--scale",
        min=0.1,
        help="Mermaid render scale factor (higher = sharper). [default: 2.0]",
    ),
    image_format: Optional[ImageFormat] = typer.Option(
        None,
        "--format",
        help="Diagram image format. [default: png]",
    ),
    background: Optional[str] = typer.Option(
        None,
        "--background",
        help="Mermaid diagram background color (e.g. white, transparent). [default: white]",
    ),
    pandoc_path: Optional[str] = typer.Option(
        None,
        "--pandoc",
        help="Path to the pandoc executable (overrides PATH and config file).",
    ),
    mmdc_path: Optional[str] = typer.Option(
        None,
        "--mmdc",
        help="Path to the mermaid-cli (mmdc) executable (overrides PATH and config file).",
    ),
    force: bool = typer.Option(
        False,
        "--force",
        "-f",
        help="Overwrite the output file if it already exists.",
    ),
    verbose: bool = typer.Option(
        False,
        "--verbose",
        "-v",
        help="Print detailed progress information.",
    ),
) -> None:
    """Convert a Markdown SOURCE to a Word document."""
    output_path = output if output is not None else _default_output(source, ".docx")
    if output is not None:
        _warn_if_ext_mismatch(output_path, ".docx")
    _check_overwrite(output_path, force)

    try:
        settings = load_settings(config)
    except (FileNotFoundError, ValueError) as exc:
        typer.secho(f"Error: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc

    options = _build_options(
        settings,
        reference_doc=reference_doc,
        theme=theme,
        scale=scale,
        image_format=image_format,
        background=background,
        pandoc_path=pandoc_path,
        mmdc_path=mmdc_path,
    )

    if verbose:
        typer.echo(f"Converting {source} -> {output_path}")
        if settings.source is not None:
            typer.echo(f"Using config: {settings.source}")

    try:
        converter = Converter(options)
        converter.convert_file(source, output_path)
    except Md2wError as exc:
        typer.secho(f"Error: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc

    typer.secho(f"Wrote {output_path}", fg=typer.colors.GREEN)


@app.command("to-md")
def to_md(
    source: Path = typer.Argument(
        ...,
        exists=True,
        dir_okay=False,
        readable=True,
        help="Path to the input Word (.docx) file.",
    ),
    output: Optional[Path] = typer.Option(
        None,
        "--output",
        "-o",
        dir_okay=False,
        writable=True,
        help="Output Markdown file. [default: source name with .md]",
    ),
    config: Optional[Path] = typer.Option(
        None,
        "--config",
        "-c",
        exists=True,
        dir_okay=False,
        help="Path to an md2w TOML config file (tool paths).",
    ),
    pandoc_path: Optional[str] = typer.Option(
        None,
        "--pandoc",
        help="Path to the pandoc executable (overrides PATH and config file).",
    ),
    force: bool = typer.Option(
        False,
        "--force",
        "-f",
        help="Overwrite the output file if it already exists.",
    ),
    verbose: bool = typer.Option(
        False,
        "--verbose",
        "-v",
        help="Print detailed progress information.",
    ),
) -> None:
    """Convert a Word SOURCE (.docx) to Markdown."""
    if source.suffix.lower() != ".docx":
        typer.secho(
            f"Error: to-md expects a .docx source, got {source.name!r}.",
            fg=typer.colors.RED,
            err=True,
        )
        raise typer.Exit(code=1)

    output_path = output if output is not None else _default_output(source, ".md")
    if output is not None:
        _warn_if_ext_mismatch(output_path, ".md")
    _check_overwrite(output_path, force)

    try:
        settings = load_settings(config)
    except (FileNotFoundError, ValueError) as exc:
        typer.secho(f"Error: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc

    options = ConversionOptions(
        pandoc_path=pandoc_path or settings.tool_paths.get("pandoc"),
    )

    if verbose:
        typer.echo(f"Converting {source} -> {output_path}")
        if settings.source is not None:
            typer.echo(f"Using config: {settings.source}")

    try:
        convert_docx_to_markdown(source, output_path, options)
    except Md2wError as exc:
        typer.secho(f"Error: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc

    typer.secho(f"Wrote {output_path}", fg=typer.colors.GREEN)


if __name__ == "__main__":  # pragma: no cover
    app()

