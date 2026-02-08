# Oracle PL/SQL to Databricks Converter

Standalone, offline tool that converts Oracle PL/SQL source code to **PySpark (Python)** or **Databricks SQL**. No internet or API keys required.

## Installation

```bash
# 1. Clone or unzip the project
cd plsql-to-databricks-accelerator

# 2. Install dependencies
pip install -r requirements.txt
```

## Usage

### Option 1: Web GUI

```bash
python3 web/app.py
```

Open http://localhost:5000 in your browser. Drag & drop your PL/SQL files, choose output format, and click **Convert**.

### Option 2: Command Line (CLI)

```bash
# Convert a directory of files to PySpark
python3 cli.py ./oracle_files ./output

# Convert to Databricks SQL
python3 cli.py ./oracle_files ./output --format databricks_sql

# Convert a single file
python3 cli.py single_file.sql ./output

# With catalog/schema options
python3 cli.py ./oracle_files ./output --catalog analytics --schema bronze
```

**Supported input files:** `.sql`, `.prc`, `.fnc`, `.pks`, `.pkb`, `.trg`

**Output:** Converted `.py` or `.sql` files + `conversion_report.html`

## Architecture

Two-layer parsing strategy:

- **Layer 1 — sqlglot**: Transpiles SQL statements (SELECT, INSERT, UPDATE, DELETE, MERGE, DDL, analytic functions, PIVOT/UNPIVOT) from Oracle to Databricks dialect.
- **Layer 2 — Custom recursive descent parser**: Handles PL/SQL procedural constructs (procedures, functions, packages, cursors, exception handling, triggers, bulk operations, dynamic SQL, collections, object types) and produces an AST walked by code generators.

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

## Confidence Scores

Each converted unit receives a confidence score:

| Score | Label | Meaning |
|---|---|---|
| >= 90% | HIGH | Direct mapping, minimal review needed |
| 70-89% | MEDIUM | Mostly automated, review edge cases |
| 50-69% | LOW | Significant manual review needed |
| 30-49% | MANUAL REVIEW | Structural changes required |
| < 30% | UNSUPPORTED | No automated conversion possible |

## Running Tests

```bash
pip install -e ".[dev]"
pytest tests/ -v
```

## Dependencies

- **Runtime:** `sqlglot>=25.0.0`
- **Web GUI:** `flask>=3.0`
- **Dev:** `pytest>=7.0`, `pytest-cov`

## Project Structure

```
├── cli.py              # CLI entry point for batch conversion
├── web/
│   ├── app.py          # Flask web GUI
│   ├── templates/
│   └── static/
├── src/
│   ├── parser/         # Lexer, token types, recursive descent parser, AST nodes
│   ├── converter/      # Orchestrator + 13 specialized converters
│   ├── mappings/       # Data types, functions, DBMS/UTL packages, exceptions
│   ├── generator/      # PySpark and Databricks SQL output generators
│   ├── reporting/      # HTML/JSON reports with confidence scoring
│   └── utils/          # Config, logging, file I/O
├── tests/              # 309 tests
│   └── fixtures/       # Sample PL/SQL files
├── setup.py
└── requirements.txt
```
