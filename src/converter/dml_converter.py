"""Convert PL/SQL DML statements (SELECT INTO, INSERT, UPDATE, DELETE, MERGE)."""

from __future__ import annotations

from dataclasses import dataclass, field

from src.parser.ast_nodes import SqlStatement
from src.converter.sql_transpiler import transpile_sql


@dataclass
class DmlConversion:
    code: str = ""
    confidence: float = 1.0
    warnings: list[str] = field(default_factory=list)


def convert_select_into_pyspark(node: SqlStatement) -> DmlConversion:
    """SELECT ... INTO var → var = spark.sql("...").first()[0]."""
    result = transpile_sql(node.text)
    query = result.output_sql if result.success else node.text
    confidence = 0.9 if result.success else 0.5

    if node.bulk_collect:
        if len(node.into_variables) == 1:
            code = f'{node.into_variables[0]} = spark.sql("""{query}""").collect()'
        else:
            code = f'_rows = spark.sql("""{query}""").collect()\n'
            for i, var in enumerate(node.into_variables):
                code += f"{var} = [r[{i}] for r in _rows]\n"
    elif len(node.into_variables) == 1:
        code = f'{node.into_variables[0]} = spark.sql("""{query}""").first()[0]'
    else:
        code = f'_row = spark.sql("""{query}""").first()\n'
        for i, var in enumerate(node.into_variables):
            code += f"{var} = _row[{i}]\n"

    return DmlConversion(code=code, confidence=confidence, warnings=result.errors)


def convert_select_into_sql(node: SqlStatement) -> DmlConversion:
    """SELECT ... INTO var → SET var = (SELECT ...)."""
    result = transpile_sql(node.text)
    query = result.output_sql if result.success else node.text

    if len(node.into_variables) == 1:
        code = f"SET {node.into_variables[0]} = ({query})"
    else:
        code = f"SELECT {', '.join(node.into_variables)}\nINTO {', '.join(node.into_variables)}\nFROM ({query})"

    return DmlConversion(code=code, confidence=0.85 if result.success else 0.5)


def convert_dml_pyspark(node: SqlStatement) -> DmlConversion:
    """INSERT/UPDATE/DELETE/MERGE → spark.sql("...")."""
    result = transpile_sql(node.text)
    query = result.output_sql if result.success else node.text
    code = f'spark.sql("""{query}""")'
    return DmlConversion(code=code, confidence=0.9 if result.success else 0.5, warnings=result.errors)


def convert_dml_sql(node: SqlStatement) -> DmlConversion:
    """INSERT/UPDATE/DELETE/MERGE → transpiled SQL."""
    result = transpile_sql(node.text)
    code = result.output_sql if result.success else node.text
    return DmlConversion(code=code + ";", confidence=0.9 if result.success else 0.5, warnings=result.errors)
