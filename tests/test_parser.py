import unittest

from lexer import tokenize
from parser import parse, ParserError
from ast_nodes import (
    FunctionDecl,
    VarDecl,
    ReturnStmt,
    BinaryExpr,
    UnaryExpr,
    AssignmentExpr,
    CallExpr,
    IfStmt,
    WhileStmt,
    ForStmt,
    BreakStmt,
    ContinueStmt,
)


def parse_source(source):
    return parse(tokenize(source))


class TestParser(unittest.TestCase):

    def test_simple_function(self):
        ast = parse_source("""
            int main(void) {
                return 0;
            }
        """)

        self.assertEqual(len(ast.declarations), 1)
        self.assertEqual(ast.declarations[0].name, "main")

    def test_function_prototype(self):
        ast = parse_source("""
            int add(int a, int b);
            int main(void) {
                return 0;
            }
        """)

        prototype = ast.declarations[0]

        self.assertIsNone(prototype.body)
        self.assertEqual(prototype.name, "add")
        self.assertEqual(len(prototype.parameters), 2)

    def test_variable_declaration(self):
        ast = parse_source("""
            int main(void) {
                int number = 100;
                return number;
            }
        """)

        statement = ast.declarations[0].body.statements[0]

        self.assertIsInstance(statement, VarDecl)
        self.assertEqual(statement.name, "number")

    def test_operator_precedence(self):
        ast = parse_source("""
            int main(void) {
                return 10 + 20 * 3;
            }
        """)

        expression = ast.declarations[0].body.statements[0].expression

        self.assertIsInstance(expression, BinaryExpr)
        self.assertEqual(expression.operator, "+")

        self.assertIsInstance(expression.right, BinaryExpr)
        self.assertEqual(expression.right.operator, "*")

    def test_unary_expression(self):
        ast = parse_source("""
            int main(void) {
                return -10;
            }
        """)

        expression = ast.declarations[0].body.statements[0].expression

        self.assertIsInstance(expression, UnaryExpr)
        self.assertEqual(expression.operator, "-")

    def test_assignment_expression(self):
        ast = parse_source("""
            int main(void) {
                int a = 5;
                a = 10;
                return a;
            }
        """)

        expression = ast.declarations[0].body.statements[1].expression

        self.assertIsInstance(expression, AssignmentExpr)

    def test_function_call(self):
        ast = parse_source("""
            int add(int a, int b);

            int main(void) {
                return add(10, 20);
            }
        """)

        expression = ast.declarations[1].body.statements[0].expression

        self.assertIsInstance(expression, CallExpr)
        self.assertEqual(expression.function_name, "add")
        self.assertEqual(len(expression.arguments), 2)

    def test_control_statements(self):
        ast = parse_source("""
            int main(void) {
                int a = 5;

                if (a > 0) {
                    a = a - 1;
                } else {
                    a = 0;
                }

                while (a > 0) {
                    a = a - 1;
                }

                return a;
            }
        """)

        statements = ast.declarations[0].body.statements

        self.assertIsInstance(statements[1], IfStmt)
        self.assertIsInstance(statements[2], WhileStmt)

    def test_for_loop(self):
        ast = parse_source("""
            int main(void) {
                int i = 0;

                for (i = 0; i < 10; i = i + 1) {
                    continue;
                }

                return i;
            }
        """)

        loop = ast.declarations[0].body.statements[1]

        self.assertIsInstance(loop, ForStmt)
        self.assertIsInstance(
            loop.body.statements[0],
            ContinueStmt
        )

    def test_break_statement(self):
        ast = parse_source("""
            int main(void) {
                while (1) {
                    break;
                }
                return 0;
            }
        """)

        loop = ast.declarations[0].body.statements[0]

        self.assertIsInstance(
            loop.body.statements[0],
            BreakStmt
        )

    def test_invalid_assignment_target(self):
        with self.assertRaises(ParserError):
            parse_source("""
                int main(void) {
                    10 = 20;
                    return 0;
                }
            """)

    def test_missing_semicolon(self):
        with self.assertRaises(ParserError):
            parse_source("""
                int main(void) {
                    return 10
                }
            """)

    def test_missing_closing_brace(self):
        with self.assertRaises(ParserError):
            parse_source("""
                int main(void) {
                    return 0;
            """)

    def test_invalid_parameter_type(self):
        with self.assertRaises(ParserError):
            parse_source("""
                int add(void x);
                int main(void) {
                    return 0;
                }
            """)


    def test_logical_operator_precedence(self):
        ast = parse_source("""
            int main(void) {
                return 1 || 2 && 3;
            }
        """)

        expression = ast.declarations[0].body.statements[0].expression

        self.assertEqual(expression.operator, "||")
        self.assertEqual(expression.right.operator, "&&")

    def test_right_associative_assignment(self):
        ast = parse_source("""
            int main(void) {
                int a;
                int b;
                int c;
                return a = b = c;
            }
        """)

        expression = ast.declarations[0].body.statements[3].expression

        self.assertIsInstance(expression, AssignmentExpr)
        self.assertIsInstance(expression.value, AssignmentExpr)

    def test_nested_function_calls(self):
        ast = parse_source("""
            int add(int a, int b);

            int main(void) {
                return add(1, add(2, 3));
            }
        """)

        expression = ast.declarations[1].body.statements[0].expression

        self.assertIsInstance(expression, CallExpr)
        self.assertIsInstance(expression.arguments[1], CallExpr)

    def test_empty_for_loop_sections(self):
        ast = parse_source("""
            int main(void) {
                for (;;) {
                    break;
                }
                return 0;
            }
        """)

        loop = ast.declarations[0].body.statements[0]

        self.assertIsInstance(loop, ForStmt)
        self.assertIsNone(loop.initializer)
        self.assertIsNone(loop.condition)
        self.assertIsNone(loop.update)

    def test_six_parameters_accepted(self):
        parse_source("""
            int test(int a, int b, int c, int d, int e, int f);

            int main(void) {
                return 0;
            }
        """)

    def test_seven_parameters_rejected(self):
        with self.assertRaises(ParserError):
            parse_source("""
                int test(int a, int b, int c, int d, int e, int f, int g);

                int main(void) {
                    return 0;
                }
            """)


if __name__ == "__main__":
    unittest.main()
