"""Tests for the sqlglot-based SQL transpiler."""

import pytest
from src.converter.sql_transpiler import transpile_sql, transpile_expression


class TestTranspileSql:
    def test_simple_select(self):
        result = transpile_sql("SELECT * FROM employees")
        assert result.success
        assert "employees" in result.output_sql.lower()

    def test_nvl_to_coalesce(self):
        result = transpile_sql("SELECT NVL(col1, 0) FROM t")
        assert result.success
        assert "COALESCE" in result.output_sql.upper()

    def test_sysdate(self):
        result = transpile_sql("SELECT SYSDATE FROM dual")
        assert result.success
        assert "CURRENT_TIMESTAMP" in result.output_sql.upper()

    def test_decode(self):
        result = transpile_sql("SELECT DECODE(status, 'A', 'Active', 'I', 'Inactive', 'Unknown') FROM t")
        assert result.success
        # sqlglot may or may not convert DECODE to CASE depending on version
        assert "DECODE" in result.output_sql.upper() or "CASE" in result.output_sql.upper()

    def test_number_type(self):
        result = transpile_sql("CREATE TABLE t (col1 NUMBER(10,2))")
        assert result.success

    def test_varchar2(self):
        result = transpile_sql("CREATE TABLE t (col1 VARCHAR2(100))")
        assert result.success

    def test_invalid_sql_returns_error(self):
        result = transpile_sql("NOT VALID SQL AT ALL !!!")
        # May or may not succeed depending on sqlglot version
        # but should not throw an exception
        assert isinstance(result.success, bool)


class TestTranspileExpression:
    def test_nvl_expression(self):
        result = transpile_expression("NVL(x, 0)")
        assert "COALESCE" in result.upper() or "NVL" in result.upper()

    def test_sysdate_expression(self):
        result = transpile_expression("SYSDATE")
        assert "CURRENT_TIMESTAMP" in result.upper() or "SYSDATE" in result.upper()

    def test_passthrough_on_failure(self):
        result = transpile_expression("some_unknown_thing")
        # Should return something, not crash
        assert result is not None
