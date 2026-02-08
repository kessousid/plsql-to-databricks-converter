"""Preprocessor: strips comments and normalises whitespace for the lexer."""

from __future__ import annotations

import re


def preprocess(source: str) -> str:
    """Remove comments and normalise line endings while preserving line numbers."""
    # Normalise line endings
    source = source.replace("\r\n", "\n").replace("\r", "\n")

    result: list[str] = []
    i = 0
    length = len(source)
    in_string = False
    string_char = ""

    while i < length:
        # Inside a string literal — pass through until closing quote
        if in_string:
            ch = source[i]
            result.append(ch)
            if ch == string_char:
                # Check for escaped quote (double-quote inside string)
                if i + 1 < length and source[i + 1] == string_char:
                    result.append(source[i + 1])
                    i += 2
                    continue
                in_string = False
            i += 1
            continue

        # Single-line comment --
        if source[i] == "-" and i + 1 < length and source[i + 1] == "-":
            # Replace with spaces up to newline to preserve positions
            while i < length and source[i] != "\n":
                result.append(" ")
                i += 1
            continue

        # Multi-line comment /* ... */
        if source[i] == "/" and i + 1 < length and source[i + 1] == "*":
            i += 2
            while i < length:
                if source[i] == "*" and i + 1 < length and source[i + 1] == "/":
                    result.append(" ")  # placeholder for /*
                    result.append(" ")  # placeholder for */
                    i += 2
                    break
                # Preserve newlines inside comments so line numbers stay correct
                if source[i] == "\n":
                    result.append("\n")
                else:
                    result.append(" ")
                i += 1
            continue

        # Start of string literal
        if source[i] in ("'",):
            in_string = True
            string_char = source[i]
            result.append(source[i])
            i += 1
            continue

        # Quoted identifier "..."
        if source[i] == '"':
            result.append(source[i])
            i += 1
            while i < length and source[i] != '"':
                result.append(source[i])
                i += 1
            if i < length:
                result.append(source[i])
                i += 1
            continue

        result.append(source[i])
        i += 1

    return "".join(result)
