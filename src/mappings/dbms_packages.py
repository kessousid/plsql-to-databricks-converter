"""Mappings for Oracle DBMS_* package calls."""
from __future__ import annotations

# DBMS_OUTPUT → PySpark
DBMS_OUTPUT_PYSPARK: dict[str, str] = {
    "DBMS_OUTPUT.PUT_LINE": "print({args})",
    "DBMS_OUTPUT.PUT": "print({args}, end='')",
    "DBMS_OUTPUT.NEW_LINE": "print()",
    "DBMS_OUTPUT.ENABLE": "pass  # DBMS_OUTPUT.ENABLE",
    "DBMS_OUTPUT.DISABLE": "pass  # DBMS_OUTPUT.DISABLE",
}

# DBMS_OUTPUT → Databricks SQL
DBMS_OUTPUT_SQL: dict[str, str] = {
    "DBMS_OUTPUT.PUT_LINE": "SELECT {args}",
    "DBMS_OUTPUT.PUT": "SELECT {args}",
    "DBMS_OUTPUT.NEW_LINE": "-- DBMS_OUTPUT.NEW_LINE (no-op)",
    "DBMS_OUTPUT.ENABLE": "-- DBMS_OUTPUT.ENABLE (no-op)",
    "DBMS_OUTPUT.DISABLE": "-- DBMS_OUTPUT.DISABLE (no-op)",
}

# DBMS_LOB → PySpark
DBMS_LOB_PYSPARK: dict[str, str] = {
    "DBMS_LOB.GETLENGTH": "len({args})",
    "DBMS_LOB.SUBSTR": "{args[0]}[{args[2]}-1:{args[2]}-1+{args[1]}]",
    "DBMS_LOB.INSTR": "{args[0]}.find({args[1]})",
    "DBMS_LOB.APPEND": "{args[0]} += {args[1]}",
    "DBMS_LOB.CREATETEMPORARY": "{args[0]} = ''",
    "DBMS_LOB.FREETEMPORARY": "del {args[0]}",
    "DBMS_LOB.WRITE": "{args[0]} = {args[0]}[:{args[2]}-1] + {args[3]} + {args[0]}[{args[2]}-1+{args[1]}:]",
}

# DBMS_SQL (manual review recommended)
DBMS_SQL_PYSPARK: dict[str, str] = {
    "DBMS_SQL.OPEN_CURSOR": "# DBMS_SQL.OPEN_CURSOR → use spark.sql() instead",
    "DBMS_SQL.PARSE": "# DBMS_SQL.PARSE → spark.sql({args[1]})",
    "DBMS_SQL.EXECUTE": "# DBMS_SQL.EXECUTE → cursor already executed via spark.sql()",
    "DBMS_SQL.CLOSE_CURSOR": "# DBMS_SQL.CLOSE_CURSOR → no-op",
}

# DBMS_JOB / DBMS_SCHEDULER
DBMS_JOB_PYSPARK: dict[str, str] = {
    "DBMS_JOB.SUBMIT": "# TODO: Replace with Databricks Jobs API call",
    "DBMS_SCHEDULER.CREATE_JOB": "# TODO: Replace with Databricks Workflow",
}

# DBMS_LOCK
DBMS_LOCK_PYSPARK: dict[str, str] = {
    "DBMS_LOCK.SLEEP": "import time; time.sleep({args})",
}

ALL_DBMS_PYSPARK: dict[str, str] = {
    **DBMS_OUTPUT_PYSPARK,
    **DBMS_LOB_PYSPARK,
    **DBMS_SQL_PYSPARK,
    **DBMS_JOB_PYSPARK,
    **DBMS_LOCK_PYSPARK,
}

ALL_DBMS_SQL: dict[str, str] = {
    **DBMS_OUTPUT_SQL,
}


def map_dbms_call(qualified_name: str, *, pyspark: bool = True) -> str | None:
    """Return the template for a DBMS_* call, or None."""
    table = ALL_DBMS_PYSPARK if pyspark else ALL_DBMS_SQL
    return table.get(qualified_name.upper())
