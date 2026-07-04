"""Mermaid diagram renderer backed by the mermaid-cli (``mmdc``) tool."""

from __future__ import annotations

import subprocess
from pathlib import Path

from md2w.config import ConversionOptions
from md2w.errors import RenderError
from md2w.renderers.base import DiagramRenderer, register_renderer
from md2w.tools import find_tool

MMDC = "mmdc"


@register_renderer
class MermaidRenderer(DiagramRenderer):
    """Render ``mermaid`` code blocks to images using mermaid-cli (``mmdc``).

    Args:
        options: Conversion options controlling theme, scale, background and
            image format. Defaults to :class:`ConversionOptions` defaults.
    """

    language = "mermaid"

    def __init__(self, options: ConversionOptions | None = None) -> None:
        self.options = options or ConversionOptions()

    def with_options(self, options: object) -> "MermaidRenderer":
        """Return a MermaidRenderer configured with the given options."""
        if isinstance(options, ConversionOptions):
            return MermaidRenderer(options)
        return self

    def render(self, code: str, out_dir: Path) -> Path:
        """Render Mermaid source to an image file.

        Args:
            code: Mermaid diagram source.
            out_dir: Directory to write the input and output files into.

        Returns:
            Path to the generated image.

        Raises:
            RenderError: If ``mmdc`` fails or produces no output.
        """
        executable = find_tool(MMDC, self.options.mmdc_path)
        out_dir.mkdir(parents=True, exist_ok=True)

        input_file = out_dir / "diagram.mmd"
        output_file = out_dir / f"diagram.{self.options.image_format}"
        input_file.write_text(code, encoding="utf-8")

        command = [
            executable,
            "--input", str(input_file),
            "--output", str(output_file),
            "--theme", self.options.mermaid_theme,
            "--backgroundColor", self.options.mermaid_background,
            "--scale", str(self.options.mermaid_scale),
        ]

        try:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                check=False,
            )
        except OSError as exc:  # pragma: no cover - defensive
            raise RenderError(f"Failed to invoke mmdc: {exc}") from exc

        if result.returncode != 0:
            raise RenderError(
                "mmdc failed to render the Mermaid diagram "
                f"(exit code {result.returncode}).\n{result.stderr.strip()}"
            )
        if not output_file.exists():
            raise RenderError(
                f"mmdc reported success but no output file was produced at {output_file}."
            )
        return output_file
