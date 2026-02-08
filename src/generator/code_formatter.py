"""Code formatting utilities for generated output."""

from __future__ import annotations

import re
import textwrap


def format_python(code: str, max_line_length: int = 120) -> str:
    """Basic formatting for generated Python code.

    - Normalises blank lines (max 2 consecutive).
    - Strips trailing whitespace.
    """
    lines = code.split("\n")
    result: list[str] = []
    blank_count = 0
    for line in lines:
        stripped = line.rstrip()
        if not stripped:
            blank_count += 1
            if blank_count <= 2:
                result.append("")
        else:
            blank_count = 0
            result.append(stripped)
    return "\n".join(result).strip() + "\n"


def format_sql(code: str) -> str:
    """Basic formatting for generated SQL code.

    - Normalises blank lines.
    - Strips trailing whitespace.
    """
    lines = code.split("\n")
    result: list[str] = []
    blank_count = 0
    for line in lines:
        stripped = line.rstrip()
        if not stripped:
            blank_count += 1
            if blank_count <= 2:
                result.append("")
        else:
            blank_count = 0
            result.append(stripped)
    return "\n".join(result).strip() + "\n"


def indent(code: str, level: int = 1, size: int = 4) -> str:
    """Indent every line of *code* by *level* * *size* spaces."""
    prefix = " " * (level * size)
    return textwrap.indent(code, prefix)
