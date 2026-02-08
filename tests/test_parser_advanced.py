"""Advanced parser tests — covers trigger, package, types, dynamic SQL, bulk ops, etc."""

import pytest
from src.parser.parser import parse_plsql, ParseError
from src.parser.ast_nodes import *
from src.parser.compilation_unit_splitter import split_units


# ===================================================================
# Trigger
# ===================================================================
class TestTriggerParsing:
    def test_simple_trigger(self):
        src = """
        CREATE OR REPLACE TRIGGER trg BEFORE INSERT ON t
        BEGIN NULL; END trg;
        """
        node = parse_plsql(src)
        assert isinstance(node, TriggerNode)
        assert node.name == "trg"
        assert node.timing == "BEFORE"
        assert node.events == ["INSERT"]
        assert node.table_name == "t"
        assert node.for_each_row is False

    def test_trigger_for_each_row(self):
        src = """
        CREATE TRIGGER trg AFTER UPDATE ON t FOR EACH ROW
        BEGIN NULL; END;
        """
        node = parse_plsql(src)
        assert isinstance(node, TriggerNode)
        assert node.for_each_row is True
        assert node.timing == "AFTER"

    def test_trigger_multiple_events(self):
        src = """
        CREATE TRIGGER trg BEFORE INSERT OR UPDATE OR DELETE ON t
        BEGIN NULL; END;
        """
        node = parse_plsql(src)
        assert set(node.events) == {"INSERT", "UPDATE", "DELETE"}

    def test_trigger_instead_of(self):
        src = """
        CREATE TRIGGER trg INSTEAD OF INSERT ON v
        BEGIN NULL; END;
        """
        node = parse_plsql(src)
        assert node.timing == "INSTEAD OF"

    def test_trigger_with_declare(self):
        src = """
        CREATE TRIGGER trg AFTER INSERT ON t FOR EACH ROW
        DECLARE v NUMBER;
        BEGIN NULL; END;
        """
        node = parse_plsql(src)
        assert len(node.declarations) == 1

    def test_trigger_with_referencing(self):
        src = """
        CREATE TRIGGER trg AFTER INSERT ON t
        REFERENCING OLD AS o NEW AS n
        FOR EACH ROW
        BEGIN NULL; END;
        """
        node = parse_plsql(src)
        assert node.referencing_old == "o"
        assert node.referencing_new == "n"

    def test_trigger_with_when(self):
        src = """
        CREATE TRIGGER trg BEFORE UPDATE ON t FOR EACH ROW
        WHEN (NEW.salary > 100000)
        BEGIN NULL; END;
        """
        node = parse_plsql(src)
        assert node.when_condition is not None
        assert "salary" in node.when_condition


# ===================================================================
# Package
# ===================================================================
class TestPackageParsing:
    def test_package_spec(self):
        src = """
        CREATE PACKAGE my_pkg IS
            PROCEDURE do_thing;
            FUNCTION get_val RETURN NUMBER;
        END my_pkg;
        """
        node = parse_plsql(src)
        assert isinstance(node, PackageSpecNode)
        assert node.name == "my_pkg"
        assert len(node.declarations) >= 2

    def test_package_body(self):
        src = """
        CREATE PACKAGE BODY my_pkg IS
            g_count NUMBER := 0;
            PROCEDURE do_thing IS
            BEGIN
                NULL;
            END do_thing;
            FUNCTION get_val RETURN NUMBER IS
            BEGIN
                RETURN g_count;
            END get_val;
        END my_pkg;
        """
        node = parse_plsql(src)
        assert isinstance(node, PackageBodyNode)
        assert node.name == "my_pkg"
        assert len(node.procedures) == 1
        assert len(node.functions) == 1

    def test_package_body_with_init(self):
        src = """
        CREATE PACKAGE BODY pkg IS
            PROCEDURE p IS BEGIN NULL; END p;
        BEGIN
            NULL;
        END pkg;
        """
        node = parse_plsql(src)
        assert isinstance(node, PackageBodyNode)
        assert node.init_block is not None

    def test_package_with_schema(self):
        src = "CREATE PACKAGE myschema.pkg IS END pkg;"
        node = parse_plsql(src)
        assert isinstance(node, PackageSpecNode)
        assert node.schema == "myschema"
        assert node.name == "pkg"


# ===================================================================
# Type declarations
# ===================================================================
class TestTypeDeclarations:
    def test_record_type(self):
        src = """
        CREATE PROCEDURE p IS
            TYPE rec_t IS RECORD (
                id   NUMBER,
                name VARCHAR2(100)
            );
        BEGIN NULL; END;
        """
        node = parse_plsql(src)
        assert len(node.declarations) == 1
        rec = node.declarations[0]
        assert isinstance(rec, RecordTypeDeclaration)
        assert rec.name == "rec_t"
        assert len(rec.fields) == 2

    def test_nested_table_type(self):
        src = """
        CREATE PROCEDURE p IS
            TYPE tab_t IS TABLE OF NUMBER;
        BEGIN NULL; END;
        """
        node = parse_plsql(src)
        coll = node.declarations[0]
        assert isinstance(coll, CollectionTypeDeclaration)
        assert coll.collection_kind == "NESTED_TABLE"

    def test_assoc_array_type(self):
        src = """
        CREATE PROCEDURE p IS
            TYPE map_t IS TABLE OF VARCHAR2(100) INDEX BY PLS_INTEGER;
        BEGIN NULL; END;
        """
        node = parse_plsql(src)
        coll = node.declarations[0]
        assert isinstance(coll, CollectionTypeDeclaration)
        assert coll.collection_kind == "ASSOCIATIVE_ARRAY"
        assert coll.index_type is not None

    def test_varray_type(self):
        src = """
        CREATE PROCEDURE p IS
            TYPE arr_t IS VARRAY(10) OF NUMBER;
        BEGIN NULL; END;
        """
        node = parse_plsql(src)
        coll = node.declarations[0]
        assert isinstance(coll, CollectionTypeDeclaration)
        assert coll.collection_kind == "VARRAY"
        assert coll.size_limit == 10

    def test_object_type(self):
        src = """
        CREATE PROCEDURE p IS
            TYPE obj_t IS OBJECT (
                x NUMBER,
                y NUMBER
            );
        BEGIN NULL; END;
        """
        node = parse_plsql(src)
        obj = node.declarations[0]
        assert isinstance(obj, ObjectTypeDeclaration)
        assert obj.name == "obj_t"
        assert len(obj.attributes) == 2

    def test_ref_cursor_type(self):
        src = """
        CREATE PROCEDURE p IS
            TYPE rc_t IS REF CURSOR;
        BEGIN NULL; END;
        """
        node = parse_plsql(src)
        coll = node.declarations[0]
        assert isinstance(coll, CollectionTypeDeclaration)
        assert coll.collection_kind == "REF_CURSOR"

    def test_subtype(self):
        src = """
        CREATE PROCEDURE p IS
            SUBTYPE my_int IS PLS_INTEGER;
        BEGIN NULL; END;
        """
        node = parse_plsql(src)
        sub = node.declarations[0]
        assert isinstance(sub, SubtypeDeclaration)
        assert sub.name == "my_int"


# ===================================================================
# Dynamic SQL
# ===================================================================
class TestDynamicSqlParsing:
    def test_execute_immediate_simple(self):
        src = """
        CREATE PROCEDURE p IS BEGIN
            EXECUTE IMMEDIATE 'DROP TABLE t';
        END;
        """
        node = parse_plsql(src)
        stmt = node.body[0]
        assert isinstance(stmt, ExecuteImmediateStatement)

    def test_execute_immediate_into(self):
        src = """
        CREATE PROCEDURE p IS v NUMBER; BEGIN
            EXECUTE IMMEDIATE 'SELECT 1 FROM DUAL' INTO v;
        END;
        """
        node = parse_plsql(src)
        stmt = node.body[0]
        assert isinstance(stmt, ExecuteImmediateStatement)
        assert "v" in stmt.into_variables

    def test_execute_immediate_using(self):
        src = """
        CREATE PROCEDURE p IS BEGIN
            EXECUTE IMMEDIATE 'DELETE FROM t WHERE id = :1' USING p_id;
        END;
        """
        node = parse_plsql(src)
        stmt = node.body[0]
        assert isinstance(stmt, ExecuteImmediateStatement)
        assert len(stmt.using_params) > 0


# ===================================================================
# Cursor operations
# ===================================================================
class TestCursorOperationsParsing:
    def test_open_close(self):
        src = """
        CREATE PROCEDURE p IS
            CURSOR c IS SELECT 1 FROM DUAL;
            v NUMBER;
        BEGIN
            OPEN c;
            FETCH c INTO v;
            CLOSE c;
        END;
        """
        node = parse_plsql(src)
        assert isinstance(node.body[0], OpenCursorStatement)
        assert isinstance(node.body[1], FetchStatement)
        assert isinstance(node.body[2], CloseCursorStatement)

    def test_bulk_collect_fetch(self):
        src = """
        CREATE PROCEDURE p IS
            CURSOR c IS SELECT id FROM t;
            v_ids NUMBER;
        BEGIN
            OPEN c;
            FETCH c BULK COLLECT INTO v_ids LIMIT 100;
            CLOSE c;
        END;
        """
        node = parse_plsql(src)
        fetch = node.body[1]
        assert isinstance(fetch, FetchStatement)
        assert fetch.bulk_collect is True
        assert fetch.limit == "100"


# ===================================================================
# CASE statement
# ===================================================================
class TestCaseStatementParsing:
    def test_simple_case(self):
        src = """
        CREATE PROCEDURE p IS v VARCHAR2(10); BEGIN
            CASE v
                WHEN 'A' THEN NULL;
                WHEN 'B' THEN NULL;
                ELSE NULL;
            END CASE;
        END;
        """
        node = parse_plsql(src)
        stmt = node.body[0]
        assert isinstance(stmt, IfStatement)
        assert len(stmt.elsif_clauses) == 1
        assert len(stmt.else_body) == 1

    def test_searched_case(self):
        src = """
        CREATE PROCEDURE p IS BEGIN
            CASE
                WHEN x > 0 THEN NULL;
                WHEN x = 0 THEN NULL;
            END CASE;
        END;
        """
        node = parse_plsql(src)
        stmt = node.body[0]
        assert isinstance(stmt, IfStatement)


# ===================================================================
# Transaction control
# ===================================================================
class TestTransactionControl:
    def test_commit(self):
        src = "CREATE PROCEDURE p IS BEGIN COMMIT; END;"
        node = parse_plsql(src)
        assert isinstance(node.body[0], CommitStatement)

    def test_rollback(self):
        src = "CREATE PROCEDURE p IS BEGIN ROLLBACK; END;"
        node = parse_plsql(src)
        assert isinstance(node.body[0], RollbackStatement)

    def test_rollback_to_savepoint(self):
        src = "CREATE PROCEDURE p IS BEGIN ROLLBACK TO SAVEPOINT sp1; END;"
        node = parse_plsql(src)
        rb = node.body[0]
        assert isinstance(rb, RollbackStatement)
        assert rb.savepoint == "sp1"

    def test_savepoint(self):
        src = "CREATE PROCEDURE p IS BEGIN SAVEPOINT sp1; END;"
        node = parse_plsql(src)
        sp = node.body[0]
        assert isinstance(sp, SavepointStatement)
        assert sp.name == "sp1"


# ===================================================================
# RAISE / RAISE_APPLICATION_ERROR
# ===================================================================
class TestRaiseParsing:
    def test_raise_named(self):
        src = "CREATE PROCEDURE p IS BEGIN RAISE NO_DATA_FOUND; END;"
        node = parse_plsql(src)
        assert isinstance(node.body[0], RaiseStatement)
        assert node.body[0].exception_name is not None

    def test_raise_bare(self):
        src = """
        CREATE PROCEDURE p IS BEGIN
            NULL;
        EXCEPTION
            WHEN OTHERS THEN RAISE;
        END;
        """
        node = parse_plsql(src)
        handler = node.exception_block.handlers[0]
        assert isinstance(handler.body[0], RaiseStatement)
        assert handler.body[0].exception_name is None

    def test_raise_application_error(self):
        src = "CREATE PROCEDURE p IS BEGIN RAISE_APPLICATION_ERROR(-20001, 'msg'); END;"
        node = parse_plsql(src)
        rae = node.body[0]
        assert isinstance(rae, RaiseApplicationError)
        assert "20001" in rae.error_code


# ===================================================================
# PIPE ROW
# ===================================================================
class TestPipeRow:
    def test_pipe_row(self):
        src = """
        CREATE FUNCTION f RETURN NUMBER PIPELINED IS BEGIN
            PIPE ROW (42);
            RETURN;
        END;
        """
        node = parse_plsql(src)
        assert isinstance(node, FunctionNode)
        assert node.pipelined is True
        assert isinstance(node.body[0], PipeRowStatement)


# ===================================================================
# Labels and GOTO
# ===================================================================
class TestLabelsAndGoto:
    def test_label(self):
        src = "CREATE PROCEDURE p IS BEGIN <<done>> NULL; END;"
        node = parse_plsql(src)
        assert isinstance(node.body[0], LabelStatement)
        assert node.body[0].label == "done"

    def test_goto(self):
        src = "CREATE PROCEDURE p IS BEGIN GOTO done; END;"
        node = parse_plsql(src)
        assert isinstance(node.body[0], GotoStatement)
        assert node.body[0].label == "done"


# ===================================================================
# Nested blocks
# ===================================================================
class TestNestedBlocks:
    def test_nested_begin_end(self):
        src = """
        CREATE PROCEDURE p IS BEGIN
            BEGIN
                NULL;
            END;
        END;
        """
        node = parse_plsql(src)
        assert isinstance(node.body[0], Block)

    def test_nested_declare(self):
        src = """
        CREATE PROCEDURE p IS BEGIN
            DECLARE
                v NUMBER;
            BEGIN
                NULL;
            END;
        END;
        """
        node = parse_plsql(src)
        blk = node.body[0]
        assert isinstance(blk, Block)
        assert len(blk.declarations) == 1


# ===================================================================
# Compilation unit splitter edge cases
# ===================================================================
class TestSplitterEdgeCases:
    def test_empty_source(self):
        assert split_units("") == []
        assert split_units("   \n  ") == []

    def test_anonymous_block(self):
        units = split_units("BEGIN NULL; END;")
        assert len(units) == 1
        assert units[0].unit_type == UnitType.ANONYMOUS_BLOCK

    def test_declare_block(self):
        units = split_units("DECLARE v NUMBER; BEGIN NULL; END;")
        assert len(units) == 1
        assert units[0].unit_type == UnitType.ANONYMOUS_BLOCK

    def test_plain_sql(self):
        units = split_units("SELECT 1 FROM DUAL;")
        assert len(units) == 1
        assert units[0].unit_type == UnitType.SQL_STATEMENT

    def test_preamble_before_create(self):
        src = "SET SERVEROUTPUT ON;\nCREATE PROCEDURE p IS BEGIN NULL; END;"
        units = split_units(src)
        assert len(units) == 2
        assert units[0].unit_type == UnitType.SQL_STATEMENT
        assert units[1].unit_type == UnitType.PROCEDURE

    def test_trailing_slash(self):
        src = "CREATE PROCEDURE p IS BEGIN NULL; END;\n/"
        units = split_units(src)
        assert len(units) == 1
        assert units[0].source.rstrip() != "/"

    def test_function_unit_type(self):
        units = split_units("CREATE FUNCTION f RETURN NUMBER IS BEGIN RETURN 1; END;")
        assert units[0].unit_type == UnitType.FUNCTION

    def test_trigger_unit_type(self):
        units = split_units("CREATE TRIGGER trg AFTER INSERT ON t BEGIN NULL; END;")
        assert units[0].unit_type == UnitType.TRIGGER


# ===================================================================
# Data type parsing
# ===================================================================
class TestDataTypeParsing:
    def test_percent_type(self):
        src = "CREATE PROCEDURE p IS v employees.salary%TYPE; BEGIN NULL; END;"
        node = parse_plsql(src)
        assert "%TYPE" in node.declarations[0].data_type.upper()

    def test_constant_declaration(self):
        src = "CREATE PROCEDURE p IS c CONSTANT NUMBER := 42; BEGIN NULL; END;"
        node = parse_plsql(src)
        assert node.declarations[0].constant is True

    def test_not_null_declaration(self):
        src = "CREATE PROCEDURE p IS v NUMBER NOT NULL := 1; BEGIN NULL; END;"
        node = parse_plsql(src)
        assert node.declarations[0].not_null is True


# ===================================================================
# Parameter parsing
# ===================================================================
class TestParameterParsing:
    def test_in_out_param(self):
        src = "CREATE PROCEDURE p(x IN OUT NUMBER) IS BEGIN NULL; END;"
        node = parse_plsql(src)
        assert node.parameters[0].mode == ParameterMode.IN_OUT

    def test_nocopy(self):
        src = "CREATE PROCEDURE p(x OUT NOCOPY NUMBER) IS BEGIN NULL; END;"
        node = parse_plsql(src)
        assert node.parameters[0].nocopy is True

    def test_default_value(self):
        src = "CREATE PROCEDURE p(x NUMBER := 10) IS BEGIN NULL; END;"
        node = parse_plsql(src)
        assert node.parameters[0].default_value is not None

    def test_schema_qualified_name(self):
        src = "CREATE PROCEDURE myschema.myproc IS BEGIN NULL; END;"
        node = parse_plsql(src)
        assert node.schema == "myschema"
        assert node.name == "myproc"


# ===================================================================
# Procedure calls
# ===================================================================
class TestProcedureCallParsing:
    def test_simple_call(self):
        src = "CREATE PROCEDURE p IS BEGIN do_thing; END;"
        node = parse_plsql(src)
        assert isinstance(node.body[0], ProcedureCall)

    def test_call_with_args(self):
        src = "CREATE PROCEDURE p IS BEGIN do_thing(1, 'abc'); END;"
        node = parse_plsql(src)
        call = node.body[0]
        assert isinstance(call, ProcedureCall)
        assert len(call.arguments) == 2

    def test_dotted_call(self):
        src = "CREATE PROCEDURE p IS BEGIN pkg.do_thing(1); END;"
        node = parse_plsql(src)
        call = node.body[0]
        assert isinstance(call, ProcedureCall)
        assert "pkg.do_thing" in call.name


# ===================================================================
# Bulk collect in SELECT
# ===================================================================
class TestBulkCollectParsing:
    def test_bulk_collect_into(self):
        src = """
        CREATE PROCEDURE p IS v NUMBER; BEGIN
            SELECT id BULK COLLECT INTO v FROM t;
        END;
        """
        node = parse_plsql(src)
        stmt = node.body[0]
        assert isinstance(stmt, SqlStatement)
        assert stmt.bulk_collect is True


# ===================================================================
# Lexer edge cases
# ===================================================================
class TestLexerEdgeCases:
    def test_scientific_notation(self):
        from src.parser.lexer import Lexer
        from src.parser.preprocessor import preprocess
        from src.parser.token_types import TokenType
        tokens = Lexer(preprocess("1.5E10")).tokenize()
        assert tokens[0].type == TokenType.NUMBER

    def test_at_sign(self):
        from src.parser.lexer import Lexer
        from src.parser.preprocessor import preprocess
        from src.parser.token_types import TokenType
        tokens = Lexer(preprocess("@link")).tokenize()
        assert tokens[0].type == TokenType.AT_SIGN
