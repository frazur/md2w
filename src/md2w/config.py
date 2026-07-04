"""Configuration for a conversion run."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True, slots=True)
class ConversionOptions:
    """Options controlling a Markdown-to-docx conversion.

    Attributes:
        image_format: Output format for rendered diagrams ("png" or "svg").
        mermaid_theme: Mermaid theme name (default, dark, forest, neutral).
        mermaid_scale: Scale factor passed to mmdc (higher = sharper raster images).
        mermaid_background: Background color for rendered diagrams ("transparent",
            "white", or any CSS color).
        reference_doc: Optional Word template (.docx) used by pandoc for styling.
        image_width_inches: Width applied to inserted images; ``None`` keeps native size.
        pandoc_path: Explicit path to (or name of) the pandoc executable. When set,
            it overrides PATH lookup. Useful when pandoc is not on PATH.
        mmdc_path: Explicit path to (or name of) the mermaid-cli (``mmdc``)
            executable. When set, it overrides PATH lookup. Useful when mmdc was
            installed with pnpm/npm to a directory that is not on PATH.
    """

    image_format: str = "png"
    mermaid_theme: str = "default"
    mermaid_scale: float = 2.0
    mermaid_background: str = "white"
    reference_doc: Path | None = None
    image_width_inches: float | None = 6.0
    pandoc_path: str | None = None
    mmdc_path: str | None = None

    def __post_init__(self) -> None:
        allowed_formats = {"png", "svg"}
        if self.image_format not in allowed_formats:
            raise ValueError(
                f"image_format must be one of {sorted(allowed_formats)}, "
                f"got {self.image_format!r}"
            )
        if self.mermaid_scale <= 0:
            raise ValueError("mermaid_scale must be positive")
        if self.image_width_inches is not None and self.image_width_inches <= 0:
            raise ValueError("image_width_inches must be positive or None")
