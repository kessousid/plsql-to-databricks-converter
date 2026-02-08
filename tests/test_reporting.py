"""Tests for reporting modules: report_model, confidence_scorer, html_report, json_report."""

import json
import pytest

from src.reporting.report_model import ConversionReport, FileReport
from src.reporting.confidence_scorer import score_label, score_color, overall_confidence
from src.reporting.html_report import generate_html_report
from src.reporting.json_report import generate_json_report


# ---------------------------------------------------------------------------
# ConversionReport / FileReport
# ---------------------------------------------------------------------------
class TestReportModel:
    def test_empty_report(self):
        r = ConversionReport(run_id="test1", input_path="/in", output_path="/out", output_format="pyspark")
        assert r.total_files == 0
        assert r.successful == 0
        assert r.failed == 0
        assert r.avg_confidence == 0.0

    def test_add_successful_file(self):
        r = ConversionReport(run_id="r1")
        fr = FileReport(source_file="a.sql", object_name="proc_a", confidence=0.9)
        r.add(fr)
        assert r.total_files == 1
        assert r.successful == 1
        assert r.failed == 0
        assert r.avg_confidence == 0.9

    def test_add_failed_file(self):
        r = ConversionReport(run_id="r2")
        fr = FileReport(source_file="b.sql", object_name="proc_b", confidence=0.0, errors=["parse error"])
        r.add(fr)
        assert r.total_files == 1
        assert r.successful == 0
        assert r.failed == 1

    def test_add_multiple_files(self):
        r = ConversionReport(run_id="r3")
        r.add(FileReport(source_file="a.sql", confidence=0.8))
        r.add(FileReport(source_file="b.sql", confidence=0.6))
        r.add(FileReport(source_file="c.sql", confidence=0.0, errors=["err"]))
        assert r.total_files == 3
        assert r.successful == 2
        assert r.failed == 1
        assert abs(r.avg_confidence - (0.8 + 0.6 + 0.0) / 3) < 0.01

    def test_file_report_defaults(self):
        fr = FileReport()
        assert fr.source_file == ""
        assert fr.confidence == 1.0
        assert fr.warnings == []
        assert fr.errors == []
        assert fr.line_count_source == 0
        assert fr.line_count_output == 0

    def test_file_report_with_warnings(self):
        fr = FileReport(warnings=["w1", "w2"], source_type="ProcedureNode")
        assert len(fr.warnings) == 2
        assert fr.source_type == "ProcedureNode"


# ---------------------------------------------------------------------------
# ConfidenceScorer
# ---------------------------------------------------------------------------
class TestConfidenceScorer:
    def test_high(self):
        assert score_label(0.95) == "HIGH"
        assert score_label(0.90) == "HIGH"

    def test_medium(self):
        assert score_label(0.75) == "MEDIUM"
        assert score_label(0.70) == "MEDIUM"

    def test_low(self):
        assert score_label(0.55) == "LOW"
        assert score_label(0.50) == "LOW"

    def test_manual_review(self):
        assert score_label(0.35) == "MANUAL REVIEW"
        assert score_label(0.30) == "MANUAL REVIEW"

    def test_unsupported(self):
        assert score_label(0.1) == "UNSUPPORTED"
        assert score_label(0.0) == "UNSUPPORTED"

    def test_colors(self):
        assert score_color(0.95) == "#28a745"
        assert score_color(0.75) == "#ffc107"
        assert score_color(0.55) == "#fd7e14"
        assert score_color(0.1) == "#dc3545"

    def test_overall_confidence_empty(self):
        assert overall_confidence([]) == 0.0

    def test_overall_confidence_values(self):
        assert overall_confidence([0.8, 0.6]) == 0.7
        assert overall_confidence([1.0, 1.0, 1.0]) == 1.0


# ---------------------------------------------------------------------------
# HTML Report
# ---------------------------------------------------------------------------
class TestHtmlReport:
    def _sample_report(self):
        r = ConversionReport(run_id="html1", input_path="/in", output_path="/out", output_format="pyspark")
        r.add(FileReport(source_file="a.sql", object_name="proc_a", source_type="ProcedureNode",
                         confidence=0.9, output_file="proc_a.py"))
        r.add(FileReport(source_file="b.sql", object_name="func_b", source_type="FunctionNode",
                         confidence=0.5, output_file="func_b.py",
                         warnings=["cursor needs review"]))
        r.add(FileReport(source_file="c.sql", object_name="trg_c", source_type="TriggerNode",
                         confidence=0.0, errors=["parse failed"]))
        return r

    def test_html_contains_structure(self):
        html = generate_html_report(self._sample_report())
        assert "<!DOCTYPE html>" in html
        assert "PL/SQL" in html
        assert "proc_a" in html
        assert "func_b" in html
        assert "trg_c" in html

    def test_html_contains_confidence(self):
        html = generate_html_report(self._sample_report())
        assert "90%" in html
        assert "50%" in html
        assert "0%" in html

    def test_html_contains_warnings_and_errors(self):
        html = generate_html_report(self._sample_report())
        assert "cursor needs review" in html
        assert "parse failed" in html

    def test_html_empty_report(self):
        r = ConversionReport(run_id="empty")
        html = generate_html_report(r)
        assert "<!DOCTYPE html>" in html
        assert "0" in html


# ---------------------------------------------------------------------------
# JSON Report
# ---------------------------------------------------------------------------
class TestJsonReport:
    def test_json_valid(self):
        r = ConversionReport(run_id="j1", input_path="/in", output_format="pyspark")
        r.add(FileReport(source_file="a.sql", object_name="p", confidence=0.85))
        text = generate_json_report(r)
        data = json.loads(text)
        assert data["run_id"] == "j1"
        assert data["total_files"] == 1
        assert len(data["files"]) == 1
        assert data["files"][0]["confidence"] == 0.85

    def test_json_empty(self):
        r = ConversionReport(run_id="j2")
        data = json.loads(generate_json_report(r))
        assert data["total_files"] == 0
        assert data["files"] == []
