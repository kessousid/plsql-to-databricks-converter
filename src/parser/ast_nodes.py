"""AST node definitions for PL/SQL parsing."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Any, Optional


class UnitType(Enum):
    PROCEDURE = auto()
    FUNCTION = auto()
    PACKAGE_SPEC = auto()
    PACKAGE_BODY = auto()
    TRIGGER = auto()
    ANONYMOUS_BLOCK = auto()
    TYPE_DEF = auto()
    SQL_STATEMENT = auto()


class ParameterMode(Enum):
    IN = "IN"
    OUT = "OUT"
    IN_OUT = "IN OUT"


class LoopType(Enum):
    BASIC = auto()
    WHILE = auto()
    FOR_RANGE = auto()
    FOR_CURSOR = auto()
    FOR_SELECT = auto()


# ---------------------------------------------------------------------------
# Base
# ---------------------------------------------------------------------------
@dataclass
class ASTNode:
    """Base class for all AST nodes."""
    line: int = 0
    col: int = 0


# ---------------------------------------------------------------------------
# Compilation unit wrapper
# ---------------------------------------------------------------------------
@dataclass
class CompilationUnit(ASTNode):
    unit_type: UnitType = UnitType.SQL_STATEMENT
    name: str = ""
    source: str = ""
    body: ASTNode | None = None


# ---------------------------------------------------------------------------
# Declarations
# ---------------------------------------------------------------------------
@dataclass
class Parameter(ASTNode):
    name: str = ""
    data_type: str = ""
    mode: ParameterMode = ParameterMode.IN
    default_value: str | None = None
    nocopy: bool = False


@dataclass
class VariableDeclaration(ASTNode):
    name: str = ""
    data_type: str = ""
    constant: bool = False
    not_null: bool = False
    default_value: str | None = None


@dataclass
class CursorDeclaration(ASTNode):
    name: str = ""
    parameters: list[Parameter] = field(default_factory=list)
    query: str = ""


@dataclass
class ExceptionDeclaration(ASTNode):
    name: str = ""
    error_code: int | None = None  # from PRAGMA EXCEPTION_INIT


@dataclass
class RecordTypeDeclaration(ASTNode):
    name: str = ""
    fields: list[VariableDeclaration] = field(default_factory=list)


@dataclass
class CollectionTypeDeclaration(ASTNode):
    name: str = ""
    collection_kind: str = ""  # TABLE, VARRAY, ASSOCIATIVE_ARRAY
    element_type: str = ""
    index_type: str | None = None  # for associative arrays
    size_limit: int | None = None  # for VARRAY


@dataclass
class ObjectTypeDeclaration(ASTNode):
    name: str = ""
    parent_type: str | None = None
    attributes: list[VariableDeclaration] = field(default_factory=list)
    methods: list[ASTNode] = field(default_factory=list)


@dataclass
class SubtypeDeclaration(ASTNode):
    name: str = ""
    base_type: str = ""


# ---------------------------------------------------------------------------
# Statements
# ---------------------------------------------------------------------------
@dataclass
class AssignmentStatement(ASTNode):
    target: str = ""
    expression: str = ""


@dataclass
class SqlStatement(ASTNode):
    """Wraps raw SQL text (SELECT, INSERT, UPDATE, DELETE, MERGE, DDL)."""
    sql_type: str = ""   # SELECT, INSERT, UPDATE, DELETE, MERGE, DDL
    text: str = ""
    into_variables: list[str] = field(default_factory=list)
    bulk_collect: bool = False


@dataclass
class IfStatement(ASTNode):
    condition: str = ""
    then_body: list[ASTNode] = field(default_factory=list)
    elsif_clauses: list[tuple[str, list[ASTNode]]] = field(default_factory=list)
    else_body: list[ASTNode] = field(default_factory=list)


@dataclass
class LoopStatement(ASTNode):
    loop_type: LoopType = LoopType.BASIC
    condition: str | None = None        # WHILE condition
    iterator_var: str | None = None     # FOR var IN ...
    range_low: str | None = None
    range_high: str | None = None
    reverse: bool = False
    cursor_name: str | None = None
    cursor_params: list[str] = field(default_factory=list)
    select_query: str | None = None     # FOR r IN (SELECT ...)
    body: list[ASTNode] = field(default_factory=list)


@dataclass
class ExitStatement(ASTNode):
    label: str | None = None
    condition: str | None = None   # EXIT WHEN ...


@dataclass
class ContinueStatement(ASTNode):
    label: str | None = None
    condition: str | None = None


@dataclass
class ReturnStatement(ASTNode):
    expression: str | None = None


@dataclass
class NullStatement(ASTNode):
    pass


@dataclass
class GotoStatement(ASTNode):
    label: str = ""


@dataclass
class LabelStatement(ASTNode):
    label: str = ""


@dataclass
class RaiseStatement(ASTNode):
    exception_name: str | None = None


@dataclass
class RaiseApplicationError(ASTNode):
    error_code: str = ""
    error_message: str = ""


# ---------------------------------------------------------------------------
# Cursor operations
# ---------------------------------------------------------------------------
@dataclass
class OpenCursorStatement(ASTNode):
    cursor_name: str = ""
    parameters: list[str] = field(default_factory=list)


@dataclass
class FetchStatement(ASTNode):
    cursor_name: str = ""
    into_variables: list[str] = field(default_factory=list)
    bulk_collect: bool = False
    limit: str | None = None


@dataclass
class CloseCursorStatement(ASTNode):
    cursor_name: str = ""


# ---------------------------------------------------------------------------
# Dynamic SQL
# ---------------------------------------------------------------------------
@dataclass
class ExecuteImmediateStatement(ASTNode):
    sql_expression: str = ""
    into_variables: list[str] = field(default_factory=list)
    using_params: list[str] = field(default_factory=list)
    returning_into: list[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Bulk operations
# ---------------------------------------------------------------------------
@dataclass
class ForallStatement(ASTNode):
    index_var: str = ""
    range_low: str = ""
    range_high: str = ""
    dml_statement: ASTNode | None = None
    save_exceptions: bool = False


@dataclass
class PipeRowStatement(ASTNode):
    expression: str = ""


# ---------------------------------------------------------------------------
# Transaction control
# ---------------------------------------------------------------------------
@dataclass
class CommitStatement(ASTNode):
    pass


@dataclass
class RollbackStatement(ASTNode):
    savepoint: str | None = None


@dataclass
class SavepointStatement(ASTNode):
    name: str = ""


# ---------------------------------------------------------------------------
# Procedure call
# ---------------------------------------------------------------------------
@dataclass
class ProcedureCall(ASTNode):
    name: str = ""
    arguments: list[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Exception handler
# ---------------------------------------------------------------------------
@dataclass
class ExceptionHandler(ASTNode):
    exception_names: list[str] = field(default_factory=list)  # ["NO_DATA_FOUND"] or ["OTHERS"]
    body: list[ASTNode] = field(default_factory=list)


@dataclass
class ExceptionBlock(ASTNode):
    handlers: list[ExceptionHandler] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Block (declare/begin/exception/end)
# ---------------------------------------------------------------------------
@dataclass
class Block(ASTNode):
    declarations: list[ASTNode] = field(default_factory=list)
    body: list[ASTNode] = field(default_factory=list)
    exception_block: ExceptionBlock | None = None


# ---------------------------------------------------------------------------
# Top-level program units
# ---------------------------------------------------------------------------
@dataclass
class ProcedureNode(ASTNode):
    name: str = ""
    schema: str | None = None
    parameters: list[Parameter] = field(default_factory=list)
    declarations: list[ASTNode] = field(default_factory=list)
    body: list[ASTNode] = field(default_factory=list)
    exception_block: ExceptionBlock | None = None
    is_replace: bool = False
    pragmas: list[str] = field(default_factory=list)


@dataclass
class FunctionNode(ASTNode):
    name: str = ""
    schema: str | None = None
    parameters: list[Parameter] = field(default_factory=list)
    return_type: str = ""
    declarations: list[ASTNode] = field(default_factory=list)
    body: list[ASTNode] = field(default_factory=list)
    exception_block: ExceptionBlock | None = None
    is_replace: bool = False
    deterministic: bool = False
    pipelined: bool = False
    result_cache: bool = False
    pragmas: list[str] = field(default_factory=list)


@dataclass
class PackageSpecNode(ASTNode):
    name: str = ""
    schema: str | None = None
    declarations: list[ASTNode] = field(default_factory=list)
    is_replace: bool = False


@dataclass
class PackageBodyNode(ASTNode):
    name: str = ""
    schema: str | None = None
    declarations: list[ASTNode] = field(default_factory=list)
    procedures: list[ProcedureNode] = field(default_factory=list)
    functions: list[FunctionNode] = field(default_factory=list)
    init_block: Block | None = None
    is_replace: bool = False


@dataclass
class TriggerNode(ASTNode):
    name: str = ""
    schema: str | None = None
    timing: str = ""          # BEFORE, AFTER, INSTEAD OF
    events: list[str] = field(default_factory=list)  # INSERT, UPDATE, DELETE
    table_name: str = ""
    for_each_row: bool = False
    when_condition: str | None = None
    referencing_old: str | None = None
    referencing_new: str | None = None
    declarations: list[ASTNode] = field(default_factory=list)
    body: list[ASTNode] = field(default_factory=list)
    exception_block: ExceptionBlock | None = None
    is_replace: bool = False
