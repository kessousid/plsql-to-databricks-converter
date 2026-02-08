"""Oracle predefined exception → Python / Databricks SQL mappings."""
from __future__ import annotations

# PySpark: Oracle exception name → (Python exception class, SQLSTATE)
ORACLE_EXCEPTION_TO_PYTHON: dict[str, tuple[str, str]] = {
    "NO_DATA_FOUND": ("LookupError", "02000"),
    "TOO_MANY_ROWS": ("RuntimeError", "21000"),
    "DUP_VAL_ON_INDEX": ("ValueError", "23000"),
    "VALUE_ERROR": ("ValueError", "22000"),
    "ZERO_DIVIDE": ("ZeroDivisionError", "22012"),
    "INVALID_CURSOR": ("RuntimeError", "24000"),
    "CURSOR_ALREADY_OPEN": ("RuntimeError", "24000"),
    "PROGRAM_ERROR": ("RuntimeError", "HY000"),
    "STORAGE_ERROR": ("MemoryError", "HY001"),
    "TIMEOUT_ON_RESOURCE": ("TimeoutError", "HY000"),
    "LOGIN_DENIED": ("PermissionError", "28000"),
    "ACCESS_INTO_NULL": ("RuntimeError", "22004"),
    "CASE_NOT_FOUND": ("RuntimeError", "20000"),
    "COLLECTION_IS_NULL": ("RuntimeError", "22004"),
    "INVALID_NUMBER": ("ValueError", "22018"),
    "SUBSCRIPT_BEYOND_COUNT": ("IndexError", "22003"),
    "SUBSCRIPT_OUTSIDE_LIMIT": ("IndexError", "22003"),
    "SELF_IS_NULL": ("RuntimeError", "22004"),
    "OTHERS": ("Exception", "HY000"),
}

# Databricks SQL SIGNAL SQLSTATE codes
ORACLE_EXCEPTION_TO_SQLSTATE: dict[str, str] = {
    name: info[1] for name, info in ORACLE_EXCEPTION_TO_PYTHON.items()
}


def python_exception_for(oracle_name: str) -> str:
    """Return the Python exception class name for an Oracle exception."""
    info = ORACLE_EXCEPTION_TO_PYTHON.get(oracle_name.upper())
    return info[0] if info else "Exception"


def sqlstate_for(oracle_name: str) -> str:
    """Return the SQLSTATE code for an Oracle exception."""
    return ORACLE_EXCEPTION_TO_SQLSTATE.get(oracle_name.upper(), "HY000")
