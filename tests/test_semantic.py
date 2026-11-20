import unittest

from lexer import tokenize
from parser import parse
from semantic import analyze, SemanticError


def check(source):
    tokens = tokenize(source)
    program = parse(tokens)
    return analyze(program)


class TestSemantic(unittest.TestCase):

    def test_valid_int_function(self):
        source = """
        int main(void) {
            int x = 10;
            return x;
        }
        """
        check(source)

    def test_valid_void_function(self):
        source = """
        void display(void) {
            return;
        }

        int main(void) {
            display();
            return 0;
        }
        """
        check(source)

    def test_void_call_used_as_value(self):
        source = """
        void display(void) {
            return;
        }

        int main(void) {
            int x = display();
            return 0;
        }
        """
        with self.assertRaises(SemanticError):
            check(source)

    def test_wrong_argument_count(self):
        source = """
        int add(int a, int b) {
            return a + b;
        }

        int main(void) {
            return add(1);
        }
        """
        with self.assertRaises(SemanticError):
            check(source)

    def test_correct_function_arguments(self):
        source = """
        int add(int a, int b) {
            return a + b;
        }

        int main(void) {
            return add(10, 20);
        }
        """
        check(source)

    def test_int_function_without_final_return(self):
        source = """
        int main(void) {
            int x = 10;
        }
        """
        with self.assertRaises(SemanticError):
            check(source)

    def test_void_function_cannot_return_value(self):
        source = """
        void display(void) {
            return 10;
        }

        int main(void) {
            return 0;
        }
        """
        with self.assertRaises(SemanticError):
            check(source)

    def test_int_function_cannot_use_empty_return(self):
        source = """
        int main(void) {
            return;
        }
        """
        with self.assertRaises(SemanticError):
            check(source)

    def test_void_condition_rejected(self):
        source = """
        void display(void) {
            return;
        }

        int main(void) {
            if (display()) {
                return 1;
            }
            return 0;
        }
        """
        with self.assertRaises(SemanticError):
            check(source)

    def test_assignment_to_undeclared_variable(self):
        source = """
        int main(void) {
            x = 10;
            return 0;
        }
        """
        with self.assertRaises(SemanticError):
            check(source)

    def test_void_function_call_as_expression_statement(self):
        source = """
        void display(void) {
            return;
        }

        int main(void) {
            display();
            return 0;
        }
        """
        check(source)

    def test_nested_void_call_in_binary_expression(self):
        source = """
        void display(void) {
            return;
        }

        int main(void) {
            return display() + 1;
        }
        """
        with self.assertRaises(SemanticError):
            check(source)


if __name__ == "__main__":
    unittest.main()
