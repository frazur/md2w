"""md2w — convert Markdown files to Word (.docx), rendering Mermaid diagrams as images."""

from md2w.config import ConversionOptions
from md2w.converter import Converter
from md2w.errors import (
    ConversionError,
    Md2wError,
    RenderError,
    ToolNotFoundError,
)

__all__ = [
    "ConversionOptions",
    "Converter",
    "ConversionError",
    "Md2wError",
    "RenderError",
    "ToolNotFoundError",
]

__version__ = "0.2.0"
