"""Convert Oracle triggers to Databricks patterns (CDF consumer / DLT)."""

from __future__ import annotations

from dataclasses import dataclass, field

from src.parser.ast_nodes import TriggerNode
from src.utils.config import OutputFormat


@dataclass
class TriggerConversion:
    name: str = ""
    code: str = ""
    confidence: float = 0.3  # triggers always need manual review
    warnings: list[str] = field(default_factory=list)


def convert_trigger_pyspark(node: TriggerNode) -> TriggerConversion:
    """Convert trigger → PySpark CDF consumer skeleton."""
    warnings = [
        f"Trigger '{node.name}' requires manual review.",
        "Consider: (1) Delta CDF consumer, (2) DLT expectations, (3) application-level logic.",
    ]
    events = ", ".join(node.events)
    lines = [
        f'# -------------------------------------------------------',
        f'# Trigger: {node.name}',
        f'# Original: {node.timing} {events} ON {node.table_name}',
        f'#   FOR EACH ROW: {node.for_each_row}',
        f'# -------------------------------------------------------',
        f'# TODO: Implement as Delta CDF consumer or DLT expectation',
        f'',
        f'def trigger_{node.name}(spark):',
        f'    """',
        f'    Converted from Oracle trigger {node.name}.',
        f'    {node.timing} {events} ON {node.table_name}',
        f'    """',
        f'    # Read Change Data Feed from the source table',
        f'    changes_df = (',
        f'        spark.readStream',
        f'        .format("delta")',
        f'        .option("readChangeFeed", "true")',
        f'        .table("{node.table_name}")',
        f'    )',
        f'',
        f'    # TODO: Implement trigger logic here',
        f'    # Original body needs manual conversion',
        f'    pass',
    ]
    return TriggerConversion(
        name=node.name, code="\n".join(lines),
        confidence=0.3, warnings=warnings,
    )


def convert_trigger_sql(node: TriggerNode) -> TriggerConversion:
    """Convert trigger → Databricks SQL comment block (no direct equivalent)."""
    events = ", ".join(node.events)
    warnings = [
        f"Trigger '{node.name}' has no direct Databricks SQL equivalent.",
        "Consider using DLT expectations, streaming tables, or application logic.",
    ]
    lines = [
        f"-- =============================================",
        f"-- Trigger: {node.name} (MANUAL REVIEW REQUIRED)",
        f"-- Original: {node.timing} {events} ON {node.table_name}",
        f"--   FOR EACH ROW: {node.for_each_row}",
        f"-- =============================================",
        f"-- Databricks does not support triggers.",
        f"-- Options:",
        f"--   1. Delta CDF consumer (Structured Streaming)",
        f"--   2. DLT expectations / quality rules",
        f"--   3. Application-level enforcement",
        f"-- TODO: Implement equivalent logic",
    ]
    return TriggerConversion(
        name=node.name, code="\n".join(lines),
        confidence=0.2, warnings=warnings,
    )
