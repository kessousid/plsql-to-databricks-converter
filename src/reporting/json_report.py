"""Generate JSON conversion reports."""

from __future__ import annotations

import json
from dataclasses import asdict

from src.reporting.report_model import ConversionReport


def generate_json_report(report: ConversionReport) -> str:
    """Serialise a ConversionReport to a JSON string."""
    data = asdict(report)
    return json.dumps(data, indent=2, default=str)
