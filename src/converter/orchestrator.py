"""Conversion orchestrator — walks the AST and dispatches to specialised converters."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List

from src.parser.ast_nodes import *
from src.converter.sql_transpiler import transpile_sql, transpile_expression
from src.converter.procedure_converter import (
    convert_procedure_pyspark, convert_function_pyspark,
    convert_procedure_sql, convert_function_sql,
)
from src.converter.cursor_converter import (
    convert_cursor_declaration_pyspark, convert_cursor_declaration_sql,
    convert_open_cursor_pyspark, convert_fetch_pyspark,
    convert_close_cursor_pyspark,
    convert_cursor_for_loop_pyspark, convert_cursor_for_loop_sql,
)
from src.converter.exception_converter import (
    convert_exception_block_pyspark, convert_exception_block_sql,
    convert_raise_pyspark, convert_raise_sql,
    convert_raise_app_error_pyspark, convert_raise_app_error_sql,
)
from src.converter.package_converter import convert_package_pyspark, convert_package_sql
from src.converter.trigger_converter import convert_trigger_pyspark, convert_trigger_sql
from src.converter.bulk_ops_converter import (
    convert_bulk_collect_pyspark, convert_bulk_collect_sql,
    convert_forall_pyspark, convert_forall_sql,
)
from src.converter.dynamic_sql_converter import (
    convert_execute_immediate_pyspark, convert_execute_immediate_sql,
)
from src.converter.collection_converter import convert_collection_pyspark, convert_collection_sql
from src.converter.object_type_converter import convert_object_type_pyspark, convert_object_type_sql
from src.converter.dml_converter import (
    convert_select_into_pyspark, convert_select_into_sql,
    convert_dml_pyspark, convert_dml_sql,
)
from src.converter.ddl_converter import convert_ddl_pyspark, convert_ddl_sql
from src.mappings.data_types import map_oracle_type
from src.mappings.dbms_packages import map_dbms_call
from src.mappings.system_variables import map_system_var
from src.utils.config import OutputFormat
from src.utils.logging_utils import get_logger

logger = get_logger(__name__)


@dataclass
class ConversionResult:
    """Outcome of converting one compilation unit."""
    name: str = ""
    source_type: str = ""
    output_code: str = ""
    confidence: float = 1.0
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


class ConversionOrchestrator:
    """Walk an AST and emit converted code."""

    def __init__(self, output_format: OutputFormat = OutputFormat.PYSPARK):
        self.fmt = output_format
        self._pyspark = output_format == OutputFormat.PYSPARK
        self._indent = 0
        self._lines: list[str] = []
        self._confidence_scores: list[float] = []
        self._warnings: list[str] = []

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def convert(self, node: ASTNode, name: str = "") -> ConversionResult:
        """Convert an AST node tree to the target format."""
        self._lines = []
        self._indent = 0
        self._confidence_scores = []
        self._warnings = []

        source_type = type(node).__name__
        try:
            self._visit(node)
        except Exception as exc:
            return ConversionResult(
                name=name, source_type=source_type,
                output_code="", confidence=0.0,
                errors=[f"Conversion error: {exc}"],
            )

        avg_conf = (
            sum(self._confidence_scores) / len(self._confidence_scores)
            if self._confidence_scores else 1.0
        )

        return ConversionResult(
            name=name, source_type=source_type,
            output_code="\n".join(self._lines),
            confidence=round(avg_conf, 2),
            warnings=self._warnings,
        )

    # ------------------------------------------------------------------
    # Visitor dispatch
    # ------------------------------------------------------------------
    def _visit(self, node: ASTNode) -> None:
        method_name = f"_visit_{type(node).__name__}"
        visitor = getattr(self, method_name, None)
        if visitor:
            visitor(node)
        else:
            self._emit(f"# Unsupported node: {type(node).__name__}")
            self._score(0.3)

    # ------------------------------------------------------------------
    # Procedure / Function
    # ------------------------------------------------------------------
    def _visit_ProcedureNode(self, node: ProcedureNode) -> None:
        if self._pyspark:
            conv = convert_procedure_pyspark(node)
            self._emit(conv.code)
            self._score(conv.confidence)
            self._indent += 1
            self._visit_declarations(node.declarations)
            self._visit_body(node.body)
            self._visit_exception_block(node.exception_block)
            self._indent -= 1
        else:
            conv = convert_procedure_sql(node)
            self._emit(conv.code)
            self._emit("LANGUAGE SQL")
            self._emit("BEGIN")
            self._indent += 1
            self._visit_declarations(node.declarations)
            self._visit_body(node.body)
            self._visit_exception_block(node.exception_block)
            self._indent -= 1
            self._emit("END;")
            self._score(conv.confidence)

    def _visit_FunctionNode(self, node: FunctionNode) -> None:
        if self._pyspark:
            conv = convert_function_pyspark(node)
            self._emit(conv.code)
            self._score(conv.confidence)
            self._indent += 1
            self._visit_declarations(node.declarations)
            self._visit_body(node.body)
            self._visit_exception_block(node.exception_block)
            self._indent -= 1
        else:
            conv = convert_function_sql(node)
            self._emit(conv.code)
            self._emit("LANGUAGE SQL")
            self._emit("BEGIN")
            self._indent += 1
            self._visit_declarations(node.declarations)
            self._visit_body(node.body)
            self._visit_exception_block(node.exception_block)
            self._indent -= 1
            self._emit("END;")
            self._score(conv.confidence)

    # ------------------------------------------------------------------
    # Package
    # ------------------------------------------------------------------
    def _visit_PackageSpecNode(self, node: PackageSpecNode) -> None:
        self._emit(f"# Package spec: {node.name} (declarations only)")
        self._score(0.7)

    def _visit_PackageBodyNode(self, node: PackageBodyNode) -> None:
        if self._pyspark:
            conv = convert_package_pyspark(None, node)
        else:
            conv = convert_package_sql(None, node)
        self._emit(conv.code)
        self._score(conv.confidence)
        self._warnings.extend(conv.warnings)

        # Convert each procedure/function in the body
        for proc in node.procedures:
            self._emit("")
            self._visit_ProcedureNode(proc)
        for func in node.functions:
            self._emit("")
            self._visit_FunctionNode(func)

    # ------------------------------------------------------------------
    # Trigger
    # ------------------------------------------------------------------
    def _visit_TriggerNode(self, node: TriggerNode) -> None:
        if self._pyspark:
            conv = convert_trigger_pyspark(node)
        else:
            conv = convert_trigger_sql(node)
        self._emit(conv.code)
        self._score(conv.confidence)
        self._warnings.extend(conv.warnings)

    # ------------------------------------------------------------------
    # Block
    # ------------------------------------------------------------------
    def _visit_Block(self, node: Block) -> None:
        if self._pyspark:
            self._visit_declarations(node.declarations)
            self._visit_body(node.body)
            self._visit_exception_block(node.exception_block)
        else:
            self._emit("BEGIN")
            self._indent += 1
            self._visit_declarations(node.declarations)
            self._visit_body(node.body)
            self._visit_exception_block(node.exception_block)
            self._indent -= 1
            self._emit("END;")

    # ------------------------------------------------------------------
    # Declarations
    # ------------------------------------------------------------------
    def _visit_declarations(self, decls: list[ASTNode]) -> None:
        for d in decls:
            self._visit_declaration(d)

    def _visit_declaration(self, node: ASTNode) -> None:
        if isinstance(node, VariableDeclaration):
            self._visit_VariableDeclaration(node)
        elif isinstance(node, CursorDeclaration):
            self._visit_CursorDeclaration(node)
        elif isinstance(node, ExceptionDeclaration):
            self._visit_ExceptionDeclaration(node)
        elif isinstance(node, RecordTypeDeclaration):
            self._visit_RecordTypeDeclaration(node)
        elif isinstance(node, CollectionTypeDeclaration):
            self._visit_CollectionTypeDeclaration(node)
        elif isinstance(node, ObjectTypeDeclaration):
            self._visit_ObjectTypeDeclaration(node)
        elif isinstance(node, SubtypeDeclaration):
            self._visit_SubtypeDeclaration(node)

    def _visit_VariableDeclaration(self, node: VariableDeclaration) -> None:
        spark_type = map_oracle_type(node.data_type)
        if self._pyspark:
            val = node.default_value or "None"
            self._emit(f"{node.name} = {val}  # {spark_type}")
        else:
            val = f" DEFAULT {node.default_value}" if node.default_value else ""
            self._emit(f"DECLARE {node.name} {spark_type}{val};")
        self._score(0.95)

    def _visit_CursorDeclaration(self, node: CursorDeclaration) -> None:
        if self._pyspark:
            conv = convert_cursor_declaration_pyspark(node)
        else:
            conv = convert_cursor_declaration_sql(node)
        self._emit(conv.code)
        self._score(conv.confidence)

    def _visit_ExceptionDeclaration(self, node: ExceptionDeclaration) -> None:
        if self._pyspark:
            self._emit(f"# Exception: {node.name}")
        else:
            self._emit(f"-- Exception: {node.name}")
        self._score(0.9)

    def _visit_RecordTypeDeclaration(self, node: RecordTypeDeclaration) -> None:
        if self._pyspark:
            self._emit(f"# RECORD TYPE {node.name} — use a dict or namedtuple")
        else:
            self._emit(f"-- RECORD TYPE {node.name}")
        self._score(0.7)

    def _visit_CollectionTypeDeclaration(self, node: CollectionTypeDeclaration) -> None:
        if self._pyspark:
            conv = convert_collection_pyspark(node)
        else:
            conv = convert_collection_sql(node)
        self._emit(conv.code)
        self._score(conv.confidence)

    def _visit_ObjectTypeDeclaration(self, node: ObjectTypeDeclaration) -> None:
        if self._pyspark:
            conv = convert_object_type_pyspark(node)
        else:
            conv = convert_object_type_sql(node)
        self._emit(conv.code)
        self._score(conv.confidence)
        self._warnings.extend(conv.warnings)

    def _visit_SubtypeDeclaration(self, node: SubtypeDeclaration) -> None:
        if self._pyspark:
            self._emit(f"# SUBTYPE {node.name} IS {node.base_type}")
        else:
            self._emit(f"-- SUBTYPE {node.name} IS {node.base_type}")
        self._score(0.9)

    # ------------------------------------------------------------------
    # Statement body
    # ------------------------------------------------------------------
    def _visit_body(self, stmts: list[ASTNode]) -> None:
        if not stmts:
            if self._pyspark:
                self._emit("pass")
            return
        for stmt in stmts:
            self._visit(stmt)

    # ------------------------------------------------------------------
    # Statements
    # ------------------------------------------------------------------
    def _visit_AssignmentStatement(self, node: AssignmentStatement) -> None:
        expr = self._convert_expression(node.expression)
        if self._pyspark:
            self._emit(f"{node.target} = {expr}")
        else:
            self._emit(f"SET {node.target} = {expr};")
        self._score(0.95)

    def _visit_SqlStatement(self, node: SqlStatement) -> None:
        if node.into_variables:
            if self._pyspark:
                conv = convert_select_into_pyspark(node)
            else:
                conv = convert_select_into_sql(node)
        elif node.sql_type.upper() in ("SELECT", "INSERT", "UPDATE", "DELETE", "MERGE"):
            if self._pyspark:
                conv = convert_dml_pyspark(node)
            else:
                conv = convert_dml_sql(node)
        else:
            if self._pyspark:
                conv = convert_ddl_pyspark(node)
            else:
                conv = convert_ddl_sql(node)
        self._emit(conv.code)
        self._score(conv.confidence)
        self._warnings.extend(conv.warnings)

    def _visit_IfStatement(self, node: IfStatement) -> None:
        cond = self._convert_expression(node.condition)
        if self._pyspark:
            self._emit(f"if {cond}:")
            self._indent += 1
            self._visit_body(node.then_body)
            self._indent -= 1
            for elsif_cond, elsif_body in node.elsif_clauses:
                ec = self._convert_expression(elsif_cond)
                self._emit(f"elif {ec}:")
                self._indent += 1
                self._visit_body(elsif_body)
                self._indent -= 1
            if node.else_body:
                self._emit("else:")
                self._indent += 1
                self._visit_body(node.else_body)
                self._indent -= 1
        else:
            self._emit(f"IF {cond} THEN")
            self._indent += 1
            self._visit_body(node.then_body)
            self._indent -= 1
            for elsif_cond, elsif_body in node.elsif_clauses:
                ec = self._convert_expression(elsif_cond)
                self._emit(f"ELSEIF {ec} THEN")
                self._indent += 1
                self._visit_body(elsif_body)
                self._indent -= 1
            if node.else_body:
                self._emit("ELSE")
                self._indent += 1
                self._visit_body(node.else_body)
                self._indent -= 1
            self._emit("END IF;")
        self._score(0.95)

    def _visit_LoopStatement(self, node: LoopStatement) -> None:
        if node.loop_type == LoopType.BASIC:
            if self._pyspark:
                self._emit("while True:")
                self._indent += 1
                self._visit_body(node.body)
                self._indent -= 1
            else:
                self._emit("LOOP")
                self._indent += 1
                self._visit_body(node.body)
                self._indent -= 1
                self._emit("END LOOP;")
            self._score(0.9)

        elif node.loop_type == LoopType.WHILE:
            cond = self._convert_expression(node.condition or "True")
            if self._pyspark:
                self._emit(f"while {cond}:")
                self._indent += 1
                self._visit_body(node.body)
                self._indent -= 1
            else:
                self._emit(f"WHILE {cond} DO")
                self._indent += 1
                self._visit_body(node.body)
                self._indent -= 1
                self._emit("END WHILE;")
            self._score(0.9)

        elif node.loop_type == LoopType.FOR_RANGE:
            if self._pyspark:
                low = node.range_low or "0"
                high = node.range_high or "0"
                if node.reverse:
                    self._emit(f"for {node.iterator_var} in range({high}, {low} - 1, -1):")
                else:
                    self._emit(f"for {node.iterator_var} in range({low}, {high} + 1):")
                self._indent += 1
                self._visit_body(node.body)
                self._indent -= 1
            else:
                rev = " REVERSE" if node.reverse else ""
                self._emit(f"FOR {node.iterator_var} IN{rev} {node.range_low} .. {node.range_high} DO")
                self._indent += 1
                self._visit_body(node.body)
                self._indent -= 1
                self._emit("END FOR;")
            self._score(0.95)

        elif node.loop_type in (LoopType.FOR_CURSOR, LoopType.FOR_SELECT):
            if self._pyspark:
                conv = convert_cursor_for_loop_pyspark(node)
            else:
                conv = convert_cursor_for_loop_sql(node)
            self._emit(conv.code)
            self._indent += 1
            self._visit_body(node.body)
            self._indent -= 1
            if not self._pyspark:
                self._emit("END FOR;")
            self._score(conv.confidence)

    def _visit_ExitStatement(self, node: ExitStatement) -> None:
        if self._pyspark:
            if node.condition:
                cond = self._convert_expression(node.condition)
                self._emit(f"if {cond}:")
                self._indent += 1
                self._emit("break")
                self._indent -= 1
            else:
                self._emit("break")
        else:
            if node.condition:
                cond = self._convert_expression(node.condition)
                self._emit(f"IF {cond} THEN LEAVE;")
            else:
                self._emit("LEAVE;")
        self._score(0.95)

    def _visit_ContinueStatement(self, node: ContinueStatement) -> None:
        if self._pyspark:
            if node.condition:
                cond = self._convert_expression(node.condition)
                self._emit(f"if {cond}:")
                self._indent += 1
                self._emit("continue")
                self._indent -= 1
            else:
                self._emit("continue")
        else:
            if node.condition:
                cond = self._convert_expression(node.condition)
                self._emit(f"IF {cond} THEN ITERATE;")
            else:
                self._emit("ITERATE;")
        self._score(0.9)

    def _visit_ReturnStatement(self, node: ReturnStatement) -> None:
        if self._pyspark:
            if node.expression:
                expr = self._convert_expression(node.expression)
                self._emit(f"return {expr}")
            else:
                self._emit("return")
        else:
            if node.expression:
                expr = self._convert_expression(node.expression)
                self._emit(f"RETURN {expr};")
            else:
                self._emit("RETURN;")
        self._score(0.95)

    def _visit_NullStatement(self, _node: NullStatement) -> None:
        if self._pyspark:
            self._emit("pass")
        else:
            self._emit("-- NULL statement")
        self._score(1.0)

    def _visit_LabelStatement(self, node: LabelStatement) -> None:
        if self._pyspark:
            self._emit(f"# <<{node.label}>>")
        else:
            self._emit(f"<<{node.label}>>")
        self._score(0.8)

    def _visit_GotoStatement(self, node: GotoStatement) -> None:
        self._emit(f"# GOTO {node.label} — not supported, refactor needed")
        self._score(0.2)
        self._warnings.append(f"GOTO {node.label} requires manual refactoring")

    def _visit_RaiseStatement(self, node: RaiseStatement) -> None:
        if self._pyspark:
            conv = convert_raise_pyspark(node)
        else:
            conv = convert_raise_sql(node)
        self._emit(conv.code)
        self._score(conv.confidence)

    def _visit_RaiseApplicationError(self, node: RaiseApplicationError) -> None:
        if self._pyspark:
            conv = convert_raise_app_error_pyspark(node)
        else:
            conv = convert_raise_app_error_sql(node)
        self._emit(conv.code)
        self._score(conv.confidence)

    def _visit_OpenCursorStatement(self, node: OpenCursorStatement) -> None:
        if self._pyspark:
            conv = convert_open_cursor_pyspark(node)
            self._emit(conv.code)
            self._score(conv.confidence)
        else:
            self._emit(f"-- OPEN {node.cursor_name} (inlined in FOR loop)")
            self._score(0.7)

    def _visit_FetchStatement(self, node: FetchStatement) -> None:
        if self._pyspark:
            conv = convert_fetch_pyspark(node)
            self._emit(conv.code)
            self._score(conv.confidence)
        else:
            self._emit(f"-- FETCH {node.cursor_name} (use cursor FOR loop instead)")
            self._score(0.5)

    def _visit_CloseCursorStatement(self, node: CloseCursorStatement) -> None:
        if self._pyspark:
            conv = convert_close_cursor_pyspark(node)
            self._emit(conv.code)
            self._score(conv.confidence)
        else:
            self._emit(f"-- CLOSE {node.cursor_name}")
            self._score(0.8)

    def _visit_ExecuteImmediateStatement(self, node: ExecuteImmediateStatement) -> None:
        if self._pyspark:
            conv = convert_execute_immediate_pyspark(node)
        else:
            conv = convert_execute_immediate_sql(node)
        self._emit(conv.code)
        self._score(conv.confidence)
        self._warnings.extend(conv.warnings)

    def _visit_ForallStatement(self, node: ForallStatement) -> None:
        if self._pyspark:
            conv = convert_forall_pyspark(node)
        else:
            conv = convert_forall_sql(node)
        self._emit(conv.code)
        self._score(conv.confidence)
        self._warnings.extend(conv.warnings)

    def _visit_PipeRowStatement(self, node: PipeRowStatement) -> None:
        if self._pyspark:
            self._emit(f"yield {node.expression}")
        else:
            self._emit(f"-- PIPE ROW({node.expression}) — not supported in Databricks SQL")
            self._warnings.append("PIPE ROW requires manual conversion")
        self._score(0.5)

    def _visit_CommitStatement(self, _node: CommitStatement) -> None:
        if self._pyspark:
            self._emit("# COMMIT — Delta Lake handles transactions automatically")
        else:
            self._emit("-- COMMIT — Delta Lake handles transactions automatically")
        self._score(0.9)

    def _visit_RollbackStatement(self, node: RollbackStatement) -> None:
        msg = f" TO {node.savepoint}" if node.savepoint else ""
        if self._pyspark:
            self._emit(f"# ROLLBACK{msg} — Delta Lake handles transactions automatically")
        else:
            self._emit(f"-- ROLLBACK{msg} — Delta Lake handles transactions automatically")
        self._score(0.7)

    def _visit_SavepointStatement(self, node: SavepointStatement) -> None:
        if self._pyspark:
            self._emit(f"# SAVEPOINT {node.name} — not supported in Databricks")
        else:
            self._emit(f"-- SAVEPOINT {node.name} — not supported in Databricks")
        self._score(0.5)

    def _visit_ProcedureCall(self, node: ProcedureCall) -> None:
        name_upper = node.name.upper()
        args_str = ", ".join(node.arguments)

        # DBMS_OUTPUT / other DBMS_* calls
        dbms_key = name_upper
        template = map_dbms_call(dbms_key, pyspark=self._pyspark)
        if template:
            code = template.replace("{args}", args_str)
            self._emit(code)
            self._score(0.85)
            return

        if self._pyspark:
            self._emit(f"{node.name}(spark{', ' + args_str if args_str else ''})")
        else:
            self._emit(f"CALL {node.name}({args_str});")
        self._score(0.9)

    # ------------------------------------------------------------------
    # Exception block
    # ------------------------------------------------------------------
    def _visit_exception_block(self, block: ExceptionBlock | None) -> None:
        if block is None:
            return
        if self._pyspark:
            # We need to wrap the body in try/except; adjust indentation
            conv = convert_exception_block_pyspark(block)
            for handler in block.handlers:
                from src.mappings.exception_names import python_exception_for
                exc_classes = sorted(set(python_exception_for(n) for n in handler.exception_names))
                classes_str = ", ".join(exc_classes)
                self._emit(f"except ({classes_str}) as e:  # {', '.join(handler.exception_names)}")
                self._indent += 1
                self._visit_body(handler.body)
                self._indent -= 1
            self._score(conv.confidence)
        else:
            conv = convert_exception_block_sql(block)
            self._emit(conv.code)
            for handler in block.handlers:
                self._indent += 1
                self._emit("BEGIN")
                self._indent += 1
                self._visit_body(handler.body)
                self._indent -= 1
                self._emit("END;")
                self._indent -= 1
            self._score(conv.confidence)

    # ------------------------------------------------------------------
    # Expression conversion
    # ------------------------------------------------------------------
    def _convert_expression(self, expr: str) -> str:
        """Best-effort conversion of a PL/SQL expression."""
        if not expr:
            return expr

        # System variables
        upper = expr.strip().upper()
        mapped = map_system_var(upper, pyspark=self._pyspark)
        if mapped:
            return mapped

        # Use sqlglot for SQL expressions
        converted = transpile_expression(expr)
        return converted

    # ------------------------------------------------------------------
    # Output helpers
    # ------------------------------------------------------------------
    def _emit(self, text: str) -> None:
        prefix = "    " * self._indent
        for line in text.split("\n"):
            self._lines.append(prefix + line)

    def _score(self, confidence: float) -> None:
        self._confidence_scores.append(confidence)
