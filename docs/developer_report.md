# C Minor Compiler — Developer Report

**SRS baseline:** Version 1.0, 9 October 2026  
**Implementation:** Python  
**Target platform:** Linux x86-64  
**Native backend:** LLVM (`llc`)

## 1. Project Overview

C Minor Compiler is a compiler for a restricted C-like teaching language. It reads `.cm` or `.c` source files and translates valid programs into x86-64 assembly.

The compilation pipeline consists of:

1. Source loading and validation
2. Lexical analysis
3. Parsing and AST construction
4. Semantic analysis
5. Student intermediate representation (IR) generation
6. LLVM textual IR generation
7. Native assembly generation

GCC is used to assemble and link generated assembly. It is not used as the C Minor frontend.

## 2. Source Code Organization

| File | Responsibility |
|---|---|
| `src/main.py` | CLI, pipeline orchestration, output modes and diagnostics |
| `src/lexer.py` | Character scanning, tokenization and lexical errors |
| `src/tokens.py` | Token definitions and representation |
| `src/parser.py` | Recursive-descent parser and AST construction |
| `src/ast_nodes.py` | Abstract syntax tree node definitions |
| `src/semantic.py` | Semantic checks, function declarations and scope analysis |
| `src/symbol_table.py` | Symbol and scope management |
| `src/ir.py` | Student IR instructions, blocks, functions and modules |
| `src/ir_generator.py` | AST-to-student-IR translation |
| `src/llvm_generator.py` | Student-IR-to-LLVM-IR translation |
| `src/codegen.py` | LLVM backend invocation and assembly output |
| `tests/` | Automated compiler tests |
| `examples/` | Valid and invalid sample programs |
| `docs/requirements_traceability.md` | SRS requirement groups and recorded evidence |

## 3. Lexical Analysis

The lexer scans source characters and produces tokens with source locations. It recognizes supported keywords, identifiers, integer literals, punctuation and operators.

It handles whitespace, line comments and block comments. Unsupported directives, unsupported lexical forms and invalid characters are reported as errors. The lexer implementation is in `src/lexer.py`; token definitions are in `src/tokens.py`.

## 4. Parsing and AST

The parser is a hand-written recursive-descent parser. Expression parsing is separated into precedence levels, including assignment, logical, equality, relational, additive, multiplicative, unary and primary expressions.

The AST represents functions, parameters, blocks, declarations, statements and expressions. AST classes are in `src/ast_nodes.py`; parsing logic is in `src/parser.py`.

Source-span attributes record offsets and line/column positions. The CLI provides an AST dump for inspection.

## 5. Semantic Analysis

Semantic analysis is implemented in `src/semantic.py`, supported by `src/symbol_table.py`.

The analyzer checks function declarations, definitions, variable declarations, scope rules, identifier resolution, expression types, function-call arguments, return statements and loop-control statements.

Function calls must follow a prior declaration or definition. Recursive calls are supported. Mutual recursion requires suitable prior prototypes.

Semantic errors prevent successful backend generation.

## 6. Student Intermediate Representation

The student IR is a separate compiler representation, not the AST and not LLVM IR.

- `src/ir.py` defines instructions, basic blocks, functions and modules.
- `src/ir_generator.py` lowers AST constructs into the student IR.

The representation supports operations, temporaries, variables, calls, labels, branches and terminators. Control-flow lowering handles conditional branches, loops, break/continue and returns. Logical expressions use control flow to preserve short-circuit behavior.

Use `--dump-ir` to inspect this representation.

## 7. LLVM IR Generation

`src/llvm_generator.py` translates student IR into LLVM textual IR.

It emits LLVM integer types, arithmetic and comparison instructions, branches, function calls and returns. Comparison and logical results are converted to integer values where required by the language model.

Use `--emit-backend-ir` to inspect the generated LLVM IR. This output is distinct from the student IR.

## 8. Native Code Generation

`src/codegen.py` invokes LLVM `llc` to generate x86-64 assembly.

External programs are invoked using structured argument lists. Assembly is written through a temporary file and replaced only after successful backend completion. Backend failures are reported.

GCC is used to assemble generated assembly and link object files into an executable.

## 9. Command-Line Interface

The CLI is implemented in `src/main.py`. Available options include:

- Normal compilation
- `--check`
- `--dump-tokens`
- `--dump-ast`
- `--dump-symbols`
- `--dump-ir`
- `--emit-backend-ir`
- `--capabilities`
- `--backend=llvm`
- `--help`
- `--version`

LLVM is the selected backend. QBE is not presented as a supported backend.

## 10. Diagnostics

The compiler reports lexical, syntax, semantic, I/O and backend failures through the CLI. Formatted diagnostics can include category, severity, source filename and source location.

Diagnostic formatting is implemented in `src/main.py`; frontend errors originate in the lexer, parser and semantic analyzer, while backend errors originate in `src/codegen.py`.

The diagnostic implementation still needs to be assessed against every individual SRS diagnostic requirement. Formatted output alone does not establish complete diagnostic compliance.

## 11. Testing and Verification

The test suite is organized by compiler stage:

- `tests/test_lexer.py`
- `tests/test_parser.py`
- `tests/test_semantic.py`
- `tests/test_semantic_extra.py`
- `tests/test_ir.py`
- `tests/test_ir_generator.py`
- `tests/test_llvm_generator.py`
- `tests/test_cli.py`
- `tests/test_malformed_inputs.py`

Latest recorded full test run:

**233 passed, 5 subtests passed in 6.76 seconds.**

A 100-case malformed-input corpus is recorded. Additional semantic and CLI evidence is documented in `docs/requirements_traceability.md`.

Passing tests do not automatically prove that every compulsory SRS requirement is satisfied. Requirements without individual evidence must remain unverified.

## 12. Known Verification Limitations

1. The traceability register is grouped by requirement area and is not yet a complete per-ID expected/observed/evidence ledger.
2. Not every compulsory language, expression, statement, backend and diagnostic requirement has an individual acceptance test recorded.
3. AST source-span evidence includes a manual smoke test; exhaustive coverage for every AST node has not been established.
4. The malformed-input corpus does not independently prove every CLI diagnostic and backend property.
5. A student walkthrough and explanation of each component are still necessary for the project demonstration.

These limitations are stated explicitly rather than marking unverified requirements as complete.
