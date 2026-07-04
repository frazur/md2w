"""Shared pytest fixtures for the md2w test suite."""

from __future__ import annotations

from pathlib import Path

import pytest

from md2w.renderers import base as renderer_base
from md2w.renderers.mermaid import MermaidRenderer


@pytest.fixture(autouse=True)
def clean_registry():
    """Reset the renderer registry around each test.

    The built-in MermaidRenderer is re-registered so tests see a predictable
    default set without side effects leaking between tests.
    """
    renderer_base.clear_registry()
    renderer_base.register_renderer(MermaidRenderer())
    yield
    renderer_base.clear_registry()


@pytest.fixture
def sample_markdown() -> str:
    """Markdown containing a mermaid block, a normal code block, and prose."""
    return (
        "# Title\n\n"
        "Some intro text.\n\n"
        "```mermaid\n"
        "graph TD; A-->B;\n"
        "```\n\n"
        "Body paragraph.\n\n"
        "```python\n"
        "print('not a diagram')\n"
        "```\n"
    )


@pytest.fixture
def fake_image(tmp_path: Path) -> Path:
    """Create a tiny valid PNG file and return its path."""
    # 1x1 white PNG.
    png_bytes = bytes.fromhex(
        "89504e470d0a1a0a0000000d4948445200000001000000010802000000907753"
        "de0000000c49444154789c63f8ffff3f0005fe02fe0def46b80000000049454e"
        "44ae426082"
    )
    path = tmp_path / "image.png"
    path.write_bytes(png_bytes)
    return path
