"""Configuration constants for the PL/SQL to Databricks accelerator."""

from dataclasses import dataclass, field
from enum import Enum


class OutputFormat(Enum):
    PYSPARK = "pyspark"
    DATABRICKS_SQL = "databricks_sql"


@dataclass
class ConversionConfig:
    """Configuration for a conversion run."""
    input_path: str = ""
    output_path: str = ""
    output_format: OutputFormat = OutputFormat.PYSPARK
    catalog_name: str = "main"
    schema_name: str = "default"
    generate_report: bool = True
    file_extensions: tuple = (".sql", ".pks", ".pkb", ".prc", ".fnc", ".trg")
    max_line_length: int = 120
    indent_size: int = 4


# Oracle → Spark SQL dialect identifiers for sqlglot
SQLGLOT_READ_DIALECT = "oracle"
SQLGLOT_WRITE_DIALECT = "databricks"

# Confidence score thresholds
CONFIDENCE_HIGH = 0.9
CONFIDENCE_MEDIUM = 0.7
CONFIDENCE_LOW = 0.5
CONFIDENCE_MANUAL = 0.3
