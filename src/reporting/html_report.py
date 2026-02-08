"""Generate HTML conversion reports."""

from __future__ import annotations

from src.reporting.report_model import ConversionReport
from src.reporting.confidence_scorer import score_label, score_color


def generate_html_report(report: ConversionReport) -> str:
    """Generate a self-contained HTML report for a conversion run."""
    rows = ""
    for f in report.files:
        color = score_color(f.confidence)
        label = score_label(f.confidence)
        warnings_html = "<br>".join(f.warnings) if f.warnings else "&mdash;"
        errors_html = "<br>".join(f.errors) if f.errors else "&mdash;"
        rows += f"""
        <tr>
            <td>{_esc(f.source_file)}</td>
            <td>{_esc(f.object_name)}</td>
            <td>{_esc(f.source_type)}</td>
            <td style="color:{color};font-weight:bold">{f.confidence:.0%} ({label})</td>
            <td>{_esc(f.output_file)}</td>
            <td>{warnings_html}</td>
            <td>{errors_html}</td>
        </tr>"""

    overall_color = score_color(report.avg_confidence)
    overall_label = score_label(report.avg_confidence)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>PL/SQL Conversion Report</title>
<style>
  body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; margin: 2rem; }}
  h1 {{ color: #333; }}
  .summary {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 1rem; margin: 1.5rem 0; }}
  .card {{ background: #f8f9fa; border-radius: 8px; padding: 1rem; text-align: center; }}
  .card .value {{ font-size: 2rem; font-weight: bold; }}
  .card .label {{ color: #666; font-size: 0.9rem; }}
  table {{ border-collapse: collapse; width: 100%; margin-top: 1rem; }}
  th, td {{ border: 1px solid #dee2e6; padding: 0.5rem 0.75rem; text-align: left; }}
  th {{ background: #343a40; color: white; }}
  tr:nth-child(even) {{ background: #f8f9fa; }}
</style>
</head>
<body>
<h1>Oracle PL/SQL &rarr; Databricks Conversion Report</h1>
<p><strong>Run:</strong> {_esc(report.run_id)} &middot; <strong>Date:</strong> {_esc(report.timestamp)}</p>
<p><strong>Input:</strong> {_esc(report.input_path)} &middot; <strong>Output format:</strong> {_esc(report.output_format)}</p>

<div class="summary">
  <div class="card"><div class="value">{report.total_files}</div><div class="label">Total Files</div></div>
  <div class="card"><div class="value" style="color:#28a745">{report.successful}</div><div class="label">Successful</div></div>
  <div class="card"><div class="value" style="color:#dc3545">{report.failed}</div><div class="label">Failed</div></div>
  <div class="card"><div class="value" style="color:{overall_color}">{report.avg_confidence:.0%}</div><div class="label">Avg Confidence ({overall_label})</div></div>
</div>

<table>
<thead>
<tr><th>Source File</th><th>Object</th><th>Type</th><th>Confidence</th><th>Output File</th><th>Warnings</th><th>Errors</th></tr>
</thead>
<tbody>
{rows}
</tbody>
</table>
</body>
</html>"""


def _esc(s: str) -> str:
    """Minimal HTML escaping."""
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
