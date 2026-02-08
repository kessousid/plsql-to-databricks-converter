"""Split a PL/SQL source file into individual compilation units."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List

from src.parser.ast_nodes import UnitType


@dataclass
class RawUnit:
    """A raw compilation unit extracted from a source file."""
    unit_type: UnitType
    name: str
    source: str
    start_line: int = 0


# Regex patterns for detecting compilation unit boundaries
_CREATE_PATTERN = re.compile(
    r"^\s*CREATE\s+(?:OR\s+REPLACE\s+)?(?:EDITIONABLE\s+|NONEDITIONABLE\s+)?"
    r"(PROCEDURE|FUNCTION|PACKAGE\s+BODY|PACKAGE|TRIGGER|TYPE\s+BODY|TYPE)\s+"
    r"(?:(\w+)\.)?(\w+)",
    re.IGNORECASE | re.MULTILINE,
)

_DECLARE_PATTERN = re.compile(r"^\s*DECLARE\b", re.IGNORECASE | re.MULTILINE)
_BEGIN_PATTERN = re.compile(r"^\s*BEGIN\b", re.IGNORECASE | re.MULTILINE)


def _unit_type_from_keyword(kw: str) -> UnitType:
    kw = kw.upper().strip()
    if kw == "PROCEDURE":
        return UnitType.PROCEDURE
    if kw == "FUNCTION":
        return UnitType.FUNCTION
    if kw == "PACKAGE BODY":
        return UnitType.PACKAGE_BODY
    if kw == "PACKAGE":
        return UnitType.PACKAGE_SPEC
    if kw == "TRIGGER":
        return UnitType.TRIGGER
    if kw in ("TYPE", "TYPE BODY"):
        return UnitType.TYPE_DEF
    return UnitType.SQL_STATEMENT


def split_units(source: str) -> List[RawUnit]:
    """Split *source* into a list of :class:`RawUnit` objects.

    Heuristic: we look for ``CREATE [OR REPLACE] ...`` boundaries, and also
    detect standalone ``DECLARE ... BEGIN ... END`` anonymous blocks.  Anything
    that doesn't match a known boundary is treated as a SQL statement unit.
    """
    units: List[RawUnit] = []

    # Find all CREATE boundaries
    matches = list(_CREATE_PATTERN.finditer(source))
    if not matches:
        # No CREATE statements — treat entire source as one unit
        stripped = source.strip()
        if not stripped:
            return []
        if _DECLARE_PATTERN.search(stripped) or _BEGIN_PATTERN.search(stripped):
            return [RawUnit(UnitType.ANONYMOUS_BLOCK, "<anonymous>", stripped, start_line=1)]
        return [RawUnit(UnitType.SQL_STATEMENT, "<sql>", stripped, start_line=1)]

    # Grab any text before the first CREATE as a SQL preamble
    pre = source[: matches[0].start()].strip()
    if pre:
        units.append(RawUnit(UnitType.SQL_STATEMENT, "<preamble>", pre, start_line=1))

    for idx, m in enumerate(matches):
        start = m.start()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(source)
        chunk = source[start:end].rstrip()
        # Remove trailing / that Oracle SQL*Plus uses
        if chunk.endswith("\n/") or chunk.endswith("\n/\n"):
            chunk = chunk.rsplit("/", 1)[0].rstrip()
        elif chunk.endswith("/"):
            chunk = chunk[:-1].rstrip()

        kind = m.group(1)
        name = m.group(3)
        line_no = source[:start].count("\n") + 1
        units.append(RawUnit(_unit_type_from_keyword(kind), name, chunk, start_line=line_no))

    return units
