"""Flask web application for PL/SQL to Databricks conversion."""

import os
import sys
import uuid
import shutil
import tempfile
import zipfile
from io import BytesIO

from flask import Flask, render_template, request, jsonify, send_file

# Ensure the project root is on sys.path so `src.*` imports work
_project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)

from src.parser.compilation_unit_splitter import split_units
from src.parser.parser import parse_plsql
from src.converter.orchestrator import ConversionOrchestrator
from src.generator.pyspark_generator import generate_pyspark_file
from src.generator.databricks_sql_generator import generate_databricks_sql_file
from src.reporting.report_model import ConversionReport, FileReport
from src.reporting.html_report import generate_html_report
from src.utils.config import OutputFormat

app = Flask(__name__)

ALLOWED_EXTENSIONS = {".sql", ".prc", ".fnc", ".pks", ".pkb", ".trg"}

# In-memory store for completed conversion results (job_id -> zip bytes)
_jobs: dict[str, bytes] = {}


def _allowed_file(filename: str) -> bool:
    _, ext = os.path.splitext(filename)
    return ext.lower() in ALLOWED_EXTENSIONS


def _convert_source(source: str, filename: str, output_format: OutputFormat):
    """Run the full conversion pipeline on a single source string.

    Returns a list of dicts with per-unit results.
    """
    units = split_units(source)
    if not units:
        return [{
            "name": filename,
            "code": "",
            "confidence": 0.0,
            "warnings": ["No compilation units found"],
            "errors": ["Could not parse any PL/SQL units from this file"],
            "source_type": "",
        }]

    results = []
    orch = ConversionOrchestrator(output_format)
    for unit in units:
        try:
            ast_node = parse_plsql(unit.source)
        except Exception as exc:
            results.append({
                "name": unit.name,
                "code": "",
                "confidence": 0.0,
                "warnings": [],
                "errors": [f"Parse error: {exc}"],
                "source_type": str(unit.unit_type.value) if unit.unit_type else "",
            })
            continue

        conv_result = orch.convert(ast_node, name=unit.name)

        if output_format == OutputFormat.PYSPARK:
            generated = generate_pyspark_file(conv_result)
            ext = ".py"
        else:
            generated = generate_databricks_sql_file(conv_result)
            ext = ".sql"

        results.append({
            "name": unit.name,
            "output_filename": f"{unit.name}{ext}",
            "code": generated,
            "confidence": conv_result.confidence,
            "warnings": conv_result.warnings,
            "errors": conv_result.errors,
            "source_type": conv_result.source_type,
        })

    return results


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/convert", methods=["POST"])
def api_convert():
    files = request.files.getlist("files[]")
    if not files or all(f.filename == "" for f in files):
        return jsonify({"error": "No files uploaded"}), 400

    output_format_str = request.form.get("output_format", "pyspark")
    try:
        output_format = OutputFormat(output_format_str)
    except ValueError:
        return jsonify({"error": f"Invalid output format: {output_format_str}"}), 400

    catalog_name = request.form.get("catalog_name", "main")
    schema_name = request.form.get("schema_name", "default")

    all_results = []
    report = ConversionReport(
        run_id=str(uuid.uuid4())[:8],
        output_format=output_format_str,
    )

    for uploaded_file in files:
        if not uploaded_file.filename or not _allowed_file(uploaded_file.filename):
            continue

        source = uploaded_file.read().decode("utf-8", errors="replace")
        file_results = _convert_source(source, uploaded_file.filename, output_format)

        for r in file_results:
            fr = FileReport(
                source_file=uploaded_file.filename,
                source_type=r.get("source_type", ""),
                object_name=r["name"],
                output_file=r.get("output_filename", r["name"]),
                confidence=r["confidence"],
                warnings=r["warnings"],
                errors=r["errors"],
                line_count_source=source.count("\n") + 1,
                line_count_output=r["code"].count("\n") + 1 if r["code"] else 0,
            )
            report.add(fr)

        all_results.extend(file_results)

    if not all_results:
        return jsonify({"error": "No valid PL/SQL files found in upload"}), 400

    # Generate HTML report
    report_html = generate_html_report(report)

    # Build zip archive in memory
    zip_buffer = BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        for r in all_results:
            if r["code"]:
                zf.writestr(r.get("output_filename", r["name"]), r["code"])
        zf.writestr("conversion_report.html", report_html)
    zip_bytes = zip_buffer.getvalue()

    # Store for download
    job_id = report.run_id
    _jobs[job_id] = zip_bytes

    return jsonify({
        "job_id": job_id,
        "files": all_results,
        "report_html": report_html,
        "summary": {
            "total_files": report.total_files,
            "successful": report.successful,
            "failed": report.failed,
            "avg_confidence": round(report.avg_confidence, 2),
        },
    })


@app.route("/api/download/<job_id>")
def api_download(job_id: str):
    zip_bytes = _jobs.get(job_id)
    if not zip_bytes:
        return jsonify({"error": "Job not found or expired"}), 404

    return send_file(
        BytesIO(zip_bytes),
        mimetype="application/zip",
        as_attachment=True,
        download_name=f"conversion_{job_id}.zip",
    )


if __name__ == "__main__":
    print("Starting PL/SQL to Databricks Converter — http://localhost:5000")
    app.run(debug=True, host="127.0.0.1", port=5000)
