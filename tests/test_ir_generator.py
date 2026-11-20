import unittest

from lexer import tokenize
from parser import parse
from semantic import analyze
from ir_generator import generate_ir, IRGenerationError


class TestIRGenerator(unittest.TestCase):

    def compile_to_ir(self, source):
        program = parse(tokenize(source))
        analyze(program)
        return generate_ir(program).format()

    def test_integer_return(self):
        output = self.compile_to_ir(
            "int main(void) { return 10; }"
        )
        self.assertIn("const 10", output)
        self.assertIn("ret %t0", output)

    def test_variable_initialization(self):
        output = self.compile_to_ir(
            "int main(void) { int x = 10; return x; }"
        )
        self.assertIn("%v0 = move %t0", output)
        self.assertIn("ret %v0", output)

    def test_arithmetic_expression(self):
        output = self.compile_to_ir(
            "int main(void) { return 10 + 20; }"
        )
        self.assertIn("add %t0, %t1", output)

    def test_variable_assignment(self):
        output = self.compile_to_ir(
            "int main(void) { int x = 5; x = 10; return x; }"
        )
        self.assertIn("%v0 = move %t1", output)
        self.assertIn("ret %v0", output)

    def test_unary_expression(self):
        output = self.compile_to_ir(
            "int main(void) { return -10; }"
        )
        self.assertIn("neg %t0", output)

    def test_function_call(self):
        output = self.compile_to_ir(
            """
            int add(int a, int b) {
                return a + b;
            }

            int main(void) {
                return add(10, 20);
            }
            """
        )
        self.assertIn("call add", output)

    def test_logical_operator_requires_control_flow(self):
        program = parse(tokenize(
            "int main(void) { return 1 && 2; }"
        ))
        analyze(program)

        with self.assertRaises(IRGenerationError):
            generate_ir(program)


if __name__ == "__main__":
    unittest.main()
