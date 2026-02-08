"""Oracle → Spark/Databricks built-in function mappings."""
from __future__ import annotations

# Keys are upper-cased Oracle function names; values are Spark SQL equivalents.
ORACLE_TO_SPARK_FUNCTIONS: dict[str, str] = {
    # String functions
    "NVL": "COALESCE",
    "NVL2": "NVL2",  # Databricks supports NVL2
    "DECODE": "CASE",  # needs special expansion
    "SUBSTR": "SUBSTRING",
    "INSTR": "LOCATE",  # arg order differs
    "LENGTH": "LENGTH",
    "LENGTHB": "LENGTH",
    "LPAD": "LPAD",
    "RPAD": "RPAD",
    "LTRIM": "LTRIM",
    "RTRIM": "RTRIM",
    "TRIM": "TRIM",
    "UPPER": "UPPER",
    "LOWER": "LOWER",
    "INITCAP": "INITCAP",
    "REPLACE": "REPLACE",
    "TRANSLATE": "TRANSLATE",
    "REGEXP_SUBSTR": "REGEXP_EXTRACT",
    "REGEXP_REPLACE": "REGEXP_REPLACE",
    "REGEXP_INSTR": "REGEXP_INSTR",
    "REGEXP_LIKE": "RLIKE",
    "REGEXP_COUNT": "REGEXP_COUNT",
    "CHR": "CHR",
    "ASCII": "ASCII",
    "CONCAT": "CONCAT",
    "TO_CHAR": "CAST",  # needs context-aware rewrite
    "TO_NUMBER": "CAST",
    "TO_DATE": "TO_DATE",
    "TO_TIMESTAMP": "TO_TIMESTAMP",

    # Numeric
    "ROUND": "ROUND",
    "TRUNC": "TRUNC",
    "CEIL": "CEIL",
    "FLOOR": "FLOOR",
    "ABS": "ABS",
    "MOD": "MOD",
    "POWER": "POWER",
    "SQRT": "SQRT",
    "SIGN": "SIGN",
    "GREATEST": "GREATEST",
    "LEAST": "LEAST",
    "LOG": "LOG",
    "LN": "LN",
    "EXP": "EXP",

    # Date functions
    "ADD_MONTHS": "ADD_MONTHS",
    "MONTHS_BETWEEN": "MONTHS_BETWEEN",
    "LAST_DAY": "LAST_DAY",
    "NEXT_DAY": "NEXT_DAY",
    "EXTRACT": "EXTRACT",
    "TRUNC_DATE": "TRUNC",  # TRUNC applied to dates
    "NUMTODSINTERVAL": "MAKE_INTERVAL",  # approximate
    "NUMTOYMINTERVAL": "MAKE_INTERVAL",

    # Aggregate
    "COUNT": "COUNT",
    "SUM": "SUM",
    "AVG": "AVG",
    "MIN": "MIN",
    "MAX": "MAX",
    "LISTAGG": "ARRAY_JOIN",  # needs rewrite
    "WM_CONCAT": "COLLECT_LIST",
    "MEDIAN": "PERCENTILE",
    "STDDEV": "STDDEV",
    "VARIANCE": "VARIANCE",

    # Analytic
    "ROW_NUMBER": "ROW_NUMBER",
    "RANK": "RANK",
    "DENSE_RANK": "DENSE_RANK",
    "NTILE": "NTILE",
    "LAG": "LAG",
    "LEAD": "LEAD",
    "FIRST_VALUE": "FIRST_VALUE",
    "LAST_VALUE": "LAST_VALUE",
    "NTH_VALUE": "NTH_VALUE",
    "RATIO_TO_REPORT": "RATIO_TO_REPORT",
    "CUME_DIST": "CUME_DIST",
    "PERCENT_RANK": "PERCENT_RANK",

    # Conversion / type
    "CAST": "CAST",
    "COALESCE": "COALESCE",
    "NULLIF": "NULLIF",
    "CASE": "CASE",
    "RAWTOHEX": "HEX",
    "HEXTORAW": "UNHEX",
    "ROWIDTOCHAR": "CAST",
    "DUMP": "NULL",  # no equivalent

    # Misc
    "SYS_GUID": "UUID",
    "USERENV": "CURRENT_USER",
    "SYS_CONTEXT": "CURRENT_USER",  # simplified
    "DBMS_RANDOM.VALUE": "RAND",
    "DBMS_RANDOM.RANDOM": "RAND",
}


def map_function(oracle_func: str) -> str | None:
    """Return the Spark SQL equivalent of *oracle_func*, or ``None``."""
    return ORACLE_TO_SPARK_FUNCTIONS.get(oracle_func.upper())
