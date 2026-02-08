"""Confidence scoring logic for conversion quality."""

from __future__ import annotations

from src.utils.config import CONFIDENCE_HIGH, CONFIDENCE_MEDIUM, CONFIDENCE_LOW, CONFIDENCE_MANUAL


def score_label(score: float) -> str:
    """Return a human-readable label for a confidence score."""
    if score >= CONFIDENCE_HIGH:
        return "HIGH"
    if score >= CONFIDENCE_MEDIUM:
        return "MEDIUM"
    if score >= CONFIDENCE_LOW:
        return "LOW"
    if score >= CONFIDENCE_MANUAL:
        return "MANUAL REVIEW"
    return "UNSUPPORTED"


def score_color(score: float) -> str:
    """Return an HTML colour code for a confidence score."""
    if score >= CONFIDENCE_HIGH:
        return "#28a745"  # green
    if score >= CONFIDENCE_MEDIUM:
        return "#ffc107"  # amber
    if score >= CONFIDENCE_LOW:
        return "#fd7e14"  # orange
    return "#dc3545"  # red


def overall_confidence(scores: list[float]) -> float:
    """Compute an overall confidence from a list of per-unit scores."""
    if not scores:
        return 0.0
    return round(sum(scores) / len(scores), 2)
