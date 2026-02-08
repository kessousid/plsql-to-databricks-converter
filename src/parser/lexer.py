"""PL/SQL lexer — tokenises preprocessed source text."""

from __future__ import annotations

from dataclasses import dataclass
from typing import List

from src.parser.token_types import TokenType, KEYWORDS


@dataclass
class Token:
    type: TokenType
    value: str
    line: int
    col: int

    def __repr__(self) -> str:
        return f"Token({self.type.name}, {self.value!r}, L{self.line}:{self.col})"


class LexerError(Exception):
    def __init__(self, message: str, line: int, col: int):
        super().__init__(f"Lexer error at L{line}:{col}: {message}")
        self.line = line
        self.col = col


class Lexer:
    """Tokenise PL/SQL source (already preprocessed to remove comments)."""

    def __init__(self, source: str):
        self.source = source
        self.pos = 0
        self.line = 1
        self.col = 1
        self.tokens: List[Token] = []

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def tokenize(self) -> List[Token]:
        while self.pos < len(self.source):
            self._skip_whitespace()
            if self.pos >= len(self.source):
                break
            ch = self.source[self.pos]

            # Label <<name>>
            if ch == "<" and self._peek(1) == "<":
                self._read_label()
                continue

            # Number
            if ch.isdigit() or (ch == "." and self._peek(1).isdigit()):
                self._read_number()
                continue

            # String literal
            if ch == "'":
                self._read_string()
                continue

            # Quoted identifier
            if ch == '"':
                self._read_quoted_identifier()
                continue

            # Identifier / keyword
            if ch.isalpha() or ch == "_":
                self._read_identifier()
                continue

            # Two-character operators
            if self.pos + 1 < len(self.source):
                two = self.source[self.pos:self.pos + 2]
                tt = self._two_char_op(two)
                if tt is not None:
                    self._emit(tt, two, advance=2)
                    continue

            # Single-character operators / delimiters
            tt = self._single_char_op(ch)
            if tt is not None:
                self._emit(tt, ch, advance=1)
                continue

            # Unknown character — skip
            self._advance()

        self.tokens.append(Token(TokenType.EOF, "", self.line, self.col))
        return self.tokens

    # ------------------------------------------------------------------
    # Readers
    # ------------------------------------------------------------------
    def _read_number(self) -> None:
        start = self.pos
        line, col = self.line, self.col
        has_dot = False
        while self.pos < len(self.source):
            ch = self.source[self.pos]
            if ch.isdigit():
                self._advance()
            elif ch == "." and not has_dot:
                if self._peek(1) == ".":  # range operator ..
                    break
                has_dot = True
                self._advance()
            elif ch.upper() == "E":
                self._advance()
                if self.pos < len(self.source) and self.source[self.pos] in "+-":
                    self._advance()
            else:
                break
        self.tokens.append(Token(TokenType.NUMBER, self.source[start:self.pos], line, col))

    def _read_string(self) -> None:
        line, col = self.line, self.col
        self._advance()  # skip opening quote
        parts: list[str] = []
        while self.pos < len(self.source):
            ch = self.source[self.pos]
            if ch == "'":
                if self._peek(1) == "'":
                    parts.append("'")
                    self._advance()
                    self._advance()
                    continue
                self._advance()  # closing quote
                break
            parts.append(ch)
            self._advance()
        self.tokens.append(Token(TokenType.STRING, "".join(parts), line, col))

    def _read_quoted_identifier(self) -> None:
        line, col = self.line, self.col
        self._advance()  # skip "
        parts: list[str] = []
        while self.pos < len(self.source) and self.source[self.pos] != '"':
            parts.append(self.source[self.pos])
            self._advance()
        if self.pos < len(self.source):
            self._advance()  # skip closing "
        self.tokens.append(Token(TokenType.QUOTED_IDENTIFIER, "".join(parts), line, col))

    def _read_identifier(self) -> None:
        start = self.pos
        line, col = self.line, self.col
        while self.pos < len(self.source) and (self.source[self.pos].isalnum() or self.source[self.pos] in ("_", "$", "#")):
            self._advance()
        word = self.source[start:self.pos]
        upper = word.upper()
        tt = KEYWORDS.get(upper, TokenType.IDENTIFIER)
        self.tokens.append(Token(tt, word, line, col))

    def _read_label(self) -> None:
        line, col = self.line, self.col
        self._advance()  # <
        self._advance()  # <
        parts: list[str] = []
        while self.pos < len(self.source):
            if self.source[self.pos] == ">" and self._peek(1) == ">":
                self._advance()
                self._advance()
                break
            parts.append(self.source[self.pos])
            self._advance()
        self.tokens.append(Token(TokenType.LABEL, "".join(parts).strip(), line, col))

    # ------------------------------------------------------------------
    # Operator helpers
    # ------------------------------------------------------------------
    @staticmethod
    def _two_char_op(s: str) -> TokenType | None:
        return {
            ":=": TokenType.ASSIGN,
            "||": TokenType.CONCAT,
            "<=": TokenType.LESS_EQUAL,
            ">=": TokenType.GREATER_EQUAL,
            "<>": TokenType.NOT_EQUALS,
            "!=": TokenType.NOT_EQUALS,
            "^=": TokenType.NOT_EQUALS,
            "..": TokenType.RANGE,
            "=>": TokenType.ARROW,
        }.get(s)

    @staticmethod
    def _single_char_op(ch: str) -> TokenType | None:
        return {
            "+": TokenType.PLUS,
            "-": TokenType.MINUS,
            "*": TokenType.STAR,
            "/": TokenType.SLASH,
            "=": TokenType.EQUALS,
            "<": TokenType.LESS_THAN,
            ">": TokenType.GREATER_THAN,
            "(": TokenType.LPAREN,
            ")": TokenType.RPAREN,
            ",": TokenType.COMMA,
            ";": TokenType.SEMICOLON,
            ".": TokenType.DOT,
            ":": TokenType.COLON,
            "@": TokenType.AT_SIGN,
            "%": TokenType.PERCENT,
        }.get(ch)

    # ------------------------------------------------------------------
    # Utility
    # ------------------------------------------------------------------
    def _emit(self, tt: TokenType, value: str, advance: int = 0) -> None:
        self.tokens.append(Token(tt, value, self.line, self.col))
        for _ in range(advance):
            self._advance()

    def _advance(self) -> str:
        ch = self.source[self.pos]
        if ch == "\n":
            self.line += 1
            self.col = 1
        else:
            self.col += 1
        self.pos += 1
        return ch

    def _peek(self, offset: int = 1) -> str:
        idx = self.pos + offset
        if 0 <= idx < len(self.source):
            return self.source[idx]
        return ""

    def _skip_whitespace(self) -> None:
        while self.pos < len(self.source) and self.source[self.pos] in (" ", "\t", "\n", "\r"):
            self._advance()
