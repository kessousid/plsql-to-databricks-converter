"""Convert PL/SQL dynamic SQL (EXECUTE IMMEDIATE) to PySpark/SQL."""

from __future__ import annotations

from dataclasses import dataclass, field

from src.parser.ast_nodes import ExecuteImmediateStatement


@dataclass
class DynamicSqlConversion:
    code: str = ""
    confidence: float = 1.0
    warnings: list[str] = field(default_factory=list)


def convert_execute_immediate_pyspark(node: ExecuteImmediateStatement) -> DynamicSqlConversion:
    """EXECUTE IMMEDIATE → spark.sql(variable)."""
    warnings: list[str] = []
    sql_expr = node.sql_expression.strip()

    if node.using_params:
        warnings.append("USING bind variables converted to f-string interpolation — review for SQL injection")
        for i, param in enumerate(node.using_params):
            sql_expr = sql_expr.replace(f":{i+1}", f"{{{param}}}")
            # Named binds
            sql_expr = sql_expr.replace(f":{param}", f"{{{param}}}")

    if node.into_variables:
        vars_str = ", ".join(node.into_variables)
        if len(node.into_variables) == 1:
            code = f'{node.into_variables[0]} = spark.sql(f{sql_expr}).first()[0]'
        else:
            code = f'_row = spark.sql(f{sql_expr}).first()\n'
            for i, var in enumerate(node.into_variables):
                code += f"{var} = _row[{i}]\n"
    elif node.returning_into:
        vars_str = ", ".join(node.returning_into)
        code = f'_result = spark.sql(f{sql_expr}).first()\n'
        for i, var in enumerate(node.returning_into):
            code += f"{var} = _result[{i}]\n"
    else:
        code = f'spark.sql(f{sql_expr})'

    return DynamicSqlConversion(code=code, confidence=0.7, warnings=warnings)


def convert_execute_immediate_sql(node: ExecuteImmediateStatement) -> DynamicSqlConversion:
    """EXECUTE IMMEDIATE → Databricks SQL EXECUTE IMMEDIATE."""
    warnings: list[str] = []
    sql_expr = node.sql_expression.strip()

    parts = [f"EXECUTE IMMEDIATE {sql_expr}"]
    if node.into_variables:
        parts.append(f"INTO {', '.join(node.into_variables)}")
    if node.using_params:
        parts.append(f"USING {', '.join(node.using_params)}")

    return DynamicSqlConversion(
        code="\n".join(parts) + ";",
        confidence=0.8,
        warnings=warnings,
    )
