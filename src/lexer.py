from tokens import Token, TokenType


MAX_TOKEN_COUNT = 4000


KEYWORDS = {
    "int": TokenType.INT,
    "void": TokenType.VOID,
    "if": TokenType.IF,
    "else": TokenType.ELSE,
    "while": TokenType.WHILE,
    "for": TokenType.FOR,
    "break": TokenType.BREAK,
    "continue": TokenType.CONTINUE,
    "return": TokenType.RETURN,
}

TWO_CHARACTER_TOKENS = {
    "==": TokenType.EQ,
    "!=": TokenType.NEQ,
    "<=": TokenType.LTE,
    ">=": TokenType.GTE,
    "&&": TokenType.AND_AND,
    "||": TokenType.OR_OR,
}

ONE_CHARACTER_TOKENS = {
    "+": TokenType.PLUS,
    "-": TokenType.MINUS,
    "*": TokenType.STAR,
    "/": TokenType.SLASH,
    "%": TokenType.PERCENT,
    "<": TokenType.LT,
    ">": TokenType.GT,
    "!": TokenType.BANG,
    "=": TokenType.ASSIGN,
    ";": TokenType.SEMICOLON,
    ",": TokenType.COMMA,
    "(": TokenType.LPAREN,
    ")": TokenType.RPAREN,
    "{": TokenType.LBRACE,
    "}": TokenType.RBRACE,
}


class LexerError(Exception):
    pass


class Lexer:
    def __init__(self, source):
        self.source = source
        self.index = 0
        self.line = 1
        self.column = 1
        self.line_has_code = False

    def peek(self, offset=0):
        position = self.index + offset
        if position >= len(self.source):
            return ""
        return self.source[position]

    def advance(self):
        if self.index >= len(self.source):
            return ""

        char = self.source[self.index]
        self.index += 1

        if char == "\n":
            self.line += 1
            self.column = 1
            self.line_has_code = False
        else:
            self.column += 1

        return char

    def skip_whitespace_and_comments(self):
        while True:
            if self.peek() and self.peek().isspace():
                self.advance()
                continue

            if self.peek() == "/" and self.peek(1) == "/":
                while self.peek() and self.peek() != "\n":
                    self.advance()
                continue

            if self.peek() == "/" and self.peek(1) == "*":
                start_line = self.line
                start_column = self.column

                self.advance()
                self.advance()

                while True:
                    if not self.peek():
                        raise LexerError(
                            f"Unterminated comment at line {start_line}, "
                            f"column {start_column}"
                        )

                    if self.peek() == "*" and self.peek(1) == "/":
                        self.advance()
                        self.advance()
                        break

                    self.advance()

                continue

            break

    def tokenize(self):
        tokens = []

        while self.index < len(self.source):
            self.skip_whitespace_and_comments()

            if self.index >= len(self.source):
                break

            start_line = self.line
            start_column = self.column
            start_offset = self.index
            char = self.peek()
            two_chars = char + self.peek(1)

            if char == "\\" and (
                self.peek(1) == "\n"
                or (self.peek(1) == "\r" and self.peek(2) == "\n")
            ):
                raise LexerError(
                    "UNSUPPORTED_LINE_SPLICING: "
                    f"line splicing at line {start_line}, column {start_column}"
                )

            if not self.line_has_code and (
                char == "#" or two_chars == "%:"
            ):
                raise LexerError(
                    "UNSUPPORTED_PREPROCESSING_DIRECTIVE: "
                    f"directive at line {start_line}, column {start_column}"
                )

            if char.isascii() and (char.isalpha() or char == "_"):
                identifier = ""

                while self.peek() and self.peek().isascii() and (
                    self.peek().isalnum() or self.peek() == "_"
                ):
                    identifier += self.advance()

                token_type = KEYWORDS.get(
                    identifier, TokenType.IDENTIFIER
                )

                tokens.append(
                    Token(
                        token_type, identifier, start_line, start_column,
                        start_offset, self.index, self.line, self.column
                    )
                )
                self.line_has_code = True
                continue

            if char.isascii() and char.isdigit():
                number = ""

                while self.peek() and self.peek().isascii() and self.peek().isdigit():
                    number += self.advance()

                tokens.append(
                    Token(
                        TokenType.INTEGER_LITERAL,
                        number,
                        start_line,
                        start_column,
                        start_offset,
                        self.index,
                        self.line,
                        self.column,
                    )
                )
                self.line_has_code = True
                continue

            if two_chars in TWO_CHARACTER_TOKENS:
                self.advance()
                self.advance()

                tokens.append(
                    Token(
                        TWO_CHARACTER_TOKENS[two_chars],
                        two_chars,
                        start_line,
                        start_column,
                        start_offset,
                        self.index,
                        self.line,
                        self.column,
                    )
                )
                self.line_has_code = True
                continue

            if char in ONE_CHARACTER_TOKENS:
                self.advance()

                tokens.append(
                    Token(
                        ONE_CHARACTER_TOKENS[char],
                        char,
                        start_line,
                        start_column,
                        start_offset,
                        self.index,
                        self.line,
                        self.column,
                    )
                )
                self.line_has_code = True
                continue

            raise LexerError(
                f"Unexpected character {char!r} at line {start_line}, "
                f"column {start_column}"
            )

        if len(tokens) > MAX_TOKEN_COUNT:
            raise LexerError(
                "LIMIT_ERROR: token count exceeds the 4000-token limit"
            )

        tokens.append(
            Token(
                TokenType.EOF, "", self.line, self.column,
                self.index, self.index, self.line, self.column
            )
        )

        return tokens


def tokenize(source):
    return Lexer(source).tokenize()
