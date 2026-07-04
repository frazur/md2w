# md2w Sample

This document demonstrates a Mermaid diagram embedded in Markdown.

## A flowchart

```mermaid
graph TD;
    A[Start] --> B{Is it working?};
    B -- Yes --> C[Great!];
    B -- No --> D[Debug];
    D --> B;
```

## A regular code block

This one is *not* a diagram and should stay as code:

```python
print("hello world")
```

The end.
