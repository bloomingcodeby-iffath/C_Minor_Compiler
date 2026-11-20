from ast_nodes import (
    Block,
    VarDecl,
    ExprStmt,
    ReturnStmt,
    IntegerLiteral,
    Variable,
    BinaryExpr,
    UnaryExpr,
    AssignmentExpr,
    CallExpr,
)

from ir import IRInstruction, BasicBlock, IRFunction, IRModule


class IRGenerationError(Exception):
    pass


class IRGenerator:

    BINARY_OPERATORS = {
        "+": "add",
        "-": "sub",
        "*": "mul",
        "/": "div",
        "%": "mod",
        "<": "lt",
        "<=": "lte",
        ">": "gt",
        ">=": "gte",
        "==": "eq",
        "!=": "neq",
    }

    def __init__(self):
        self.module = IRModule()
        self.current_function = None
        self.current_block = None
        self.symbol_names = {}
        self.temp_counter = 0
        self.variable_counter = 0

    def new_temp(self):
        name = f"%t{self.temp_counter}"
        self.temp_counter += 1
        return name

    def new_variable(self):
        name = f"%v{self.variable_counter}"
        self.variable_counter += 1
        return name

    def emit(self, opcode, result=None, operands=None, node=None):
        instruction = IRInstruction(
            opcode=opcode,
            result=result,
            operands=[] if operands is None else operands,
            line=getattr(node, "line", None),
            column=getattr(node, "column", None),
        )

        self.current_block.add_instruction(instruction)
        return instruction

    def terminate(self, opcode, operands=None, node=None):
        instruction = IRInstruction(
            opcode=opcode,
            operands=[] if operands is None else operands,
            line=getattr(node, "line", None),
            column=getattr(node, "column", None),
        )

        self.current_block.set_terminator(instruction)

    def get_symbol_name(self, symbol, node):
        if symbol is None:
            raise IRGenerationError(
                f"Missing resolved symbol at "
                f"line {getattr(node, 'line', '?')}"
            )

        key = id(symbol)

        if key not in self.symbol_names:
            raise IRGenerationError(
                f"No IR storage found for symbol '{symbol.name}'"
            )

        return self.symbol_names[key]

    def generate(self, program):
        self.module = IRModule()

        for declaration in program.declarations:
            # Function prototypes do not generate function bodies.
            if declaration.body is None:
                continue

            self.generate_function(declaration)

        return self.module

    def generate_function(self, declaration):
        self.temp_counter = 0
        self.variable_counter = 0
        self.symbol_names = {}

        parameters = []

        for parameter in declaration.parameters:
            symbol = getattr(parameter, "resolved_symbol", None)

            if symbol is None:
                raise IRGenerationError(
                    f"Parameter '{parameter.name}' has no resolved symbol"
                )

            ir_name = self.new_variable()
            self.symbol_names[id(symbol)] = ir_name
            parameters.append((parameter.type_name, ir_name))

        function = IRFunction(
            name=declaration.name,
            return_type=declaration.return_type,
            parameters=parameters,
        )

        self.current_function = function

        entry = BasicBlock("entry")
        function.add_block(entry)
        self.current_block = entry

        self.generate_statement(declaration.body)

        self.module.add_function(function)

    def generate_statement(self, statement):

        if isinstance(statement, Block):
            for child in statement.statements:
                self.generate_statement(child)

        elif isinstance(statement, VarDecl):
            symbol = getattr(statement, "resolved_symbol", None)

            if symbol is None:
                raise IRGenerationError(
                    f"Variable '{statement.name}' has no resolved symbol"
                )

            variable_name = self.new_variable()
            self.symbol_names[id(symbol)] = variable_name

            if statement.initializer is not None:
                value = self.generate_expression(statement.initializer)

                self.emit(
                    "move",
                    result=variable_name,
                    operands=[value],
                    node=statement,
                )

        elif isinstance(statement, ExprStmt):
            if statement.expression is not None:
                self.generate_expression(statement.expression)

        elif isinstance(statement, ReturnStmt):
            if statement.expression is None:
                self.terminate("ret", node=statement)
            else:
                value = self.generate_expression(statement.expression)
                self.terminate("ret", [value], statement)

        else:
            raise IRGenerationError(
                f"Unsupported statement: {type(statement).__name__}"
            )

    def generate_expression(self, expression):

        if isinstance(expression, IntegerLiteral):
            result = self.new_temp()

            self.emit(
                "const",
                result=result,
                operands=[expression.value],
                node=expression,
            )

            return result

        if isinstance(expression, Variable):
            symbol = expression.resolved_symbol
            return self.get_symbol_name(symbol, expression)

        if isinstance(expression, BinaryExpr):
            operator = expression.operator

            if operator not in self.BINARY_OPERATORS:
                raise IRGenerationError(
                    f"Operator '{operator}' requires control-flow lowering"
                )

            left = self.generate_expression(expression.left)
            right = self.generate_expression(expression.right)

            result = self.new_temp()

            self.emit(
                self.BINARY_OPERATORS[operator],
                result=result,
                operands=[left, right],
                node=expression,
            )

            return result

        if isinstance(expression, UnaryExpr):
            operand = self.generate_expression(expression.operand)

            if expression.operator == "+":
                return operand

            opcode_map = {
                "-": "neg",
                "!": "not",
            }

            opcode = opcode_map.get(expression.operator)

            if opcode is None:
                raise IRGenerationError(
                    f"Unsupported unary operator: {expression.operator}"
                )

            result = self.new_temp()

            self.emit(
                opcode,
                result=result,
                operands=[operand],
                node=expression,
            )

            return result

        if isinstance(expression, AssignmentExpr):
            if not isinstance(expression.target, Variable):
                raise IRGenerationError(
                    "Only variable assignment targets are supported"
                )

            value = self.generate_expression(expression.value)

            target = self.get_symbol_name(
                expression.target.resolved_symbol,
                expression.target,
            )

            self.emit(
                "move",
                result=target,
                operands=[value],
                node=expression,
            )

            return target

        if isinstance(expression, CallExpr):
            arguments = [
                self.generate_expression(argument)
                for argument in expression.arguments
            ]

            symbol = expression.resolved_symbol

            if symbol is None:
                raise IRGenerationError(
                    f"Function '{expression.function_name}' "
                    "has no resolved symbol"
                )

            if symbol.type_name == "void":
                self.emit(
                    "call",
                    operands=[expression.function_name, *arguments],
                    node=expression,
                )
                return None

            result = self.new_temp()

            self.emit(
                "call",
                result=result,
                operands=[expression.function_name, *arguments],
                node=expression,
            )

            return result

        raise IRGenerationError(
            f"Unsupported expression: {type(expression).__name__}"
        )


def generate_ir(program):
    return IRGenerator().generate(program)
