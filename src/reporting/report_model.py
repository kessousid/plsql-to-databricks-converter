"""Data model for conversion reports."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import List


@dataclass
class FileReport:
    """Report for a single converted file."""
    source_file: str = ""
    source_type: str = ""
    object_name: str = ""
    output_file: str = ""
    confidence: float = 1.0
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    line_count_source: int = 0
    line_count_output: int = 0


@dataclass
class ConversionReport:
    """Aggregate report for a full conversion run."""
    run_id: str = ""
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    input_path: str = ""
    output_path: str = ""
    output_format: str = ""
    total_files: int = 0
    successful: int = 0
    failed: int = 0
    avg_confidence: float = 0.0
    files: List[FileReport] = field(default_factory=list)

    def add(self, fr: FileReport) -> None:
        self.files.append(fr)
        self.total_files = len(self.files)
        if fr.errors:
            self.failed += 1
        else:
            self.successful += 1
        scores = [f.confidence for f in self.files]
        self.avg_confidence = sum(scores) / len(scores) if scores else 0.0
