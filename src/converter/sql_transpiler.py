"""Wrapper around sqlglot for Oracle → Databricks SQL transpilation."""

from __future__ import annotations

from dataclasses import dataclass

import sqlglot

from src.utils.config import SQLGLOT_READ_DIALECT, SQLGLOT_WRITE_DIALECT


@dataclass
class TranspileResult:
    """Result of a SQL transpilation attempt."""
    success: bool
    output_sql: str
    errors: list[str]
    warnings: list[str]


def transpile_sql(sql: str, *, pretty: bool = True) -> TranspileResult:
    """Transpile a single SQL statement from Oracle to Databricks dialect.

    Uses sqlglot with ``read='oracle'`` and ``write='databricks'``.
    Returns a :class:`TranspileResult` with the output or error details.
    """
    errors: list[str] = []
    warnings: list[str] = []
    try:
        results = sqlglot.transpile(
            sql,
            read=SQLGLOT_READ_DIALECT,
            write=SQLGLOT_WRITE_DIALECT,
            pretty=pretty,
            error_level=sqlglot.ErrorLevel.WARN,
        )
        if not results:
            return TranspileResult(success=False, output_sql=sql, errors=["Empty transpilation result"], warnings=[])
        return TranspileResult(success=True, output_sql=results[0], errors=[], warnings=warnings)
    except sqlglot.errors.ErrorLevel as exc:
        errors.append(str(exc))
        return TranspileResult(success=False, output_sql=sql, errors=errors, warnings=warnings)
    except Exception as exc:
        errors.append(f"sqlglot error: {exc}")
        return TranspileResult(success=False, output_sql=sql, errors=errors, warnings=warnings)


def transpile_expression(expr: str) -> str:
    """Best-effort transpile of a SQL expression fragment.

    Falls back to the original expression if transpilation fails.
    """
    # Wrap in SELECT to make it a valid statement
    wrapped = f"SELECT {expr} FROM DUAL"
    result = transpile_sql(wrapped, pretty=False)
    if result.success:
        out = result.output_sql
        # Strip the wrapping
        upper = out.upper()
        if upper.startswith("SELECT "):
            out = out[7:]
        # Remove trailing FROM DUAL / FROM dual
        for suffix in (" FROM DUAL", " FROM dual", " from dual"):
            if out.endswith(suffix):
                out = out[: -len(suffix)]
                break
        return out.strip()
    return expr
