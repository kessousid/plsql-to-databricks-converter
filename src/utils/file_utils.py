"""File I/O utilities — works both locally and on DBFS."""

import os
from pathlib import Path
from typing import List, Tuple

from src.utils.config import ConversionConfig


def discover_files(base_path: str, extensions: Tuple[str, ...]) -> List[str]:
    """Return list of file paths under *base_path* matching *extensions*."""
    results: List[str] = []
    base = Path(base_path)
    if base.is_file():
        if base.suffix.lower() in extensions:
            return [str(base)]
        return []
    for root, _, files in os.walk(base):
        for fname in sorted(files):
            if any(fname.lower().endswith(ext) for ext in extensions):
                results.append(os.path.join(root, fname))
    return results


def read_text(path: str) -> str:
    """Read file contents as text."""
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        return fh.read()


def write_text(path: str, content: str) -> None:
    """Write text to a file, creating parent dirs if needed."""
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(content)
