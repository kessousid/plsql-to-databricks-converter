"""Recursive descent parser for PL/SQL → AST."""

from __future__ import annotations

from typing import List, Optional

from src.parser.lexer import Token, Lexer
from src.parser.token_types import TokenType
from src.parser.preprocessor import preprocess
from src.parser.ast_nodes import (
    ASTNode, CompilationUnit, UnitType,
    Parameter, ParameterMode, VariableDeclaration, CursorDeclaration,
    ExceptionDeclaration, RecordTypeDeclaration, CollectionTypeDeclaration,
    ObjectTypeDeclaration, SubtypeDeclaration,
    AssignmentStatement, SqlStatement, IfStatement, LoopStatement, LoopType,
    ExitStatement, ContinueStatement, ReturnStatement, NullStatement,
    GotoStatement, LabelStatement, RaiseStatement, RaiseApplicationError,
    OpenCursorStatement, FetchStatement, CloseCursorStatement,
    ExecuteImmediateStatement, ForallStatement, PipeRowStatement,
    CommitStatement, RollbackStatement, SavepointStatement, ProcedureCall,
    ExceptionHandler, ExceptionBlock, Block,
    ProcedureNode, FunctionNode, PackageSpecNode, PackageBodyNode, TriggerNode,
)


class ParseError(Exception):
    def __init__(self, message: str, token: Token | None = None):
        loc = f" at L{token.line}:{token.col}" if token else ""
        super().__init__(f"Parse error{loc}: {message}")
        self.token = token


class Parser:
    """Recursive descent parser for PL/SQL compilation units."""

    def __init__(self, tokens: List[Token]):
        self.tokens = tokens
        self.pos = 0

    # ------------------------------------------------------------------
    # Utility helpers
    # ------------------------------------------------------------------
    def _current(self) -> Token:
        if self.pos < len(self.tokens):
            return self.tokens[self.pos]
        return self.tokens[-1]  # EOF

    def _peek(self, offset: int = 0) -> Token:
        idx = self.pos + offset
        if idx < len(self.tokens):
            return self.tokens[idx]
        return self.tokens[-1]

    def _at(self, *types: TokenType) -> bool:
        return self._current().type in types

    def _at_keyword(self, *values: str) -> bool:
        tok = self._current()
        return tok.value.upper() in values

    def _match(self, *types: TokenType) -> Token:
        tok = self._current()
        if tok.type in types:
            self.pos += 1
            return tok
        expected = " or ".join(t.name for t in types)
        raise ParseError(f"Expected {expected}, got {tok.type.name} ({tok.value!r})", tok)

    def _match_keyword(self, value: str) -> Token:
        tok = self._current()
        if tok.value.upper() == value.upper():
            self.pos += 1
            return tok
        raise ParseError(f"Expected keyword {value!r}, got {tok.value!r}", tok)

    def _consume(self, *types: TokenType) -> Token | None:
        if self._current().type in types:
            tok = self._current()
            self.pos += 1
            return tok
        return None

    def _consume_keyword(self, value: str) -> Token | None:
        if self._current().value.upper() == value.upper():
            tok = self._current()
            self.pos += 1
            return tok
        return None

    def _skip_to_semicolon(self) -> str:
        """Collect all token values up to and including the next semicolon."""
        parts: list[str] = []
        while not self._at(TokenType.SEMICOLON, TokenType.EOF):
            parts.append(self._current().value)
            self.pos += 1
        self._consume(TokenType.SEMICOLON)
        return " ".join(parts)

    @staticmethod
    def _token_text(tok: Token) -> str:
        """Return the source-like text for a token, re-quoting strings."""
        if tok.type == TokenType.STRING:
            escaped = tok.value.replace("'", "''")
            return f"'{escaped}'"
        if tok.type == TokenType.QUOTED_IDENTIFIER:
            return f'"{tok.value}"'
        return tok.value

    def _collect_until(self, *stop_types: TokenType) -> str:
        """Collect token text until one of *stop_types* is current."""
        parts: list[str] = []
        depth = 0
        while self.pos < len(self.tokens):
            tok = self._current()
            if tok.type == TokenType.EOF:
                break
            if tok.type == TokenType.LPAREN:
                depth += 1
            elif tok.type == TokenType.RPAREN:
                if depth > 0:
                    depth -= 1
                elif TokenType.RPAREN in stop_types:
                    break
            if depth == 0 and tok.type in stop_types:
                break
            parts.append(self._token_text(tok))
            self.pos += 1
        return " ".join(parts)

    def _collect_expression(self) -> str:
        """Collect a general expression up to ; or THEN or LOOP or WHEN."""
        parts: list[str] = []
        depth = 0
        while self.pos < len(self.tokens):
            tok = self._current()
            if tok.type == TokenType.EOF:
                break
            if tok.type == TokenType.LPAREN:
                depth += 1
            elif tok.type == TokenType.RPAREN:
                depth -= 1
            if depth == 0 and tok.type in (TokenType.SEMICOLON, TokenType.THEN, TokenType.LOOP, TokenType.WHEN):
                break
            parts.append(self._token_text(tok))
            self.pos += 1
        return " ".join(parts)

    def _collect_sql_statement(self) -> str:
        """Collect a full SQL statement (SELECT/INSERT/UPDATE/DELETE/MERGE) up to ';'."""
        parts: list[str] = []
        depth = 0
        while self.pos < len(self.tokens):
            tok = self._current()
            if tok.type == TokenType.EOF:
                break
            if tok.type == TokenType.LPAREN:
                depth += 1
            elif tok.type == TokenType.RPAREN:
                depth -= 1
            if depth == 0 and tok.type == TokenType.SEMICOLON:
                break
            parts.append(self._token_text(tok))
            self.pos += 1
        self._consume(TokenType.SEMICOLON)
        return " ".join(parts)

    def _collect_parenthesised(self) -> str:
        """Collect everything inside balanced parens, consuming the parens."""
        self._match(TokenType.LPAREN)
        parts: list[str] = []
        depth = 1
        while self.pos < len(self.tokens) and depth > 0:
            tok = self._current()
            if tok.type == TokenType.LPAREN:
                depth += 1
            elif tok.type == TokenType.RPAREN:
                depth -= 1
                if depth == 0:
                    self.pos += 1
                    break
            parts.append(self._token_text(tok))
            self.pos += 1
        return " ".join(parts)

    def _identifier(self) -> str:
        """Parse a possibly dotted identifier (schema.name or pkg.proc)."""
        tok = self._match(TokenType.IDENTIFIER, TokenType.QUOTED_IDENTIFIER,
                          *[t for t in TokenType if t in (
                              TokenType.TYPE, TokenType.BODY, TokenType.LEVEL,
                              TokenType.ROWNUM, TokenType.ROWCOUNT,
                              TokenType.COMMENT, TokenType.SET, TokenType.NEW,
                              TokenType.OLD, TokenType.INDEX, TokenType.TABLE,
                              TokenType.OBJECT, TokenType.ENABLE, TokenType.DISABLE,
                              TokenType.START, TokenType.VALUES, TokenType.ROW,
                              TokenType.CURRENT, TokenType.USER, TokenType.DEFAULT,
                              TokenType.PARTITION, TokenType.LIMIT, TokenType.RESULT_CACHE,
                          )])
        name = tok.value
        while self._at(TokenType.DOT):
            self.pos += 1
            nxt = self._current()
            self.pos += 1
            name += "." + nxt.value
        return name

    def _simple_name(self) -> str:
        """Parse a single non-dotted name."""
        tok = self._current()
        self.pos += 1
        return tok.value

    # ------------------------------------------------------------------
    # Data type parsing
    # ------------------------------------------------------------------
    def _parse_data_type(self) -> str:
        """Parse an Oracle data type reference, returning it as a string."""
        parts: list[str] = []
        # Collect name (possibly dotted, e.g. schema.table%ROWTYPE)
        tok = self._current()
        if tok.type in (TokenType.IDENTIFIER, TokenType.QUOTED_IDENTIFIER) or tok.type in KEYWORDS_USABLE_AS_TYPES:
            parts.append(tok.value)
            self.pos += 1
            while self._at(TokenType.DOT):
                self.pos += 1
                parts.append(".")
                parts.append(self._current().value)
                self.pos += 1
        else:
            parts.append(tok.value)
            self.pos += 1

        # %TYPE or %ROWTYPE
        if self._at(TokenType.PERCENT):
            self.pos += 1
            attr = self._current().value.upper()
            self.pos += 1
            parts.append("%" + attr)

        # Precision/scale: (N) or (N,M)
        if self._at(TokenType.LPAREN):
            inner = self._collect_parenthesised()
            parts.append(f"({inner})")

        return " ".join(parts).replace(" . ", ".").replace("( ", "(").replace(" )", ")")

    # ------------------------------------------------------------------
    # Top-level parse entry
    # ------------------------------------------------------------------
    def parse(self) -> ASTNode:
        """Parse the token stream and return the top-level AST node."""
        # Skip optional CREATE [OR REPLACE]
        is_replace = False
        if self._at(TokenType.CREATE):
            self.pos += 1
            if self._consume_keyword("OR"):
                self._match_keyword("REPLACE")
                is_replace = True
            # skip EDITIONABLE / NONEDITIONABLE
            self._consume_keyword("EDITIONABLE")
            self._consume_keyword("NONEDITIONABLE")

        tok = self._current()
        tval = tok.value.upper()

        if tval == "PROCEDURE":
            return self._parse_procedure(is_replace)
        if tval == "FUNCTION":
            return self._parse_function(is_replace)
        if tval == "PACKAGE":
            self.pos += 1
            if self._current().value.upper() == "BODY":
                self.pos += 1
                return self._parse_package_body(is_replace)
            return self._parse_package_spec(is_replace)
        if tval == "TRIGGER":
            return self._parse_trigger(is_replace)
        if tval == "DECLARE" or tval == "BEGIN":
            return self._parse_anonymous_block()

        # Fallback: SQL statement
        text = self._collect_sql_statement()
        return SqlStatement(line=tok.line, col=tok.col, sql_type=tval, text=text)

    # ------------------------------------------------------------------
    # Procedure
    # ------------------------------------------------------------------
    def _parse_procedure(self, is_replace: bool) -> ProcedureNode:
        tok = self._match(TokenType.PROCEDURE)
        name = self._identifier()
        schema = None
        if "." in name:
            schema, name = name.rsplit(".", 1)

        params: list[Parameter] = []
        if self._at(TokenType.LPAREN):
            params = self._parse_parameter_list()

        pragmas = self._parse_pragmas()

        self._match(TokenType.IS, TokenType.AS)
        decls = self._parse_declarations()
        self._match(TokenType.BEGIN)
        body = self._parse_statements()
        exc = self._parse_exception_section()
        self._match(TokenType.END)
        self._consume(TokenType.IDENTIFIER)  # optional name after END
        self._consume(TokenType.SEMICOLON)

        return ProcedureNode(
            line=tok.line, col=tok.col, name=name, schema=schema,
            parameters=params, declarations=decls, body=body,
            exception_block=exc, is_replace=is_replace, pragmas=pragmas,
        )

    # ------------------------------------------------------------------
    # Function
    # ------------------------------------------------------------------
    def _parse_function(self, is_replace: bool) -> FunctionNode:
        tok = self._match(TokenType.FUNCTION)
        name = self._identifier()
        schema = None
        if "." in name:
            schema, name = name.rsplit(".", 1)

        params: list[Parameter] = []
        if self._at(TokenType.LPAREN):
            params = self._parse_parameter_list()

        self._match_keyword("RETURN")
        return_type = self._parse_data_type()

        deterministic = bool(self._consume_keyword("DETERMINISTIC"))
        pipelined = bool(self._consume_keyword("PIPELINED"))
        result_cache = bool(self._consume(TokenType.RESULT_CACHE))

        pragmas = self._parse_pragmas()

        self._match(TokenType.IS, TokenType.AS)
        decls = self._parse_declarations()
        self._match(TokenType.BEGIN)
        body = self._parse_statements()
        exc = self._parse_exception_section()
        self._match(TokenType.END)
        self._consume(TokenType.IDENTIFIER)
        self._consume(TokenType.SEMICOLON)

        return FunctionNode(
            line=tok.line, col=tok.col, name=name, schema=schema,
            parameters=params, return_type=return_type,
            declarations=decls, body=body, exception_block=exc,
            is_replace=is_replace, deterministic=deterministic,
            pipelined=pipelined, result_cache=result_cache, pragmas=pragmas,
        )

    # ------------------------------------------------------------------
    # Package spec
    # ------------------------------------------------------------------
    def _parse_package_spec(self, is_replace: bool) -> PackageSpecNode:
        name = self._identifier()
        schema = None
        if "." in name:
            schema, name = name.rsplit(".", 1)
        self._match(TokenType.IS, TokenType.AS)
        decls = self._parse_package_declarations()
        self._match(TokenType.END)
        self._consume(TokenType.IDENTIFIER)
        self._consume(TokenType.SEMICOLON)
        return PackageSpecNode(line=0, name=name, schema=schema, declarations=decls, is_replace=is_replace)

    # ------------------------------------------------------------------
    # Package body
    # ------------------------------------------------------------------
    def _parse_package_body(self, is_replace: bool) -> PackageBodyNode:
        name = self._identifier()
        schema = None
        if "." in name:
            schema, name = name.rsplit(".", 1)
        self._match(TokenType.IS, TokenType.AS)

        decls: list[ASTNode] = []
        procs: list[ProcedureNode] = []
        funcs: list[FunctionNode] = []
        init_block: Block | None = None

        while not self._at(TokenType.END, TokenType.EOF):
            if self._at(TokenType.PROCEDURE):
                procs.append(self._parse_procedure(False))
            elif self._at(TokenType.FUNCTION):
                funcs.append(self._parse_function(False))
            elif self._at(TokenType.BEGIN):
                # Package initialisation block
                self.pos += 1
                stmts = self._parse_statements()
                exc = self._parse_exception_section()
                init_block = Block(body=stmts, exception_block=exc)
                break
            else:
                d = self._parse_single_declaration()
                if d:
                    decls.append(d)

        self._match(TokenType.END)
        self._consume(TokenType.IDENTIFIER)
        self._consume(TokenType.SEMICOLON)

        return PackageBodyNode(
            name=name, schema=schema, declarations=decls,
            procedures=procs, functions=funcs, init_block=init_block,
            is_replace=is_replace,
        )

    # ------------------------------------------------------------------
    # Trigger
    # ------------------------------------------------------------------
    def _parse_trigger(self, is_replace: bool) -> TriggerNode:
        tok = self._match(TokenType.TRIGGER)
        name = self._identifier()
        schema = None
        if "." in name:
            schema, name = name.rsplit(".", 1)

        timing = self._current().value.upper()
        self.pos += 1  # BEFORE / AFTER / INSTEAD
        if timing == "INSTEAD":
            self._match_keyword("OF")
            timing = "INSTEAD OF"

        events: list[str] = [self._current().value.upper()]
        self.pos += 1
        while self._consume(TokenType.OR):
            events.append(self._current().value.upper())
            self.pos += 1

        self._match_keyword("ON")
        table_name = self._identifier()

        ref_old = ref_new = None
        if self._consume_keyword("REFERENCING"):
            while self._at(TokenType.OLD, TokenType.NEW):
                if self._consume(TokenType.OLD):
                    self._consume_keyword("AS")
                    ref_old = self._simple_name()
                elif self._consume(TokenType.NEW):
                    self._consume_keyword("AS")
                    ref_new = self._simple_name()

        for_each_row = False
        if self._consume_keyword("FOR"):
            self._match_keyword("EACH")
            self._match_keyword("ROW")
            for_each_row = True

        when_cond = None
        if self._consume(TokenType.WHEN):
            when_cond = self._collect_parenthesised()

        decls: list[ASTNode] = []
        if self._at(TokenType.DECLARE):
            self.pos += 1
            decls = self._parse_declarations()

        self._match(TokenType.BEGIN)
        body = self._parse_statements()
        exc = self._parse_exception_section()
        self._match(TokenType.END)
        self._consume(TokenType.IDENTIFIER)
        self._consume(TokenType.SEMICOLON)

        return TriggerNode(
            line=tok.line, col=tok.col, name=name, schema=schema,
            timing=timing, events=events, table_name=table_name,
            for_each_row=for_each_row, when_condition=when_cond,
            referencing_old=ref_old, referencing_new=ref_new,
            declarations=decls, body=body, exception_block=exc,
            is_replace=is_replace,
        )

    # ------------------------------------------------------------------
    # Anonymous block
    # ------------------------------------------------------------------
    def _parse_anonymous_block(self) -> Block:
        decls: list[ASTNode] = []
        if self._consume(TokenType.DECLARE):
            decls = self._parse_declarations()
        self._match(TokenType.BEGIN)
        body = self._parse_statements()
        exc = self._parse_exception_section()
        self._match(TokenType.END)
        self._consume(TokenType.SEMICOLON)
        return Block(declarations=decls, body=body, exception_block=exc)

    # ------------------------------------------------------------------
    # Parameters
    # ------------------------------------------------------------------
    def _parse_parameter_list(self) -> list[Parameter]:
        self._match(TokenType.LPAREN)
        params: list[Parameter] = []
        while not self._at(TokenType.RPAREN, TokenType.EOF):
            p = self._parse_parameter()
            params.append(p)
            if not self._consume(TokenType.COMMA):
                break
        self._match(TokenType.RPAREN)
        return params

    def _parse_parameter(self) -> Parameter:
        tok = self._current()
        name = self._simple_name()

        mode = ParameterMode.IN
        if self._consume(TokenType.IN):
            if self._consume(TokenType.OUT):
                mode = ParameterMode.IN_OUT
        elif self._consume(TokenType.OUT):
            mode = ParameterMode.OUT

        nocopy = bool(self._consume(TokenType.NOCOPY))
        data_type = self._parse_data_type()

        default_value = None
        if self._consume(TokenType.ASSIGN) or self._consume(TokenType.DEFAULT):
            default_value = self._collect_until(TokenType.COMMA, TokenType.RPAREN)

        return Parameter(
            line=tok.line, col=tok.col, name=name, data_type=data_type,
            mode=mode, default_value=default_value, nocopy=nocopy,
        )

    # ------------------------------------------------------------------
    # Declarations
    # ------------------------------------------------------------------
    def _parse_pragmas(self) -> list[str]:
        pragmas: list[str] = []
        while self._at(TokenType.PRAGMA):
            self.pos += 1
            text = self._skip_to_semicolon()
            pragmas.append(text)
        return pragmas

    def _parse_declarations(self) -> list[ASTNode]:
        decls: list[ASTNode] = []
        while not self._at(TokenType.BEGIN, TokenType.END, TokenType.EOF):
            d = self._parse_single_declaration()
            if d:
                decls.append(d)
        return decls

    def _parse_package_declarations(self) -> list[ASTNode]:
        decls: list[ASTNode] = []
        while not self._at(TokenType.END, TokenType.EOF):
            d = self._parse_single_declaration()
            if d:
                decls.append(d)
        return decls

    def _parse_single_declaration(self) -> ASTNode | None:
        tok = self._current()

        # PRAGMA
        if self._at(TokenType.PRAGMA):
            self.pos += 1
            self._skip_to_semicolon()
            return None

        # CURSOR
        if self._at(TokenType.CURSOR):
            return self._parse_cursor_declaration()

        # SUBTYPE
        if self._at(TokenType.SUBTYPE):
            return self._parse_subtype_declaration()

        # TYPE ... IS RECORD / TABLE / VARRAY / OBJECT
        if self._at(TokenType.TYPE):
            if self._peek(1).type in (TokenType.IDENTIFIER, TokenType.QUOTED_IDENTIFIER):
                peek2 = self._peek(2)
                if peek2.type in (TokenType.IS, TokenType.AS):
                    return self._parse_type_declaration()

        # PROCEDURE forward declaration (in package spec)
        if self._at(TokenType.PROCEDURE):
            # Check if it's a forward declaration (no IS/AS ... BEGIN)
            save = self.pos
            self.pos += 1
            self._identifier()
            if self._at(TokenType.LPAREN):
                self._skip_parens()
            if self._at(TokenType.SEMICOLON):
                self._consume(TokenType.SEMICOLON)
                # It's a forward decl — create a stub ProcedureNode
                self.pos = save
                self.pos += 1  # skip PROCEDURE
                name = self._identifier()
                params: list[Parameter] = []
                if self._at(TokenType.LPAREN):
                    params = self._parse_parameter_list()
                self._consume(TokenType.SEMICOLON)
                return ProcedureNode(name=name, parameters=params)
            self.pos = save
            return self._parse_procedure(False)

        # FUNCTION forward declaration
        if self._at(TokenType.FUNCTION):
            save = self.pos
            self.pos += 1
            self._identifier()
            if self._at(TokenType.LPAREN):
                self._skip_parens()
            if self._at_keyword("RETURN"):
                self.pos += 1
                self._parse_data_type()
                # optional DETERMINISTIC / PIPELINED / RESULT_CACHE
                self._consume_keyword("DETERMINISTIC")
                self._consume_keyword("PIPELINED")
                self._consume(TokenType.RESULT_CACHE)
            if self._at(TokenType.SEMICOLON):
                self._consume(TokenType.SEMICOLON)
                self.pos = save
                self.pos += 1
                name = self._identifier()
                params2: list[Parameter] = []
                if self._at(TokenType.LPAREN):
                    params2 = self._parse_parameter_list()
                self._match_keyword("RETURN")
                rt = self._parse_data_type()
                self._consume_keyword("DETERMINISTIC")
                self._consume_keyword("PIPELINED")
                self._consume(TokenType.RESULT_CACHE)
                self._consume(TokenType.SEMICOLON)
                return FunctionNode(name=name, parameters=params2, return_type=rt)
            self.pos = save
            return self._parse_function(False)

        # Exception declaration: name EXCEPTION;
        if self._is_exception_declaration():
            return self._parse_exception_declaration()

        # Variable / constant declaration
        if tok.type in (TokenType.IDENTIFIER, TokenType.QUOTED_IDENTIFIER):
            return self._parse_variable_declaration()

        # Skip unknown
        self._skip_to_semicolon()
        return None

    def _skip_parens(self) -> None:
        if not self._at(TokenType.LPAREN):
            return
        self.pos += 1
        depth = 1
        while self.pos < len(self.tokens) and depth > 0:
            if self._current().type == TokenType.LPAREN:
                depth += 1
            elif self._current().type == TokenType.RPAREN:
                depth -= 1
            self.pos += 1

    def _is_exception_declaration(self) -> bool:
        if not self._at(TokenType.IDENTIFIER, TokenType.QUOTED_IDENTIFIER):
            return False
        if self._peek(1).type == TokenType.EXCEPTION:
            return True
        return False

    def _parse_exception_declaration(self) -> ExceptionDeclaration:
        tok = self._current()
        name = self._simple_name()
        self._match(TokenType.EXCEPTION)
        self._match(TokenType.SEMICOLON)
        return ExceptionDeclaration(line=tok.line, col=tok.col, name=name)

    def _parse_variable_declaration(self) -> VariableDeclaration:
        tok = self._current()
        name = self._simple_name()
        constant = bool(self._consume(TokenType.CONSTANT))
        data_type = self._parse_data_type()
        not_null = False
        if self._consume(TokenType.NOT):
            self._match(TokenType.NULL)
            not_null = True
        default_value = None
        if self._consume(TokenType.ASSIGN) or self._consume(TokenType.DEFAULT):
            default_value = self._collect_until(TokenType.SEMICOLON)
        self._consume(TokenType.SEMICOLON)
        return VariableDeclaration(
            line=tok.line, col=tok.col, name=name, data_type=data_type,
            constant=constant, not_null=not_null, default_value=default_value,
        )

    def _parse_cursor_declaration(self) -> CursorDeclaration:
        tok = self._match(TokenType.CURSOR)
        name = self._simple_name()
        params: list[Parameter] = []
        if self._at(TokenType.LPAREN):
            params = self._parse_parameter_list()
        self._match(TokenType.IS)
        query = self._collect_until(TokenType.SEMICOLON)
        self._consume(TokenType.SEMICOLON)
        return CursorDeclaration(line=tok.line, col=tok.col, name=name, parameters=params, query=query)

    def _parse_subtype_declaration(self) -> SubtypeDeclaration:
        tok = self._match(TokenType.SUBTYPE)
        name = self._simple_name()
        self._match(TokenType.IS)
        base = self._parse_data_type()
        self._consume(TokenType.SEMICOLON)
        return SubtypeDeclaration(line=tok.line, col=tok.col, name=name, base_type=base)

    def _parse_type_declaration(self) -> ASTNode:
        self._match(TokenType.TYPE)
        name = self._simple_name()
        self._match(TokenType.IS, TokenType.AS)

        tok = self._current()
        tval = tok.value.upper()

        if tval == "RECORD":
            return self._parse_record_type(name)
        if tval in ("TABLE", "VARRAY", "VARYING"):
            return self._parse_collection_type(name)
        if tval == "OBJECT":
            return self._parse_object_type(name)
        if tval == "REF":
            self.pos += 1
            self._consume_keyword("CURSOR")
            # REF CURSOR — treat as collection
            self._consume_keyword("RETURN")
            if not self._at(TokenType.SEMICOLON):
                self._collect_until(TokenType.SEMICOLON)
            self._consume(TokenType.SEMICOLON)
            return CollectionTypeDeclaration(name=name, collection_kind="REF_CURSOR", element_type="")

        # Fallback: might be a simple type alias
        base = self._parse_data_type()
        self._consume(TokenType.SEMICOLON)
        return SubtypeDeclaration(name=name, base_type=base)

    def _parse_record_type(self, name: str) -> RecordTypeDeclaration:
        self._match_keyword("RECORD")
        self._match(TokenType.LPAREN)
        fields: list[VariableDeclaration] = []
        while not self._at(TokenType.RPAREN, TokenType.EOF):
            fn = self._simple_name()
            dt = self._parse_data_type()
            nn = False
            if self._consume(TokenType.NOT):
                self._match(TokenType.NULL)
                nn = True
            dv = None
            if self._consume(TokenType.ASSIGN) or self._consume(TokenType.DEFAULT):
                dv = self._collect_until(TokenType.COMMA, TokenType.RPAREN)
            fields.append(VariableDeclaration(name=fn, data_type=dt, not_null=nn, default_value=dv))
            if not self._consume(TokenType.COMMA):
                break
        self._match(TokenType.RPAREN)
        self._consume(TokenType.SEMICOLON)
        return RecordTypeDeclaration(name=name, fields=fields)

    def _parse_collection_type(self, name: str) -> CollectionTypeDeclaration:
        tok = self._current()
        kind = tok.value.upper()

        if kind == "VARRAY" or kind == "VARYING":
            self.pos += 1
            if kind == "VARYING":
                self._match_keyword("ARRAY")
            self._match(TokenType.LPAREN)
            size = self._collect_until(TokenType.RPAREN)
            self._match(TokenType.RPAREN)
            self._match(TokenType.OF)
            elem = self._parse_data_type()
            self._consume(TokenType.SEMICOLON)
            return CollectionTypeDeclaration(
                name=name, collection_kind="VARRAY", element_type=elem,
                size_limit=int(size.strip()) if size.strip().isdigit() else None,
            )

        # TABLE OF ...
        self._match_keyword("TABLE")
        self._match(TokenType.OF)
        elem = self._parse_data_type()
        idx_type = None
        if self._consume(TokenType.INDEX):
            self._match_keyword("BY")
            idx_type = self._parse_data_type()
            kind_str = "ASSOCIATIVE_ARRAY"
        else:
            kind_str = "NESTED_TABLE"
        self._consume(TokenType.SEMICOLON)
        return CollectionTypeDeclaration(name=name, collection_kind=kind_str, element_type=elem, index_type=idx_type)

    def _parse_object_type(self, name: str) -> ObjectTypeDeclaration:
        self._match_keyword("OBJECT")
        self._match(TokenType.LPAREN)
        attrs: list[VariableDeclaration] = []
        # Simplified: read attributes until )
        while not self._at(TokenType.RPAREN, TokenType.EOF):
            if self._at(TokenType.MEMBER, TokenType.STATIC, TokenType.CONSTRUCTOR, TokenType.MAP):
                # Skip methods for now
                self._collect_until(TokenType.RPAREN)
                break
            fn = self._simple_name()
            dt = self._parse_data_type()
            attrs.append(VariableDeclaration(name=fn, data_type=dt))
            if not self._consume(TokenType.COMMA):
                break
        self._match(TokenType.RPAREN)
        self._consume(TokenType.SEMICOLON)
        return ObjectTypeDeclaration(name=name, attributes=attrs)

    # ------------------------------------------------------------------
    # Statement parsing
    # ------------------------------------------------------------------
    def _parse_statements(self, *, in_exception: bool = False, stop_at_when: bool = False) -> list[ASTNode]:
        stop = {TokenType.END, TokenType.EXCEPTION, TokenType.ELSIF, TokenType.ELSE, TokenType.EOF}
        if in_exception or stop_at_when:
            stop.add(TokenType.WHEN)
        stmts: list[ASTNode] = []
        while self._current().type not in stop:
            s = self._parse_statement()
            if s:
                stmts.append(s)
        return stmts

    def _parse_statement(self) -> ASTNode | None:
        tok = self._current()

        # Label
        if tok.type == TokenType.LABEL:
            self.pos += 1
            return LabelStatement(line=tok.line, col=tok.col, label=tok.value)

        # NULL;
        if self._at(TokenType.NULL):
            self.pos += 1
            self._consume(TokenType.SEMICOLON)
            return NullStatement(line=tok.line, col=tok.col)

        # IF
        if self._at(TokenType.IF):
            return self._parse_if()

        # CASE statement (PL/SQL searched or simple CASE)
        if self._at(TokenType.CASE):
            return self._parse_case_statement()

        # LOOP / WHILE / FOR
        if self._at(TokenType.LOOP):
            return self._parse_basic_loop()
        if self._at(TokenType.WHILE):
            return self._parse_while_loop()
        if self._at(TokenType.FOR):
            return self._parse_for_loop()

        # RETURN
        if self._at(TokenType.RETURN):
            return self._parse_return()

        # EXIT
        if self._at(TokenType.EXIT):
            return self._parse_exit()

        # CONTINUE
        if self._at(TokenType.CONTINUE):
            return self._parse_continue()

        # GOTO
        if self._at(TokenType.GOTO):
            self.pos += 1
            label = self._simple_name()
            self._consume(TokenType.SEMICOLON)
            return GotoStatement(line=tok.line, col=tok.col, label=label)

        # RAISE
        if self._at(TokenType.RAISE):
            return self._parse_raise()

        # RAISE_APPLICATION_ERROR
        if self._at(TokenType.RAISE_APPLICATION_ERROR):
            return self._parse_raise_app_error()

        # OPEN cursor
        if self._at(TokenType.OPEN):
            return self._parse_open_cursor()

        # FETCH
        if self._at(TokenType.FETCH):
            return self._parse_fetch()

        # CLOSE cursor
        if self._at(TokenType.CLOSE):
            return self._parse_close_cursor()

        # EXECUTE IMMEDIATE
        if self._at(TokenType.EXECUTE):
            return self._parse_execute_immediate()

        # FORALL
        if self._at(TokenType.FORALL):
            return self._parse_forall()

        # PIPE ROW
        if self._at(TokenType.PIPE):
            return self._parse_pipe_row()

        # Transaction control
        if self._at(TokenType.COMMIT):
            self.pos += 1
            self._consume(TokenType.SEMICOLON)
            return CommitStatement(line=tok.line, col=tok.col)
        if self._at(TokenType.ROLLBACK):
            self.pos += 1
            sp = None
            if self._consume_keyword("TO"):
                self._consume_keyword("SAVEPOINT")
                sp = self._simple_name()
            self._consume(TokenType.SEMICOLON)
            return RollbackStatement(line=tok.line, col=tok.col, savepoint=sp)
        if self._at(TokenType.SAVEPOINT):
            self.pos += 1
            nm = self._simple_name()
            self._consume(TokenType.SEMICOLON)
            return SavepointStatement(line=tok.line, col=tok.col, name=nm)

        # DECLARE / BEGIN (nested block)
        if self._at(TokenType.DECLARE, TokenType.BEGIN):
            return self._parse_anonymous_block()

        # SQL DML
        if self._at(TokenType.SELECT, TokenType.INSERT, TokenType.UPDATE, TokenType.DELETE, TokenType.MERGE):
            return self._parse_sql_statement()

        # Assignment or procedure call
        if self._at(TokenType.IDENTIFIER, TokenType.QUOTED_IDENTIFIER):
            return self._parse_assignment_or_call()

        # Skip unknown token
        self._skip_to_semicolon()
        return None

    # ------------------------------------------------------------------
    # IF
    # ------------------------------------------------------------------
    def _parse_if(self) -> IfStatement:
        tok = self._match(TokenType.IF)
        condition = self._collect_expression()
        self._match(TokenType.THEN)
        then_body = self._parse_statements()

        elsif_clauses: list[tuple[str, list[ASTNode]]] = []
        while self._at(TokenType.ELSIF):
            self.pos += 1
            cond = self._collect_expression()
            self._match(TokenType.THEN)
            body = self._parse_statements()
            elsif_clauses.append((cond, body))

        else_body: list[ASTNode] = []
        if self._consume(TokenType.ELSE):
            else_body = self._parse_statements()

        self._match(TokenType.END)
        self._match(TokenType.IF)
        self._consume(TokenType.SEMICOLON)

        return IfStatement(
            line=tok.line, col=tok.col, condition=condition,
            then_body=then_body, elsif_clauses=elsif_clauses, else_body=else_body,
        )

    # ------------------------------------------------------------------
    # CASE statement
    # ------------------------------------------------------------------
    def _parse_case_statement(self) -> IfStatement:
        """Parse PL/SQL CASE statement → IfStatement AST node.

        Handles both:
          CASE expr WHEN val THEN ... END CASE;
          CASE WHEN cond THEN ... END CASE;
        """
        tok = self._match(TokenType.CASE)

        # Determine if it's a simple CASE (has a selector expression) or searched CASE
        selector = ""
        if not self._at(TokenType.WHEN):
            selector = self._collect_expression()  # stops at WHEN/THEN/LOOP

        # First WHEN
        self._match(TokenType.WHEN)
        if selector:
            first_val = self._collect_expression()  # stops at THEN
            condition = f"{selector} = {first_val}"
        else:
            condition = self._collect_expression()
        self._match(TokenType.THEN)
        then_body = self._parse_statements(stop_at_when=True)

        elsif_clauses: list[tuple[str, list[ASTNode]]] = []
        while self._at(TokenType.WHEN):
            self.pos += 1
            if selector:
                val = self._collect_expression()
                cond = f"{selector} = {val}"
            else:
                cond = self._collect_expression()
            self._match(TokenType.THEN)
            body = self._parse_statements(stop_at_when=True)
            elsif_clauses.append((cond, body))

        else_body: list[ASTNode] = []
        if self._consume(TokenType.ELSE):
            else_body = self._parse_statements(stop_at_when=True)

        self._match(TokenType.END)
        self._consume(TokenType.CASE)
        self._consume(TokenType.SEMICOLON)

        return IfStatement(
            line=tok.line, col=tok.col, condition=condition,
            then_body=then_body, elsif_clauses=elsif_clauses, else_body=else_body,
        )

    # ------------------------------------------------------------------
    # Loops
    # ------------------------------------------------------------------
    def _parse_basic_loop(self) -> LoopStatement:
        tok = self._match(TokenType.LOOP)
        body = self._parse_loop_body()
        return LoopStatement(line=tok.line, col=tok.col, loop_type=LoopType.BASIC, body=body)

    def _parse_while_loop(self) -> LoopStatement:
        tok = self._match(TokenType.WHILE)
        condition = self._collect_expression()
        self._match(TokenType.LOOP)
        body = self._parse_loop_body()
        return LoopStatement(line=tok.line, col=tok.col, loop_type=LoopType.WHILE, condition=condition, body=body)

    def _parse_for_loop(self) -> LoopStatement:
        tok = self._match(TokenType.FOR)
        var = self._simple_name()
        self._match(TokenType.IN)

        # FOR r IN (SELECT ...)
        if self._at(TokenType.LPAREN):
            query = self._collect_parenthesised()
            self._match(TokenType.LOOP)
            body = self._parse_loop_body()
            return LoopStatement(
                line=tok.line, col=tok.col, loop_type=LoopType.FOR_SELECT,
                iterator_var=var, select_query=query, body=body,
            )

        reverse = bool(self._consume(TokenType.REVERSE))

        # Check if it's a range (low..high) or cursor reference
        save = self.pos
        first_part = self._collect_expression()

        # If we stopped at LOOP and there's ".." in the expression, it's a range loop
        if ".." in first_part:
            low, high = first_part.split("..", 1)
            self._match(TokenType.LOOP)
            body = self._parse_loop_body()
            return LoopStatement(
                line=tok.line, col=tok.col, loop_type=LoopType.FOR_RANGE,
                iterator_var=var, range_low=low.strip(), range_high=high.strip(),
                reverse=reverse, body=body,
            )

        # Otherwise it's a cursor FOR loop
        cursor_name = first_part.strip()
        params: list[str] = []
        if self._at(TokenType.LPAREN):
            params_str = self._collect_parenthesised()
            params = [p.strip() for p in params_str.split(",") if p.strip()]

        self._match(TokenType.LOOP)
        body = self._parse_loop_body()
        return LoopStatement(
            line=tok.line, col=tok.col, loop_type=LoopType.FOR_CURSOR,
            iterator_var=var, cursor_name=cursor_name, cursor_params=params,
            reverse=reverse, body=body,
        )

    def _parse_loop_body(self) -> list[ASTNode]:
        stmts = self._parse_statements()
        self._match(TokenType.END)
        self._match(TokenType.LOOP)
        self._consume(TokenType.IDENTIFIER)  # optional label
        self._consume(TokenType.SEMICOLON)
        return stmts

    # ------------------------------------------------------------------
    # EXIT / CONTINUE / RETURN
    # ------------------------------------------------------------------
    def _parse_exit(self) -> ExitStatement:
        tok = self._match(TokenType.EXIT)
        label = None
        if self._at(TokenType.IDENTIFIER):
            label = self._simple_name()
        condition = None
        if self._consume(TokenType.WHEN):
            condition = self._collect_until(TokenType.SEMICOLON)
        self._consume(TokenType.SEMICOLON)
        return ExitStatement(line=tok.line, col=tok.col, label=label, condition=condition)

    def _parse_continue(self) -> ContinueStatement:
        tok = self._match(TokenType.CONTINUE)
        label = None
        if self._at(TokenType.IDENTIFIER):
            label = self._simple_name()
        condition = None
        if self._consume(TokenType.WHEN):
            condition = self._collect_until(TokenType.SEMICOLON)
        self._consume(TokenType.SEMICOLON)
        return ContinueStatement(line=tok.line, col=tok.col, label=label, condition=condition)

    def _parse_return(self) -> ReturnStatement:
        tok = self._match(TokenType.RETURN)
        expr = None
        if not self._at(TokenType.SEMICOLON):
            expr = self._collect_until(TokenType.SEMICOLON)
        self._consume(TokenType.SEMICOLON)
        return ReturnStatement(line=tok.line, col=tok.col, expression=expr)

    # ------------------------------------------------------------------
    # RAISE
    # ------------------------------------------------------------------
    def _parse_raise(self) -> RaiseStatement:
        tok = self._match(TokenType.RAISE)
        name = None
        if not self._at(TokenType.SEMICOLON):
            name = self._collect_until(TokenType.SEMICOLON)
        self._consume(TokenType.SEMICOLON)
        return RaiseStatement(line=tok.line, col=tok.col, exception_name=name)

    def _parse_raise_app_error(self) -> RaiseApplicationError:
        tok = self._match(TokenType.RAISE_APPLICATION_ERROR)
        self._match(TokenType.LPAREN)
        code = self._collect_until(TokenType.COMMA)
        self._match(TokenType.COMMA)
        msg = self._collect_until(TokenType.RPAREN)
        self._match(TokenType.RPAREN)
        self._consume(TokenType.SEMICOLON)
        return RaiseApplicationError(line=tok.line, col=tok.col, error_code=code, error_message=msg)

    # ------------------------------------------------------------------
    # Cursor operations
    # ------------------------------------------------------------------
    def _parse_open_cursor(self) -> OpenCursorStatement:
        tok = self._match(TokenType.OPEN)
        name = self._identifier()
        params: list[str] = []
        if self._at(TokenType.LPAREN):
            p = self._collect_parenthesised()
            params = [x.strip() for x in p.split(",") if x.strip()]
        self._consume(TokenType.SEMICOLON)
        return OpenCursorStatement(line=tok.line, col=tok.col, cursor_name=name, parameters=params)

    def _parse_fetch(self) -> FetchStatement:
        tok = self._match(TokenType.FETCH)
        name = self._identifier()
        bulk = False
        if self._consume(TokenType.BULK):
            self._match(TokenType.COLLECT)
            bulk = True
        self._match(TokenType.INTO)
        vars_str = self._collect_until(TokenType.SEMICOLON, TokenType.LIMIT)
        into_vars = [v.strip() for v in vars_str.split(",") if v.strip()]
        limit = None
        if self._consume(TokenType.LIMIT):
            limit = self._collect_until(TokenType.SEMICOLON)
        self._consume(TokenType.SEMICOLON)
        return FetchStatement(
            line=tok.line, col=tok.col, cursor_name=name,
            into_variables=into_vars, bulk_collect=bulk, limit=limit,
        )

    def _parse_close_cursor(self) -> CloseCursorStatement:
        tok = self._match(TokenType.CLOSE)
        name = self._identifier()
        self._consume(TokenType.SEMICOLON)
        return CloseCursorStatement(line=tok.line, col=tok.col, cursor_name=name)

    # ------------------------------------------------------------------
    # EXECUTE IMMEDIATE
    # ------------------------------------------------------------------
    def _parse_execute_immediate(self) -> ExecuteImmediateStatement:
        tok = self._match(TokenType.EXECUTE)
        self._match(TokenType.IMMEDIATE)
        sql_expr = self._collect_until(TokenType.SEMICOLON, TokenType.INTO, TokenType.USING, TokenType.RETURNING)

        into_vars: list[str] = []
        if self._consume(TokenType.INTO):
            v = self._collect_until(TokenType.SEMICOLON, TokenType.USING, TokenType.RETURNING)
            into_vars = [x.strip() for x in v.split(",") if x.strip()]

        using_params: list[str] = []
        if self._consume(TokenType.USING):
            v = self._collect_until(TokenType.SEMICOLON, TokenType.RETURNING)
            using_params = [x.strip() for x in v.split(",") if x.strip()]

        returning_into: list[str] = []
        if self._consume(TokenType.RETURNING):
            self._consume(TokenType.INTO)
            v = self._collect_until(TokenType.SEMICOLON)
            returning_into = [x.strip() for x in v.split(",") if x.strip()]

        self._consume(TokenType.SEMICOLON)
        return ExecuteImmediateStatement(
            line=tok.line, col=tok.col, sql_expression=sql_expr,
            into_variables=into_vars, using_params=using_params,
            returning_into=returning_into,
        )

    # ------------------------------------------------------------------
    # FORALL
    # ------------------------------------------------------------------
    def _parse_forall(self) -> ForallStatement:
        tok = self._match(TokenType.FORALL)
        idx = self._simple_name()
        self._match(TokenType.IN)
        low = self._collect_until(TokenType.RANGE)
        self._match(TokenType.RANGE)
        high = self._collect_expression()
        save_exc = bool(self._consume_keyword("SAVE"))
        if save_exc:
            self._consume(TokenType.EXCEPTIONS)
        # DML follows
        dml = self._parse_sql_statement()
        return ForallStatement(
            line=tok.line, col=tok.col, index_var=idx,
            range_low=low, range_high=high, dml_statement=dml,
            save_exceptions=save_exc,
        )

    # ------------------------------------------------------------------
    # PIPE ROW
    # ------------------------------------------------------------------
    def _parse_pipe_row(self) -> PipeRowStatement:
        tok = self._match(TokenType.PIPE)
        self._match_keyword("ROW")
        expr = self._collect_parenthesised()
        self._consume(TokenType.SEMICOLON)
        return PipeRowStatement(line=tok.line, col=tok.col, expression=expr)

    # ------------------------------------------------------------------
    # SQL statements (SELECT/INSERT/UPDATE/DELETE/MERGE)
    # ------------------------------------------------------------------
    def _parse_sql_statement(self) -> SqlStatement:
        tok = self._current()
        sql_type = tok.value.upper()

        # SELECT INTO detection
        if sql_type == "SELECT":
            return self._parse_select_statement()

        text = self._collect_sql_statement()
        return SqlStatement(line=tok.line, col=tok.col, sql_type=sql_type, text=text)

    def _parse_select_statement(self) -> SqlStatement:
        tok = self._current()
        parts: list[str] = []
        into_vars: list[str] = []
        bulk_collect = False
        depth = 0

        while self.pos < len(self.tokens):
            cur = self._current()
            if cur.type == TokenType.EOF:
                break
            if cur.type == TokenType.LPAREN:
                depth += 1
            elif cur.type == TokenType.RPAREN:
                depth -= 1
            if depth == 0 and cur.type == TokenType.SEMICOLON:
                break

            # Detect BULK COLLECT INTO at top level
            if depth == 0 and cur.type == TokenType.BULK:
                self.pos += 1
                self._match(TokenType.COLLECT)
                self._match(TokenType.INTO)
                bulk_collect = True
                v = self._collect_until(TokenType.FROM, TokenType.SEMICOLON)
                into_vars = [x.strip() for x in v.split(",") if x.strip()]
                continue

            # Detect INTO at top level (not inside subquery)
            if depth == 0 and cur.type == TokenType.INTO:
                self.pos += 1
                v = self._collect_until(TokenType.FROM, TokenType.SEMICOLON)
                into_vars = [x.strip() for x in v.split(",") if x.strip()]
                continue

            parts.append(self._token_text(cur))
            self.pos += 1

        self._consume(TokenType.SEMICOLON)
        return SqlStatement(
            line=tok.line, col=tok.col, sql_type="SELECT",
            text=" ".join(parts), into_variables=into_vars,
            bulk_collect=bulk_collect,
        )

    # ------------------------------------------------------------------
    # Assignment or procedure call
    # ------------------------------------------------------------------
    def _parse_assignment_or_call(self) -> ASTNode:
        tok = self._current()
        save = self.pos

        # Collect target (possibly dotted, possibly with subscripts)
        target_parts: list[str] = [self._simple_name()]
        while self._at(TokenType.DOT):
            self.pos += 1
            target_parts.append(".")
            target_parts.append(self._simple_name())
        while self._at(TokenType.LPAREN):
            # Could be subscript or function call
            inner = self._collect_parenthesised()
            target_parts.append(f"({inner})")

        target = "".join(target_parts)

        # Assignment
        if self._at(TokenType.ASSIGN):
            self.pos += 1
            expr = self._collect_until(TokenType.SEMICOLON)
            self._consume(TokenType.SEMICOLON)
            return AssignmentStatement(line=tok.line, col=tok.col, target=target, expression=expr)

        # Otherwise it's a procedure call — the parens were already consumed
        self._consume(TokenType.SEMICOLON)
        # Re-parse to separate name from args
        name = target
        args: list[str] = []
        if "(" in target:
            idx = target.index("(")
            name = target[:idx]
            arg_str = target[idx + 1: -1]  # strip outer parens
            if arg_str.strip():
                args = [a.strip() for a in self._split_args(arg_str)]
        return ProcedureCall(line=tok.line, col=tok.col, name=name, arguments=args)

    @staticmethod
    def _split_args(s: str) -> list[str]:
        """Split comma-separated args respecting parentheses."""
        args: list[str] = []
        depth = 0
        current: list[str] = []
        for ch in s:
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
            if ch == "," and depth == 0:
                args.append("".join(current))
                current = []
            else:
                current.append(ch)
        if current:
            args.append("".join(current))
        return args

    # ------------------------------------------------------------------
    # Exception section
    # ------------------------------------------------------------------
    def _parse_exception_section(self) -> ExceptionBlock | None:
        if not self._consume(TokenType.EXCEPTION):
            return None
        handlers: list[ExceptionHandler] = []
        while self._at(TokenType.WHEN):
            self.pos += 1
            names: list[str] = [self._simple_name()]
            while self._consume(TokenType.OR):
                names.append(self._simple_name())
            self._match(TokenType.THEN)
            body = self._parse_statements(in_exception=True)
            handlers.append(ExceptionHandler(exception_names=names, body=body))
        return ExceptionBlock(handlers=handlers)


# Tokens that can appear as type names
KEYWORDS_USABLE_AS_TYPES = {
    TokenType.NUMBER, TokenType.TABLE, TokenType.INDEX,
    TokenType.TYPE, TokenType.RECORD, TokenType.VARRAY,
    TokenType.OBJECT, TokenType.REF, TokenType.VARYING,
    TokenType.ARRAY, TokenType.ROW, TokenType.CURRENT,
    TokenType.LEVEL, TokenType.ROWNUM, TokenType.SELF,
    TokenType.BODY, TokenType.NEW, TokenType.OLD,
    TokenType.PARTITION, TokenType.COMMENT, TokenType.SET,
    TokenType.VALUES, TokenType.ENABLE, TokenType.DISABLE,
    TokenType.START, TokenType.DEFAULT, TokenType.LIMIT,
    TokenType.RESULT_CACHE, TokenType.USER,
}


def parse_plsql(source: str) -> ASTNode:
    """Convenience: preprocess + tokenize + parse a PL/SQL source string."""
    cleaned = preprocess(source)
    tokens = Lexer(cleaned).tokenize()
    return Parser(tokens).parse()
