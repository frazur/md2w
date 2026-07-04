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


@app.command()
def convert(
    input: Path = typer.Argument(
        ...,
        exists=True,
        dir_okay=False,
        readable=True,
        help="Path to the input Markdown (.md) file.",
    ),
    output: Path = typer.Argument(
        ...,
        dir_okay=False,
        writable=True,
        help="Path to the output Word (.docx) file.",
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
    verbose: bool = typer.Option(
        False,
        "--verbose",
        "-v",
        help="Print detailed progress information.",
    ),
    _version: Optional[bool] = typer.Option(
        None,
        "--version",
        callback=_version_callback,
        is_eager=True,
        help="Show the version and exit.",
    ),
) -> None:
    """Convert INPUT Markdown to OUTPUT Word document."""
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
        typer.echo(f"Converting {input} -> {output}")
        if settings.source is not None:
            typer.echo(f"Using config: {settings.source}")

    try:
        converter = Converter(options)
        converter.convert_file(input, output)
    except Md2wError as exc:
        typer.secho(f"Error: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc

    typer.secho(f"Wrote {output}", fg=typer.colors.GREEN)


if __name__ == "__main__":  # pragma: no cover
    app()

