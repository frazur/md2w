"""Diagram renderer abstraction and registry.

A :class:`DiagramRenderer` turns the source of a fenced code block (identified by
its language, e.g. ``mermaid``) into an image file. Renderers are looked up by
language through a registry, which is the primary extensibility seam of md2w.

New renderers can be added in three ways:

1. Subclass :class:`DiagramRenderer` and decorate it with :func:`register_renderer`.
2. Call :func:`register_renderer` explicitly with a renderer instance/class.
3. Ship a package that exposes a renderer via the ``md2w.renderers`` entry-point
   group; :func:`load_entry_point_renderers` discovers them at runtime.
"""

from __future__ import annotations

import abc
from importlib import metadata
from pathlib import Path

ENTRY_POINT_GROUP = "md2w.renderers"

# Language (lower-case) -> renderer instance.
_REGISTRY: dict[str, "DiagramRenderer"] = {}


class DiagramRenderer(abc.ABC):
    """Base class for diagram renderers.

    Subclasses must set the :attr:`language` class attribute and implement
    :meth:`render`.
    """

    #: The fenced code-block language this renderer handles (lower-case).
    language: str = ""

    def with_options(self, options: "object") -> "DiagramRenderer":
        """Return a renderer configured for a specific conversion run.

        The default implementation ignores the options and returns ``self``.
        Renderers that depend on run options (theme, scale, image format, ...)
        should override this to return a configured instance.

        Args:
            options: A :class:`~md2w.config.ConversionOptions` instance.

        Returns:
            A renderer to use for the current conversion.
        """
        return self

    @abc.abstractmethod
    def render(self, code: str, out_dir: Path) -> Path:
        """Render diagram source to an image file.

        Args:
            code: The raw source of the diagram.
            out_dir: A directory the renderer may write output files into.

        Returns:
            The path to the generated image file.

        Raises:
            RenderError: If rendering fails.
        """
        raise NotImplementedError


def register_renderer(renderer: type[DiagramRenderer] | DiagramRenderer) -> type[DiagramRenderer] | DiagramRenderer:
    """Register a renderer, keyed by its ``language``.

    Usable as a decorator on a :class:`DiagramRenderer` subclass or called
    directly with a class or instance.

    Args:
        renderer: A ``DiagramRenderer`` subclass or instance.

    Returns:
        The same object passed in, so it can be used as a decorator.

    Raises:
        ValueError: If the renderer has no ``language`` set.
    """
    instance = renderer() if isinstance(renderer, type) else renderer
    language = instance.language.lower().strip()
    if not language:
        raise ValueError(
            f"{type(instance).__name__} must define a non-empty 'language' attribute"
        )
    _REGISTRY[language] = instance
    return renderer


def get_renderer(language: str) -> DiagramRenderer | None:
    """Return the renderer registered for ``language``, or ``None``."""
    return _REGISTRY.get(language.lower().strip())


def registered_languages() -> set[str]:
    """Return the set of languages that currently have a renderer."""
    return set(_REGISTRY)


def clear_registry() -> None:
    """Remove all registered renderers. Primarily for tests."""
    _REGISTRY.clear()


def load_entry_point_renderers() -> None:
    """Discover and register renderers advertised via entry points."""
    try:
        entry_points = metadata.entry_points(group=ENTRY_POINT_GROUP)
    except TypeError:  # pragma: no cover - older importlib.metadata API
        entry_points = metadata.entry_points().get(ENTRY_POINT_GROUP, [])  # type: ignore[attr-defined]
    for entry_point in entry_points:
        renderer = entry_point.load()
        register_renderer(renderer)
