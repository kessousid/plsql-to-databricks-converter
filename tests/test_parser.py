"""Tests for the PL/SQL recursive descent parser."""

import pytest
from src.parser.parser import parse_plsql
from src.parser.ast_nodes import (
    ProcedureNode, FunctionNode, Block,
    VariableDeclaration, CursorDeclaration,
    IfStatement, LoopStatement, LoopType,
    SqlStatement, AssignmentStatement, ReturnStatement,
    ExitStatement, ProcedureCall, ExceptionBlock,
    ParameterMode,
)


class TestProcedure:
    def test_simple_procedure(self):
        src = """
        CREATE OR REPLACE PROCEDURE hello(p_name IN VARCHAR2) IS
        BEGIN
            NULL;
        END hello;
        """
        node = parse_plsql(src)
        assert isinstance(node, ProcedureNode)
        assert node.name == "hello"
        assert node.is_replace is True
        assert len(node.parameters) == 1
        assert node.parameters[0].name == "p_name"
        assert node.parameters[0].mode == ParameterMode.IN

    def test_procedure_with_out_param(self):
        src = """
        CREATE PROCEDURE get_val(p_id IN NUMBER, p_val OUT NUMBER) IS
        BEGIN
            NULL;
        END;
        """
        node = parse_plsql(src)
        assert isinstance(node, ProcedureNode)
        assert node.parameters[1].mode == ParameterMode.OUT

    def test_procedure_with_declarations(self):
        src = """
        CREATE OR REPLACE PROCEDURE test_proc IS
            v_count NUMBER := 0;
            v_name  VARCHAR2(100);
        BEGIN
            NULL;
        END;
        """
        node = parse_plsql(src)
        assert isinstance(node, ProcedureNode)
        assert len(node.declarations) == 2
        assert isinstance(node.declarations[0], VariableDeclaration)
        assert node.declarations[0].name == "v_count"
        assert node.declarations[0].default_value == "0"


class TestFunction:
    def test_simple_function(self):
        src = """
        CREATE OR REPLACE FUNCTION add_nums(a NUMBER, b NUMBER) RETURN NUMBER IS
        BEGIN
            RETURN a + b;
        END;
        """
        node = parse_plsql(src)
        assert isinstance(node, FunctionNode)
        assert node.name == "add_nums"
        assert node.return_type.upper().startswith("NUMBER")
        assert len(node.parameters) == 2


class TestIfStatement:
    def test_simple_if(self):
        src = """
        CREATE PROCEDURE test_if IS
        BEGIN
            IF x > 0 THEN
                NULL;
            END IF;
        END;
        """
        node = parse_plsql(src)
        assert isinstance(node, ProcedureNode)
        assert len(node.body) == 1
        assert isinstance(node.body[0], IfStatement)
        assert "x" in node.body[0].condition

    def test_if_elsif_else(self):
        src = """
        CREATE PROCEDURE test_if IS
        BEGIN
            IF x > 0 THEN
                NULL;
            ELSIF x = 0 THEN
                NULL;
            ELSE
                NULL;
            END IF;
        END;
        """
        node = parse_plsql(src)
        stmt = node.body[0]
        assert isinstance(stmt, IfStatement)
        assert len(stmt.elsif_clauses) == 1
        assert len(stmt.else_body) == 1


class TestLoops:
    def test_basic_loop(self):
        src = """
        CREATE PROCEDURE test_loop IS
        BEGIN
            LOOP
                EXIT;
            END LOOP;
        END;
        """
        node = parse_plsql(src)
        loop = node.body[0]
        assert isinstance(loop, LoopStatement)
        assert loop.loop_type == LoopType.BASIC
        assert isinstance(loop.body[0], ExitStatement)

    def test_while_loop(self):
        src = """
        CREATE PROCEDURE test_while IS
        BEGIN
            WHILE x > 0 LOOP
                NULL;
            END LOOP;
        END;
        """
        node = parse_plsql(src)
        loop = node.body[0]
        assert isinstance(loop, LoopStatement)
        assert loop.loop_type == LoopType.WHILE

    def test_for_range_loop(self):
        src = """
        CREATE PROCEDURE test_for IS
        BEGIN
            FOR i IN 1..10 LOOP
                NULL;
            END LOOP;
        END;
        """
        node = parse_plsql(src)
        loop = node.body[0]
        assert isinstance(loop, LoopStatement)
        assert loop.loop_type == LoopType.FOR_RANGE
        assert loop.iterator_var == "i"


class TestExceptionHandling:
    def test_exception_block(self):
        src = """
        CREATE PROCEDURE test_exc IS
        BEGIN
            NULL;
        EXCEPTION
            WHEN NO_DATA_FOUND THEN
                NULL;
            WHEN OTHERS THEN
                NULL;
        END;
        """
        node = parse_plsql(src)
        assert isinstance(node, ProcedureNode)
        assert node.exception_block is not None
        assert len(node.exception_block.handlers) == 2
        assert "NO_DATA_FOUND" in node.exception_block.handlers[0].exception_names


class TestSqlStatements:
    def test_select_into(self):
        src = """
        CREATE PROCEDURE test_sel IS
            v_count NUMBER;
        BEGIN
            SELECT COUNT(*) INTO v_count FROM employees;
        END;
        """
        node = parse_plsql(src)
        stmt = node.body[0]
        assert isinstance(stmt, SqlStatement)
        assert stmt.sql_type == "SELECT"
        assert "v_count" in stmt.into_variables


class TestCursor:
    def test_cursor_declaration(self):
        src = """
        CREATE PROCEDURE test_cur IS
            CURSOR c_emp IS SELECT employee_id FROM employees;
        BEGIN
            NULL;
        END;
        """
        node = parse_plsql(src)
        assert len(node.declarations) == 1
        assert isinstance(node.declarations[0], CursorDeclaration)
        assert node.declarations[0].name == "c_emp"


class TestAnonymousBlock:
    def test_declare_begin_end(self):
        src = """
        DECLARE
            v_x NUMBER := 10;
        BEGIN
            NULL;
        END;
        """
        node = parse_plsql(src)
        assert isinstance(node, Block)
        assert len(node.declarations) == 1
