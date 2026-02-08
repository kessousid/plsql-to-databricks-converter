"""Generate PySpark + SQL output files from conversion results."""

from __future__ import annotations

from src.converter.orchestrator import ConversionResult
from src.generator.code_formatter import format_python
from src.generator.comment_generator import pyspark_file_header, warning_comment


def generate_pyspark_file(result: ConversionResult) -> str:
    """Produce the full PySpark .py file content for a conversion result."""
    parts: list[str] = []

    # Header
    parts.append(pyspark_file_header(result.name, result.confidence))

    # Warnings
    for w in result.warnings:
        parts.append(warning_comment(w, pyspark=True))
    if result.warnings:
        parts.append("")

    # Main converted code
    parts.append(result.output_code)

    return format_python("\n".join(parts))
