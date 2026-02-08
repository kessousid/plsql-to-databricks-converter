"""Convert PL/SQL exception handling to PySpark or Databricks SQL."""

from __future__ import annotations

from dataclasses import dataclass, field

from src.parser.ast_nodes import (
    ExceptionBlock, ExceptionHandler, RaiseStatement, RaiseApplicationError,
)
from src.mappings.exception_names import python_exception_for, sqlstate_for
from src.utils.config import OutputFormat


@dataclass
class ExceptionConversion:
    code: str = ""
    confidence: float = 1.0
    warnings: list[str] = field(default_factory=list)


def convert_exception_block_pyspark(block: ExceptionBlock) -> ExceptionConversion:
    """Convert EXCEPTION WHEN ... THEN to Python try/except."""
    parts: list[str] = []
    for handler in block.handlers:
        exc_classes = []
        for name in handler.exception_names:
            exc_classes.append(python_exception_for(name))
        classes_str = ", ".join(sorted(set(exc_classes)))
        parts.append(f"except ({classes_str}) as e:  # {', '.join(handler.exception_names)}")
    return ExceptionConversion(code="\n".join(parts), confidence=0.85)


def convert_exception_block_sql(block: ExceptionBlock) -> ExceptionConversion:
    """Convert EXCEPTION block to Databricks SQL DECLARE ... HANDLER."""
    parts: list[str] = []
    for handler in block.handlers:
        if "OTHERS" in [n.upper() for n in handler.exception_names]:
            parts.append("DECLARE CONTINUE HANDLER FOR SQLEXCEPTION")
        else:
            states = [sqlstate_for(n) for n in handler.exception_names]
            for st in states:
                parts.append(f"DECLARE CONTINUE HANDLER FOR SQLSTATE '{st}'")
    return ExceptionConversion(code="\n".join(parts), confidence=0.7)


def convert_raise_pyspark(node: RaiseStatement) -> ExceptionConversion:
    """Convert RAISE to Python raise."""
    if node.exception_name:
        exc_cls = python_exception_for(node.exception_name)
        code = f'raise {exc_cls}("{node.exception_name}")'
    else:
        code = "raise"
    return ExceptionConversion(code=code)


def convert_raise_sql(node: RaiseStatement) -> ExceptionConversion:
    """Convert RAISE to SIGNAL SQLSTATE."""
    if node.exception_name:
        state = sqlstate_for(node.exception_name)
        code = f"SIGNAL SQLSTATE '{state}' SET MESSAGE_TEXT = '{node.exception_name}'"
    else:
        code = "RESIGNAL"
    return ExceptionConversion(code=code, confidence=0.8)


def convert_raise_app_error_pyspark(node: RaiseApplicationError) -> ExceptionConversion:
    """RAISE_APPLICATION_ERROR → raise ValueError."""
    code = f'raise ValueError(f"{{({node.error_code})}}: {{{node.error_message}}}")'
    return ExceptionConversion(code=code)


def convert_raise_app_error_sql(node: RaiseApplicationError) -> ExceptionConversion:
    """RAISE_APPLICATION_ERROR → SIGNAL SQLSTATE."""
    code = f"SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = {node.error_message}"
    return ExceptionConversion(code=code, confidence=0.85)
