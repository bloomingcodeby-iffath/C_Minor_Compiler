from ast_nodes import (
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
        self.label_counter = 0
        self.loop_stack = []

    def new_temp(self):
        name = f"%t{self.temp_counter}"
        self.temp_counter += 1
        return name

    def new_variable(self):
        name = f"%v{self.variable_counter}"
        self.variable_counter += 1
        return name

    def new_label(self, prefix):
        name = f"{prefix}_{self.label_counter}"
        self.label_counter += 1
        return name

    def create_block(self, prefix):
        block = BasicBlock(self.new_label(prefix))
        self.current_function.add_block(block)
        return block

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

    def jump(self, target):
        self.terminate("jump", [target.label])

    def get_symbol_name(self, symbol, node):
        if symbol is None:
            raise IRGenerationError(
                f"Missing resolved symbol at line "
                f"{getattr(node, 'line', '?')}"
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
            if declaration.body is None:
                continue

            self.generate_function(declaration)

        return self.module

    def generate_function(self, declaration):
        self.temp_counter = 0
        self.variable_counter = 0
        self.label_counter = 0
        self.symbol_names = {}
        self.loop_stack = []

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

        # Automatically terminate a void function when its body
        # reaches the end without an explicit return statement.
        if (
            self.current_block is not None
            and self.current_block.terminator is None
        ):
            if declaration.return_type == "void":
                self.terminate("ret")
            else:
                raise IRGenerationError(
                    f"Function '{declaration.name}' "
                    "ended without a return terminator"
                )

        self.module.add_function(function)

    def generate_condition(self, expression, true_block, false_block):
        """
        Generate control flow for a condition.
        Supports short-circuit evaluation for && and ||.
        """

        # A && B:
        # If A is false, skip B.
        if (
            isinstance(expression, BinaryExpr)
            and expression.operator == "&&"
        ):
            right_block = self.create_block("and_rhs")

            self.generate_condition(
                expression.left,
                right_block,
                false_block,
            )

            self.current_block = right_block

            self.generate_condition(
                expression.right,
                true_block,
                false_block,
            )
            return

        # A || B:
        # If A is true, skip B.
        if (
            isinstance(expression, BinaryExpr)
            and expression.operator == "||"
        ):
            right_block = self.create_block("or_rhs")

            self.generate_condition(
                expression.left,
                true_block,
                right_block,
            )

            self.current_block = right_block

            self.generate_condition(
                expression.right,
                true_block,
                false_block,
            )
            return

        # !A: reverse the true and false destinations.
        if (
            isinstance(expression, UnaryExpr)
            and expression.operator == "!"
        ):
            self.generate_condition(
                expression.operand,
                false_block,
                true_block,
            )
            return

        # Normal condition.
        value = self.generate_expression(expression)

        self.terminate(
            "br_if",
            [value, true_block.label, false_block.label],
            expression,
        )

    def generate_logical_value(self, expression):
        """
        Convert a logical expression into an integer:
        true = 1, false = 0.
        """

        true_block = self.create_block("logic_true")
        false_block = self.create_block("logic_false")
        merge_block = self.create_block("logic_end")

        result = self.new_variable()

        self.generate_condition(
            expression,
            true_block,
            false_block,
        )

        self.current_block = true_block

        self.emit(
            "const",
            result=result,
            operands=[1],
            node=expression,
        )
        self.jump(merge_block)

        self.current_block = false_block

        self.emit(
            "const",
            result=result,
            operands=[0],
            node=expression,
        )
        self.jump(merge_block)

        self.current_block = merge_block

        return result


    def generate_if(self, statement):
        then_block = self.create_block("if_then")

        # If there is no else branch.
        if statement.else_branch is None:
            merge_block = self.create_block("if_end")

            self.generate_condition(
                statement.condition,
                then_block,
                merge_block,
            )

            self.current_block = then_block
            self.generate_statement(statement.then_branch)

            if (
                self.current_block is not None
                and self.current_block.terminator is None
            ):
                self.jump(merge_block)

            self.current_block = merge_block
            return

        # If an else branch exists.
        else_block = self.create_block("if_else")

        self.generate_condition(
            statement.condition,
            then_block,
            else_block,
        )

        self.current_block = then_block
        self.generate_statement(statement.then_branch)

        then_falls_through = (
            self.current_block is not None
            and self.current_block.terminator is None
        )

        merge_block = None

        if then_falls_through:
            merge_block = self.create_block("if_end")
            self.jump(merge_block)

        self.current_block = else_block
        self.generate_statement(statement.else_branch)

        else_falls_through = (
            self.current_block is not None
            and self.current_block.terminator is None
        )

        if else_falls_through:
            if merge_block is None:
                merge_block = self.create_block("if_end")

            self.jump(merge_block)

        self.current_block = merge_block


    def generate_while(self, statement):
        condition_block = self.create_block("while_condition")
        body_block = self.create_block("while_body")
        end_block = self.create_block("while_end")

        self.jump(condition_block)

        # Evaluate condition on every iteration.
        self.current_block = condition_block
        self.generate_condition(
            statement.condition,
            body_block,
            end_block,
        )

        # break -> end, continue -> condition.
        self.loop_stack.append((end_block, condition_block))

        self.current_block = body_block
        self.generate_statement(statement.body)

        self.loop_stack.pop()

        if (
            self.current_block is not None
            and self.current_block.terminator is None
        ):
            self.jump(condition_block)

        self.current_block = end_block

    def generate_for(self, statement):
        # Execute initializer once.
        if statement.initializer is not None:
            self.generate_statement(statement.initializer)

        condition_block = self.create_block("for_condition")
        body_block = self.create_block("for_body")
        update_block = self.create_block("for_update")
        end_block = self.create_block("for_end")

        self.jump(condition_block)

        # Empty condition means true.
        self.current_block = condition_block

        if statement.condition is None:
            self.jump(body_block)
        else:
            self.generate_condition(
                    statement.condition,
                    body_block,
                    end_block,
            )

        # break -> end, continue -> update.
        self.loop_stack.append((end_block, update_block))

        self.current_block = body_block
        self.generate_statement(statement.body)

        self.loop_stack.pop()

        if (
            self.current_block is not None
            and self.current_block.terminator is None
        ):
            self.jump(update_block)

        # Update executes after normal body completion or continue.
        self.current_block = update_block

        if statement.update is not None:
            self.generate_expression(statement.update)

        if self.current_block.terminator is None:
            self.jump(condition_block)

        self.current_block = end_block

    def generate_statement(self, statement):
        if self.current_block is None:
            return

        if self.current_block.terminator is not None:
            return

        if isinstance(statement, Block):
            for child in statement.statements:
                if self.current_block is None:
                    break

                if self.current_block.terminator is not None:
                    break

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

        elif isinstance(statement, IfStmt):
            self.generate_if(statement)

        elif isinstance(statement, WhileStmt):
            self.generate_while(statement)

        elif isinstance(statement, ForStmt):
            self.generate_for(statement)

        elif isinstance(statement, BreakStmt):
            if not self.loop_stack:
                raise IRGenerationError("'break' outside a loop")

            break_target, _ = self.loop_stack[-1]
            self.jump(break_target)

        elif isinstance(statement, ContinueStmt):
            if not self.loop_stack:
                raise IRGenerationError("'continue' outside a loop")

            _, continue_target = self.loop_stack[-1]
            self.jump(continue_target)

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
            return self.get_symbol_name(
                expression.resolved_symbol,
                expression,
            )

        if isinstance(expression, BinaryExpr):
            operator = expression.operator

            # Logical operators need short-circuit control flow.
            if operator in ("&&", "||"):
                return self.generate_logical_value(expression)

            if operator not in self.BINARY_OPERATORS:
                raise IRGenerationError(
                    f"Unsupported binary operator: {operator}"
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
