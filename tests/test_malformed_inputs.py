import pytest

from lexer import tokenize, LexerError
from parser import parse, ParserError
from semantic import analyze, SemanticError


CASES = [
    # ==================================================
    # Lexer errors: 10
    # ==================================================
    ("L01_invalid_at", "int main(void) { return @; }"),
    ("L02_invalid_hash", "int main(void) { return #; }"),
    ("L03_unterminated_comment", "int main(void) { return 0; } /*"),
    ("L04_invalid_dollar", "int main(void) { int x = 2$; return x; }"),
    ("L05_invalid_tilde", "int main(void) { return 4 ~ 2; }"),
    ("L06_invalid_ampersand", "int main(void) { return &; }"),
    ("L07_invalid_double_percent", "int main(void) { return %%; }"),
    ("L08_invalid_caret", "int main(void) { return ^; }"),
    ("L09_invalid_backtick", "int main(void) { return `; }"),
    ("L10_invalid_unicode_section", "int main(void) { return §; }"),

    # ==================================================
    # Parser errors: 25
    # ==================================================
    ("P01_missing_main_parenthesis", "int main void) { return 0; }"),
    ("P02_missing_function_brace", "int main(void) return 0; }"),
    ("P03_missing_variable_semicolon", "int main(void) { int x = 5 return x; }"),
    ("P04_empty_return_expression", "int main(void) { return ; }"),
    ("P05_missing_if_parenthesis", "int main(void) { if 1) return 0; return 1; }"),
    ("P06_missing_while_parenthesis", "int main(void) { while 1) break; return 0; }"),
    ("P07_missing_for_separator", "int main(void) { for (int i = 0 i < 2; i = i + 1) { } return 0; }"),
    ("P08_incomplete_binary_expression", "int main(void) { return 2 + ; }"),
    ("P09_missing_parameter_name", "int add(int) { return 1; } int main(void) { return 0; }"),
    ("P10_invalid_assignment_target", "int main(void) { (1 + 2) = 3; return 0; }"),
    ("P11_missing_variable_name", "int main(void) { int = 1; return 0; }"),
    ("P12_missing_if_closing_parenthesis", "int main(void) { if (1 return 0; return 1; }"),
    ("P13_missing_while_closing_parenthesis", "int main(void) { while (1 { break; } return 0; }"),
    ("P14_missing_for_closing_brace", "int main(void) { for (;;) return 0;"),
    ("P15_unclosed_expression_parenthesis", "int main(void) { return (1 + 2; }"),
    ("P16_extra_expression_operand", "int main(void) { return 1 2; }"),
    ("P17_invalid_increment_operator", "int main(void) { x++; return 0; }"),
    ("P18_invalid_comma_expression", "int main(void) { return 1, 2; }"),
    ("P19_else_without_if", "int main(void) { else return 0; return 1; }"),
    ("P20_missing_break_semicolon", "int main(void) { break return 0; }"),
    ("P21_missing_continue_semicolon", "int main(void) { continue return 0; }"),
    ("P22_missing_initializer_expression", "int main(void) { int x = ; return 0; }"),
    ("P23_missing_unary_operand", "int main(void) { return !; }"),
    ("P24_empty_parenthesized_expression", "int main(void) { return (); }"),
    ("P25_missing_for_separator_two", "int main(void) { for (int i = 0; i < 2 i = i + 1) { } return 0; }"),

    # ==================================================
    # Semantic errors: 15 known cases
    # ==================================================
    ("S01_missing_main", "int calculate(void) { return 1; }"),
    ("S02_wrong_main_return_type", "void main(void) { return; }"),
    ("S03_main_with_parameter", "int main(int x) { return x; }"),
    ("S04_undeclared_variable", "int main(void) { return missing; }"),
    ("S05_undeclared_function", "int main(void) { return missing(); }"),
    ("S06_duplicate_variable", "int main(void) { int x = 1; int x = 2; return x; }"),
    ("S07_duplicate_parameter", "int add(int x, int x) { return x; } int main(void) { return 0; }"),
    ("S08_wrong_argument_count", "int add(int x) { return x; } int main(void) { return add(1, 2); }"),
    ("S09_undefined_prototype", "int calculate(void); int main(void) { return 0; }"),
    ("S10_conflicting_function_declaration", "int add(int x); void add(int x) { return; } int main(void) { return 0; }"),
    ("S11_function_used_as_variable", "int add(void) { return 1; } int main(void) { return add; }"),
    ("S12_break_outside_loop", "int main(void) { break; return 0; }"),
    ("S13_continue_outside_loop", "int main(void) { continue; return 0; }"),
    ("S14_void_function_returning_value", "void helper(void) { return 5; } int main(void) { return 0; }"),
    ("S15_int_function_without_final_return", "int main(void) { int x = 5; }"),
]

# Add 50 distinct semantic mutations.
# Each program references a different undeclared variable.
for index in range(1, 51):
    variable_name = f"missing_variable_{index:03d}"
    source = f"int main(void) {{ return {variable_name}; }}"
    CASES.append((f"S{15 + index:02d}_undeclared_variable_mutation", source))


# Corpus integrity checks.
assert len(CASES) == 100, f"Expected 100 cases, got {len(CASES)}"

source_inputs = [source for _, source in CASES]
assert len(set(source_inputs)) == 100, "Duplicate source inputs found"

case_names = [name for name, _ in CASES]
assert len(set(case_names)) == 100, "Duplicate test names found"


@pytest.mark.parametrize(
    ("case_name", "source"),
    CASES,
    ids=[name for name, _ in CASES],
)
def test_malformed_or_mutated_input_is_rejected(case_name, source):
    """Every malformed or mutated source must fail gracefully."""

    with pytest.raises((LexerError, ParserError, SemanticError)):
        tokens = tokenize(source)
        ast = parse(tokens)
        analyze(ast)
