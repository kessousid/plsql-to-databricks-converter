"""Tests for procedure/function conversion."""

import pytest
from src.parser.parser import parse_plsql
from src.parser.ast_nodes import ProcedureNode, FunctionNode
from src.converter.procedure_converter import (
    convert_procedure_pyspark, convert_function_pyspark,
    convert_procedure_sql, convert_function_sql,
)


class TestProcedureConverterPySpark:
    def test_simple_procedure(self):
        src = "CREATE PROCEDURE greet(p_name VARCHAR2) IS BEGIN NULL; END;"
        node = parse_plsql(src)
        assert isinstance(node, ProcedureNode)
        result = convert_procedure_pyspark(node)
        assert "def greet" in result.code
        assert "spark" in result.code
        assert "p_name" in result.code

    def test_no_params(self):
        src = "CREATE PROCEDURE do_stuff IS BEGIN NULL; END;"
        node = parse_plsql(src)
        result = convert_procedure_pyspark(node)
        assert "def do_stuff(spark)" in result.code


class TestFunctionConverterPySpark:
    def test_simple_function(self):
        src = "CREATE FUNCTION add_nums(a NUMBER, b NUMBER) RETURN NUMBER IS BEGIN RETURN a + b; END;"
        node = parse_plsql(src)
        assert isinstance(node, FunctionNode)
        result = convert_function_pyspark(node)
        assert "def add_nums" in result.code
        assert "spark" in result.code


class TestProcedureConverterSQL:
    def test_procedure_sql(self):
        src = "CREATE PROCEDURE greet(p_name VARCHAR2) IS BEGIN NULL; END;"
        node = parse_plsql(src)
        result = convert_procedure_sql(node)
        assert "CREATE OR REPLACE PROCEDURE greet" in result.code

    def test_function_sql(self):
        src = "CREATE FUNCTION calc(x NUMBER) RETURN NUMBER IS BEGIN RETURN x; END;"
        node = parse_plsql(src)
        result = convert_function_sql(node)
        assert "CREATE OR REPLACE FUNCTION calc" in result.code
        assert "RETURNS" in result.code
