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

   
    def test_logical_and_generation(self):
        output = self.compile_to_ir("""
            int main(void) {
                return 1 && 2;
            }
        """)

        self.assertIn("logic_true", output)
        self.assertIn("logic_false", output)
        self.assertIn("br_if", output)
        self.assertIn("const 1", output)
        self.assertIn("const 0", output)

    def test_logical_or_generation(self):
        output = self.compile_to_ir("""
            int main(void) {
                return 0 || 1;
            }
        """)

        self.assertIn("or_rhs", output)
        self.assertIn("logic_true", output)
        self.assertIn("logic_false", output)
        self.assertIn("br_if", output)

    def test_logical_and_in_if_condition(self):
        output = self.compile_to_ir("""
            int main(void) {
                int a = 5;
                int b = 10;

                if (a > 0 && b > 5) {
                    return 1;
                }

                return 0;
            }
        """)

        self.assertIn("and_rhs", output)
        self.assertIn("if_then", output)
        self.assertIn("br_if", output)

    def test_logical_or_in_while_condition(self):
        output = self.compile_to_ir("""
            int main(void) {
                int a = 0;

                while (a < 3 || a > 10) {
                    a = a + 1;
                    break;
                }

                return a;
            }
        """)

        self.assertIn("or_rhs", output)
        self.assertIn("while_condition", output)
        self.assertIn("br_if", output)


    def test_nested_logical_expression(self):
        output = self.compile_to_ir("""
            int main(void) {
                int a = 1;
                int b = 2;
                int c = 3;

                return (a && b) || c;
            }
        """)

        self.assertIn("and_rhs", output)
        self.assertIn("or_rhs", output)
        self.assertIn("logic_true", output)
        self.assertIn("logic_false", output)
        self.assertIn("br_if", output)

    def test_logical_not_in_condition(self):
        output = self.compile_to_ir("""
            int main(void) {
                int a = 0;

                if (!(a > 0)) {
                    return 1;
                }

                return 0;
            }
        """)

        self.assertIn("if_then", output)
        self.assertIn("br_if", output)



    def test_if_else_generation(self):
        output = self.compile_to_ir("""
            int main(void) {
                int x = 10;

                if (x > 5) {
                    return 1;
                } else {
                    return 0;
                }

                return 3;
            }
        """)

        self.assertIn("br_if", output)
        self.assertIn("if_then", output)
        self.assertIn("if_else", output)
        self.assertIn("ret", output)

    def test_if_without_else(self):
        output = self.compile_to_ir("""
            int main(void) {
                int x = 0;

                if (x > 5) {
                    x = 10;
                }

                return x;
            }
        """)

        self.assertIn("br_if", output)
        self.assertIn("if_end", output)
        self.assertIn("jump", output)
        self.assertIn("ret", output)

    def test_nested_if_else(self):
        output = self.compile_to_ir("""
            int main(void) {
                int x = 10;

                if (x > 5) {
                    if (x > 8) {
                        return 1;
                    } else {
                        return 2;
                    }
                } else {
                    return 0;
                }

                return 3;
            }
        """)

        self.assertIn("if_then", output)
        self.assertIn("if_else", output)
        self.assertIn("br_if", output)


    def test_while_loop_generation(self):
        output = self.compile_to_ir("""
            int main(void) {
                int i = 0;

                while (i < 3) {
                    i = i + 1;
                }

                return i;
            }
        """)

        self.assertIn("while_condition", output)
        self.assertIn("while_body", output)
        self.assertIn("while_end", output)
        self.assertIn("br_if", output)
        self.assertIn("jump while_condition", output)

    def test_for_loop_generation(self):
        output = self.compile_to_ir("""
            int main(void) {
                for (int i = 0; i < 3; i = i + 1) {
                    i = i + 1;
                }

                return 0;
            }
        """)

        self.assertIn("for_condition", output)
        self.assertIn("for_body", output)
        self.assertIn("for_update", output)
        self.assertIn("for_end", output)
        self.assertIn("br_if", output)
        self.assertIn("jump for_condition", output)

    def test_for_loop_without_condition(self):
        output = self.compile_to_ir("""
            int main(void) {
                for (;;) {
                    break;
                }

                return 0;
            }
        """)

        self.assertIn("for_body", output)
        self.assertIn("for_end", output)
        self.assertIn("jump for_body", output)

    def test_break_in_while_loop(self):
        output = self.compile_to_ir("""
            int main(void) {
                while (1) {
                    break;
                }

                return 0;
            }
        """)

        self.assertIn("while_end", output)
        self.assertRegex(output, r"jump while_end_\d+")

    def test_continue_in_while_loop(self):
        output = self.compile_to_ir("""
            int main(void) {
                int i = 0;

                while (i < 3) {
                    i = i + 1;
                    continue;
                }

                return i;
            }
        """)

        self.assertIn("while_condition", output)
        self.assertRegex(output, r"jump while_condition_\d+")

    def test_continue_in_for_loop(self):
        output = self.compile_to_ir("""
            int main(void) {
                for (int i = 0; i < 3; i = i + 1) {
                    continue;
                }

                return 0;
            }
        """)

        self.assertIn("for_update", output)
        self.assertRegex(output, r"jump for_update_\d+")

    def test_nested_loop_break_targets_inner_loop(self):
        output = self.compile_to_ir("""
            int main(void) {
                int i = 0;

                while (i < 3) {
                    int j = 0;

                    while (j < 3) {
                        break;
                    }

                    i = i + 1;
                }

                return i;
            }
        """)

        self.assertIn("while_end_2", output)
        self.assertRegex(output, r"jump while_end_\d+")


if __name__ == "__main__":
    unittest.main()
