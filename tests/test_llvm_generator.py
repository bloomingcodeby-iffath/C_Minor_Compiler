
import unittest

from lexer import tokenize
from parser import parse
from semantic import analyze
from ir_generator import generate_ir
from llvm_generator import generate_llvm, LLVMGenerationError


class TestLLVMGenerator(unittest.TestCase):

    def compile_to_llvm(self, source):
        program = parse(tokenize(source))
        analyze(program)

        module = generate_ir(program)
        return generate_llvm(module)

    def test_simple_integer_return(self):
        output = self.compile_to_llvm("""
            int main(void) {
                return 10;
            }
        """)

        self.assertIn("define i32 @main()", output)
        self.assertIn("ret i32", output)

    def test_function_parameters(self):
        output = self.compile_to_llvm("""
            int add(int a, int b) {
                return a + b;
            }

            int main(void) {
                return add(10, 20);
            }
        """)

        self.assertIn("define i32 @add(i32 %arg0, i32 %arg1)", output)
        self.assertIn("alloca i32", output)
        self.assertIn("store i32 %arg0", output)
        self.assertIn("add i32", output)

    def test_variable_initialization_and_assignment(self):
        output = self.compile_to_llvm("""
            int main(void) {
                int x = 10;
                x = 20;
                return x;
            }
        """)

        self.assertIn("alloca i32", output)
        self.assertIn("store i32", output)
        self.assertIn("load i32", output)

    def test_arithmetic_operations(self):
        output = self.compile_to_llvm("""
            int main(void) {
                int a = 20;
                int b = 5;
                return (a + b) * (a - b) / b % 3;
            }
        """)

        self.assertIn("add i32", output)
        self.assertIn("sub i32", output)
        self.assertIn("mul i32", output)
        self.assertIn("sdiv i32", output)
        self.assertIn("srem i32", output)

    def test_comparison_and_conditional_branch(self):
        output = self.compile_to_llvm("""
            int main(void) {
                int x = 10;

                if (x > 5) {
                    return 1;
                }

                return 0;
            }
        """)

        self.assertIn("icmp sgt i32", output)
        self.assertIn("br i1", output)
        self.assertIn("if_then", output)

    def test_while_loop(self):
        output = self.compile_to_llvm("""
            int main(void) {
                int x = 0;

                while (x < 3) {
                    x = x + 1;
                }

                return x;
            }
        """)

        self.assertIn("while_", output)
        self.assertIn("br i1", output)
        self.assertIn("br label", output)
        self.assertIn("icmp slt i32", output)


    def test_for_loop(self):
        output = self.compile_to_llvm("""
            int main(void) {
                int sum = 0;

                for (int i = 0; i < 5; i = i + 1) {
                    sum = sum + i;
                }

                return sum;
            }
        """)

        self.assertIn("for_", output)
        self.assertIn("br i1", output)
        self.assertIn("icmp slt i32", output)
        self.assertIn("add i32", output)

    def test_break_in_while_loop(self):
        output = self.compile_to_llvm("""
            int main(void) {
                int x = 0;

                while (x < 10) {
                    if (x == 5) {
                        break;
                    }

                    x = x + 1;
                }

                return x;
            }
        """)

        self.assertIn("while_", output)
        self.assertIn("br label", output)
        self.assertIn("icmp eq i32", output) 

    def test_continue_in_while_loop(self):
        output = self.compile_to_llvm("""
            int main(void) {
                int x = 0;

                while (x < 5) {
                    x = x + 1;

                    if (x == 3) {
                        continue;
                    }
                }

                return x;
            }
        """)

        self.assertIn("while_", output)
        self.assertIn("br label", output)
        self.assertIn("icmp eq i32", output)

    def test_unary_operations(self):
        output = self.compile_to_llvm("""
            int main(void) {
                int x = 10;
                int y = -x;

                if (!y) {
                    return 1;
                }

                return 0;
            }
        """)

        self.assertIn("sub i32 0,", output)
        self.assertIn("icmp ne i32", output)

    def test_function_call(self):
        output = self.compile_to_llvm("""
            int square(int x) {
                return x * x;
            }

            int main(void) {
                return square(5);
            }
        """)

        self.assertIn("call i32 @square", output)


    def test_void_function_call(self):
        output = self.compile_to_llvm("""
            void set_value(int x) {
                int y = x;
                return;
            }

            int main(void) {
                set_value(5);
                return 0;
            }
        """)

        self.assertIn("define void @set_value(i32 %arg0)", output)
        self.assertIn("ret void", output)
        self.assertIn("call void @set_value", output)


    def test_logical_and_short_circuit(self):
        output = self.compile_to_llvm("""
            int main(void) {
                int a = 1;
                int b = 2;

                if (a && b) {
                    return 1;
                }

                return 0;
            }
        """)

        self.assertIn("and_rhs", output)
        self.assertIn("br i1", output)

    def test_logical_or_short_circuit(self):
        output = self.compile_to_llvm("""
            int main(void) {
                int a = 0;
                int b = 1;

                if (a || b) {
                    return 1;
                }

                return 0;
            }
        """)

        self.assertIn("or_rhs", output)
        self.assertIn("br i1", output)


if __name__ == "__main__":
    unittest.main()
