import unittest

from lexer import tokenize
from parser import parse
from semantic import analyze, SemanticError


def check(source):
    return analyze(parse(tokenize(source)))


class TestSemanticExtra(unittest.TestCase):

    def test_void_function_as_unary_operand(self):
        source = """
        void f(void) { return; }
        int main(void) { return -f(); }
        """
        with self.assertRaises(SemanticError):
            check(source)

    def test_void_function_as_function_argument(self):
        source = """
        void f(void) { return; }
        int add(int x) { return x; }
        int main(void) { return add(f()); }
        """
        with self.assertRaises(SemanticError):
            check(source)

    def test_assignment_to_function_name(self):
        source = """
        int f(void) { return 1; }
        int main(void) {
            f = 10;
            return 0;
        }
        """
        with self.assertRaises(SemanticError):
            check(source)

    def test_void_function_in_while_condition(self):
        source = """
        void f(void) { return; }
        int main(void) {
            while (f()) { }
            return 0;
        }
        """
        with self.assertRaises(SemanticError):
            check(source)

    def test_void_function_in_for_condition(self):
        source = """
        void f(void) { return; }
        int main(void) {
            for (; f(); ) { }
            return 0;
        }
        """
        with self.assertRaises(SemanticError):
            check(source)

    def test_final_return_inside_nested_block_is_not_enough(self):
        source = """
        int main(void) {
            {
                return 0;
            }
        }
        """
        with self.assertRaises(SemanticError):
            check(source)

    def test_valid_forward_function_call(self):
        source = """
        int add(int a, int b);

        int main(void) {
            return add(2, 3);
        }

        int add(int a, int b) {
            return a + b;
        }
        """
        check(source)

    def test_function_call_without_prior_declaration_is_rejected(self):
        source = """
        int main(void) {
            return later();
        }

        int later(void) {
            return 0;
        }
        """
        with self.assertRaisesRegex(SemanticError, "declared before use"):
            check(source)

    def test_recursive_function_call_is_valid(self):
        source = """
        int factorial(int n) {
            if (n <= 1) return 1;
            return n * factorial(n - 1);
        }

        int main(void) {
            return factorial(5);
        }
        """
        check(source)

    def test_mutual_recursion_with_prior_prototypes_is_valid(self):
        source = """
        int even(int n);
        int odd(int n);

        int even(int n) {
            if (n == 0) return 1;
            return odd(n - 1);
        }

        int odd(int n) {
            if (n == 0) return 0;
            return even(n - 1);
        }

        int main(void) {
            return even(4);
        }
        """
        check(source)

    def test_break_outside_loop(self):
        source = """
        int main(void) {
            break;
            return 0;
        }
        """
        with self.assertRaises(SemanticError):
            check(source)


if __name__ == "__main__":
    unittest.main()
