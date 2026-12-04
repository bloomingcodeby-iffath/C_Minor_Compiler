from tokens import TokenType
from ast_nodes import (
    Program,
    Parameter,
    FunctionDecl,
    Block,
    VarDecl,
    ExprStmt,
    IfStmt,
    WhileStmt,
    ForStmt,
    BreakStmt,
    ContinueStmt,
    ReturnStmt,
    IntegerLiteral,
    Variable,
    BinaryExpr,
    UnaryExpr,
    AssignmentExpr,
    CallExpr,
)


MAX_BLOCK_NESTING = 16
MAX_EXPRESSION_NESTING = 16
MAX_USER_FUNCTIONS = 32
MAX_LOCAL_DECLARATIONS = 64


class ParserError(Exception):
    pass


class Parser:

    def __init__(self, tokens):
        self.tokens = tokens
        self.position = 0
        self.block_depth = 0
        self.expression_depth = 0
        self.function_count = 0
        self.local_declaration_counts = []

    # ----------------------------------
    # Token navigation
    # ----------------------------------

    def current(self):
        return self.tokens[self.position]

    def peek(self, offset=1):
        index = self.position + offset

        if index >= len(self.tokens):
            return self.tokens[-1]

        return self.tokens[index]

    def advance(self):
        token = self.current()

        if token.type != TokenType.EOF:
            self.position += 1

        return token

    def check(self, token_type):
        return self.current().type == token_type

    def match(self, *token_types):
        if self.current().type in token_types:
            return self.advance()

        return None

    def expect(self, token_type, message=None):
        if self.check(token_type):
            return self.advance()

        token = self.current()

        description = message or (
            f"Expected {token_type.name}, "
            f"got {token.type.name}"
        )

        raise ParserError(
            f"{description} at line {token.line}, "
            f"column {token.column}"
        )

    # ----------------------------------
    # Program and declarations
    # ----------------------------------

    def parse(self):
        declarations = []

        while not self.check(TokenType.EOF):
            declarations.append(self.parse_function_declaration())

        self.expect(TokenType.EOF)

        return Program(declarations)

    def parse_type(self):
        token = self.match(TokenType.INT, TokenType.VOID)

        if token is None:
            current = self.current()

            raise ParserError(
                f"Expected type at line {current.line}, "
                f"column {current.column}"
            )

        return token.lexeme

    def parse_function_declaration(self):
        return_type = self.parse_type()

        name_token = self.expect(
            TokenType.IDENTIFIER,
            "Expected function name"
        )
        name = name_token.lexeme

        self.expect(TokenType.LPAREN)

        parameters = self.parse_parameters()

        self.expect(TokenType.RPAREN)

        # Function prototype
        if self.match(TokenType.SEMICOLON):
            return FunctionDecl(
                return_type=return_type,
                name=name,
                parameters=parameters,
                body=None,
                line=name_token.line,
                column=name_token.column
            )

        # Function definition
        if self.function_count >= MAX_USER_FUNCTIONS:
            raise ParserError(
                "LIMIT_ERROR: user-defined function count exceeds "
                f"the {MAX_USER_FUNCTIONS}-function limit at "
                f"line {name_token.line}, column {name_token.column}"
            )

        self.function_count += 1
        body = self.parse_block()

        return FunctionDecl(
            return_type=return_type,
            name=name,
            parameters=parameters,
            body=body,
            line=name_token.line,
            column=name_token.column
        )

    def parse_parameters(self):
        parameters = []

        # No parameters: empty parentheses or void
        if self.check(TokenType.RPAREN):
            return parameters

        if self.match(TokenType.VOID):
            return parameters

        # Otherwise, parse int parameters
        while True:
            if len(parameters) >= 6:
                raise ParserError(
                    "A function cannot have more than 6 parameters"
                )

            self.expect(
                TokenType.INT,
                "Function parameters must have type int"
            )

            name_token = self.expect(
                TokenType.IDENTIFIER,
                "Expected parameter name"
            )

            parameters.append(
                Parameter(
                    "int",
                    name_token.lexeme,
                    line=name_token.line,
                    column=name_token.column
                )
            )

            if not self.match(TokenType.COMMA):
                break

        return parameters

    # ----------------------------------
    # Statements
    # ----------------------------------

    def parse_block(self):
        start_token = self.current()
        if self.block_depth >= MAX_BLOCK_NESTING:
            token = self.current()
            raise ParserError(
                "LIMIT_ERROR: block nesting exceeds the 16-level limit "
                f"at line {token.line}, column {token.column}"
            )

        self.block_depth += 1
        self.local_declaration_counts.append(0)

        try:
            self.expect(TokenType.LBRACE)

            statements = []

            while not self.check(TokenType.RBRACE):
                if self.check(TokenType.EOF):
                    self.expect(
                        TokenType.RBRACE,
                        "Expected '}' before end of file"
                    )

                statements.append(self.parse_statement())

            self.expect(TokenType.RBRACE)

            return Block(
                statements,
                line=start_token.line,
                column=start_token.column,
            )
        finally:
            self.local_declaration_counts.pop()
            self.block_depth -= 1

    def parse_statement(self):

        if self.check(TokenType.LBRACE):
            return self.parse_block()

        if self.check(TokenType.INT):
            return self.parse_variable_declaration()

        if self.check(TokenType.IF):
            return self.parse_if_statement()

        if self.check(TokenType.WHILE):
            return self.parse_while_statement()

        if self.check(TokenType.FOR):
            return self.parse_for_statement()

        if self.check(TokenType.BREAK):
            start_token = self.advance()
            self.expect(TokenType.SEMICOLON)
            return BreakStmt(
                line=start_token.line,
                column=start_token.column,
            )

        if self.check(TokenType.CONTINUE):
            start_token = self.advance()
            self.expect(TokenType.SEMICOLON)
            return ContinueStmt(
                line=start_token.line,
                column=start_token.column,
            )

        if self.check(TokenType.RETURN):
            return self.parse_return_statement()

        return self.parse_expression_statement()

    def parse_variable_declaration(self):
        self.expect(TokenType.INT)

        name_token = self.expect(
            TokenType.IDENTIFIER,
            "Expected variable name"
        )

        if self.local_declaration_counts:
            if self.local_declaration_counts[-1] >= MAX_LOCAL_DECLARATIONS:
                raise ParserError(
                    "LIMIT_ERROR: local declarations in one block exceed "
                    f"the {MAX_LOCAL_DECLARATIONS}-declaration limit at "
                    f"line {name_token.line}, column {name_token.column}"
                )

            self.local_declaration_counts[-1] += 1

        initializer = None

        if self.match(TokenType.ASSIGN):
            initializer = self.parse_expression()

        self.expect(TokenType.SEMICOLON)

        return VarDecl(
            type_name="int",
            name=name_token.lexeme,
            initializer=initializer,
            line=name_token.line,
            column=name_token.column
        )

    def parse_if_statement(self):
        start_token = self.expect(TokenType.IF)
        self.expect(TokenType.LPAREN)

        condition = self.parse_expression()

        self.expect(TokenType.RPAREN)

        then_branch = self.parse_statement()

        else_branch = None

        if self.match(TokenType.ELSE):
            else_branch = self.parse_statement()

        return IfStmt(
            condition,
            then_branch,
            else_branch,
            line=start_token.line,
            column=start_token.column,
        )

    def parse_while_statement(self):
        start_token = self.expect(TokenType.WHILE)
        self.expect(TokenType.LPAREN)

        condition = self.parse_expression()

        self.expect(TokenType.RPAREN)

        body = self.parse_statement()

        return WhileStmt(
            condition,
            body,
            line=start_token.line,
            column=start_token.column,
        )

    def parse_for_statement(self):
        start_token = self.expect(TokenType.FOR)
        self.expect(TokenType.LPAREN)

        # Initializer
        initializer = None

        if self.check(TokenType.INT):
            initializer = self.parse_variable_declaration()

        elif not self.check(TokenType.SEMICOLON):
            expression = self.parse_expression()

            self.expect(TokenType.SEMICOLON)

            initializer = ExprStmt(
                expression,
                line=expression.line,
                column=expression.column,
            )

        else:
            self.advance()

        # Condition
        condition = None

        if not self.check(TokenType.SEMICOLON):
            condition = self.parse_expression()

        self.expect(TokenType.SEMICOLON)

        # Update
        update = None

        if not self.check(TokenType.RPAREN):
            update = self.parse_expression()

        self.expect(TokenType.RPAREN)

        body = self.parse_statement()

        return ForStmt(
            initializer,
            condition,
            update,
            body,
            line=start_token.line,
            column=start_token.column,
        )

    def parse_return_statement(self):
        start_token = self.expect(TokenType.RETURN)

        expression = None

        if not self.check(TokenType.SEMICOLON):
            expression = self.parse_expression()

        self.expect(TokenType.SEMICOLON)

        return ReturnStmt(
            expression,
            line=start_token.line,
            column=start_token.column,
        )

    def parse_expression_statement(self):
        if self.check(TokenType.SEMICOLON):
            start_token = self.advance()
            return ExprStmt(
                None,
                line=start_token.line,
                column=start_token.column,
            )

        expression = self.parse_expression()

        self.expect(TokenType.SEMICOLON)

        return ExprStmt(
            expression,
            line=expression.line,
            column=expression.column,
        )

    def parse_nested_expression(self, parser_method):
        if self.expression_depth >= MAX_EXPRESSION_NESTING:
            token = self.current()
            raise ParserError(
                "LIMIT_ERROR: expression nesting exceeds the 16-level limit "
                f"at line {token.line}, column {token.column}"
            )

        self.expression_depth += 1
        try:
            return parser_method()
        finally:
            self.expression_depth -= 1

    # ----------------------------------
    # Expressions
    # ----------------------------------

    def parse_expression(self):
        return self.parse_assignment()

    # Assignment: right associative
    def parse_assignment(self):
        expression = self.parse_logical_or()

        if self.match(TokenType.ASSIGN):
            if not isinstance(expression, Variable):
                token = self.current()

                raise ParserError(
                    "Invalid assignment target at "
                    f"line {token.line}, column {token.column}"
                )

            value = self.parse_nested_expression(self.parse_assignment)

            return AssignmentExpr(expression, value)

        return expression

    # Logical OR: ||
    def parse_logical_or(self):
        expression = self.parse_logical_and()

        while self.match(TokenType.OR_OR):
            operator = "||"
            right = self.parse_logical_and()

            expression = BinaryExpr(
                operator,
                expression,
                right
            )

        return expression

    # Logical AND: &&
    def parse_logical_and(self):
        expression = self.parse_equality()

        while self.match(TokenType.AND_AND):
            right = self.parse_equality()

            expression = BinaryExpr(
                "&&",
                expression,
                right
            )

        return expression

    # Equality: == !=
    def parse_equality(self):
        expression = self.parse_relational()

        while True:
            operator = self.match(
                TokenType.EQ,
                TokenType.NEQ
            )

            if operator is None:
                break

            right = self.parse_relational()

            expression = BinaryExpr(
                operator.lexeme,
                expression,
                right
            )

        return expression

    # Relational: < <= > >=
    def parse_relational(self):
        expression = self.parse_additive()

        while True:
            operator = self.match(
                TokenType.LT,
                TokenType.LTE,
                TokenType.GT,
                TokenType.GTE
            )

            if operator is None:
                break

            right = self.parse_additive()

            expression = BinaryExpr(
                operator.lexeme,
                expression,
                right
            )

        return expression

    # Addition and subtraction
    def parse_additive(self):
        expression = self.parse_multiplicative()

        while True:
            operator = self.match(
                TokenType.PLUS,
                TokenType.MINUS
            )

            if operator is None:
                break

            right = self.parse_multiplicative()

            expression = BinaryExpr(
                operator.lexeme,
                expression,
                right
            )

        return expression

    # Multiplication, division, modulo
    def parse_multiplicative(self):
        expression = self.parse_unary()

        while True:
            operator = self.match(
                TokenType.STAR,
                TokenType.SLASH,
                TokenType.PERCENT
            )

            if operator is None:
                break

            right = self.parse_unary()

            expression = BinaryExpr(
                operator.lexeme,
                expression,
                right
            )

        return expression

    # Unary: + - !
    def parse_unary(self):
        operator = self.match(
            TokenType.PLUS,
            TokenType.MINUS,
            TokenType.BANG
        )

        if operator is not None:
            operand = self.parse_nested_expression(self.parse_unary)

            return UnaryExpr(
                operator.lexeme,
                operand
            )

        return self.parse_primary()

    # Literals, variables, calls, parentheses
    def parse_primary(self):

        token = self.match(TokenType.INTEGER_LITERAL)

        if token is not None:
            return IntegerLiteral(
                int(token.lexeme),
                line=token.line,
                column=token.column
            )

        token = self.match(TokenType.IDENTIFIER)

        if token is not None:

            name = token.lexeme

            # Function call
            if self.match(TokenType.LPAREN):
                arguments = []

                if not self.check(TokenType.RPAREN):
                    while True:
                        arguments.append(self.parse_expression())

                        if not self.match(TokenType.COMMA):
                            break

                self.expect(TokenType.RPAREN)

                return CallExpr(
                    name,
                    arguments,
                    line=token.line,
                    column=token.column
                )

            # Variable reference
            return Variable(
                name,
                line=token.line,
                column=token.column
            )

        if self.match(TokenType.LPAREN):
            expression = self.parse_nested_expression(self.parse_expression)
            self.expect(TokenType.RPAREN)
            return expression

        current = self.current()

        raise ParserError(
            f"Expected expression at line {current.line}, "
            f"column {current.column}"
        )


def parse(tokens):
    return Parser(tokens).parse()

def _track_source_spans(method):
    """Attach an end-exclusive source span to AST nodes returned by a parser method."""
    from functools import wraps

    @wraps(method)
    def wrapper(self, *args, **kwargs):
        start_token = self.current()
        result = method(self, *args, **kwargs)

        if not isinstance(result, list) and hasattr(result, "start_offset"):
            if self.position > 0:
                end_token = self.tokens[self.position - 1]
            else:
                end_token = start_token

            # The program's end is the EOF position.
            if method.__name__ == "parse" and self.check(TokenType.EOF):
                end_token = self.current()

            result.line = start_token.line
            result.column = start_token.column
            result.start_offset = start_token.start_offset
            result.end_offset = end_token.end_offset
            result.end_line = end_token.end_line
            result.end_column = end_token.end_column

        return result

    return wrapper


# Track source spans for every AST-producing parser method.
for _method_name in (
    "parse",
    "parse_function_declaration",
    "parse_block",
    "parse_statement",
    "parse_variable_declaration",
    "parse_if_statement",
    "parse_while_statement",
    "parse_for_statement",
    "parse_return_statement",
    "parse_expression_statement",
    "parse_assignment",
    "parse_logical_or",
    "parse_logical_and",
    "parse_equality",
    "parse_relational",
    "parse_additive",
    "parse_multiplicative",
    "parse_unary",
    "parse_primary",
):
    setattr(
        Parser,
        _method_name,
        _track_source_spans(getattr(Parser, _method_name)),
    )
