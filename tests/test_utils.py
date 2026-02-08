"""Tests for utility modules: file_utils, logging_utils, config, comment_generator, code_formatter."""

import os
import tempfile
import pytest

from src.utils.file_utils import discover_files, read_text, write_text
from src.utils.logging_utils import get_logger
from src.utils.config import ConversionConfig, OutputFormat
from src.generator.comment_generator import (
    pyspark_file_header, sql_file_header, warning_comment, todo_comment,
)
from src.generator.code_formatter import format_python, format_sql, indent


# ---------------------------------------------------------------------------
# file_utils
# ---------------------------------------------------------------------------
class TestFileUtils:
    def test_discover_files_directory(self, tmp_path):
        (tmp_path / "a.sql").write_text("SELECT 1")
        (tmp_path / "b.prc").write_text("CREATE PROC")
        (tmp_path / "c.txt").write_text("not sql")
        sub = tmp_path / "sub"
        sub.mkdir()
        (sub / "d.fnc").write_text("CREATE FUNC")
        files = discover_files(str(tmp_path), (".sql", ".prc", ".fnc"))
        assert len(files) == 3
        names = [os.path.basename(f) for f in files]
        assert "a.sql" in names
        assert "b.prc" in names
        assert "d.fnc" in names
        assert "c.txt" not in names

    def test_discover_single_file(self, tmp_path):
        f = tmp_path / "x.sql"
        f.write_text("SELECT 1")
        files = discover_files(str(f), (".sql",))
        assert len(files) == 1

    def test_discover_single_file_wrong_ext(self, tmp_path):
        f = tmp_path / "x.txt"
        f.write_text("text")
        files = discover_files(str(f), (".sql",))
        assert len(files) == 0

    def test_read_text(self, tmp_path):
        f = tmp_path / "read.sql"
        f.write_text("SELECT 42;")
        assert read_text(str(f)) == "SELECT 42;"

    def test_write_text(self, tmp_path):
        out = str(tmp_path / "subdir" / "out.sql")
        write_text(out, "CREATE TABLE t(id INT);")
        assert os.path.exists(out)
        assert read_text(out) == "CREATE TABLE t(id INT);"

    def test_discover_empty_dir(self, tmp_path):
        files = discover_files(str(tmp_path), (".sql",))
        assert files == []


# ---------------------------------------------------------------------------
# logging_utils
# ---------------------------------------------------------------------------
class TestLoggingUtils:
    def test_get_logger(self):
        logger = get_logger("test_logger")
        assert logger.name == "test_logger"
        assert len(logger.handlers) >= 1

    def test_get_logger_idempotent(self):
        l1 = get_logger("idem")
        l2 = get_logger("idem")
        assert l1 is l2
        assert len(l1.handlers) == 1  # not duplicated


# ---------------------------------------------------------------------------
# config
# ---------------------------------------------------------------------------
class TestConfig:
    def test_defaults(self):
        c = ConversionConfig()
        assert c.output_format == OutputFormat.PYSPARK
        assert c.catalog_name == "main"
        assert c.schema_name == "default"
        assert ".sql" in c.file_extensions

    def test_custom(self):
        c = ConversionConfig(
            input_path="/in", output_path="/out",
            output_format=OutputFormat.DATABRICKS_SQL,
            catalog_name="catalog1",
        )
        assert c.output_format == OutputFormat.DATABRICKS_SQL
        assert c.catalog_name == "catalog1"

    def test_output_format_values(self):
        assert OutputFormat.PYSPARK.value == "pyspark"
        assert OutputFormat.DATABRICKS_SQL.value == "databricks_sql"


# ---------------------------------------------------------------------------
# comment_generator
# ---------------------------------------------------------------------------
class TestCommentGenerator:
    def test_pyspark_header(self):
        h = pyspark_file_header("my_proc", 0.85)
        assert "my_proc" in h
        assert "85%" in h
        assert '"""' in h

    def test_sql_header(self):
        h = sql_file_header("my_func", 0.72)
        assert "my_func" in h
        assert "72%" in h
        assert "--" in h

    def test_warning_pyspark(self):
        c = warning_comment("something wrong", pyspark=True)
        assert c.startswith("# WARNING:")
        assert "something wrong" in c

    def test_warning_sql(self):
        c = warning_comment("something wrong", pyspark=False)
        assert c.startswith("-- WARNING:")

    def test_todo_pyspark(self):
        c = todo_comment("fix this", pyspark=True)
        assert c.startswith("# TODO:")

    def test_todo_sql(self):
        c = todo_comment("fix this", pyspark=False)
        assert c.startswith("-- TODO:")


# ---------------------------------------------------------------------------
# code_formatter
# ---------------------------------------------------------------------------
class TestCodeFormatter:
    def test_format_python_blank_lines(self):
        code = "a\n\n\n\n\nb"
        result = format_python(code)
        # Max 2 consecutive blank lines allowed (3 newlines in a row)
        assert "\n\n\n\n" not in result

    def test_format_python_trailing_whitespace(self):
        code = "line1   \nline2  \n"
        result = format_python(code)
        for line in result.split("\n"):
            assert line == line.rstrip()

    def test_format_sql_blank_lines(self):
        code = "SELECT 1;\n\n\n\n\nSELECT 2;"
        result = format_sql(code)
        assert "\n\n\n\n" not in result

    def test_indent(self):
        code = "line1\nline2"
        result = indent(code, level=1, size=4)
        assert result == "    line1\n    line2"

    def test_indent_level2(self):
        result = indent("x", level=2, size=2)
        assert result == "    x"
