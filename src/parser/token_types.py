"""Token type definitions for the PL/SQL lexer."""
from __future__ import annotations

from enum import Enum, auto


class TokenType(Enum):
    # Literals
    NUMBER = auto()
    STRING = auto()
    IDENTIFIER = auto()
    QUOTED_IDENTIFIER = auto()

    # Operators
    PLUS = auto()
    MINUS = auto()
    STAR = auto()
    SLASH = auto()
    EQUALS = auto()
    NOT_EQUALS = auto()      # != or <> or ^=
    LESS_THAN = auto()
    GREATER_THAN = auto()
    LESS_EQUAL = auto()
    GREATER_EQUAL = auto()
    CONCAT = auto()           # ||
    ASSIGN = auto()           # :=
    DOT = auto()
    COMMA = auto()
    SEMICOLON = auto()
    COLON = auto()
    AT_SIGN = auto()          # @
    PERCENT = auto()          # %
    RANGE = auto()            # ..
    ARROW = auto()            # =>

    # Delimiters
    LPAREN = auto()
    RPAREN = auto()

    # PL/SQL keywords
    CREATE = auto()
    OR = auto()
    REPLACE = auto()
    PROCEDURE = auto()
    FUNCTION = auto()
    PACKAGE = auto()
    BODY = auto()
    TRIGGER = auto()
    TYPE = auto()
    IS = auto()
    AS = auto()
    BEGIN = auto()
    END = auto()
    DECLARE = auto()
    EXCEPTION = auto()
    WHEN = auto()
    THEN = auto()
    ELSE = auto()
    ELSIF = auto()
    IF = auto()
    LOOP = auto()
    WHILE = auto()
    FOR = auto()
    IN = auto()
    OUT = auto()
    REVERSE = auto()
    EXIT = auto()
    CONTINUE = auto()
    RETURN = auto()
    NULL = auto()
    NOT = auto()
    AND = auto()
    BETWEEN = auto()
    LIKE = auto()
    EXISTS = auto()
    CASE = auto()
    INTO = auto()
    FROM = auto()
    WHERE = auto()
    GROUP = auto()
    BY = auto()
    HAVING = auto()
    ORDER = auto()
    UNION = auto()
    ALL = auto()
    DISTINCT = auto()
    ON = auto()
    SET = auto()
    VALUES = auto()
    DEFAULT = auto()
    CURSOR = auto()
    OPEN = auto()
    CLOSE = auto()
    FETCH = auto()
    ROWTYPE = auto()           # %ROWTYPE
    TYPATTR = auto()           # %TYPE
    FOUND = auto()             # %FOUND
    NOTFOUND = auto()          # %NOTFOUND
    ISOPEN = auto()            # %ISOPEN
    ROWCOUNT = auto()          # %ROWCOUNT
    BULK = auto()
    COLLECT = auto()
    FORALL = auto()
    SAVE = auto()
    EXCEPTIONS = auto()
    LIMIT = auto()
    EXECUTE = auto()
    IMMEDIATE = auto()
    USING = auto()
    RETURNING = auto()
    RAISE = auto()
    RAISE_APPLICATION_ERROR = auto()
    PRAGMA = auto()
    EXCEPTION_INIT = auto()
    AUTONOMOUS_TRANSACTION = auto()
    NO_DATA_FOUND = auto()
    TOO_MANY_ROWS = auto()
    DUP_VAL_ON_INDEX = auto()
    OTHERS = auto()
    SQLCODE = auto()
    SQLERRM = auto()
    TABLE = auto()
    OF = auto()
    INDEX = auto()
    RECORD = auto()
    VARRAY = auto()
    VARYING = auto()
    ARRAY = auto()
    REF = auto()
    OBJECT = auto()
    UNDER = auto()
    MEMBER = auto()
    STATIC = auto()
    CONSTRUCTOR = auto()
    MAP = auto()
    SELF = auto()
    RESULT_CACHE = auto()
    DETERMINISTIC = auto()
    PIPELINED = auto()
    PIPE = auto()
    ROW = auto()
    SUBTYPE = auto()
    CONSTANT = auto()
    NOCOPY = auto()

    # SQL DML/DDL
    SELECT = auto()
    INSERT = auto()
    UPDATE = auto()
    DELETE = auto()
    MERGE = auto()
    ALTER = auto()
    DROP = auto()
    TRUNCATE = auto()
    GRANT = auto()
    REVOKE = auto()
    COMMIT = auto()
    ROLLBACK = auto()
    SAVEPOINT = auto()
    COMMENT = auto()

    # Additional SQL keywords
    JOIN = auto()
    LEFT = auto()
    RIGHT = auto()
    INNER = auto()
    OUTER = auto()
    FULL = auto()
    CROSS = auto()
    NATURAL = auto()
    PARTITION = auto()
    OVER = auto()
    ROWS = auto()
    RANGE_KW = auto()
    UNBOUNDED = auto()
    PRECEDING = auto()
    FOLLOWING = auto()
    CURRENT = auto()
    PIVOT = auto()
    UNPIVOT = auto()
    WITH = auto()
    RECURSIVE = auto()
    CONNECT = auto()
    START = auto()
    PRIOR = auto()
    LEVEL = auto()
    ROWNUM = auto()
    SYSDATE = auto()
    SYSTIMESTAMP = auto()
    USER = auto()
    DUAL = auto()

    # DBMS / UTL
    DBMS_OUTPUT = auto()
    UTL_FILE = auto()

    # Trigger-specific
    BEFORE = auto()
    AFTER = auto()
    INSTEAD = auto()
    EACH = auto()
    NEW = auto()
    OLD = auto()
    REFERENCING = auto()
    ENABLE = auto()
    DISABLE = auto()

    # Misc
    GOTO = auto()
    LABEL = auto()           # <<label>>
    EOF = auto()
    NEWLINE = auto()


# Map of keyword strings to token types
KEYWORDS: dict[str, TokenType] = {
    "CREATE": TokenType.CREATE,
    "OR": TokenType.OR,
    "REPLACE": TokenType.REPLACE,
    "PROCEDURE": TokenType.PROCEDURE,
    "FUNCTION": TokenType.FUNCTION,
    "PACKAGE": TokenType.PACKAGE,
    "BODY": TokenType.BODY,
    "TRIGGER": TokenType.TRIGGER,
    "TYPE": TokenType.TYPE,
    "IS": TokenType.IS,
    "AS": TokenType.AS,
    "BEGIN": TokenType.BEGIN,
    "END": TokenType.END,
    "DECLARE": TokenType.DECLARE,
    "EXCEPTION": TokenType.EXCEPTION,
    "WHEN": TokenType.WHEN,
    "THEN": TokenType.THEN,
    "ELSE": TokenType.ELSE,
    "ELSIF": TokenType.ELSIF,
    "IF": TokenType.IF,
    "LOOP": TokenType.LOOP,
    "WHILE": TokenType.WHILE,
    "FOR": TokenType.FOR,
    "IN": TokenType.IN,
    "OUT": TokenType.OUT,
    "REVERSE": TokenType.REVERSE,
    "EXIT": TokenType.EXIT,
    "CONTINUE": TokenType.CONTINUE,
    "RETURN": TokenType.RETURN,
    "NULL": TokenType.NULL,
    "NOT": TokenType.NOT,
    "AND": TokenType.AND,
    "BETWEEN": TokenType.BETWEEN,
    "LIKE": TokenType.LIKE,
    "EXISTS": TokenType.EXISTS,
    "CASE": TokenType.CASE,
    "INTO": TokenType.INTO,
    "FROM": TokenType.FROM,
    "WHERE": TokenType.WHERE,
    "GROUP": TokenType.GROUP,
    "BY": TokenType.BY,
    "HAVING": TokenType.HAVING,
    "ORDER": TokenType.ORDER,
    "UNION": TokenType.UNION,
    "ALL": TokenType.ALL,
    "DISTINCT": TokenType.DISTINCT,
    "ON": TokenType.ON,
    "SET": TokenType.SET,
    "VALUES": TokenType.VALUES,
    "DEFAULT": TokenType.DEFAULT,
    "CURSOR": TokenType.CURSOR,
    "OPEN": TokenType.OPEN,
    "CLOSE": TokenType.CLOSE,
    "FETCH": TokenType.FETCH,
    "BULK": TokenType.BULK,
    "COLLECT": TokenType.COLLECT,
    "FORALL": TokenType.FORALL,
    "SAVE": TokenType.SAVE,
    "EXCEPTIONS": TokenType.EXCEPTIONS,
    "LIMIT": TokenType.LIMIT,
    "EXECUTE": TokenType.EXECUTE,
    "IMMEDIATE": TokenType.IMMEDIATE,
    "USING": TokenType.USING,
    "RETURNING": TokenType.RETURNING,
    "RAISE": TokenType.RAISE,
    "RAISE_APPLICATION_ERROR": TokenType.RAISE_APPLICATION_ERROR,
    "PRAGMA": TokenType.PRAGMA,
    "EXCEPTION_INIT": TokenType.EXCEPTION_INIT,
    "AUTONOMOUS_TRANSACTION": TokenType.AUTONOMOUS_TRANSACTION,
    "NO_DATA_FOUND": TokenType.NO_DATA_FOUND,
    "TOO_MANY_ROWS": TokenType.TOO_MANY_ROWS,
    "DUP_VAL_ON_INDEX": TokenType.DUP_VAL_ON_INDEX,
    "OTHERS": TokenType.OTHERS,
    "SQLCODE": TokenType.SQLCODE,
    "SQLERRM": TokenType.SQLERRM,
    "TABLE": TokenType.TABLE,
    "OF": TokenType.OF,
    "INDEX": TokenType.INDEX,
    "RECORD": TokenType.RECORD,
    "VARRAY": TokenType.VARRAY,
    "VARYING": TokenType.VARYING,
    "ARRAY": TokenType.ARRAY,
    "REF": TokenType.REF,
    "OBJECT": TokenType.OBJECT,
    "UNDER": TokenType.UNDER,
    "MEMBER": TokenType.MEMBER,
    "STATIC": TokenType.STATIC,
    "CONSTRUCTOR": TokenType.CONSTRUCTOR,
    "MAP": TokenType.MAP,
    "SELF": TokenType.SELF,
    "RESULT_CACHE": TokenType.RESULT_CACHE,
    "DETERMINISTIC": TokenType.DETERMINISTIC,
    "PIPELINED": TokenType.PIPELINED,
    "PIPE": TokenType.PIPE,
    "ROW": TokenType.ROW,
    "SUBTYPE": TokenType.SUBTYPE,
    "CONSTANT": TokenType.CONSTANT,
    "NOCOPY": TokenType.NOCOPY,
    "SELECT": TokenType.SELECT,
    "INSERT": TokenType.INSERT,
    "UPDATE": TokenType.UPDATE,
    "DELETE": TokenType.DELETE,
    "MERGE": TokenType.MERGE,
    "ALTER": TokenType.ALTER,
    "DROP": TokenType.DROP,
    "TRUNCATE": TokenType.TRUNCATE,
    "GRANT": TokenType.GRANT,
    "REVOKE": TokenType.REVOKE,
    "COMMIT": TokenType.COMMIT,
    "ROLLBACK": TokenType.ROLLBACK,
    "SAVEPOINT": TokenType.SAVEPOINT,
    "COMMENT": TokenType.COMMENT,
    "JOIN": TokenType.JOIN,
    "LEFT": TokenType.LEFT,
    "RIGHT": TokenType.RIGHT,
    "INNER": TokenType.INNER,
    "OUTER": TokenType.OUTER,
    "FULL": TokenType.FULL,
    "CROSS": TokenType.CROSS,
    "NATURAL": TokenType.NATURAL,
    "PARTITION": TokenType.PARTITION,
    "OVER": TokenType.OVER,
    "ROWS": TokenType.ROWS,
    "RANGE": TokenType.RANGE_KW,
    "UNBOUNDED": TokenType.UNBOUNDED,
    "PRECEDING": TokenType.PRECEDING,
    "FOLLOWING": TokenType.FOLLOWING,
    "CURRENT": TokenType.CURRENT,
    "PIVOT": TokenType.PIVOT,
    "UNPIVOT": TokenType.UNPIVOT,
    "WITH": TokenType.WITH,
    "RECURSIVE": TokenType.RECURSIVE,
    "CONNECT": TokenType.CONNECT,
    "START": TokenType.START,
    "PRIOR": TokenType.PRIOR,
    "LEVEL": TokenType.LEVEL,
    "ROWNUM": TokenType.ROWNUM,
    "SYSDATE": TokenType.SYSDATE,
    "SYSTIMESTAMP": TokenType.SYSTIMESTAMP,
    "USER": TokenType.USER,
    "DUAL": TokenType.DUAL,
    "BEFORE": TokenType.BEFORE,
    "AFTER": TokenType.AFTER,
    "INSTEAD": TokenType.INSTEAD,
    "EACH": TokenType.EACH,
    "NEW": TokenType.NEW,
    "OLD": TokenType.OLD,
    "REFERENCING": TokenType.REFERENCING,
    "ENABLE": TokenType.ENABLE,
    "DISABLE": TokenType.DISABLE,
    "GOTO": TokenType.GOTO,
}
