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


    def test_4000_tokens_accepted(self):
        tokens = tokenize(" ".join(["x"] * 4000))
        self.assertEqual(len(tokens) - 1, 4000)

    def test_4001_tokens_rejected(self):
        with self.assertRaisesRegex(LexerError, "LIMIT_ERROR.*4000"):
            tokenize(" ".join(["x"] * 4001))

    def test_eof_token(self):
        tokens = tokenize("int")
        self.assertEqual(tokens[-1].type, TokenType.EOF)


    def test_hash_preprocessor_directive_rejected(self):
        with self.assertRaisesRegex(
            LexerError, "UNSUPPORTED_PREPROCESSING_DIRECTIVE"
        ):
            tokenize("#include <stdio.h>")

    def test_percent_colon_directive_rejected(self):
        with self.assertRaisesRegex(
            LexerError, "UNSUPPORTED_PREPROCESSING_DIRECTIVE"
        ):
            tokenize("%:define VALUE 10")

    def test_directive_after_whitespace_and_comment_rejected(self):
        with self.assertRaisesRegex(
            LexerError, "UNSUPPORTED_PREPROCESSING_DIRECTIVE"
        ):
            tokenize("  /* comment */ #define VALUE 10")

    def test_line_splicing_lf_rejected(self):
        source = "int main(void) {" + chr(92) + "\nreturn 0; }"
        with self.assertRaisesRegex(
            LexerError, "UNSUPPORTED_LINE_SPLICING"
        ):
            tokenize(source)

    def test_line_splicing_crlf_rejected(self):
        source = "int main(void) {" + chr(92) + "\r\nreturn 0; }"
        with self.assertRaisesRegex(
            LexerError, "UNSUPPORTED_LINE_SPLICING"
        ):
            tokenize(source)

    def test_non_ascii_character_rejected(self):
        with self.assertRaisesRegex(LexerError, "Unexpected character"):
            tokenize("int café;")

    def test_hash_after_code_is_not_a_directive(self):
        with self.assertRaisesRegex(LexerError, "Unexpected character"):
            tokenize("int x; #define VALUE 10")


if __name__ == "__main__":
    unittest.main()
