"""Tests for cursor conversion."""

import pytest
from src.parser.ast_nodes import (
    CursorDeclaration, OpenCursorStatement, FetchStatement,
    CloseCursorStatement, LoopStatement, LoopType,
)
from src.converter.cursor_converter import (
    convert_cursor_declaration_pyspark,
    convert_open_cursor_pyspark,
    convert_fetch_pyspark,
    convert_close_cursor_pyspark,
    convert_cursor_for_loop_pyspark,
    convert_cursor_for_loop_sql,
)


class TestCursorDeclaration:
    def test_pyspark(self):
        node = CursorDeclaration(name="c_emp", query="SELECT id, name FROM employees")
        result = convert_cursor_declaration_pyspark(node)
        assert "c_emp_sql" in result.code
        assert "SELECT" in result.code


class TestOpenCursor:
    def test_pyspark(self):
        node = OpenCursorStatement(cursor_name="c_emp")
        result = convert_open_cursor_pyspark(node)
        assert "spark.sql" in result.code
        assert "c_emp_rows" in result.code


class TestFetchCursor:
    def test_single_var(self):
        node = FetchStatement(cursor_name="c_emp", into_variables=["v_id"])
        result = convert_fetch_pyspark(node)
        assert "v_id" in result.code
        assert "c_emp_rows" in result.code

    def test_bulk_collect(self):
        node = FetchStatement(cursor_name="c_emp", into_variables=["v_ids"], bulk_collect=True)
        result = convert_fetch_pyspark(node)
        assert "v_ids" in result.code


class TestCloseCursor:
    def test_pyspark(self):
        node = CloseCursorStatement(cursor_name="c_emp")
        result = convert_close_cursor_pyspark(node)
        assert "del" in result.code
        assert "c_emp" in result.code


class TestCursorForLoop:
    def test_for_select_pyspark(self):
        node = LoopStatement(
            loop_type=LoopType.FOR_SELECT,
            iterator_var="rec",
            select_query="SELECT id FROM employees",
        )
        result = convert_cursor_for_loop_pyspark(node)
        assert "for rec in" in result.code
        assert "spark.sql" in result.code

    def test_for_select_sql(self):
        node = LoopStatement(
            loop_type=LoopType.FOR_SELECT,
            iterator_var="rec",
            select_query="SELECT id FROM employees",
        )
        result = convert_cursor_for_loop_sql(node)
        assert "FOR rec AS" in result.code

    def test_for_cursor_pyspark(self):
        node = LoopStatement(
            loop_type=LoopType.FOR_CURSOR,
            iterator_var="rec",
            cursor_name="c_emp",
        )
        result = convert_cursor_for_loop_pyspark(node)
        assert "for rec in" in result.code
        assert "c_emp_sql" in result.code
