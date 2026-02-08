"""Convert Oracle collections (VARRAY, nested table, associative array) to PySpark/SQL."""

from __future__ import annotations

from dataclasses import dataclass, field

from src.parser.ast_nodes import CollectionTypeDeclaration
from src.mappings.data_types import map_oracle_type


@dataclass
class CollectionConversion:
    code: str = ""
    confidence: float = 1.0
    warnings: list[str] = field(default_factory=list)


def convert_collection_pyspark(node: CollectionTypeDeclaration) -> CollectionConversion:
    """Convert Oracle collection types to Python equivalents."""
    elem = map_oracle_type(node.element_type)
    warnings: list[str] = []

    if node.collection_kind == "VARRAY":
        code = f"# TYPE {node.name} IS VARRAY({node.size_limit}) OF {node.element_type}\n"
        code += f"{node.name} = list  # Python list (max {node.size_limit} elements)"
        return CollectionConversion(code=code, confidence=0.8, warnings=warnings)

    if node.collection_kind == "NESTED_TABLE":
        code = f"# TYPE {node.name} IS TABLE OF {node.element_type}\n"
        code += f"{node.name} = list  # Python list"
        return CollectionConversion(code=code, confidence=0.8)

    if node.collection_kind == "ASSOCIATIVE_ARRAY":
        idx = map_oracle_type(node.index_type or "VARCHAR2")
        code = f"# TYPE {node.name} IS TABLE OF {node.element_type} INDEX BY {node.index_type}\n"
        code += f"{node.name} = dict  # Python dict[{idx}, {elem}]"
        return CollectionConversion(code=code, confidence=0.8)

    if node.collection_kind == "REF_CURSOR":
        code = f"# TYPE {node.name} IS REF CURSOR\n"
        code += f"# Use spark.sql() to execute queries and iterate results"
        return CollectionConversion(code=code, confidence=0.7)

    warnings.append(f"Unknown collection kind: {node.collection_kind}")
    return CollectionConversion(
        code=f"# TYPE {node.name} — unsupported collection kind: {node.collection_kind}",
        confidence=0.3, warnings=warnings,
    )


def convert_collection_sql(node: CollectionTypeDeclaration) -> CollectionConversion:
    """Convert Oracle collection types to Databricks SQL types."""
    elem = map_oracle_type(node.element_type)

    if node.collection_kind in ("VARRAY", "NESTED_TABLE"):
        code = f"-- TYPE {node.name} IS TABLE/VARRAY OF {node.element_type}\n"
        code += f"-- Use ARRAY<{elem}> in Databricks SQL"
        return CollectionConversion(code=code, confidence=0.8)

    if node.collection_kind == "ASSOCIATIVE_ARRAY":
        idx = map_oracle_type(node.index_type or "VARCHAR2")
        code = f"-- TYPE {node.name} IS TABLE OF {node.element_type} INDEX BY {node.index_type}\n"
        code += f"-- Use MAP<{idx}, {elem}> in Databricks SQL"
        return CollectionConversion(code=code, confidence=0.8)

    return CollectionConversion(
        code=f"-- TYPE {node.name} — unsupported: {node.collection_kind}",
        confidence=0.3,
    )
