# Databricks notebook source
# MAGIC %md
# MAGIC # 05 — Code Generator
# MAGIC Generates final `.py` or `.sql` output files from conversion results.

# COMMAND ----------

import sys, os
project_root = os.path.abspath(os.path.join(os.getcwd(), ".."))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from src.generator.pyspark_generator import generate_pyspark_file
from src.generator.databricks_sql_generator import generate_databricks_sql_file
from src.utils.file_utils import write_text
from src.utils.config import OutputFormat

# COMMAND ----------

def generate_output(conversion_results, output_path: str, output_format: OutputFormat):
    """Write converted output files to *output_path*.

    Attaches ``output_file`` attribute to each result for report generation.
    """
    ext = ".py" if output_format == OutputFormat.PYSPARK else ".sql"
    os.makedirs(output_path, exist_ok=True)

    for result in conversion_results:
        safe_name = result.name.replace(".", "_").replace("/", "_")
        output_name = safe_name + ext
        output_file = os.path.join(output_path, output_name)

        if output_format == OutputFormat.PYSPARK:
            content = generate_pyspark_file(result)
        else:
            content = generate_databricks_sql_file(result)

        write_text(output_file, content)
        result.output_file = output_file  # type: ignore[attr-defined]
        print(f"  Wrote: {output_file}")

    print(f"[Generator] {len(conversion_results)} file(s) written to {output_path}")
