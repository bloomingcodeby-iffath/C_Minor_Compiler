from symbol_table import SymbolInfo, SymbolTable

from ast_nodes import (
    Block, VarDecl, ExprStmt, IfStmt, WhileStmt, ForStmt,
    BreakStmt, ContinueStmt, ReturnStmt,
    IntegerLiteral, Variable, BinaryExpr, UnaryExpr,
    AssignmentExpr, CallExpr,
)


class SemanticError(Exception):
    pass


class SemanticAnalyzer:

    def __init__(self):
        self.symbol_table = SymbolTable()
        self.current_function = None
        self.loop_depth = 0
        self.function_declaration_offsets = {}

    @staticmethod
    def location(node):
        line = getattr(node, "line", None)
        column = getattr(node, "column", None)

        if line is None or column is None:
            return ""

        return f" at line {line}, column {column}"

    def error(self, message, node=None):
        raise SemanticError(message + self.location(node))

    def require_int(self, expression, context):
        actual_type = self.analyze_expression(expression)

        if actual_type != "int":
            self.error(
                f"{context} requires an int expression, got '{actual_type}'",
                expression,
            )

    # ==================================
    # Main semantic analysis
    # ==================================

    def analyze(self, program):

        # Record source positions of all function declarations.
        self.function_declaration_offsets = {}
        for declaration in program.declarations:
            if declaration.start_offset is not None:
                self.function_declaration_offsets.setdefault(
                    declaration.name, []
                ).append(declaration.start_offset)

        # Pass 1: Register all function declarations.
        for declaration in program.declarations:
            self.register_function(declaration)

        # Every declared function must have a definition.
        for symbol in self.symbol_table.global_scope.symbols.values():
            if not symbol.defined:
                self.error(
                    f"Function '{symbol.name}' was declared but never defined",
                    symbol.declarations[0],
                )

        # Validate main.
        main_symbol = self.symbol_table.lookup_global("main")

        if main_symbol is None:
            self.error(
                "Program must define exactly one 'int main(void)' function"
            )

        if main_symbol.type_name != "int" or main_symbol.parameters:
            self.error(
                "Entry function must have signature 'int main(void)'",
                main_symbol.declarations[0],
            )

        # Pass 2: Analyze function bodies.
        for declaration in program.declarations:
            if declaration.body is not None:
                self.analyze_function(declaration)

        return self.symbol_table

    # ==================================
    # Function declarations
    # ==================================

    def register_function(self, declaration):

        name = declaration.name

        parameter_types = [
            parameter.type_name
            for parameter in declaration.parameters
        ]

        if name == "main":
            if declaration.return_type != "int" or parameter_types:
                self.error(
                    "Entry function must have signature 'int main(void)'",
                    declaration,
                )

        existing = self.symbol_table.lookup_global(name)

        if existing is None:

            symbol = SymbolInfo(
                name=name,
                kind="function",
                type_name=declaration.return_type,
                parameters=parameter_types,
                defined=declaration.body is not None,
                line=declaration.line,
                column=declaration.column,
                declarations=[declaration],
            )

            self.symbol_table.global_scope.define(symbol)
            declaration.resolved_symbol = symbol
            return

        if (
            existing.type_name != declaration.return_type
            or existing.parameters != parameter_types
        ):
            self.error(
                f"Conflicting declaration of function '{name}'",
                declaration,
            )

        if declaration.body is not None and existing.defined:
            self.error(
                f"Redefinition of function '{name}'",
                declaration,
            )

        if declaration.body is not None:
            existing.defined = True

        existing.declarations.append(declaration)
        declaration.resolved_symbol = existing

    # ==================================
    # Function bodies and scopes
    # ==================================

    def analyze_function(self, declaration):

        self.current_function = declaration
        self.loop_depth = 0

        # An int function must end with a top-level return statement.
        if declaration.return_type == "int":

            statements = declaration.body.statements

            if (
                not statements
                or not isinstance(statements[-1], ReturnStmt)
                or statements[-1].expression is None
            ):
                self.error(
                    f"Int function '{declaration.name}' must end with "
                    "a top-level 'return <int-expression>;'",
                    declaration,
                )

        # Parameters and outermost body share one scope.
        self.symbol_table.enter_scope(
            kind="function",
            owner=declaration.name,
            node=declaration,
        )

        try:

            for parameter in declaration.parameters:

                symbol = SymbolInfo(
                    name=parameter.name,
                    kind="parameter",
                    type_name=parameter.type_name,
                    line=parameter.line,
                    column=parameter.column,
                    declarations=[parameter],
                )

                if not self.symbol_table.define(symbol):
                    self.error(
                        f"Duplicate parameter '{parameter.name}'",
                        parameter,
                    )

                parameter.resolved_symbol = symbol

            for statement in declaration.body.statements:
                self.analyze_statement(statement)

        finally:
            self.symbol_table.exit_scope()
            self.current_function = None

    def analyze_block(self, block):

        self.symbol_table.enter_scope(kind="block", node=block)

        try:
            for statement in block.statements:
                self.analyze_statement(statement)

        finally:
            self.symbol_table.exit_scope()

    # ==================================
    # Variable declarations
    # ==================================

    def analyze_variable_declaration(self, declaration):

        symbol = SymbolInfo(
            name=declaration.name,
            kind="variable",
            type_name=declaration.type_name,
            line=declaration.line,
            column=declaration.column,
            declarations=[declaration],
        )

        if not self.symbol_table.define(symbol):
            self.error(
                f"Duplicate declaration of variable '{declaration.name}'",
                declaration,
            )

        declaration.resolved_symbol = symbol

        if declaration.initializer is not None:
            self.require_int(
                declaration.initializer,
                "Variable initializer",
            )

    # ==================================
    # Statements
    # ==================================

    def analyze_statement(self, statement):

        if isinstance(statement, Block):
            self.analyze_block(statement)
            return

        if isinstance(statement, VarDecl):
            self.analyze_variable_declaration(statement)
            return

        if isinstance(statement, ExprStmt):

            if statement.expression is not None:
                # A standalone void function call is allowed.
                self.analyze_expression(statement.expression)

            return

        if isinstance(statement, IfStmt):

            self.require_int(statement.condition, "if condition")
            self.analyze_statement(statement.then_branch)

            if statement.else_branch is not None:
                self.analyze_statement(statement.else_branch)

            return

        if isinstance(statement, WhileStmt):

            self.require_int(statement.condition, "while condition")

            self.loop_depth += 1

            try:
                self.analyze_statement(statement.body)
            finally:
                self.loop_depth -= 1

            return

        if isinstance(statement, ForStmt):

            # The for scope includes initializer, condition,
            # update, and body.
            self.symbol_table.enter_scope(
                kind="for",
                node=statement,
            )

            try:

                if statement.initializer is not None:
                    self.analyze_statement(statement.initializer)

                if statement.condition is not None:
                    self.require_int(
                        statement.condition,
                        "for condition",
                    )

                if statement.update is not None:
                    self.analyze_expression(statement.update)

                self.loop_depth += 1

                try:
                    self.analyze_statement(statement.body)
                finally:
                    self.loop_depth -= 1

            finally:
                self.symbol_table.exit_scope()

            return

        if isinstance(statement, BreakStmt):

            if self.loop_depth == 0:
                self.error(
                    "'break' statement is only allowed inside a loop",
                    statement,
                )

            return

        if isinstance(statement, ContinueStmt):

            if self.loop_depth == 0:
                self.error(
                    "'continue' statement is only allowed inside a loop",
                    statement,
                )

            return

        if isinstance(statement, ReturnStmt):

            if self.current_function.return_type == "int":

                if statement.expression is None:
                    self.error(
                        "An int function must return an int expression",
                        statement,
                    )

                self.require_int(
                    statement.expression,
                    "Return statement",
                )

            else:

                if statement.expression is not None:
                    self.error(
                        "A void function cannot return a value",
                        statement,
                    )

            return

        self.error(
            f"Unsupported statement: {type(statement).__name__}",
            statement,
        )

    # ==================================
    # Expression name and type checking
    # ==================================

    def analyze_expression(self, expression):

        # Integer literal
        if isinstance(expression, IntegerLiteral):

            expression.inferred_type = "int"
            expression.is_lvalue = False

            return "int"

        # Variable
        if isinstance(expression, Variable):

            symbol = self.symbol_table.lookup(expression.name)

            if symbol is None:

                global_symbol = self.symbol_table.lookup_global(
                    expression.name
                )

                if global_symbol is not None:
                    self.error(
                        f"Function '{expression.name}' cannot be used as a variable",
                        expression,
                    )

                self.error(
                    f"Undeclared variable '{expression.name}'",
                    expression,
                )

            if symbol.kind not in ("variable", "parameter"):
                self.error(
                    f"'{expression.name}' is not a variable",
                    expression,
                )

            expression.resolved_symbol = symbol
            self.symbol_table.record_reference(
                symbol, expression, "variable reference"
            )
            expression.inferred_type = symbol.type_name
            expression.is_lvalue = True

            return symbol.type_name

        # Function call
        if isinstance(expression, CallExpr):

            symbol = self.symbol_table.lookup_global(
                expression.function_name
            )

            if symbol is None:
                self.error(
                    f"Undeclared function '{expression.function_name}'",
                    expression,
                )

            if symbol.kind != "function":
                self.error(
                    f"'{expression.function_name}' is not a function",
                    expression,
                )

            call_offset = expression.start_offset
            prior_declarations = self.function_declaration_offsets.get(
                expression.function_name, []
            )

            if call_offset is None or not any(
                offset < call_offset for offset in prior_declarations
            ):
                self.error(
                    f"Function '{expression.function_name}' must be "
                    "declared before use",
                    expression,
                )

            expression.resolved_symbol = symbol
            self.symbol_table.record_reference(
                symbol, expression, "function call"
            )

            # Check argument count.
            if len(expression.arguments) != len(symbol.parameters):

                self.error(
                    f"Function '{expression.function_name}' expects "
                    f"{len(symbol.parameters)} argument(s), "
                    f"got {len(expression.arguments)}",
                    expression,
                )

            # Check each argument from left to right.
            for argument in expression.arguments:
                self.require_int(argument, "Function argument")

            expression.inferred_type = symbol.type_name
            expression.is_lvalue = False

            return symbol.type_name

        # Unary expression: +, -, !
        if isinstance(expression, UnaryExpr):

            self.require_int(
                expression.operand,
                "Unary operator",
            )

            expression.inferred_type = "int"
            expression.is_lvalue = False

            return "int"

        # Binary expression: arithmetic, comparison, logical
        if isinstance(expression, BinaryExpr):

            self.require_int(
                expression.left,
                "Left operand",
            )

            self.require_int(
                expression.right,
                "Right operand",
            )

            expression.inferred_type = "int"
            expression.is_lvalue = False

            return "int"

        # Assignment expression
        if isinstance(expression, AssignmentExpr):

            target_type = self.analyze_expression(
                expression.target
            )

            if (
                not expression.target.is_lvalue
                or target_type != "int"
            ):
                self.error(
                    "Assignment target must be a modifiable int variable",
                    expression.target,
                )

            self.require_int(
                expression.value,
                "Assignment value",
            )

            expression.inferred_type = "int"
            expression.is_lvalue = False

            return "int"

        self.error(
            f"Unsupported expression: {type(expression).__name__}",
            expression,
        )


def analyze(program):
    return SemanticAnalyzer().analyze(program)
