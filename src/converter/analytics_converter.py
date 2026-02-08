"""Convert Oracle analytic / window functions and PIVOT/UNPIVOT.

Most of the heavy lifting is done by sqlglot; this module handles edge cases.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from src.converter.sql_transpiler import transpile_sql, transpile_expression


@dataclass
class AnalyticsConversion:
    code: str = ""
    confidence: float = 1.0
    warnings: list[str] = field(default_factory=list)


def convert_connect_by_pyspark(sql_text: str) -> AnalyticsConversion:
    """Convert Oracle CONNECT BY / START WITH to a PySpark recursive CTE.

    sqlglot handles this for basic cases; we wrap it and flag complex ones.
    """
    result = transpile_sql(sql_text)
    if result.success and "CONNECT BY" not in result.output_sql.upper():
        return AnalyticsConversion(
            code=f'spark.sql("""{result.output_sql}""")',
            confidence=0.8,
        )
    # Fallback: leave as comment + original
    return AnalyticsConversion(
        code=f'# TODO: Manual CONNECT BY conversion needed\nspark.sql("""{sql_text}""")',
        confidence=0.3,
        warnings=["CONNECT BY hierarchy query requires manual conversion to recursive CTE"],
    )


def convert_model_clause(sql_text: str) -> AnalyticsConversion:
    """Oracle MODEL clause has no direct Databricks equivalent."""
    return AnalyticsConversion(
        code=f"-- TODO: MODEL clause requires manual rewrite\n-- Original: {sql_text}",
        confidence=0.1,
        warnings=["MODEL clause has no Databricks equivalent — rewrite with window functions or CTEs"],
    )


def convert_analytic_sql(sql_text: str) -> AnalyticsConversion:
    """General analytic SQL — delegate to sqlglot."""
    result = transpile_sql(sql_text)
    return AnalyticsConversion(
        code=result.output_sql,
        confidence=0.9 if result.success else 0.5,
        warnings=result.errors,
    )
