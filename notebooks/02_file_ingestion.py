# Databricks notebook source
# MAGIC %md
# MAGIC # 02 — File Ingestion
# MAGIC Reads `.sql`, `.pks`, `.pkb`, `.prc`, `.fnc`, `.trg` files and splits them
# MAGIC into individual compilation units.

# COMMAND ----------

import sys, os
project_root = os.path.abspath(os.path.join(os.getcwd(), ".."))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from src.utils.file_utils import discover_files, read_text
from src.parser.compilation_unit_splitter import split_units, RawUnit
from src.utils.config import ConversionConfig

# COMMAND ----------

def ingest_files(config: ConversionConfig):
    """Discover and split all PL/SQL source files into compilation units.

    Returns
    -------
    list[RawUnit]
        Each unit has an extra ``source_file`` attribute for traceability.
    """
    source_files = discover_files(config.input_path, config.file_extensions)
    print(f"[Ingestion] Found {len(source_files)} source file(s)")

    all_units = []
    for fpath in source_files:
        content = read_text(fpath)
        units = split_units(content)
        for u in units:
            u.source_file = fpath  # type: ignore[attr-defined]
        all_units.extend(units)
        print(f"  {fpath} → {len(units)} unit(s)")

    print(f"[Ingestion] Total compilation units: {len(all_units)}")
    return all_units
