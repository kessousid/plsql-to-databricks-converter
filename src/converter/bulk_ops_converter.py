"""Convert PL/SQL bulk operations (BULK COLLECT, FORALL) to PySpark/SQL."""

from __future__ import annotations

from dataclasses import dataclass, field

from src.parser.ast_nodes import ForallStatement, SqlStatement
from src.converter.sql_transpiler import transpile_sql


@dataclass
class BulkOpsConversion:
    code: str = ""
    confidence: float = 1.0
    warnings: list[str] = field(default_factory=list)


def convert_bulk_collect_pyspark(node: SqlStatement) -> BulkOpsConversion:
    """SELECT ... BULK COLLECT INTO → spark.sql().collect()."""
    result = transpile_sql(node.text)
    query = result.output_sql if result.success else node.text
    if len(node.into_variables) == 1:
        code = f'{node.into_variables[0]} = spark.sql("""{query}""").collect()'
    else:
        code = f'_bulk_result = spark.sql("""{query}""").collect()\n'
        for i, var in enumerate(node.into_variables):
            code += f"{var} = [row[{i}] for row in _bulk_result]\n"
    return BulkOpsConversion(code=code, confidence=0.85 if result.success else 0.5)


def convert_bulk_collect_sql(node: SqlStatement) -> BulkOpsConversion:
    """BULK COLLECT → regular SELECT INTO in Databricks SQL."""
    result = transpile_sql(node.text)
    query = result.output_sql if result.success else node.text
    vars_str = ", ".join(node.into_variables)
    code = f"SELECT INTO {vars_str}\n{query}"
    return BulkOpsConversion(code=code, confidence=0.7)


def convert_forall_pyspark(node: ForallStatement) -> BulkOpsConversion:
    """FORALL i IN low..high DML → Python for-loop with spark.sql()."""
    warnings: list[str] = []
    dml_text = ""
    if isinstance(node.dml_statement, SqlStatement):
        result = transpile_sql(node.dml_statement.text)
        dml_text = result.output_sql if result.success else node.dml_statement.text

    lines = [
        f"for {node.index_var} in range({node.range_low}, {node.range_high} + 1):",
        f'    spark.sql(f"""{dml_text}""")',
    ]
    if node.save_exceptions:
        warnings.append("SAVE EXCEPTIONS not directly supported; errors will propagate immediately")
        lines.insert(0, "_forall_errors = []")
        lines[1] = "    try:"
        lines.append(f'        spark.sql(f"""{dml_text}""")')
        lines.append("    except Exception as e:")
        lines.append(f"        _forall_errors.append(({node.index_var}, e))")
    return BulkOpsConversion(code="\n".join(lines), confidence=0.7, warnings=warnings)


def convert_forall_sql(node: ForallStatement) -> BulkOpsConversion:
    """FORALL → Databricks SQL FOR loop."""
    dml_text = ""
    if isinstance(node.dml_statement, SqlStatement):
        result = transpile_sql(node.dml_statement.text)
        dml_text = result.output_sql if result.success else node.dml_statement.text
    lines = [
        f"FOR {node.index_var} IN {node.range_low} .. {node.range_high} DO",
        f"  {dml_text};",
        "END FOR;",
    ]
    return BulkOpsConversion(code="\n".join(lines), confidence=0.7)
