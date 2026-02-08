"""Oracle → Databricks/Spark SQL data type mappings."""
from __future__ import annotations

# Maps Oracle data type (upper-cased) to Spark SQL equivalent.
ORACLE_TO_SPARK_TYPES: dict[str, str] = {
    # Numeric
    "NUMBER": "DECIMAL",
    "INTEGER": "INT",
    "INT": "INT",
    "SMALLINT": "SMALLINT",
    "FLOAT": "DOUBLE",
    "REAL": "FLOAT",
    "DOUBLE PRECISION": "DOUBLE",
    "BINARY_FLOAT": "FLOAT",
    "BINARY_DOUBLE": "DOUBLE",
    "PLS_INTEGER": "INT",
    "BINARY_INTEGER": "INT",
    "NATURAL": "INT",
    "NATURALN": "INT",
    "POSITIVE": "INT",
    "POSITIVEN": "INT",
    "SIGNTYPE": "SMALLINT",
    "SIMPLE_INTEGER": "INT",
    "SIMPLE_FLOAT": "FLOAT",
    "SIMPLE_DOUBLE": "DOUBLE",

    # Character
    "VARCHAR2": "STRING",
    "VARCHAR": "STRING",
    "NVARCHAR2": "STRING",
    "CHAR": "STRING",
    "NCHAR": "STRING",
    "CLOB": "STRING",
    "NCLOB": "STRING",
    "LONG": "STRING",
    "LONG RAW": "BINARY",
    "RAW": "BINARY",
    "BLOB": "BINARY",
    "BFILE": "STRING",

    # Date / Time
    "DATE": "TIMESTAMP",
    "TIMESTAMP": "TIMESTAMP",
    "TIMESTAMP WITH TIME ZONE": "TIMESTAMP",
    "TIMESTAMP WITH LOCAL TIME ZONE": "TIMESTAMP",
    "INTERVAL YEAR TO MONTH": "STRING",
    "INTERVAL DAY TO SECOND": "STRING",

    # Boolean (PL/SQL only)
    "BOOLEAN": "BOOLEAN",

    # ROWID
    "ROWID": "STRING",
    "UROWID": "STRING",

    # XMLType
    "XMLTYPE": "STRING",
    "SYS.XMLTYPE": "STRING",

    # Cursor
    "SYS_REFCURSOR": "VOID",
    "REF CURSOR": "VOID",
}


def map_oracle_type(oracle_type: str) -> str:
    """Map an Oracle data type to its Spark SQL equivalent.

    Handles precision/scale annotations like ``NUMBER(10,2)`` → ``DECIMAL(10,2)``.
    Returns the original type string (uppercased) if no mapping is found.
    """
    raw = oracle_type.strip().upper()

    # Handle %TYPE / %ROWTYPE — cannot map, leave as-is with a marker
    if "%TYPE" in raw or "%ROWTYPE" in raw:
        return raw  # caller should handle

    # Strip precision for lookup
    base = raw.split("(")[0].strip()
    precision = ""
    if "(" in raw:
        precision = "(" + raw.split("(", 1)[1]

    mapped = ORACLE_TO_SPARK_TYPES.get(base)
    if mapped is None:
        return raw  # unknown type — pass through

    # NUMBER special rules
    if base == "NUMBER":
        if not precision:
            return "DECIMAL(38,10)"
        return f"DECIMAL{precision}"

    # VARCHAR2(N) → STRING (no size needed in Spark)
    if mapped == "STRING":
        return "STRING"

    if mapped == "BINARY":
        return "BINARY"

    return mapped + precision if precision and mapped == "DECIMAL" else mapped
