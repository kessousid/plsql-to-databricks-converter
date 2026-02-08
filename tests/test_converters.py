"""Tests for all converter modules: analytics, bulk_ops, collection, dynamic_sql,
object_type, ddl, dml, exception, package, trigger, and the orchestrator."""

import pytest

from src.parser.parser import parse_plsql
from src.parser.ast_nodes import *
from src.converter.orchestrator import ConversionOrchestrator, ConversionResult
from src.converter.analytics_converter import (
    convert_connect_by_pyspark, convert_model_clause, convert_analytic_sql,
)
from src.converter.bulk_ops_converter import (
    convert_bulk_collect_pyspark, convert_bulk_collect_sql,
    convert_forall_pyspark, convert_forall_sql,
)
from src.converter.collection_converter import convert_collection_pyspark, convert_collection_sql
from src.converter.dynamic_sql_converter import (
    convert_execute_immediate_pyspark, convert_execute_immediate_sql,
)
from src.converter.object_type_converter import convert_object_type_pyspark, convert_object_type_sql
from src.converter.ddl_converter import convert_ddl_pyspark, convert_ddl_sql
from src.converter.dml_converter import (
    convert_select_into_pyspark, convert_select_into_sql,
    convert_dml_pyspark, convert_dml_sql,
)
from src.converter.exception_converter import (
    convert_raise_sql, convert_raise_app_error_sql,
)
from src.converter.package_converter import convert_package_pyspark, convert_package_sql
from src.converter.trigger_converter import convert_trigger_sql
from src.converter.cursor_converter import (
    convert_cursor_declaration_sql, convert_cursor_for_loop_sql,
)
from src.mappings.builtin_functions import map_function
from src.mappings.utl_packages import map_utl_call
from src.utils.config import OutputFormat


# ===================================================================
# Analytics converter
# ===================================================================
class TestAnalyticsConverter:
    def test_connect_by_basic(self):
        sql = "SELECT employee_id, manager_id FROM employees START WITH manager_id IS NULL CONNECT BY PRIOR employee_id = manager_id"
        result = convert_connect_by_pyspark(sql)
        assert result.code
        assert result.confidence > 0

    def test_model_clause(self):
        result = convert_model_clause("SELECT ... MODEL ...")
        assert result.confidence <= 0.1
        assert "MODEL" in result.code
        assert len(result.warnings) > 0

    def test_analytic_sql(self):
        result = convert_analytic_sql("SELECT ROW_NUMBER() OVER (ORDER BY id) FROM t")
        assert result.code
        assert result.confidence > 0


# ===================================================================
# Bulk ops converter
# ===================================================================
class TestBulkOpsConverter:
    def test_bulk_collect_pyspark_single_var(self):
        node = SqlStatement(sql_type="SELECT", text="SELECT id FROM employees",
                            into_variables=["v_ids"], bulk_collect=True)
        result = convert_bulk_collect_pyspark(node)
        assert "v_ids" in result.code
        assert "collect" in result.code

    def test_bulk_collect_pyspark_multi_var(self):
        node = SqlStatement(sql_type="SELECT", text="SELECT id, name FROM employees",
                            into_variables=["v_ids", "v_names"], bulk_collect=True)
        result = convert_bulk_collect_pyspark(node)
        assert "v_ids" in result.code
        assert "v_names" in result.code

    def test_bulk_collect_sql(self):
        node = SqlStatement(sql_type="SELECT", text="SELECT id FROM employees",
                            into_variables=["v_ids"], bulk_collect=True)
        result = convert_bulk_collect_sql(node)
        assert "SELECT INTO" in result.code

    def test_forall_pyspark(self):
        dml = SqlStatement(sql_type="INSERT", text="INSERT INTO t VALUES (i)")
        node = ForallStatement(index_var="i", range_low="1", range_high="100", dml_statement=dml)
        result = convert_forall_pyspark(node)
        assert "for i in range" in result.code
        assert "spark.sql" in result.code

    def test_forall_pyspark_save_exceptions(self):
        dml = SqlStatement(sql_type="INSERT", text="INSERT INTO t VALUES (i)")
        node = ForallStatement(index_var="i", range_low="1", range_high="10",
                               dml_statement=dml, save_exceptions=True)
        result = convert_forall_pyspark(node)
        assert "SAVE EXCEPTIONS" in result.warnings[0]

    def test_forall_sql(self):
        dml = SqlStatement(sql_type="INSERT", text="INSERT INTO t VALUES (i)")
        node = ForallStatement(index_var="i", range_low="1", range_high="50", dml_statement=dml)
        result = convert_forall_sql(node)
        assert "FOR i IN" in result.code
        assert "END FOR" in result.code


# ===================================================================
# Collection converter
# ===================================================================
class TestCollectionConverter:
    def test_varray_pyspark(self):
        node = CollectionTypeDeclaration(name="arr_t", collection_kind="VARRAY",
                                          element_type="NUMBER", size_limit=10)
        result = convert_collection_pyspark(node)
        assert "list" in result.code
        assert "10" in result.code

    def test_nested_table_pyspark(self):
        node = CollectionTypeDeclaration(name="tab_t", collection_kind="NESTED_TABLE",
                                          element_type="VARCHAR2")
        result = convert_collection_pyspark(node)
        assert "list" in result.code

    def test_assoc_array_pyspark(self):
        node = CollectionTypeDeclaration(name="map_t", collection_kind="ASSOCIATIVE_ARRAY",
                                          element_type="NUMBER", index_type="VARCHAR2")
        result = convert_collection_pyspark(node)
        assert "dict" in result.code

    def test_ref_cursor_pyspark(self):
        node = CollectionTypeDeclaration(name="rc_t", collection_kind="REF_CURSOR",
                                          element_type="")
        result = convert_collection_pyspark(node)
        assert "spark.sql" in result.code

    def test_unknown_kind_pyspark(self):
        node = CollectionTypeDeclaration(name="unk_t", collection_kind="UNKNOWN",
                                          element_type="NUMBER")
        result = convert_collection_pyspark(node)
        assert result.confidence == 0.3

    def test_varray_sql(self):
        node = CollectionTypeDeclaration(name="arr_t", collection_kind="VARRAY",
                                          element_type="NUMBER", size_limit=10)
        result = convert_collection_sql(node)
        assert "ARRAY" in result.code

    def test_nested_table_sql(self):
        node = CollectionTypeDeclaration(name="tab_t", collection_kind="NESTED_TABLE",
                                          element_type="VARCHAR2")
        result = convert_collection_sql(node)
        assert "ARRAY" in result.code

    def test_assoc_array_sql(self):
        node = CollectionTypeDeclaration(name="map_t", collection_kind="ASSOCIATIVE_ARRAY",
                                          element_type="NUMBER", index_type="VARCHAR2")
        result = convert_collection_sql(node)
        assert "MAP" in result.code

    def test_unknown_kind_sql(self):
        node = CollectionTypeDeclaration(name="unk_t", collection_kind="FOO",
                                          element_type="NUMBER")
        result = convert_collection_sql(node)
        assert result.confidence == 0.3


# ===================================================================
# Dynamic SQL converter
# ===================================================================
class TestDynamicSqlConverter:
    def test_exec_immediate_pyspark_simple(self):
        node = ExecuteImmediateStatement(sql_expression="'DROP TABLE t'")
        result = convert_execute_immediate_pyspark(node)
        assert "spark.sql" in result.code

    def test_exec_immediate_pyspark_into(self):
        node = ExecuteImmediateStatement(
            sql_expression="'SELECT COUNT(*) FROM t'",
            into_variables=["v_count"],
        )
        result = convert_execute_immediate_pyspark(node)
        assert "v_count" in result.code
        assert "first" in result.code

    def test_exec_immediate_pyspark_into_multi(self):
        node = ExecuteImmediateStatement(
            sql_expression="'SELECT a, b FROM t'",
            into_variables=["v_a", "v_b"],
        )
        result = convert_execute_immediate_pyspark(node)
        assert "v_a" in result.code
        assert "v_b" in result.code

    def test_exec_immediate_pyspark_using(self):
        node = ExecuteImmediateStatement(
            sql_expression="'SELECT * FROM t WHERE id = :1'",
            using_params=["p_id"],
        )
        result = convert_execute_immediate_pyspark(node)
        assert len(result.warnings) > 0  # SQL injection warning

    def test_exec_immediate_pyspark_returning(self):
        node = ExecuteImmediateStatement(
            sql_expression="'INSERT INTO t VALUES (1)'",
            returning_into=["v_id"],
        )
        result = convert_execute_immediate_pyspark(node)
        assert "v_id" in result.code

    def test_exec_immediate_sql(self):
        node = ExecuteImmediateStatement(sql_expression="sql_var")
        result = convert_execute_immediate_sql(node)
        assert "EXECUTE IMMEDIATE" in result.code

    def test_exec_immediate_sql_into_using(self):
        node = ExecuteImmediateStatement(
            sql_expression="sql_var",
            into_variables=["v1"],
            using_params=["p1"],
        )
        result = convert_execute_immediate_sql(node)
        assert "INTO" in result.code
        assert "USING" in result.code


# ===================================================================
# Object type converter
# ===================================================================
class TestObjectTypeConverter:
    def test_pyspark_basic(self):
        node = ObjectTypeDeclaration(
            name="address_t",
            attributes=[
                VariableDeclaration(name="street", data_type="VARCHAR2(100)"),
                VariableDeclaration(name="city", data_type="VARCHAR2(50)"),
                VariableDeclaration(name="zip_code", data_type="NUMBER"),
            ],
        )
        result = convert_object_type_pyspark(node)
        assert "@dataclass" in result.code
        assert "class address_t" in result.code
        assert "street" in result.code
        assert "city" in result.code

    def test_pyspark_empty(self):
        node = ObjectTypeDeclaration(name="empty_t", attributes=[])
        result = convert_object_type_pyspark(node)
        assert "pass" in result.code

    def test_pyspark_with_parent(self):
        node = ObjectTypeDeclaration(name="child_t", parent_type="parent_t",
                                      attributes=[VariableDeclaration(name="x", data_type="NUMBER")])
        result = convert_object_type_pyspark(node)
        assert len(result.warnings) > 0  # inheritance warning

    def test_sql_basic(self):
        node = ObjectTypeDeclaration(
            name="point_t",
            attributes=[
                VariableDeclaration(name="x", data_type="NUMBER"),
                VariableDeclaration(name="y", data_type="NUMBER"),
            ],
        )
        result = convert_object_type_sql(node)
        assert "STRUCT" in result.code


# ===================================================================
# DDL converter
# ===================================================================
class TestDdlConverter:
    def test_ddl_pyspark(self):
        node = SqlStatement(sql_type="CREATE", text="CREATE TABLE t (id NUMBER)")
        result = convert_ddl_pyspark(node)
        assert "spark.sql" in result.code

    def test_ddl_sql(self):
        node = SqlStatement(sql_type="CREATE", text="CREATE TABLE t (id NUMBER)")
        result = convert_ddl_sql(node)
        assert ";" in result.code


# ===================================================================
# DML converter
# ===================================================================
class TestDmlConverter:
    def test_select_into_sql_single(self):
        node = SqlStatement(sql_type="SELECT", text="SELECT COUNT(*) FROM employees",
                            into_variables=["v_count"])
        result = convert_select_into_sql(node)
        assert "SET v_count" in result.code

    def test_select_into_sql_multi(self):
        node = SqlStatement(sql_type="SELECT", text="SELECT a, b FROM t",
                            into_variables=["v_a", "v_b"])
        result = convert_select_into_sql(node)
        assert "v_a" in result.code
        assert "v_b" in result.code

    def test_select_into_pyspark_multi(self):
        node = SqlStatement(sql_type="SELECT", text="SELECT a, b FROM t",
                            into_variables=["v_a", "v_b"])
        result = convert_select_into_pyspark(node)
        assert "v_a" in result.code
        assert "v_b" in result.code
        assert "_row" in result.code

    def test_dml_pyspark(self):
        node = SqlStatement(sql_type="INSERT", text="INSERT INTO t (id) VALUES (1)")
        result = convert_dml_pyspark(node)
        assert "spark.sql" in result.code

    def test_dml_sql(self):
        node = SqlStatement(sql_type="DELETE", text="DELETE FROM t WHERE id = 1")
        result = convert_dml_sql(node)
        assert ";" in result.code


# ===================================================================
# Exception converter (SQL-specific)
# ===================================================================
class TestExceptionConverterSql:
    def test_raise_sql(self):
        node = RaiseStatement(exception_name="NO_DATA_FOUND")
        result = convert_raise_sql(node)
        assert "SIGNAL" in result.code
        assert "02000" in result.code

    def test_raise_sql_no_name(self):
        node = RaiseStatement()
        result = convert_raise_sql(node)
        assert "RESIGNAL" in result.code

    def test_raise_app_error_sql(self):
        node = RaiseApplicationError(error_code="-20001", error_message="'bad input'")
        result = convert_raise_app_error_sql(node)
        assert "SIGNAL" in result.code
        assert "45000" in result.code


# ===================================================================
# Package converter
# ===================================================================
class TestPackageConverter:
    def test_pyspark_body(self):
        body = PackageBodyNode(
            name="my_pkg",
            declarations=[VariableDeclaration(name="g_count", data_type="NUMBER")],
            procedures=[ProcedureNode(name="do_thing")],
            functions=[FunctionNode(name="get_val", return_type="NUMBER")],
        )
        result = convert_package_pyspark(None, body)
        assert "my_pkg" in result.code
        assert "def do_thing" in result.code
        assert "def get_val" in result.code

    def test_pyspark_body_with_init(self):
        body = PackageBodyNode(
            name="my_pkg",
            init_block=Block(body=[NullStatement()]),
        )
        result = convert_package_pyspark(None, body)
        assert len(result.warnings) > 0  # init block warning

    def test_pyspark_spec_only(self):
        spec = PackageSpecNode(name="spec_pkg")
        result = convert_package_pyspark(spec, None)
        assert "spec_pkg" in result.code

    def test_sql_body(self):
        body = PackageBodyNode(
            name="sql_pkg",
            procedures=[ProcedureNode(name="p1")],
            functions=[FunctionNode(name="f1", return_type="NUMBER")],
        )
        result = convert_package_sql(None, body)
        assert "CREATE SCHEMA" in result.code
        assert "sql_pkg" in result.code
        assert "sql_pkg.p1" in result.code
        assert "sql_pkg.f1" in result.code

    def test_sql_body_with_init(self):
        body = PackageBodyNode(name="pkg2", init_block=Block(body=[NullStatement()]))
        result = convert_package_sql(None, body)
        assert len(result.warnings) > 0


# ===================================================================
# Trigger converter (SQL)
# ===================================================================
class TestTriggerConverterSql:
    def test_trigger_sql(self):
        node = TriggerNode(name="trg1", timing="AFTER", events=["INSERT"],
                           table_name="orders", for_each_row=True)
        result = convert_trigger_sql(node)
        assert "MANUAL REVIEW" in result.code
        assert "trg1" in result.code
        assert len(result.warnings) > 0


# ===================================================================
# Cursor converter (SQL-specific)
# ===================================================================
class TestCursorConverterSql:
    def test_cursor_declaration_sql(self):
        node = CursorDeclaration(name="c_emp", query="SELECT id FROM employees")
        result = convert_cursor_declaration_sql(node)
        assert "Cursor c_emp" in result.code


# ===================================================================
# Mappings
# ===================================================================
class TestBuiltinFunctions:
    def test_known_function(self):
        assert map_function("NVL") == "COALESCE"
        assert map_function("SUBSTR") == "SUBSTRING"
        assert map_function("INSTR") == "LOCATE"
        assert map_function("SYS_GUID") == "UUID"

    def test_unknown_function(self):
        assert map_function("TOTALLY_UNKNOWN") is None

    def test_case_insensitive(self):
        assert map_function("nvl") == "COALESCE"
        assert map_function("Substr") == "SUBSTRING"


class TestUtlPackages:
    def test_known_utl(self):
        assert map_utl_call("UTL_FILE.FOPEN") is not None
        assert map_utl_call("UTL_FILE.FCLOSE") is not None

    def test_unknown_utl(self):
        assert map_utl_call("UTL_UNKNOWN.SOMETHING") is None

    def test_case_insensitive(self):
        assert map_utl_call("utl_file.fopen") is not None
