"""Mappings for Oracle UTL_* package calls."""
from __future__ import annotations

# UTL_FILE mappings (Oracle → PySpark)
UTL_FILE_PYSPARK: dict[str, str] = {
    "UTL_FILE.FOPEN": "open({args[1]}, {args[2]})",
    "UTL_FILE.PUT_LINE": "{args[0]}.write({args[1]} + '\\n')",
    "UTL_FILE.GET_LINE": "{args[1]} = {args[0]}.readline().rstrip('\\n')",
    "UTL_FILE.FCLOSE": "{args[0]}.close()",
    "UTL_FILE.FCLOSE_ALL": "pass  # UTL_FILE.FCLOSE_ALL — close all open files",
    "UTL_FILE.IS_OPEN": "not {args[0]}.closed",
    "UTL_FILE.FREMOVE": "import os; os.remove(os.path.join({args[0]}, {args[1]}))",
    "UTL_FILE.FCOPY": "import shutil; shutil.copy({args[0]}, {args[1]})",
    "UTL_FILE.FRENAME": "import os; os.rename(os.path.join({args[0]}, {args[1]}), os.path.join({args[2]}, {args[3]}))",
}

# UTL_HTTP mappings
UTL_HTTP_PYSPARK: dict[str, str] = {
    "UTL_HTTP.REQUEST": "requests.get({args[0]}).text",
    "UTL_HTTP.BEGIN_REQUEST": "requests.Request({args[1]}, {args[0]})",
}

# UTL_RAW
UTL_RAW_PYSPARK: dict[str, str] = {
    "UTL_RAW.CAST_TO_VARCHAR2": "{args[0]}.decode('utf-8')",
    "UTL_RAW.CAST_TO_RAW": "{args[0]}.encode('utf-8')",
}

ALL_UTL_MAPPINGS_PYSPARK: dict[str, str] = {
    **UTL_FILE_PYSPARK,
    **UTL_HTTP_PYSPARK,
    **UTL_RAW_PYSPARK,
}


def map_utl_call(qualified_name: str) -> str | None:
    """Return the PySpark equivalent template for an Oracle UTL_* call, or None."""
    return ALL_UTL_MAPPINGS_PYSPARK.get(qualified_name.upper())
