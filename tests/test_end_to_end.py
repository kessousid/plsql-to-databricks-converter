"""End-to-end tests: PL/SQL source → parsed AST → converted output."""

import os
import pytest

from src.parser.parser import parse_plsql
from src.parser.compilation_unit_splitter import split_units
from src.converter.orchestrator import ConversionOrchestrator, ConversionResult
from src.generator.pyspark_generator import generate_pyspark_file
from src.generator.databricks_sql_generator import generate_databricks_sql_file
from src.utils.config import OutputFormat

FIXTURES_DIR = os.path.join(os.path.dirname(__file__), "fixtures")


def _read_fixture(name: str) -> str:
    with open(os.path.join(FIXTURES_DIR, name), "r") as f:
        return f.read()


class TestEndToEndPySpark:
    def _convert(self, fixture: str) -> ConversionResult:
        source = _read_fixture(fixture)
        units = split_units(source)
        assert len(units) >= 1, f"No compilation units found in {fixture}"
        unit = units[0]
        ast_node = parse_plsql(unit.source)
        orch = ConversionOrchestrator(OutputFormat.PYSPARK)
        return orch.convert(ast_node, name=unit.name)

    def test_procedure(self):
        result = self._convert("sample_procedure.sql")
        assert result.confidence > 0
        assert "def update_employee_salary" in result.output_code
        assert "spark" in result.output_code

    def test_function(self):
        result = self._convert("sample_function.sql")
        assert result.confidence > 0
        assert "def get_employee_bonus" in result.output_code
        assert "return" in result.output_code.lower()

    def test_cursor(self):
        result = self._convert("sample_cursor.sql")
        assert result.confidence > 0
        assert "def process_orders" in result.output_code

    def test_generate_pyspark_file(self):
        result = self._convert("sample_procedure.sql")
        output = generate_pyspark_file(result)
        assert "Auto-converted" in output
        assert "def update_employee_salary" in output


class TestEndToEndDatabricksSQL:
    def _convert(self, fixture: str) -> ConversionResult:
        source = _read_fixture(fixture)
        units = split_units(source)
        unit = units[0]
        ast_node = parse_plsql(unit.source)
        orch = ConversionOrchestrator(OutputFormat.DATABRICKS_SQL)
        return orch.convert(ast_node, name=unit.name)

    def test_procedure_sql(self):
        result = self._convert("sample_procedure.sql")
        assert result.confidence > 0
        assert "CREATE OR REPLACE PROCEDURE" in result.output_code
        assert "BEGIN" in result.output_code

    def test_function_sql(self):
        result = self._convert("sample_function.sql")
        assert result.confidence > 0
        assert "CREATE OR REPLACE FUNCTION" in result.output_code
        assert "RETURNS" in result.output_code

    def test_generate_sql_file(self):
        result = self._convert("sample_procedure.sql")
        output = generate_databricks_sql_file(result)
        assert "Auto-converted" in output


class TestTriggerEndToEnd:
    def test_trigger_pyspark(self):
        source = _read_fixture("sample_trigger.sql")
        units = split_units(source)
        unit = units[0]
        ast_node = parse_plsql(unit.source)
        orch = ConversionOrchestrator(OutputFormat.PYSPARK)
        result = orch.convert(ast_node, name=unit.name)
        assert result.confidence > 0
        assert "trigger" in result.output_code.lower() or "CDF" in result.output_code


class TestPackageEndToEnd:
    def test_package_pyspark(self):
        source = _read_fixture("sample_package.sql")
        units = split_units(source)
        # Should have spec + body
        assert len(units) >= 2
        # Convert the body (last unit)
        body_unit = units[-1]
        ast_node = parse_plsql(body_unit.source)
        orch = ConversionOrchestrator(OutputFormat.PYSPARK)
        result = orch.convert(ast_node, name=body_unit.name)
        assert result.confidence > 0


class TestCompilationUnitSplitter:
    def test_split_package(self):
        source = _read_fixture("sample_package.sql")
        units = split_units(source)
        assert len(units) >= 2
        types = [u.unit_type.name for u in units]
        assert "PACKAGE_SPEC" in types
        assert "PACKAGE_BODY" in types

    def test_split_single_procedure(self):
        source = _read_fixture("sample_procedure.sql")
        units = split_units(source)
        assert len(units) == 1
        assert units[0].unit_type.name == "PROCEDURE"
