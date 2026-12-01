import argparse
import sys
from pathlib import Path

from lexer import tokenize, LexerError
from parser import parse, ParserError
from semantic import analyze, SemanticError
from ir_generator import generate_ir

def create_argument_parser():
    parser = argparse.ArgumentParser(
        prog="cminor",
        description="C Minor Compiler - Frontend",
    )

    parser.add_argument(
        "source",
        type=Path,
        help="Path to the C Minor source file",
    )

    parser.add_argument(
        "--check",
        action="store_true",
        help="Run lexical, syntax and semantic validation",
    )

    parser.add_argument(
        "--dump-symbols",
        action="store_true",
        help="Display the semantic symbol table",
    )

    parser.add_argument(
        "--dump-ir",
        action="store_true",
        help="Display the generated intermediate representation",
    )
    return parser


def compile_frontend(source_path):
    source = source_path.read_text(encoding="utf-8")

    # Stage 1: Lexical Analysis
    tokens = tokenize(source)

    # Stage 2: Syntax Analysis
    ast = parse(tokens)

    # Stage 3: Semantic Analysis
    symbol_table = analyze(ast)

    return symbol_table


def main():
    argument_parser = create_argument_parser()
    args = argument_parser.parse_args()

    if not args.check and not args.dump_symbols and not args.dump_ir:
        argument_parser.error(
            "Specify at least one action: "
            "--check, --dump-symbols or --dump-ir"
        )

    if not args.source.is_file():
        print(
            f"error: source file not found: {args.source}",
            file=sys.stderr,
        )
        return 1

    try:
        symbol_table = compile_frontend(args.source)
        if args.dump_ir:
            source = args.source.read_text(encoding="utf-8")
            ast = parse(tokenize(source))
            ir_module = generate_ir(ast)
            print(ir_module.format())

        if args.check:
            print("Compilation check successful.")
            print("Lexical analysis: PASS")
            print("Syntax analysis: PASS")
            print("Semantic analysis: PASS")

        if args.dump_symbols:
            print(symbol_table.dump())

        return 0

    except (LexerError, ParserError, SemanticError) as error:
        print(f"Compilation failed: {error}", file=sys.stderr)
        return 1

    except (OSError, UnicodeError) as error:
        print(f"File error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
