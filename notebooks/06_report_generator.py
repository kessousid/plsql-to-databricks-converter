# Databricks notebook source
# MAGIC %md
# MAGIC # 06 — Report Generator
# MAGIC Builds HTML and JSON conversion reports with confidence scores.

# COMMAND ----------

import sys, os, uuid
project_root = os.path.abspath(os.path.join(os.getcwd(), ".."))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from src.reporting.report_model import ConversionReport, FileReport
from src.reporting.html_report import generate_html_report
from src.reporting.json_report import generate_json_report
from src.utils.file_utils import write_text

# COMMAND ----------

def build_report(conversion_results, parse_errors, config):
    """Build and write the conversion report.

    Returns
    -------
    ConversionReport
    """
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
            line_count_output=len(result.output_code.split("\n")),
        )
        report.add(fr)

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
    os.makedirs(config.output_path, exist_ok=True)
    html_path = os.path.join(config.output_path, "conversion_report.html")
    json_path = os.path.join(config.output_path, "conversion_report.json")
    write_text(html_path, generate_html_report(report))
    write_text(json_path, generate_json_report(report))

    print(f"[Report] HTML: {html_path}")
    print(f"[Report] JSON: {json_path}")
    print(f"[Report] Avg confidence: {report.avg_confidence:.0%}")
    print(f"[Report] {report.total_files} total, {report.successful} success, {report.failed} failed")

    return report
