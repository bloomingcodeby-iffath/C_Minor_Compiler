import unittest

from ir import (
    IRInstruction,
    BasicBlock,
    IRFunction,
    IRModule,
)


class TestIR(unittest.TestCase):

    def test_instruction_format(self):
        instruction = IRInstruction("add", "%t0", ["a", "b"])
        self.assertEqual(
            instruction.format(),
            "    %t0 = add a, b",
        )

    def test_basic_block_format(self):
        block = BasicBlock("entry")
        block.add_instruction(
            IRInstruction("const", "%t0", [10])
        )
        block.set_terminator(
            IRInstruction("ret", operands=["%t0"])
        )

        self.assertIn("entry:", block.format())
        self.assertIn("%t0 = const 10", block.format())
        self.assertIn("ret %t0", block.format())

    def test_instruction_after_terminator_rejected(self):
        block = BasicBlock("entry")
        block.set_terminator(
            IRInstruction("ret", operands=["0"])
        )

        with self.assertRaises(ValueError):
            block.add_instruction(
                IRInstruction("const", "%t0", [10])
            )

    def test_duplicate_terminator_rejected(self):
        block = BasicBlock("entry")
        block.set_terminator(
            IRInstruction("ret", operands=["0"])
        )

        with self.assertRaises(ValueError):
            block.set_terminator(
                IRInstruction("ret", operands=["1"])
            )

    def test_module_format(self):
        module = IRModule()
        function = IRFunction("main", "int")
        function.add_block(BasicBlock("entry"))
        module.add_function(function)

        output = module.format()

        self.assertIn("function int main()", output)
        self.assertIn("entry:", output)


if __name__ == "__main__":
    unittest.main()
