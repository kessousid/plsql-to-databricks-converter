"""Oracle system variable → Spark SQL mappings."""
from __future__ import annotations

# PySpark expressions
ORACLE_TO_PYSPARK: dict[str, str] = {
    "SYSDATE": "current_timestamp()",
    "SYSTIMESTAMP": "current_timestamp()",
    "CURRENT_DATE": "current_date()",
    "CURRENT_TIMESTAMP": "current_timestamp()",
    "USER": "spark.sql('SELECT current_user()').first()[0]",
    "ROWNUM": "monotonically_increasing_id()",  # approximate
    "LEVEL": "level",  # needs special handling for CONNECT BY
    "ROWID": "None",
    "SQL%ROWCOUNT": "_sql_rowcount",
    "SQL%FOUND": "_sql_found",
    "SQL%NOTFOUND": "_sql_notfound",
    "SQL%ISOPEN": "False",
}

# Databricks SQL expressions
ORACLE_TO_DATABRICKS_SQL: dict[str, str] = {
    "SYSDATE": "CURRENT_TIMESTAMP()",
    "SYSTIMESTAMP": "CURRENT_TIMESTAMP()",
    "CURRENT_DATE": "CURRENT_DATE()",
    "CURRENT_TIMESTAMP": "CURRENT_TIMESTAMP()",
    "USER": "CURRENT_USER()",
    "ROWNUM": "ROW_NUMBER() OVER (ORDER BY 1)",
    "LEVEL": "level",
    "ROWID": "NULL",
}


def map_system_var(name: str, *, pyspark: bool = True) -> str | None:
    """Map an Oracle system variable to PySpark or Databricks SQL."""
    key = name.upper().replace(" ", "")
    table = ORACLE_TO_PYSPARK if pyspark else ORACLE_TO_DATABRICKS_SQL
    return table.get(key)
