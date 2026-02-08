"""Convert Oracle DDL statements to Databricks SQL."""

from __future__ import annotations

from dataclasses import dataclass, field

from src.parser.ast_nodes import SqlStatement
from src.converter.sql_transpiler import transpile_sql


@dataclass
class DdlConversion:
    code: str = ""
    confidence: float = 1.0
    warnings: list[str] = field(default_factory=list)


def convert_ddl_pyspark(node: SqlStatement) -> DdlConversion:
    """DDL statement → spark.sql("...")."""
    result = transpile_sql(node.text)
    query = result.output_sql if result.success else node.text
    code = f'spark.sql("""{query}""")'
    return DdlConversion(code=code, confidence=0.85 if result.success else 0.5, warnings=result.errors)


def convert_ddl_sql(node: SqlStatement) -> DdlConversion:
    """DDL statement → transpiled Databricks SQL."""
    result = transpile_sql(node.text)
    code = (result.output_sql if result.success else node.text) + ";"
    return DdlConversion(code=code, confidence=0.85 if result.success else 0.5, warnings=result.errors)
