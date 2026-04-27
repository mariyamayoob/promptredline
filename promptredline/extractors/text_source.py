"""Load prompt text from plain-text or Markdown files via pathlib."""

from __future__ import annotations

from pathlib import Path

_SUPPORTED = frozenset({".txt", ".md"})


def load(path: Path, encoding: str = "utf-8") -> str:
    """Return the full text of a .txt or .md file.

    Raises ValueError for unsupported extensions so callers get a clear signal
    instead of silently loading binary or structured data.
    """
    if path.suffix.lower() not in _SUPPORTED:
        raise ValueError(
            f"text_source only supports {_SUPPORTED}; got {path.suffix!r} for {path}"
        )
    return path.read_text(encoding=encoding)
