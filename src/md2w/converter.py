"""The conversion pipeline orchestrator."""

from __future__ import annotations

import tempfile
from pathlib import Path

from md2w.config import ConversionOptions
from md2w.docx.image_inserter import insert_images
from md2w.errors import RenderError
from md2w.markdown.fenced import DiagramBlock, extract_diagram_blocks
from md2w.pandoc.runner import convert_markdown_to_docx
from md2w.renderers.base import (
    DiagramRenderer,
    get_renderer,
    load_entry_point_renderers,
    registered_languages,
)


class Converter:
    """Convert a Markdown file into a ``.docx``, embedding diagram images.

    The pipeline:

    1. Extract fenced diagram blocks (for languages with a registered renderer)
       and replace them with placeholder paragraphs.
    2. Render each block to an image via its renderer.
    3. Run pandoc on the modified Markdown to produce an intermediate ``.docx``.
    4. Swap each placeholder paragraph for its rendered image with python-docx.

    Args:
        options: Conversion options. Defaults to :class:`ConversionOptions`.
        discover_plugins: If ``True``, load renderers advertised via the
            ``md2w.renderers`` entry-point group before converting.
    """

    def __init__(
        self,
        options: ConversionOptions | None = None,
        *,
        discover_plugins: bool = True,
    ) -> None:
        self.options = options or ConversionOptions()
        if discover_plugins:
            load_entry_point_renderers()

    def convert_file(self, input_path: Path, output_path: Path) -> Path:
        """Convert a Markdown file on disk to a ``.docx`` file.

        Args:
            input_path: Path to the input ``.md`` file.
            output_path: Path to the output ``.docx`` file.

        Returns:
            The path to the written ``.docx``.

        Raises:
            FileNotFoundError: If ``input_path`` does not exist.
        """
        input_path = Path(input_path)
        output_path = Path(output_path)
        if not input_path.is_file():
            raise FileNotFoundError(f"Input file not found: {input_path}")

        markdown = input_path.read_text(encoding="utf-8")
        return self.convert_text(markdown, output_path)

    def convert_text(self, markdown: str, output_path: Path) -> Path:
        """Convert Markdown text to a ``.docx`` file.

        Args:
            markdown: The Markdown source.
            output_path: Path to the output ``.docx`` file.

        Returns:
            The path to the written ``.docx``.
        """
        output_path = Path(output_path)
        languages = registered_languages()

        transformed, blocks = extract_diagram_blocks(markdown, languages)

        with tempfile.TemporaryDirectory(prefix="md2w-") as tmp:
            tmp_dir = Path(tmp)
            placeholder_to_image = self._render_blocks(blocks, tmp_dir)

            intermediate = tmp_dir / "intermediate.docx"
            convert_markdown_to_docx(transformed, intermediate, self.options)

            if placeholder_to_image:
                insert_images(
                    intermediate,
                    placeholder_to_image,
                    width_inches=self.options.image_width_inches,
                    output_path=output_path,
                )
            else:
                output_path.parent.mkdir(parents=True, exist_ok=True)
                output_path.write_bytes(intermediate.read_bytes())

        return output_path

    def _render_blocks(
        self,
        blocks: list[DiagramBlock],
        work_dir: Path,
    ) -> dict[str, Path]:
        """Render every extracted block, returning a placeholder->image map."""
        placeholder_to_image: dict[str, Path] = {}
        for index, block in enumerate(blocks):
            renderer = self._resolve_renderer(block.language)
            block_dir = work_dir / f"diagram-{index}"
            image_path = renderer.render(block.code, block_dir)
            placeholder_to_image[block.placeholder] = image_path
        return placeholder_to_image

    def _resolve_renderer(self, language: str) -> DiagramRenderer:
        """Return an options-configured renderer for a language."""
        renderer = get_renderer(language)
        if renderer is None:  # pragma: no cover - guarded by extraction
            raise RenderError(f"No renderer registered for language {language!r}.")
        return renderer.with_options(self.options)
