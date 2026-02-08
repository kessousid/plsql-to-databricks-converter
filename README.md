# Oracle PL/SQL to Databricks Conversion Accelerator

Automated conversion of Oracle PL/SQL source code to **PySpark + SQL** or **Databricks SQL**, designed to run as a Databricks Workflow.

## Architecture

Two-layer parsing strategy:

- **Layer 1 — sqlglot**: Transpiles SQL statements (SELECT, INSERT, UPDATE, DELETE, MERGE, DDL, analytic functions, PIVOT/UNPIVOT) from Oracle to Databricks dialect.
- **Layer 2 — Custom recursive descent parser**: Handles PL/SQL procedural constructs (procedures, functions, packages, cursors, exception handling, triggers, bulk operations, dynamic SQL, collections, object types) and produces an AST walked by code generators.

## Quick Start

### Local Development

```bash
pip install -e ".[dev]"
pytest tests/ -v
```

### Databricks

1. Upload the project to your Databricks workspace or mount via Repos.
2. Run `notebooks/99_setup.py` to install dependencies.
3. Open `notebooks/01_driver.py`, configure the widgets (input path, output format), and **Run All**.

## Pipeline

```
Input (.sql/.pks/.pkb/.prc/.fnc/.trg files)
  → 01_driver (orchestrator)
  → 02_file_ingestion (discover + split into compilation units)
  → 03_parser (tokenize + parse → AST)
  → 04_converter (walk AST, sqlglot for SQL, procedural transforms)
  → 05_code_generator (emit .py or .sql files)
  → 06_report_generator (HTML + JSON report with confidence scores)
  → Output files + report
```

## Conversion Patterns

| Oracle PL/SQL | PySpark + SQL | Databricks SQL |
|---|---|---|
| Procedure/Function | Python function with `spark` param | `CREATE PROCEDURE ... LANGUAGE SQL` |
| `SELECT INTO var` | `var = spark.sql("...").first()[0]` | `SET var = (SELECT ...)` |
| Cursor FOR loop | `for row in spark.sql("...").collect():` | `FOR row AS SELECT ... DO` |
| `DBMS_OUTPUT.PUT_LINE` | `print(...)` | `SELECT ...` |
| `RAISE_APPLICATION_ERROR` | `raise ValueError(...)` | `SIGNAL SQLSTATE ...` |
| Oracle packages | Python module | Schema + individual procedures |
| Triggers | CDF consumer skeleton (manual review) | Comment block (manual review) |
| `BULK COLLECT INTO` | `spark.sql("...").collect()` | `SELECT INTO` |
| `EXECUTE IMMEDIATE` | `spark.sql(variable)` | `EXECUTE IMMEDIATE` |
| Collections | Python `list` / `dict` | `ARRAY` / `MAP` |
| Object types | `@dataclass` | `STRUCT<...>` |

## Dependencies

- **Runtime**: `sqlglot>=25.0.0`
- **Dev**: `pytest>=7.0`, `pytest-cov`

## Project Structure

```
├── notebooks/          # Databricks notebooks (01-06 + 99_setup)
├── src/
│   ├── parser/         # Lexer, token types, recursive descent parser, AST nodes
│   ├── converter/      # Orchestrator + specialized converters (13 modules)
│   ├── mappings/       # Data types, functions, DBMS/UTL packages, exceptions
│   ├── generator/      # PySpark and Databricks SQL output generators
│   ├── reporting/      # HTML/JSON reports with confidence scoring
│   └── utils/          # Config, logging, file I/O
├── tests/              # 85 unit + integration tests
│   └── fixtures/       # Sample PL/SQL files
├── setup.py
└── requirements.txt
```

## Confidence Scores

Each converted unit receives a confidence score:

| Score | Label | Meaning |
|---|---|---|
| >= 90% | HIGH | Direct mapping, minimal review needed |
| 70-89% | MEDIUM | Mostly automated, review edge cases |
| 50-69% | LOW | Significant manual review needed |
| 30-49% | MANUAL REVIEW | Structural changes required |
| < 30% | UNSUPPORTED | No automated conversion possible |
