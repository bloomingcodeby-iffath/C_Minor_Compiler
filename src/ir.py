from dataclasses import dataclass, field


@dataclass
class IRInstruction:
    opcode: str
    result: str | None = None
    operands: list[object] = field(default_factory=list)
    line: int | None = None
    column: int | None = None

    def format(self):
        operands_text = ", ".join(str(item) for item in self.operands)

        if self.result is not None:
            return f"    {self.result} = {self.opcode} {operands_text}".rstrip()

        return f"    {self.opcode} {operands_text}".rstrip()


@dataclass
class BasicBlock:
    label: str
    instructions: list[IRInstruction] = field(default_factory=list)
    terminator: IRInstruction | None = None

    def add_instruction(self, instruction):
        if self.terminator is not None:
            raise ValueError(
                f"Cannot add instruction after terminator in {self.label}"
            )

        self.instructions.append(instruction)

    def set_terminator(self, instruction):
        if self.terminator is not None:
            raise ValueError(
                f"Basic block {self.label} already has a terminator"
            )

        self.terminator = instruction

    def format(self):
        lines = [f"{self.label}:"]

        for instruction in self.instructions:
            lines.append(instruction.format())

        if self.terminator is not None:
            lines.append(self.terminator.format())

        return "\n".join(lines)


@dataclass
class IRFunction:
    name: str
    return_type: str
    parameters: list[tuple[str, str]] = field(default_factory=list)
    blocks: list[BasicBlock] = field(default_factory=list)

    def add_block(self, block):
        self.blocks.append(block)

    def format(self):
        params = ", ".join(
            f"{type_name} {name}"
            for type_name, name in self.parameters
        )

        lines = [
            f"function {self.return_type} {self.name}({params}) {{"
        ]

        for block in self.blocks:
            lines.append(block.format())

        lines.append("}")
        return "\n".join(lines)


@dataclass
class IRModule:
    functions: list[IRFunction] = field(default_factory=list)

    def add_function(self, function):
        self.functions.append(function)

    def format(self):
        if not self.functions:
            return ""

        return "\n\n".join(
            function.format()
            for function in self.functions
        )

    def __str__(self):
        return self.format()
