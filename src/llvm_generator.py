
class LLVMGenerationError(Exception):
    pass


class LLVMGenerator:

    TYPE_MAP = {
        "int": "i32",
        "void": "void",
    }

    BINARY_MAP = {
        "add": "add",
        "sub": "sub",
        "mul": "mul",
        "div": "sdiv",
        "mod": "srem",
    }

    COMPARISON_MAP = {
        "lt": "slt",
        "lte": "sle",
        "gt": "sgt",
        "gte": "sge",
        "eq": "eq",
        "neq": "ne",
    }

    def __init__(self):
        self.lines = []
        self.function_signatures = {}
        self.variable_slots = {}
        self.load_counter = 0

    def llvm_type(self, type_name):
        if type_name not in self.TYPE_MAP:
            raise LLVMGenerationError(
                f"Unsupported type: {type_name}"
            )

        return self.TYPE_MAP[type_name]

    def generate(self, module):
        self.lines = []

        # Collect function signatures before translating calls.
        self.function_signatures = {}

        for function in module.functions:
            self.function_signatures[function.name] = (
                function.return_type
            )

        for function in module.functions:
            self.generate_function(function)

        return "\n".join(self.lines) + "\n"

    def generate_function(self, function):
        self.variable_slots = {}
        self.load_counter = 0

        return_type = self.llvm_type(function.return_type)

        parameters = []

        for index, (type_name, ir_name) in enumerate(
            function.parameters
        ):
            llvm_type = self.llvm_type(type_name)
            parameters.append(f"{llvm_type} %arg{index}")

            self.variable_slots[ir_name] = (
                f"{ir_name}.addr"
            )

        # Find variables written by instructions.
        for block in function.blocks:
            for instruction in block.instructions:
                if (
                    instruction.result is not None
                    and instruction.result.startswith("%v")
                ):
                    self.variable_slots[instruction.result] = (
                        f"{instruction.result}.addr"
                    )

        signature = ", ".join(parameters)

        self.lines.append(
            f"define {return_type} @{function.name}({signature}) {{"
        )

        # Entry block.
        for block_index, block in enumerate(function.blocks):
            self.lines.append(f"{block.label}:")

            if block_index == 0:
                # Allocate memory for variables.
                for ir_name, slot in self.variable_slots.items():
                    self.lines.append(
                        f"    {slot} = alloca i32"
                    )

                # Store incoming parameters.
                for index, (_, ir_name) in enumerate(
                    function.parameters
                ):
                    slot = self.variable_slots[ir_name]

                    self.lines.append(
                        f"    store i32 %arg{index}, ptr {slot}"
                    )

            for instruction in block.instructions:
                self.generate_instruction(instruction)

            if block.terminator is None:
                raise LLVMGenerationError(
                    f"Block '{block.label}' has no terminator "
                    f"in function '{function.name}'"
                )

            self.generate_terminator(block.terminator)

        self.lines.append("}")

    def read_operand(self, operand):
        if isinstance(operand, int):
            return str(operand)

        if not isinstance(operand, str):
            raise LLVMGenerationError(
                f"Invalid operand: {operand}"
            )

        if operand.startswith("%v"):
            if operand not in self.variable_slots:
                raise LLVMGenerationError(
                    f"Unknown variable: {operand}"
                )

            result = f"%load{self.load_counter}"
            self.load_counter += 1

            slot = self.variable_slots[operand]

            self.lines.append(
                f"    {result} = load i32, ptr {slot}"
            )

            return result

        return operand

    def write_result(self, result, value):
        if result.startswith("%v"):
            if result not in self.variable_slots:
                raise LLVMGenerationError(
                    f"Unknown variable destination: {result}"
                )

            slot = self.variable_slots[result]

            self.lines.append(
                f"    store i32 {value}, ptr {slot}"
            )
        else:
            self.lines.append(
                f"    {result} = add i32 0, {value}"
            )

    def generate_instruction(self, instruction):
        opcode = instruction.opcode
        result = instruction.result
        operands = instruction.operands

        if opcode == "const":
            self.write_result(result, str(operands[0]))
            return

        if opcode == "move":
            value = self.read_operand(operands[0])
            self.write_result(result, value)
            return

        if opcode in self.BINARY_MAP:
            left = self.read_operand(operands[0])
            right = self.read_operand(operands[1])

            llvm_opcode = self.BINARY_MAP[opcode]

            self.lines.append(
                f"    {result} = {llvm_opcode} i32 {left}, {right}"
            )
            return

        if opcode in self.COMPARISON_MAP:
            left = self.read_operand(operands[0])
            right = self.read_operand(operands[1])

            predicate = self.COMPARISON_MAP[opcode]
            comparison = f"%cmp{self.load_counter}"
            self.load_counter += 1

            self.lines.append(
                f"    {comparison} = icmp {predicate} "
                f"i32 {left}, {right}"
            )

            self.lines.append(
                f"    {result} = zext i1 {comparison} to i32"
            )
            return

        if opcode == "neg":
            value = self.read_operand(operands[0])

            self.lines.append(
                f"    {result} = sub i32 0, {value}"
            )
            return

        if opcode == "not":
            value = self.read_operand(operands[0])
            comparison = f"%cmp{self.load_counter}"
            self.load_counter += 1

            self.lines.append(
                f"    {comparison} = icmp eq i32 {value}, 0"
            )

            self.lines.append(
                f"    {result} = zext i1 {comparison} to i32"
            )
            return

        if opcode == "call":
            function_name = operands[0]

            if function_name not in self.function_signatures:
                raise LLVMGenerationError(
                    f"Unknown function: {function_name}"
                )

            return_type = self.llvm_type(
                self.function_signatures[function_name]
            )

            arguments = []

            for operand in operands[1:]:
                value = self.read_operand(operand)
                arguments.append(f"i32 {value}")

            argument_text = ", ".join(arguments)

            if result is None:
                self.lines.append(
                    f"    call {return_type} "
                    f"@{function_name}({argument_text})"
                )
            else:
                self.lines.append(
                    f"    {result} = call {return_type} "
                    f"@{function_name}({argument_text})"
                )

            return

        raise LLVMGenerationError(
            f"Unsupported instruction: {opcode}"
        )

    def generate_terminator(self, instruction):
        opcode = instruction.opcode
        operands = instruction.operands

        if opcode == "ret":
            if not operands:
                self.lines.append("    ret void")
            else:
                value = self.read_operand(operands[0])
                self.lines.append(f"    ret i32 {value}")
            return

        if opcode == "jump":
            target = operands[0]

            self.lines.append(
                f"    br label %{target}"
            )
            return

        if opcode == "br_if":
            condition = self.read_operand(operands[0])
            true_label = operands[1]
            false_label = operands[2]

            comparison = f"%branch{self.load_counter}"
            self.load_counter += 1

            self.lines.append(
                f"    {comparison} = icmp ne i32 {condition}, 0"
            )

            self.lines.append(
                f"    br i1 {comparison}, "
                f"label %{true_label}, label %{false_label}"
            )
            return

        raise LLVMGenerationError(
            f"Unsupported terminator: {opcode}"
        )


def generate_llvm(module):
    return LLVMGenerator().generate(module)
