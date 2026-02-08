"""Convert PL/SQL procedures and functions to PySpark or Databricks SQL."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List

from src.parser.ast_nodes import (
    ProcedureNode, FunctionNode, Parameter, ParameterMode,
)
from src.mappings.data_types import map_oracle_type
from src.utils.config import OutputFormat


@dataclass
class ConvertedProcedure:
    """Result of converting a procedure/function."""
    name: str
    output_format: OutputFormat
    code: str = ""
    confidence: float = 1.0
    warnings: list[str] = field(default_factory=list)


def convert_procedure_pyspark(node: ProcedureNode) -> ConvertedProcedure:
    """Convert a ProcedureNode to a PySpark Python function signature."""
    params = _build_python_params(node.parameters)
    sig = f"def {node.name}(spark{', ' + params if params else ''}):"
    return ConvertedProcedure(name=node.name, output_format=OutputFormat.PYSPARK, code=sig)


def convert_function_pyspark(node: FunctionNode) -> ConvertedProcedure:
    """Convert a FunctionNode to a PySpark Python function signature."""
    params = _build_python_params(node.parameters)
    ret_comment = f"  # Returns: {map_oracle_type(node.return_type)}"
    sig = f"def {node.name}(spark{', ' + params if params else ''}):"
    return ConvertedProcedure(name=node.name, output_format=OutputFormat.PYSPARK, code=sig + "\n" + ret_comment)


def convert_procedure_sql(node: ProcedureNode) -> ConvertedProcedure:
    """Convert a ProcedureNode to Databricks SQL CREATE PROCEDURE."""
    params = _build_sql_params(node.parameters)
    header = f"CREATE OR REPLACE PROCEDURE {node.name}({params})"
    return ConvertedProcedure(name=node.name, output_format=OutputFormat.DATABRICKS_SQL, code=header)


def convert_function_sql(node: FunctionNode) -> ConvertedProcedure:
    """Convert a FunctionNode to Databricks SQL CREATE FUNCTION."""
    params = _build_sql_params(node.parameters)
    ret = map_oracle_type(node.return_type)
    header = f"CREATE OR REPLACE FUNCTION {node.name}({params})\nRETURNS {ret}"
    return ConvertedProcedure(name=node.name, output_format=OutputFormat.DATABRICKS_SQL, code=header)


# ---------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------
def _build_python_params(params: List[Parameter]) -> str:
    parts: list[str] = []
    for p in params:
        annotation = map_oracle_type(p.data_type)
        default = ""
        if p.default_value is not None:
            default = f"={p.default_value}"
        elif p.mode == ParameterMode.OUT:
            default = "=None"
        parts.append(f"{p.name}{default}")
    return ", ".join(parts)


def _build_sql_params(params: List[Parameter]) -> str:
    parts: list[str] = []
    for p in params:
        spark_type = map_oracle_type(p.data_type)
        parts.append(f"{p.name} {spark_type}")
    return ", ".join(parts)
