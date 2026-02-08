"""Convert PL/SQL cursor operations to PySpark or Databricks SQL."""

from __future__ import annotations

from dataclasses import dataclass, field

from src.parser.ast_nodes import (
    CursorDeclaration, OpenCursorStatement, FetchStatement,
    CloseCursorStatement, LoopStatement, LoopType,
)
from src.converter.sql_transpiler import transpile_sql
from src.utils.config import OutputFormat


@dataclass
class CursorConversion:
    code: str = ""
    confidence: float = 1.0
    warnings: list[str] = field(default_factory=list)


def convert_cursor_declaration_pyspark(node: CursorDeclaration) -> CursorConversion:
    """Convert CURSOR declaration to a PySpark SQL string variable."""
    result = transpile_sql(node.query)
    query = result.output_sql if result.success else node.query
    code = f'{node.name}_sql = """{query}"""'
    return CursorConversion(code=code, confidence=0.9 if result.success else 0.6)


def convert_cursor_declaration_sql(node: CursorDeclaration) -> CursorConversion:
    """Cursor declarations are inlined in Databricks SQL via FOR loops."""
    result = transpile_sql(node.query)
    query = result.output_sql if result.success else node.query
    code = f"-- Cursor {node.name}: {query}"
    return CursorConversion(code=code, confidence=0.9 if result.success else 0.6)


def convert_open_cursor_pyspark(node: OpenCursorStatement) -> CursorConversion:
    """OPEN cursor → spark.sql(cursor_sql)."""
    params = ""
    if node.parameters:
        params = ".format(" + ", ".join(f"{p}" for p in node.parameters) + ")"
    code = f"{node.cursor_name}_rows = spark.sql({node.cursor_name}_sql{params}).collect()\n"
    code += f"{node.cursor_name}_idx = 0"
    return CursorConversion(code=code)


def convert_fetch_pyspark(node: FetchStatement) -> CursorConversion:
    """FETCH cursor INTO → index-based row access."""
    warnings: list[str] = []
    if node.bulk_collect:
        code = f"{', '.join(node.into_variables)} = {node.cursor_name}_rows"
        if node.limit:
            code = f"{', '.join(node.into_variables)} = {node.cursor_name}_rows[:{node.limit}]"
        return CursorConversion(code=code, confidence=0.8)

    assignments: list[str] = []
    for i, var in enumerate(node.into_variables):
        assignments.append(f"{var} = {node.cursor_name}_rows[{node.cursor_name}_idx][{i}]")
    code = "\n".join(assignments)
    code += f"\n{node.cursor_name}_idx += 1"
    return CursorConversion(code=code, confidence=0.85, warnings=warnings)


def convert_close_cursor_pyspark(node: CloseCursorStatement) -> CursorConversion:
    """CLOSE cursor → del reference."""
    code = f"del {node.cursor_name}_rows  # CLOSE {node.cursor_name}"
    return CursorConversion(code=code)


def convert_cursor_for_loop_pyspark(node: LoopStatement) -> CursorConversion:
    """FOR rec IN cursor / FOR rec IN (SELECT ...) → for loop over spark.sql()."""
    if node.loop_type == LoopType.FOR_SELECT:
        result = transpile_sql(node.select_query or "")
        query = result.output_sql if result.success else node.select_query
        code = f'for {node.iterator_var} in spark.sql("""{query}""").collect():'
        return CursorConversion(code=code, confidence=0.9 if result.success else 0.6)

    if node.loop_type == LoopType.FOR_CURSOR:
        params = ""
        if node.cursor_params:
            params = ".format(" + ", ".join(node.cursor_params) + ")"
        code = f"for {node.iterator_var} in spark.sql({node.cursor_name}_sql{params}).collect():"
        return CursorConversion(code=code, confidence=0.85)

    return CursorConversion(code="# unsupported cursor loop", confidence=0.3)


def convert_cursor_for_loop_sql(node: LoopStatement) -> CursorConversion:
    """FOR rec IN (SELECT ...) DO → Databricks SQL scripting."""
    if node.loop_type == LoopType.FOR_SELECT:
        result = transpile_sql(node.select_query or "")
        query = result.output_sql if result.success else node.select_query
        code = f"FOR {node.iterator_var} AS {query} DO"
        return CursorConversion(code=code, confidence=0.9 if result.success else 0.6)

    if node.loop_type == LoopType.FOR_CURSOR:
        code = f"FOR {node.iterator_var} AS {node.cursor_name} DO"
        return CursorConversion(code=code, confidence=0.8)

    return CursorConversion(code="-- unsupported cursor loop", confidence=0.3)
