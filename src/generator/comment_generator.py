"""Generate header comments and conversion notes for output files."""

from __future__ import annotations

from datetime import datetime


def pyspark_file_header(original_name: str, confidence: float) -> str:
    """Generate a header comment for a PySpark output file."""
    return (
        f'"""\n'
        f"Auto-converted from Oracle PL/SQL: {original_name}\n"
        f"Conversion date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        f"Confidence score: {confidence:.0%}\n"
        f"Review all TODO and WARNING comments before use.\n"
        f'"""\n\n'
    )


def sql_file_header(original_name: str, confidence: float) -> str:
    """Generate a header comment for a Databricks SQL output file."""
    return (
        f"-- ============================================================\n"
        f"-- Auto-converted from Oracle PL/SQL: {original_name}\n"
        f"-- Conversion date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        f"-- Confidence score: {confidence:.0%}\n"
        f"-- Review all TODO and WARNING comments before use.\n"
        f"-- ============================================================\n\n"
    )


def warning_comment(message: str, *, pyspark: bool = True) -> str:
    """Generate a warning comment."""
    if pyspark:
        return f"# WARNING: {message}"
    return f"-- WARNING: {message}"


def todo_comment(message: str, *, pyspark: bool = True) -> str:
    """Generate a TODO comment."""
    if pyspark:
        return f"# TODO: {message}"
    return f"-- TODO: {message}"
