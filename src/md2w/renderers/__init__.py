"""Diagram renderers and the renderer registry."""

from md2w.renderers.base import (
    DiagramRenderer,
    get_renderer,
    load_entry_point_renderers,
    register_renderer,
    registered_languages,
)

# Import built-in renderers for their registration side effects.
from md2w.renderers.mermaid import MermaidRenderer  # noqa: E402,F401

__all__ = [
    "DiagramRenderer",
    "MermaidRenderer",
    "get_renderer",
    "load_entry_point_renderers",
    "register_renderer",
    "registered_languages",
]
