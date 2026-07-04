"""Exception hierarchy for md2w."""

from __future__ import annotations


class Md2wError(Exception):
    """Base class for all md2w errors."""


class ToolNotFoundError(Md2wError):
    """Raised when a required external tool (e.g. pandoc, mmdc) is not available.

    Attributes:
        tool: The executable name that could not be found.
        install_hint: A human-readable instruction on how to install the tool.
    """

    def __init__(self, tool: str, install_hint: str) -> None:
        self.tool = tool
        self.install_hint = install_hint
        super().__init__(
            f"Required tool {tool!r} was not found on PATH. {install_hint}"
        )


class RenderError(Md2wError):
    """Raised when a diagram renderer fails to produce an image."""


class ConversionError(Md2wError):
    """Raised when the overall Markdown-to-docx conversion fails."""
