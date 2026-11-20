import unittest

from lexer import tokenize, LexerError
from tokens import TokenType


class TestLexer(unittest.TestCase):

    def test_keywords(self):
        tokens = tokenize("int void if else while for return")
        expected = [
            TokenType.INT,
            TokenType.VOID,
            TokenType.IF,
            TokenType.ELSE,
            TokenType.WHILE,
            TokenType.FOR,
            TokenType.RETURN,
        ]
        self.assertEqual([t.type for t in tokens[:-1]], expected)

    def test_identifier_and_integer(self):
        tokens = tokenize("counter 123")
        expected = [
            TokenType.IDENTIFIER,
            TokenType.INTEGER_LITERAL,
        ]
        self.assertEqual([t.type for t in tokens[:-1]], expected)

    def test_two_character_operators(self):
        tokens = tokenize(">= <= == != && ||")
        expected = [
            TokenType.GTE,
            TokenType.LTE,
            TokenType.EQ,
            TokenType.NEQ,
            TokenType.AND_AND,
            TokenType.OR_OR,
        ]
        self.assertEqual([t.type for t in tokens[:-1]], expected)

    def test_single_character_operators(self):
        tokens = tokenize("+ - * / % < > ! =")
        expected = [
            TokenType.PLUS,
            TokenType.MINUS,
            TokenType.STAR,
            TokenType.SLASH,
            TokenType.PERCENT,
            TokenType.LT,
            TokenType.GT,
            TokenType.BANG,
            TokenType.ASSIGN,
        ]
        self.assertEqual([t.type for t in tokens[:-1]], expected)

    def test_punctuation(self):
        tokens = tokenize("( ) { } , ;")
        expected = [
            TokenType.LPAREN,
            TokenType.RPAREN,
            TokenType.LBRACE,
            TokenType.RBRACE,
            TokenType.COMMA,
            TokenType.SEMICOLON,
        ]
        self.assertEqual([t.type for t in tokens[:-1]], expected)

    def test_line_comment(self):
        tokens = tokenize("int x; // this is a comment\nreturn x;")
        expected = [
            TokenType.INT,
            TokenType.IDENTIFIER,
            TokenType.SEMICOLON,
            TokenType.RETURN,
            TokenType.IDENTIFIER,
            TokenType.SEMICOLON,
        ]
        self.assertEqual([t.type for t in tokens[:-1]], expected)

    def test_block_comment(self):
        tokens = tokenize("/* comment */ int x;")
        expected = [
            TokenType.INT,
            TokenType.IDENTIFIER,
            TokenType.SEMICOLON,
        ]
        self.assertEqual([t.type for t in tokens[:-1]], expected)

    def test_invalid_character(self):
        with self.assertRaises(LexerError):
            tokenize("int x = @;")

    def test_unterminated_block_comment(self):
        with self.assertRaises(LexerError):
            tokenize("/* unfinished comment")

    def test_eof_token(self):
        tokens = tokenize("int")
        self.assertEqual(tokens[-1].type, TokenType.EOF)


if __name__ == "__main__":
    unittest.main()
