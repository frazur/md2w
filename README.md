# md2w

Convert Markdown files to Word (`.docx`), rendering Mermaid diagrams as embedded images.

`md2w` combines three tools into a single pipeline:

- **[pandoc](https://pandoc.org/)** — converts Markdown to a `.docx` document.
- **[mermaid-cli (`mmdc`)](https://github.com/mermaid-js/mermaid-cli)** — renders ` ```mermaid ` code blocks to images.
- **[python-docx](https://python-docx.readthedocs.io/)** — swaps each Mermaid placeholder in the generated Word document for the rendered image.

## Installation

```powershell
pip install -e .[dev]
```

### External prerequisites (required)

`md2w` shells out to two external programs that are **required** and must be available on your `PATH`:

| Tool    | Required | Install |
| ------- | -------- | ------- |
| pandoc  | Yes      | https://pandoc.org/installing.html |
| mmdc    | Yes      | `pnpm add -g @mermaid-js/mermaid-cli` (suggested) — or `npm install -g @mermaid-js/mermaid-cli` |

**pandoc** performs the core Markdown-to-`.docx` conversion. **mermaid-cli (`mmdc`)**
renders the Mermaid diagrams. Without both tools installed the conversion cannot run.

Installing mermaid-cli with [pnpm](https://pnpm.io/) is suggested:

```powershell
pnpm add -g @mermaid-js/mermaid-cli
```

`md2w` detects missing tools on startup and prints actionable install instructions.

## Usage

Convert Markdown to Word:

```powershell
md2w to-docx path\to\input.md
```

The output defaults to the source name with a `.docx` extension. Use `-o` to choose a
different destination, and `--force` to overwrite an existing file:

```powershell
md2w to-docx path\to\input.md -o path\to\output.docx --force
```

Convert Word back to Markdown (embedded images are extracted to a `media/` folder next to
the output):

```powershell
md2w to-md path\to\input.docx
```

Options for `to-docx`:

```
-o, --output PATH      Output .docx file (default: source name with .docx).
--reference-doc PATH   Word template (.docx) to control styles/branding.
--theme TEXT           Mermaid theme (default, dark, forest, neutral).
--scale FLOAT          Mermaid render scale factor (default: 2.0).
--format [png|svg]     Diagram image format (default: png).
-f, --force            Overwrite the output file if it already exists.
-v, --verbose          Verbose logging.
```

Options for `to-md`:

```
-o, --output PATH      Output Markdown file (default: source name with .md).
--pandoc PATH          Path to the pandoc executable.
-f, --force            Overwrite the output file if it already exists.
-v, --verbose          Verbose logging.
```

## How it works

1. Read the Markdown source.
2. Extract every registered fenced diagram block (e.g. ` ```mermaid `) and replace it with a
   unique placeholder paragraph. The original code is kept aside.
3. Render each diagram to an image with its registered renderer (`mmdc` for Mermaid).
4. Run pandoc on the modified Markdown to produce an intermediate `.docx`.
5. Use python-docx to find each placeholder paragraph and replace it with the rendered image.
6. Save the final `.docx`.

## Extending md2w

New diagram languages can be added without touching the core. Implement a `DiagramRenderer`
and register it:

```python
from pathlib import Path
from md2w.renderers.base import DiagramRenderer, register_renderer

@register_renderer
class PlantUmlRenderer(DiagramRenderer):
    language = "plantuml"

    def render(self, code: str, out_dir: Path) -> Path:
        ...  # produce an image file and return its path
```

Third-party packages can also register renderers through the `md2w.renderers`
entry-point group in their own `pyproject.toml`.

## Development

```powershell
pytest
```

Unit tests mock the external tools, so pandoc and mmdc are **not** required to run them.
Integration tests are marked with `@pytest.mark.integration` and run only when the tools are present:

```powershell
pytest -m integration
```

## License

MIT — see [LICENSE](LICENSE).
