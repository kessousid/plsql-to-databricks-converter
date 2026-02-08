"""Convert Oracle object types to Python dataclasses or Databricks SQL STRUCTs."""

from __future__ import annotations

from dataclasses import dataclass, field

from src.parser.ast_nodes import ObjectTypeDeclaration
from src.mappings.data_types import map_oracle_type


@dataclass
class ObjectTypeConversion:
    code: str = ""
    confidence: float = 1.0
    warnings: list[str] = field(default_factory=list)


def convert_object_type_pyspark(node: ObjectTypeDeclaration) -> ObjectTypeConversion:
    """Convert Oracle object type → Python @dataclass."""
    warnings: list[str] = []
    lines = [
        "from dataclasses import dataclass",
        "",
        "@dataclass",
        f"class {node.name}:",
        f'    """Converted from Oracle TYPE {node.name} AS OBJECT."""',
    ]
    if not node.attributes:
        lines.append("    pass")
    for attr in node.attributes:
        spark_type = map_oracle_type(attr.data_type)
        py_type = _spark_to_python_type(spark_type)
        default = f" = {attr.default_value}" if attr.default_value else ""
        if not default and not attr.not_null:
            default = " = None"
            py_type = f"{py_type} | None"
        lines.append(f"    {attr.name}: {py_type}{default}")

    if node.parent_type:
        warnings.append(f"UNDER {node.parent_type} inheritance converted to simple class — review manually")

    return ObjectTypeConversion(code="\n".join(lines), confidence=0.8, warnings=warnings)


def convert_object_type_sql(node: ObjectTypeDeclaration) -> ObjectTypeConversion:
    """Convert Oracle object type → Databricks SQL STRUCT<...>."""
    fields: list[str] = []
    for attr in node.attributes:
        spark_type = map_oracle_type(attr.data_type)
        fields.append(f"{attr.name}: {spark_type}")
    struct_def = ", ".join(fields)
    code = f"-- TYPE {node.name} AS OBJECT → STRUCT<{struct_def}>"
    return ObjectTypeConversion(code=code, confidence=0.8)


def _spark_to_python_type(spark_type: str) -> str:
    """Map a Spark SQL type name to a Python type hint."""
    mapping = {
        "STRING": "str",
        "INT": "int",
        "SMALLINT": "int",
        "BIGINT": "int",
        "FLOAT": "float",
        "DOUBLE": "float",
        "BOOLEAN": "bool",
        "BINARY": "bytes",
        "TIMESTAMP": "str",
        "DATE": "str",
    }
    base = spark_type.split("(")[0].upper()
    return mapping.get(base, "str")
