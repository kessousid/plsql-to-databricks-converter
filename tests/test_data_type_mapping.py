"""Tests for Oracle → Spark data type mapping."""

import pytest
from src.mappings.data_types import map_oracle_type


class TestDataTypeMapping:
    def test_number_no_precision(self):
        assert map_oracle_type("NUMBER") == "DECIMAL(38,10)"

    def test_number_with_precision(self):
        assert map_oracle_type("NUMBER(10,2)") == "DECIMAL(10,2)"

    def test_varchar2(self):
        assert map_oracle_type("VARCHAR2(100)") == "STRING"

    def test_varchar(self):
        assert map_oracle_type("VARCHAR") == "STRING"

    def test_char(self):
        assert map_oracle_type("CHAR(10)") == "STRING"

    def test_clob(self):
        assert map_oracle_type("CLOB") == "STRING"

    def test_blob(self):
        assert map_oracle_type("BLOB") == "BINARY"

    def test_date(self):
        assert map_oracle_type("DATE") == "TIMESTAMP"

    def test_timestamp(self):
        assert map_oracle_type("TIMESTAMP") == "TIMESTAMP"

    def test_integer(self):
        assert map_oracle_type("INTEGER") == "INT"

    def test_pls_integer(self):
        assert map_oracle_type("PLS_INTEGER") == "INT"

    def test_boolean(self):
        assert map_oracle_type("BOOLEAN") == "BOOLEAN"

    def test_float(self):
        assert map_oracle_type("FLOAT") == "DOUBLE"

    def test_binary_float(self):
        assert map_oracle_type("BINARY_FLOAT") == "FLOAT"

    def test_raw(self):
        assert map_oracle_type("RAW") == "BINARY"

    def test_unknown_type_passthrough(self):
        assert map_oracle_type("MY_CUSTOM_TYPE") == "MY_CUSTOM_TYPE"

    def test_percent_type_passthrough(self):
        assert map_oracle_type("employees.salary%TYPE") == "EMPLOYEES.SALARY%TYPE"

    def test_case_insensitive(self):
        assert map_oracle_type("varchar2") == "STRING"
        assert map_oracle_type("number(5)") == "DECIMAL(5)"
