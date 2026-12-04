import argparse
import importlib.metadata
import platform
import re
import shutil
import subprocess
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
    resolve_llc,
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

    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {get_compiler_version()}",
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


def validate_source_limits(source):
    source_size = len(source.encode("utf-8"))

    if source_size > 32 * 1024:
        raise LexerError(
            "LIMIT_ERROR: source size exceeds the 32 KiB limit"
        )

    for line_number, line in enumerate(source.splitlines(), start=1):
        if len(line) > 2048:
            raise LexerError(
                "LIMIT_ERROR: source line "
                f"{line_number} exceeds 2048 characters"
            )


def compile_frontend(source_path):
    source = source_path.read_text(encoding="utf-8")

    validate_source_limits(source)

    # Stage 1: Lexical Analysis
    tokens = tokenize(source)

    # Stage 2: Syntax Analysis
    ast = parse(tokens)

    # Stage 3: Semantic Analysis
    symbol_table = analyze(ast)

    return ast, symbol_table, tokens


def get_compiler_version():
    """Return the installed compiler package version."""
    try:
        return importlib.metadata.version("c-minor-compiler")
    except importlib.metadata.PackageNotFoundError:
        return "0.1.0"


def get_tool_version(command, arguments):
    """Safely retrieve a tool version."""
    try:
        result = subprocess.run(
            [command, *arguments],
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        )
        if result.returncode == 0:
            output = result.stdout.strip() or result.stderr.strip()
            if not output:
                return "Version unavailable"

            lines = output.splitlines()
            for line in lines:
                if "LLVM version" in line:
                    return line.strip()
            return lines[0].strip()
        return "Version unavailable"
    except (OSError, subprocess.TimeoutExpired):
        return "Not available"


def display_capabilities(backend):
    print("C Minor Compiler Capabilities")
    print("--------------------------------")
    print(f"Compiler version: {get_compiler_version()}")
    print("C Minor language specification: SRS 1.0")
    print(f"Python version: {platform.python_version()}")
    print(f"Selected backend: {backend}")
    print("Supported backends: llvm")
    print("Backend intermediate representation: LLVM IR (.ll)")
    print("Target triple: x86_64-pc-linux-gnu")
    print("Target architecture: x86-64")
    print("Target operating system: Linux")
    print("Calling convention / ABI: System V AMD64")
    print("Assembly output: x86_64 Linux (.s)")
    print("Object format: ELF")
    print("Native assembler/linker: GNU toolchain via GCC")

    try:
        llc_path = resolve_llc()
        llc_version = get_tool_version(llc_path, ["--version"])
    except BackendError:
        llc_version = "Not available"

    gcc_path = shutil.which("gcc")
    gcc_version = (
        get_tool_version(gcc_path, ["--version"])
        if gcc_path else "Not available"
    )

    print(f"LLVM llc version: {llc_version}")
    print(f"GCC version: {gcc_version}")
    print("Runtime library: None")
    print("Accepted source extensions: .cm, .c")
    print("Accepted source form: C Minor language subset")
    print("C preprocessing: Disabled")
    print("Optional language extensions: None")

    print("Resource limits (SRS NFR-002):")
    print("  Source size: 32 KiB (enforced)")
    print("  Token count: 4000 (enforced)")
    print("  Block nesting: 16 levels (enforced)")
    print("  Expression nesting: 16 levels (enforced)")
    print("  User-defined functions: 32 (enforced)")
    print("  Parameters per function: 6 (enforced)")
    print("  Local declarations per block: 64 (enforced)")
    print("  Source line length: 2048 characters (enforced)")



def format_diagnostic(error, source_path, category):
    """Format compiler errors with stable diagnostic metadata."""
    message = str(error)
    location = re.search(
        r"line (\d+), column (\d+)",
        message,
        re.IGNORECASE,
    )

    if category == "SEMANTIC_ERROR":
        lower = message.lower()
        if any(word in lower for word in ("undeclared", "not declared", "undefined")):
            category = "NAME_ERROR"
        elif any(word in lower for word in (
            "argument", "parameter", "function call", "called",
            "declared before use",
        )):
            category = "CALL_ERROR"
        elif "return" in lower:
            category = "RETURN_ERROR"
        elif any(word in lower for word in ("break", "continue", "loop")):
            category = "CONTROL_FLOW_ERROR"
        elif any(word in lower for word in ("requires an int", "type", "void")):
            category = "TYPE_ERROR"
        else:
            category = "SEMANTIC_ERROR"

    if message.startswith("UNSUPPORTED_PREPROCESSING_DIRECTIVE"):
        category = "UNSUPPORTED_PREPROCESSING_DIRECTIVE"
    elif message.startswith("UNSUPPORTED_LINE_SPLICING"):
        category = "UNSUPPORTED_LINE_SPLICING"
    elif message.startswith("LIMIT_ERROR"):
        category = "LIMIT_ERROR"

    fields = [
        f"code={category}",
        "severity=error",
        f"file={source_path}",
    ]

    if location:
        fields.extend([
            f"line={location.group(1)}",
            f"column={location.group(2)}",
        ])
    if location:
        message = re.sub(
            r" at line \d+, column \d+$",
            "",
            message,
            flags=re.IGNORECASE,
        )
    return f"ERROR [{', '.join(fields)}]: {message}"


def main():
    argument_parser = create_argument_parser()
    args = argument_parser.parse_args()

    dump_requested = any((
        args.dump_tokens,
        args.dump_ast,
        args.dump_symbols,
        args.dump_ir,
        args.emit_backend_ir,
    ))

    if args.check and dump_requested:
        argument_parser.error(
            "--check cannot be combined with dump or backend-IR output options"
        )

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

    except LexerError as error:
        print(
            "Compilation failed: "
            + format_diagnostic(error, args.source, "LEXICAL_ERROR"),
            file=sys.stderr,
        )
        return 1

    except ParserError as error:
        print(
            "Compilation failed: "
            + format_diagnostic(error, args.source, "SYNTAX_ERROR"),
            file=sys.stderr,
        )
        return 1

    except SemanticError as error:
        print(
            "Compilation failed: "
            + format_diagnostic(error, args.source, "SEMANTIC_ERROR"),
            file=sys.stderr,
        )
        return 1

    except BackendError as error:
        print(
            "Backend compilation failed: "
            + format_diagnostic(error, args.source, "BACKEND_ERROR"),
            file=sys.stderr,
        )
        return 1

    except (OSError, UnicodeError) as error:
        print(
            "File error: "
            + format_diagnostic(error, args.source, "IO_ERROR"),
            file=sys.stderr,
        )
        return 1


if __name__ == "__main__":
    sys.exit(main())
