"""Tests for the PL/SQL lexer."""

import pytest
from src.parser.lexer import Lexer, Token
from src.parser.token_types import TokenType
from src.parser.preprocessor import preprocess


def tokenize(source: str) -> list[Token]:
    cleaned = preprocess(source)
    return Lexer(cleaned).tokenize()


def token_types(source: str) -> list[TokenType]:
    return [t.type for t in tokenize(source) if t.type != TokenType.EOF]


class TestBasicTokens:
    def test_number(self):
        tokens = tokenize("42")
        assert tokens[0].type == TokenType.NUMBER
        assert tokens[0].value == "42"

    def test_float_number(self):
        tokens = tokenize("3.14")
        assert tokens[0].type == TokenType.NUMBER
        assert tokens[0].value == "3.14"

    def test_string_literal(self):
        tokens = tokenize("'hello world'")
        assert tokens[0].type == TokenType.STRING
        assert tokens[0].value == "hello world"

    def test_escaped_string(self):
        tokens = tokenize("'it''s'")
        assert tokens[0].type == TokenType.STRING
        assert tokens[0].value == "it's"

    def test_identifier(self):
        tokens = tokenize("my_var")
        assert tokens[0].type == TokenType.IDENTIFIER
        assert tokens[0].value == "my_var"

    def test_quoted_identifier(self):
        tokens = tokenize('"My Column"')
        assert tokens[0].type == TokenType.QUOTED_IDENTIFIER
        assert tokens[0].value == "My Column"


class TestOperators:
    def test_assign(self):
        assert token_types("x := 5") == [TokenType.IDENTIFIER, TokenType.ASSIGN, TokenType.NUMBER]

    def test_concat(self):
        assert TokenType.CONCAT in token_types("a || b")

    def test_comparison(self):
        types = token_types("a <> b")
        assert TokenType.NOT_EQUALS in types

    def test_range(self):
        types = token_types("1..10")
        assert TokenType.RANGE in types

    def test_arrow(self):
        types = token_types("p => 5")
        assert TokenType.ARROW in types


class TestKeywords:
    def test_create_procedure(self):
        types = token_types("CREATE OR REPLACE PROCEDURE")
        assert types == [TokenType.CREATE, TokenType.OR, TokenType.REPLACE, TokenType.PROCEDURE]

    def test_begin_end(self):
        types = token_types("BEGIN END")
        assert types == [TokenType.BEGIN, TokenType.END]

    def test_if_then_else(self):
        types = token_types("IF THEN ELSE ELSIF END")
        assert types == [TokenType.IF, TokenType.THEN, TokenType.ELSE, TokenType.ELSIF, TokenType.END]

    def test_case_insensitive(self):
        types1 = token_types("SELECT FROM WHERE")
        types2 = token_types("select from where")
        assert types1 == types2


class TestPreprocessor:
    def test_removes_single_line_comment(self):
        result = preprocess("SELECT 1 -- this is a comment\nFROM dual")
        assert "--" not in result
        assert "FROM" in result

    def test_removes_multiline_comment(self):
        result = preprocess("SELECT /* comment */ 1 FROM dual")
        assert "/*" not in result
        assert "SELECT" in result
        assert "FROM" in result

    def test_preserves_strings(self):
        result = preprocess("SELECT '-- not a comment' FROM dual")
        assert "-- not a comment" in result

    def test_preserves_line_numbers(self):
        source = "line1\n/* comment\nline3 */\nline4"
        result = preprocess(source)
        assert result.count("\n") == source.count("\n")


class TestLabels:
    def test_label(self):
        tokens = tokenize("<<my_label>>")
        assert tokens[0].type == TokenType.LABEL
        assert tokens[0].value == "my_label"
