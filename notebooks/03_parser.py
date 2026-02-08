# Databricks notebook source
# MAGIC %md
# MAGIC # 03 — Parser
# MAGIC Parses each compilation unit into an AST.

# COMMAND ----------

import sys, os
project_root = os.path.abspath(os.path.join(os.getcwd(), ".."))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from src.parser.preprocessor import preprocess
from src.parser.lexer import Lexer
from src.parser.parser import Parser
from src.parser.ast_nodes import ASTNode

# COMMAND ----------

def parse_units(raw_units):
    """Parse a list of RawUnit objects into (unit, AST) pairs.

    Returns
    -------
    parsed : list[tuple[RawUnit, ASTNode]]
    errors : list[tuple[RawUnit, str]]
    """
    parsed = []
    errors = []

    for unit in raw_units:
        try:
            cleaned = preprocess(unit.source)
            tokens = Lexer(cleaned).tokenize()
            ast_node = Parser(tokens).parse()
            parsed.append((unit, ast_node))
        except Exception as exc:
            errors.append((unit, str(exc)))
            print(f"  [Parse Error] {unit.name}: {exc}")

    print(f"[Parser] {len(parsed)} parsed OK, {len(errors)} error(s)")
    return parsed, errors
