"""Thorough tests for the ConversionOrchestrator covering all visitor paths."""

import pytest
from src.parser.parser import parse_plsql
from src.converter.orchestrator import ConversionOrchestrator
from src.utils.config import OutputFormat


def _convert_pyspark(src: str):
    node = parse_plsql(src)
    return ConversionOrchestrator(OutputFormat.PYSPARK).convert(node, name="test")


def _convert_sql(src: str):
    node = parse_plsql(src)
    return ConversionOrchestrator(OutputFormat.DATABRICKS_SQL).convert(node, name="test")


# ===================================================================
# Procedure / Function
# ===================================================================
class TestOrchestratorProcedure:
    def test_pyspark_procedure(self):
        r = _convert_pyspark("CREATE PROCEDURE p IS BEGIN NULL; END;")
        assert "def p(spark)" in r.output_code
        assert "pass" in r.output_code

    def test_sql_procedure(self):
        r = _convert_sql("CREATE PROCEDURE p IS BEGIN NULL; END;")
        assert "CREATE OR REPLACE PROCEDURE" in r.output_code
        assert "BEGIN" in r.output_code
        assert "END;" in r.output_code

    def test_pyspark_function(self):
        r = _convert_pyspark("CREATE FUNCTION f RETURN NUMBER IS BEGIN RETURN 42; END;")
        assert "def f(spark)" in r.output_code
        assert "return" in r.output_code

    def test_sql_function(self):
        r = _convert_sql("CREATE FUNCTION f RETURN NUMBER IS BEGIN RETURN 42; END;")
        assert "CREATE OR REPLACE FUNCTION" in r.output_code
        assert "RETURNS" in r.output_code


# ===================================================================
# Declarations
# ===================================================================
class TestOrchestratorDeclarations:
    def test_variable_pyspark(self):
        r = _convert_pyspark("CREATE PROCEDURE p IS v_x NUMBER := 10; BEGIN NULL; END;")
        assert "v_x = 10" in r.output_code

    def test_variable_sql(self):
        r = _convert_sql("CREATE PROCEDURE p IS v_x NUMBER := 10; BEGIN NULL; END;")
        assert "DECLARE v_x" in r.output_code

    def test_cursor_declaration(self):
        r = _convert_pyspark("""
        CREATE PROCEDURE p IS
            CURSOR c IS SELECT id FROM t;
        BEGIN
            NULL;
        END;
        """)
        assert "c_sql" in r.output_code

    def test_exception_declaration(self):
        r = _convert_pyspark("CREATE PROCEDURE p IS e_custom EXCEPTION; BEGIN NULL; END;")
        assert "Exception" in r.output_code

    def test_subtype_declaration(self):
        r = _convert_pyspark("CREATE PROCEDURE p IS SUBTYPE my_int IS NUMBER; BEGIN NULL; END;")
        assert "SUBTYPE" in r.output_code

    def test_record_type(self):
        r = _convert_pyspark("""
        CREATE PROCEDURE p IS
            TYPE rec_t IS RECORD (id NUMBER, name VARCHAR2(100));
        BEGIN
            NULL;
        END;
        """)
        assert "RECORD" in r.output_code

    def test_collection_type(self):
        r = _convert_pyspark("""
        CREATE PROCEDURE p IS
            TYPE tab_t IS TABLE OF NUMBER INDEX BY VARCHAR2(50);
        BEGIN
            NULL;
        END;
        """)
        assert "dict" in r.output_code


# ===================================================================
# Statements
# ===================================================================
class TestOrchestratorStatements:
    def test_assignment_pyspark(self):
        r = _convert_pyspark("CREATE PROCEDURE p IS v NUMBER; BEGIN v := 42; END;")
        assert "v = 42" in r.output_code

    def test_assignment_sql(self):
        r = _convert_sql("CREATE PROCEDURE p IS v NUMBER; BEGIN v := 42; END;")
        assert "SET v = 42" in r.output_code

    def test_if_pyspark(self):
        r = _convert_pyspark("""
        CREATE PROCEDURE p IS BEGIN
            IF x > 0 THEN NULL;
            ELSIF x = 0 THEN NULL;
            ELSE NULL;
            END IF;
        END;
        """)
        assert "if" in r.output_code
        assert "elif" in r.output_code
        assert "else" in r.output_code

    def test_if_sql(self):
        r = _convert_sql("""
        CREATE PROCEDURE p IS BEGIN
            IF x > 0 THEN NULL;
            ELSIF x = 0 THEN NULL;
            ELSE NULL;
            END IF;
        END;
        """)
        assert "IF" in r.output_code
        assert "ELSEIF" in r.output_code
        assert "ELSE" in r.output_code
        assert "END IF;" in r.output_code

    def test_basic_loop_pyspark(self):
        r = _convert_pyspark("CREATE PROCEDURE p IS BEGIN LOOP EXIT; END LOOP; END;")
        assert "while True" in r.output_code
        assert "break" in r.output_code

    def test_basic_loop_sql(self):
        r = _convert_sql("CREATE PROCEDURE p IS BEGIN LOOP EXIT; END LOOP; END;")
        assert "LOOP" in r.output_code
        assert "LEAVE" in r.output_code

    def test_while_loop_pyspark(self):
        r = _convert_pyspark("CREATE PROCEDURE p IS BEGIN WHILE x > 0 LOOP NULL; END LOOP; END;")
        assert "while" in r.output_code

    def test_while_loop_sql(self):
        r = _convert_sql("CREATE PROCEDURE p IS BEGIN WHILE x > 0 LOOP NULL; END LOOP; END;")
        assert "WHILE" in r.output_code
        assert "END WHILE;" in r.output_code

    def test_for_range_pyspark(self):
        r = _convert_pyspark("CREATE PROCEDURE p IS BEGIN FOR i IN 1..10 LOOP NULL; END LOOP; END;")
        assert "for i in range" in r.output_code

    def test_for_range_reverse_pyspark(self):
        r = _convert_pyspark("CREATE PROCEDURE p IS BEGIN FOR i IN REVERSE 1..10 LOOP NULL; END LOOP; END;")
        assert "range(10" in r.output_code
        assert "-1" in r.output_code

    def test_for_range_sql(self):
        r = _convert_sql("CREATE PROCEDURE p IS BEGIN FOR i IN 1..10 LOOP NULL; END LOOP; END;")
        assert "FOR i IN" in r.output_code
        assert "END FOR;" in r.output_code

    def test_for_cursor_loop_pyspark(self):
        r = _convert_pyspark("""
        CREATE PROCEDURE p IS
            CURSOR c IS SELECT id FROM t;
        BEGIN
            FOR rec IN c LOOP
                NULL;
            END LOOP;
        END;
        """)
        assert "for rec in" in r.output_code

    def test_for_select_loop_pyspark(self):
        r = _convert_pyspark("""
        CREATE PROCEDURE p IS
        BEGIN
            FOR rec IN (SELECT id FROM t) LOOP
                NULL;
            END LOOP;
        END;
        """)
        assert "for rec in" in r.output_code
        assert "spark.sql" in r.output_code

    def test_for_select_loop_sql(self):
        r = _convert_sql("""
        CREATE PROCEDURE p IS
        BEGIN
            FOR rec IN (SELECT id FROM t) LOOP
                NULL;
            END LOOP;
        END;
        """)
        assert "FOR rec AS" in r.output_code
        assert "END FOR;" in r.output_code

    def test_exit_with_condition_pyspark(self):
        r = _convert_pyspark("""
        CREATE PROCEDURE p IS BEGIN
            LOOP
                EXIT WHEN x > 10;
            END LOOP;
        END;
        """)
        assert "if" in r.output_code
        assert "break" in r.output_code

    def test_exit_with_condition_sql(self):
        r = _convert_sql("""
        CREATE PROCEDURE p IS BEGIN
            LOOP
                EXIT WHEN x > 10;
            END LOOP;
        END;
        """)
        assert "IF" in r.output_code
        assert "LEAVE" in r.output_code

    def test_continue_pyspark(self):
        r = _convert_pyspark("""
        CREATE PROCEDURE p IS BEGIN
            LOOP
                CONTINUE;
            END LOOP;
        END;
        """)
        assert "continue" in r.output_code

    def test_continue_with_condition_pyspark(self):
        r = _convert_pyspark("""
        CREATE PROCEDURE p IS BEGIN
            LOOP
                CONTINUE WHEN x = 5;
            END LOOP;
        END;
        """)
        assert "continue" in r.output_code
        assert "if" in r.output_code

    def test_continue_sql(self):
        r = _convert_sql("CREATE PROCEDURE p IS BEGIN LOOP CONTINUE; END LOOP; END;")
        assert "ITERATE" in r.output_code

    def test_continue_with_condition_sql(self):
        r = _convert_sql("""
        CREATE PROCEDURE p IS BEGIN
            LOOP
                CONTINUE WHEN x = 5;
            END LOOP;
        END;
        """)
        assert "ITERATE" in r.output_code

    def test_return_with_expr(self):
        r = _convert_pyspark("CREATE FUNCTION f RETURN NUMBER IS BEGIN RETURN 42; END;")
        assert "return 42" in r.output_code

    def test_return_void(self):
        r = _convert_pyspark("CREATE PROCEDURE p IS BEGIN RETURN; END;")
        assert "return" in r.output_code

    def test_return_sql(self):
        r = _convert_sql("CREATE FUNCTION f RETURN NUMBER IS BEGIN RETURN 42; END;")
        assert "RETURN 42;" in r.output_code

    def test_null_statement_pyspark(self):
        r = _convert_pyspark("CREATE PROCEDURE p IS BEGIN NULL; END;")
        assert "pass" in r.output_code

    def test_null_statement_sql(self):
        r = _convert_sql("CREATE PROCEDURE p IS BEGIN NULL; END;")
        assert "NULL" in r.output_code

    def test_label_pyspark(self):
        r = _convert_pyspark("CREATE PROCEDURE p IS BEGIN <<my_loop>> NULL; END;")
        assert "my_loop" in r.output_code

    def test_goto_pyspark(self):
        r = _convert_pyspark("CREATE PROCEDURE p IS BEGIN GOTO done; END;")
        assert "GOTO" in r.output_code
        assert len(r.warnings) > 0

    def test_commit_pyspark(self):
        r = _convert_pyspark("CREATE PROCEDURE p IS BEGIN COMMIT; END;")
        assert "COMMIT" in r.output_code
        assert "Delta" in r.output_code

    def test_rollback_pyspark(self):
        r = _convert_pyspark("CREATE PROCEDURE p IS BEGIN ROLLBACK; END;")
        assert "ROLLBACK" in r.output_code

    def test_rollback_to_savepoint(self):
        r = _convert_pyspark("CREATE PROCEDURE p IS BEGIN ROLLBACK TO SAVEPOINT sp1; END;")
        assert "sp1" in r.output_code

    def test_savepoint(self):
        r = _convert_pyspark("CREATE PROCEDURE p IS BEGIN SAVEPOINT sp1; END;")
        assert "sp1" in r.output_code

    def test_commit_sql(self):
        r = _convert_sql("CREATE PROCEDURE p IS BEGIN COMMIT; END;")
        assert "COMMIT" in r.output_code

    def test_rollback_sql(self):
        r = _convert_sql("CREATE PROCEDURE p IS BEGIN ROLLBACK; END;")
        assert "ROLLBACK" in r.output_code

    def test_savepoint_sql(self):
        r = _convert_sql("CREATE PROCEDURE p IS BEGIN SAVEPOINT sp1; END;")
        assert "sp1" in r.output_code


# ===================================================================
# SQL DML
# ===================================================================
class TestOrchestratorDml:
    def test_select_into_pyspark(self):
        r = _convert_pyspark("""
        CREATE PROCEDURE p IS v NUMBER;
        BEGIN
            SELECT COUNT(*) INTO v FROM t;
        END;
        """)
        assert "spark.sql" in r.output_code
        assert "first" in r.output_code

    def test_select_into_sql(self):
        r = _convert_sql("""
        CREATE PROCEDURE p IS v NUMBER;
        BEGIN
            SELECT COUNT(*) INTO v FROM t;
        END;
        """)
        assert "SET v" in r.output_code

    def test_insert_pyspark(self):
        r = _convert_pyspark("CREATE PROCEDURE p IS BEGIN INSERT INTO t VALUES (1); END;")
        assert "spark.sql" in r.output_code

    def test_insert_sql(self):
        r = _convert_sql("CREATE PROCEDURE p IS BEGIN INSERT INTO t VALUES (1); END;")
        assert "INSERT" in r.output_code


# ===================================================================
# Procedure calls / DBMS_OUTPUT
# ===================================================================
class TestOrchestratorCalls:
    def test_dbms_output_pyspark(self):
        r = _convert_pyspark("""
        CREATE PROCEDURE p IS BEGIN
            DBMS_OUTPUT.PUT_LINE('hello');
        END;
        """)
        assert "print" in r.output_code

    def test_dbms_output_sql(self):
        r = _convert_sql("""
        CREATE PROCEDURE p IS BEGIN
            DBMS_OUTPUT.PUT_LINE('hello');
        END;
        """)
        assert "SELECT" in r.output_code

    def test_regular_call_pyspark(self):
        r = _convert_pyspark("CREATE PROCEDURE p IS BEGIN other_proc(1, 2); END;")
        assert "other_proc(spark" in r.output_code

    def test_regular_call_sql(self):
        r = _convert_sql("CREATE PROCEDURE p IS BEGIN other_proc(1, 2); END;")
        assert "CALL other_proc" in r.output_code


# ===================================================================
# Exception handling
# ===================================================================
class TestOrchestratorExceptions:
    def test_exception_pyspark(self):
        r = _convert_pyspark("""
        CREATE PROCEDURE p IS BEGIN
            NULL;
        EXCEPTION
            WHEN NO_DATA_FOUND THEN NULL;
            WHEN OTHERS THEN NULL;
        END;
        """)
        assert "except" in r.output_code
        assert "LookupError" in r.output_code

    def test_exception_sql(self):
        r = _convert_sql("""
        CREATE PROCEDURE p IS BEGIN
            NULL;
        EXCEPTION
            WHEN NO_DATA_FOUND THEN NULL;
        END;
        """)
        assert "HANDLER" in r.output_code

    def test_raise_pyspark(self):
        r = _convert_pyspark("""
        CREATE PROCEDURE p IS BEGIN
            RAISE NO_DATA_FOUND;
        END;
        """)
        assert "raise" in r.output_code

    def test_raise_sql(self):
        r = _convert_sql("CREATE PROCEDURE p IS BEGIN RAISE NO_DATA_FOUND; END;")
        assert "SIGNAL" in r.output_code

    def test_raise_app_error_pyspark(self):
        r = _convert_pyspark("""
        CREATE PROCEDURE p IS BEGIN
            RAISE_APPLICATION_ERROR(-20001, 'bad');
        END;
        """)
        assert "raise ValueError" in r.output_code

    def test_raise_app_error_sql(self):
        r = _convert_sql("""
        CREATE PROCEDURE p IS BEGIN
            RAISE_APPLICATION_ERROR(-20001, 'bad');
        END;
        """)
        assert "SIGNAL" in r.output_code


# ===================================================================
# Cursor ops via orchestrator
# ===================================================================
class TestOrchestratorCursors:
    def test_open_fetch_close_pyspark(self):
        r = _convert_pyspark("""
        CREATE PROCEDURE p IS
            CURSOR c IS SELECT id FROM t;
            v_id NUMBER;
        BEGIN
            OPEN c;
            FETCH c INTO v_id;
            CLOSE c;
        END;
        """)
        assert "c_rows" in r.output_code
        assert "v_id" in r.output_code
        assert "del" in r.output_code

    def test_open_cursor_sql(self):
        r = _convert_sql("""
        CREATE PROCEDURE p IS
            CURSOR c IS SELECT id FROM t;
            v_id NUMBER;
        BEGIN
            OPEN c;
            FETCH c INTO v_id;
            CLOSE c;
        END;
        """)
        assert "OPEN" in r.output_code or "inlined" in r.output_code


# ===================================================================
# Execute immediate via orchestrator
# ===================================================================
class TestOrchestratorDynamicSql:
    def test_exec_immediate_pyspark(self):
        r = _convert_pyspark("""
        CREATE PROCEDURE p IS BEGIN
            EXECUTE IMMEDIATE 'DROP TABLE t';
        END;
        """)
        assert "spark.sql" in r.output_code

    def test_exec_immediate_sql(self):
        r = _convert_sql("""
        CREATE PROCEDURE p IS BEGIN
            EXECUTE IMMEDIATE 'DROP TABLE t';
        END;
        """)
        assert "EXECUTE IMMEDIATE" in r.output_code


# ===================================================================
# Trigger via orchestrator
# ===================================================================
class TestOrchestratorTrigger:
    def test_trigger_sql(self):
        src = """
        CREATE TRIGGER trg AFTER INSERT ON t
        BEGIN
            NULL;
        END;
        """
        r = _convert_sql(src)
        assert "MANUAL REVIEW" in r.output_code
        assert len(r.warnings) > 0


# ===================================================================
# Anonymous block
# ===================================================================
class TestOrchestratorBlock:
    def test_block_pyspark(self):
        r = _convert_pyspark("DECLARE v NUMBER; BEGIN v := 1; END;")
        assert "v = 1" in r.output_code

    def test_block_sql(self):
        r = _convert_sql("DECLARE v NUMBER; BEGIN v := 1; END;")
        assert "BEGIN" in r.output_code
        assert "END;" in r.output_code


# ===================================================================
# Pipe row
# ===================================================================
class TestOrchestratorPipeRow:
    def test_pipe_row_pyspark(self):
        r = _convert_pyspark("""
        CREATE FUNCTION f RETURN NUMBER PIPELINED IS BEGIN
            PIPE ROW (42);
            RETURN;
        END;
        """)
        assert "yield" in r.output_code

    def test_pipe_row_sql(self):
        r = _convert_sql("""
        CREATE FUNCTION f RETURN NUMBER PIPELINED IS BEGIN
            PIPE ROW (42);
            RETURN;
        END;
        """)
        assert "PIPE ROW" in r.output_code


# ===================================================================
# Package via orchestrator
# ===================================================================
class TestOrchestratorPackage:
    def test_package_body_pyspark(self):
        src = """
        CREATE PACKAGE BODY pkg IS
            g_x NUMBER := 0;
            PROCEDURE do_it IS BEGIN NULL; END do_it;
        END pkg;
        """
        r = _convert_pyspark(src)
        assert "pkg" in r.output_code
        assert "def do_it" in r.output_code

    def test_package_body_sql(self):
        src = """
        CREATE PACKAGE BODY pkg IS
            PROCEDURE do_it IS BEGIN NULL; END do_it;
        END pkg;
        """
        r = _convert_sql(src)
        assert "CREATE SCHEMA" in r.output_code

    def test_package_spec(self):
        src = """
        CREATE PACKAGE spec IS
            PROCEDURE do_thing;
        END spec;
        """
        r = _convert_pyspark(src)
        assert "Package spec" in r.output_code


# ===================================================================
# Error handling
# ===================================================================
class TestOrchestratorErrors:
    def test_conversion_error_returns_zero_confidence(self):
        """When the orchestrator encounters an unexpected node it should not crash."""
        from src.parser.ast_nodes import ASTNode
        # Feed a raw ASTNode that has no visitor
        orch = ConversionOrchestrator(OutputFormat.PYSPARK)
        result = orch.convert(ASTNode(), name="bad")
        assert "Unsupported" in result.output_code
