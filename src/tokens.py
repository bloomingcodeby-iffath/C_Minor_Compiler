from dataclasses import dataclass
from enum import Enum


class TokenType(Enum):
    INT = "int"
    VOID = "void"
    IF = "if"
    ELSE = "else"
    WHILE = "while"
    FOR = "for"
    BREAK = "break"
    CONTINUE = "continue"
    RETURN = "return"

    IDENTIFIER = "IDENTIFIER"
    INTEGER_LITERAL = "INTEGER_LITERAL"

    PLUS = "+"
    MINUS = "-"
    STAR = "*"
    SLASH = "/"
    PERCENT = "%"

    LT = "<"
    LTE = "<="
    GT = ">"
    GTE = ">="
    EQ = "=="
    NEQ = "!="

    AND_AND = "&&"
    OR_OR = "||"
    BANG = "!"

    ASSIGN = "="

    SEMICOLON = ";"
    COMMA = ","
    LPAREN = "("
    RPAREN = ")"
    LBRACE = "{"
    RBRACE = "}"

    EOF = "EOF"


@dataclass(frozen=True)
class Token:
    type: TokenType
    lexeme: str
    line: int
    column: int
    start_offset: int | None = None
    end_offset: int | None = None
    end_line: int | None = None
    end_column: int | None = None

    def __str__(self):
        return (
            f"Token({self.type.name}, {self.lexeme!r}, "
            f"line={self.line}, column={self.column})"
        )
