import argparse
import sys
from dataclasses import fields, is_dataclass
from pathlib import Path

from lexer import tokenize, LexerError
from parser import parse, ParserError
from semantic import analyze, SemanticError
from ir_generator import generate_ir
from codegen import (
    BackendError,
    write_backend_ir,
    compile_to_assembly,
)


def create_argument_parser():
    parser = argparse.ArgumentParser(
        prog="cminorcc",
        description="C Minor Compiler",
    )

    parser.add_argument(
        "source",
        type=Path,
        nargs="?",
        help="Path to the C Minor source file",
    )

    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        help="Output file path",
    )

    parser.add_argument(
        "--backend",
        choices=["llvm"],
        default="llvm",
        help="Select the code generation backend",
    )

    parser.add_argument(
        "--check",
        action="store_true",
        help="Run lexical, syntax and semantic validation",
    )

    parser.add_argument(
        "--dump-tokens",
        action="store_true",
        help="Display the lexer token list",
    )

    parser.add_argument(
        "--dump-ast",
        action="store_true",
        help="Display the abstract syntax tree",
    )

    parser.add_argument(
        "--dump-symbols",
        action="store_true",
        help="Display the semantic symbol table",
    )

    parser.add_argument(
        "--dump-ir",
        action="store_true",
        help="Display the student intermediate representation",
    )

    parser.add_argument(
        "--emit-backend-ir",
        action="store_true",
        help="Generate textual LLVM IR",
    )

    parser.add_argument(
        "--capabilities",
        action="store_true",
        help="Display compiler capabilities",
    )

    return parser


def format_ast(program):
    """Return a readable tree representation of an AST."""
    lines = []

    ignored_fields = {
        "line",
        "column",
        "inferred_type",
        "is_lvalue",
        "resolved_symbol",
    }

    def describe(node):
        name = type(node).__name__

        if name == "FunctionDecl":
            return f"{name}: {node.return_type} {node.name}"
        if name == "Parameter":
            return f"{name}: {node.type_name} {node.name}"
        if name == "VarDecl":
            return f"{name}: {node.type_name} {node.name}"
        if name == "IntegerLiteral":
            return f"{name}: {node.value}"
        if name == "Variable":
            return f"{name}: {node.name}"
        if name == "BinaryExpr":
            return f"{name}: {node.operator}"
        if name == "UnaryExpr":
            return f"{name}: {node.operator}"
        if name == "CallExpr":
            return f"{name}: {node.function_name}"

        return name

    def visit(value, depth=0):
        if value is None:
            return

        prefix = "  " * depth

        if isinstance(value, list):
            for item in value:
                visit(item, depth)
            return

        if is_dataclass(value):
            lines.append(prefix + describe(value))

            for field in fields(value):
                if field.name in ignored_fields:
                    continue

                child = getattr(value, field.name)

                if child is not None:
                    visit(child, depth + 1)

    visit(program)
    return "\n".join(lines)


def compile_frontend(source_path):
    source = source_path.read_text(encoding="utf-8")

    # Stage 1: Lexical Analysis
    tokens = tokenize(source)

    # Stage 2: Syntax Analysis
    ast = parse(tokens)

    # Stage 3: Semantic Analysis
    symbol_table = analyze(ast)

    return ast, symbol_table, tokens


def display_capabilities(backend):
    print("C Minor Compiler Capabilities")
    print("--------------------------------")
    print(f"Selected backend: {backend}")
    print("Supported backends: llvm")
    print("Backend intermediate representation: LLVM IR (.ll)")
    print("Assembly output: x86_64 Linux (.s)")
    print("LLVM backend tool: llc")
    print("Runtime library: None")
    print("Source extensions: .cm, .c")


def main():
    argument_parser = create_argument_parser()
    args = argument_parser.parse_args()

    if args.capabilities:
        display_capabilities(args.backend)
        return 0

    if args.source is None:
        argument_parser.error(
            "a source file is required unless --capabilities is used"
        )

    if not args.source.is_file():
        print(
            f"error: source file not found: {args.source}",
            file=sys.stderr,
        )
        return 1

    if args.source.suffix.lower() not in {".cm", ".c"}:
        print(
            "error: source file must have a .cm or .c extension",
            file=sys.stderr,
        )
        return 1

    try:
        ast, symbol_table, tokens = compile_frontend(args.source)

        if args.dump_tokens:
            print("TOKEN LIST")
            for token in tokens:
                print(token)

        if args.dump_ast:
            print("ABSTRACT SYNTAX TREE")
            print(format_ast(ast))

        if args.dump_ir:
            ir_module = generate_ir(ast)
            print(ir_module.format())

        if args.check:
            print("Compilation check successful.")
            print("Lexical analysis: PASS")
            print("Syntax analysis: PASS")
            print("Semantic analysis: PASS")

        if args.dump_symbols:
            print(symbol_table.dump())

        if args.emit_backend_ir:
            output_path = args.output or args.source.with_suffix(".ll")
            write_backend_ir(ast, output_path)
            print(f"LLVM IR generated: {output_path}")

        elif not (
            args.check
            or args.dump_tokens
            or args.dump_ast
            or args.dump_symbols
            or args.dump_ir
        ):
            output_path = args.output or args.source.with_suffix(".s")
            compile_to_assembly(ast, output_path)
            print(f"Compilation successful: {output_path}")

        return 0

    except (LexerError, ParserError, SemanticError) as error:
        print(f"Compilation failed: {error}", file=sys.stderr)
        return 1

    except BackendError as error:
        print(f"Backend compilation failed: {error}", file=sys.stderr)
        return 1

    except (OSError, UnicodeError) as error:
        print(f"File error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
