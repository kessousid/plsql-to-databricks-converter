# Databricks notebook source
# MAGIC %md
# MAGIC # 99 — Environment Setup
# MAGIC Installs dependencies and validates the environment.

# COMMAND ----------

# Install dependencies
%pip install sqlglot>=25.0.0

# COMMAND ----------

# Validate installation
import sqlglot
print(f"sqlglot version: {sqlglot.__version__}")

# Validate the accelerator package is importable
import sys, os
# Add project root to path if running from notebooks/
project_root = os.path.abspath(os.path.join(os.getcwd(), ".."))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from src.parser.lexer import Lexer
from src.parser.parser import Parser
from src.converter.orchestrator import ConversionOrchestrator
from src.utils.config import ConversionConfig

print("All modules imported successfully.")

# COMMAND ----------

# Quick smoke test
from src.converter.sql_transpiler import transpile_sql

result = transpile_sql("SELECT NVL(col1, 'default') FROM dual")
print(f"Transpile test: {result.output_sql}")
assert result.success, f"Transpilation failed: {result.errors}"
print("Setup validation complete.")
