# Databricks notebook source
# MAGIC %md
# MAGIC # 04 — Converter
# MAGIC Walks each AST and produces converted code via the orchestrator.

# COMMAND ----------

import sys, os
project_root = os.path.abspath(os.path.join(os.getcwd(), ".."))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from src.converter.orchestrator import ConversionOrchestrator, ConversionResult
from src.utils.config import OutputFormat

# COMMAND ----------

def convert_units(parsed_units, output_format: OutputFormat):
    """Convert parsed (unit, AST) pairs into ConversionResult objects.

    Returns
    -------
    list[ConversionResult]
    """
    orchestrator = ConversionOrchestrator(output_format)
    results = []

    for unit, ast_node in parsed_units:
        result = orchestrator.convert(ast_node, name=unit.name)
        result.source_file = getattr(unit, "source_file", "")  # type: ignore[attr-defined]
        results.append(result)

        status = "OK" if not result.errors else "ERROR"
        print(f"  [{status}] {unit.name} — confidence {result.confidence:.0%}")

    print(f"[Converter] {len(results)} unit(s) converted")
    return results
