# Databricks notebook source
# MAGIC %md
# MAGIC # 01 — Driver
# MAGIC Entry point for the PL/SQL to Databricks conversion pipeline.
# MAGIC
# MAGIC Configure via widgets, then **Run All** to execute the full pipeline.

# COMMAND ----------

# Widgets — configure the conversion run
dbutils.widgets.text("input_path", "/mnt/plsql_source", "Input Path (DBFS)")
dbutils.widgets.text("output_path", "/mnt/plsql_output", "Output Path (DBFS)")
dbutils.widgets.dropdown("output_format", "pyspark", ["pyspark", "databricks_sql"], "Output Format")
dbutils.widgets.text("catalog_name", "main", "Unity Catalog Name")
dbutils.widgets.text("schema_name", "default", "Schema Name")

# COMMAND ----------

# Read widget values
input_path = dbutils.widgets.get("input_path")
output_path = dbutils.widgets.get("output_path")
output_format = dbutils.widgets.get("output_format")
catalog_name = dbutils.widgets.get("catalog_name")
schema_name = dbutils.widgets.get("schema_name")

print(f"Input:  {input_path}")
print(f"Output: {output_path}")
print(f"Format: {output_format}")

# COMMAND ----------

# Build configuration
import sys, os
project_root = os.path.abspath(os.path.join(os.getcwd(), ".."))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from src.utils.config import ConversionConfig, OutputFormat

config = ConversionConfig(
    input_path=input_path,
    output_path=output_path,
    output_format=OutputFormat(output_format),
    catalog_name=catalog_name,
    schema_name=schema_name,
)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Step 1 — File Ingestion

# COMMAND ----------

# %run ./02_file_ingestion

from src.utils.file_utils import discover_files, read_text
from src.parser.compilation_unit_splitter import split_units

source_files = discover_files(config.input_path, config.file_extensions)
print(f"Discovered {len(source_files)} source file(s)")

all_units = []
for fpath in source_files:
    content = read_text(fpath)
    units = split_units(content)
    for u in units:
        u.source_file = fpath  # type: ignore[attr-defined]
    all_units.extend(units)

print(f"Split into {len(all_units)} compilation unit(s)")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Step 2 — Parse

# COMMAND ----------

from src.parser.preprocessor import preprocess
from src.parser.lexer import Lexer
from src.parser.parser import Parser

parsed_units = []
parse_errors = []

for unit in all_units:
    try:
        cleaned = preprocess(unit.source)
        tokens = Lexer(cleaned).tokenize()
        ast_node = Parser(tokens).parse()
        parsed_units.append((unit, ast_node))
    except Exception as exc:
        parse_errors.append((unit, str(exc)))

print(f"Parsed: {len(parsed_units)} OK, {len(parse_errors)} errors")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Step 3 — Convert

# COMMAND ----------

from src.converter.orchestrator import ConversionOrchestrator

orchestrator = ConversionOrchestrator(config.output_format)
conversion_results = []

for unit, ast_node in parsed_units:
    result = orchestrator.convert(ast_node, name=unit.name)
    result.source_file = getattr(unit, "source_file", "")  # type: ignore[attr-defined]
    conversion_results.append(result)

print(f"Converted {len(conversion_results)} unit(s)")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Step 4 — Generate Output

# COMMAND ----------

from src.generator.pyspark_generator import generate_pyspark_file
from src.generator.databricks_sql_generator import generate_databricks_sql_file
from src.utils.file_utils import write_text

ext = ".py" if config.output_format == OutputFormat.PYSPARK else ".sql"

for result in conversion_results:
    output_name = result.name.replace(".", "_") + ext
    output_file = os.path.join(config.output_path, output_name)
    if config.output_format == OutputFormat.PYSPARK:
        content = generate_pyspark_file(result)
    else:
        content = generate_databricks_sql_file(result)
    write_text(output_file, content)
    result.output_file = output_file  # type: ignore[attr-defined]

print(f"Wrote {len(conversion_results)} output file(s) to {config.output_path}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Step 5 — Report

# COMMAND ----------

import uuid
from src.reporting.report_model import ConversionReport, FileReport
from src.reporting.html_report import generate_html_report
from src.reporting.json_report import generate_json_report

report = ConversionReport(
    run_id=str(uuid.uuid4())[:8],
    input_path=config.input_path,
    output_path=config.output_path,
    output_format=config.output_format.value,
)

for result in conversion_results:
    fr = FileReport(
        source_file=getattr(result, "source_file", ""),
        source_type=result.source_type,
        object_name=result.name,
        output_file=getattr(result, "output_file", ""),
        confidence=result.confidence,
        warnings=result.warnings,
        errors=result.errors,
    )
    report.add(fr)

# Also add parse errors
for unit, err in parse_errors:
    fr = FileReport(
        source_file=getattr(unit, "source_file", ""),
        source_type=unit.unit_type.name,
        object_name=unit.name,
        confidence=0.0,
        errors=[err],
    )
    report.add(fr)

# Write reports
html_path = os.path.join(config.output_path, "conversion_report.html")
json_path = os.path.join(config.output_path, "conversion_report.json")
write_text(html_path, generate_html_report(report))
write_text(json_path, generate_json_report(report))

print(f"Report: {html_path}")
print(f"Avg confidence: {report.avg_confidence:.0%}")
print(f"Files: {report.total_files} total, {report.successful} success, {report.failed} failed")

# COMMAND ----------

# Display the HTML report inline
displayHTML(generate_html_report(report))
