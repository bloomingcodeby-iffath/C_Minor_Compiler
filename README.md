# C Minor Compiler

A compiler for the C Minor programming language, implemented in Python with an LLVM-based code generation backend.

The compiler performs lexical analysis, syntax analysis, semantic analysis, generates a student-designed intermediate representation (IR), lowers it to textual LLVM IR, and uses LLVM `llc` to produce x86-64 Linux assembly.

---

## Table of Contents

1. [Project Overview](#project-overview)
2. [Features](#features)
3. [Compiler Architecture](#compiler-architecture)
4. [Project Structure](#project-structure)
5. [Requirements](#requirements)
6. [Installation](#installation)
7. [Usage](#usage)
8. [Example Program](#example-program)
9. [Supported Language Features](#supported-language-features)
10. [Command-Line Options](#command-line-options)
11. [Backend Information](#backend-information)
12. [Error Handling](#error-handling)
13. [Testing](#testing)
14. [Technologies Used](#technologies-used)
15. [Repository](#repository)
16. [Documentation](#documentation)

---

## Project Overview

C Minor Compiler is an educational compiler project that translates programs written in a restricted C-like programming language into executable machine-level programs through an LLVM-based backend.

The compiler implements its own frontend, including lexical analysis, parsing, semantic analysis, symbol table management, and student-designed intermediate representation generation.

The generated intermediate representation is translated into LLVM IR, which is then processed by LLVM's `llc` tool to produce x86-64 Linux assembly.

The generated assembly can subsequently be assembled and linked using GNU development tools such as GCC.

> **Important:** GCC is used only for assembling and linking generated assembly. It is not used to compile C Minor source programs.

---

## Features

- **Lexical Analysis:** Converts source code into a sequence of tokens.
- **Syntax Analysis:** Parses tokens and constructs an Abstract Syntax Tree (AST).
- **Semantic Analysis:** Performs declaration, type, scope, and function-related checks.
- **Symbol Table Management:** Maintains identifiers and scoped symbol information.
- **Student Intermediate Representation:** Generates an intermediate representation from the AST.
- **LLVM IR Generation:** Converts the student IR into textual LLVM IR.
- **LLVM Backend Integration:** Uses LLVM `llc` to generate x86-64 Linux assembly.
- **Command-Line Interface:** Provides compilation, validation, and intermediate-output inspection commands.
- **Error Handling:** Reports lexical, syntax, semantic, and backend compilation errors.
- **Automated Testing:** Includes tests for compiler components and malformed source inputs.

---

## Compiler Architecture

The compiler follows a multi-stage compilation pipeline:

```text
        C Minor Source Code
            (.cm / .c)
                 |
                 v
         Lexical Analysis
                 |
                 v
            Token Stream
                 |
                 v
          Syntax Analysis
                 |
                 v
      Abstract Syntax Tree (AST)
                 |
                 v
         Semantic Analysis
                 |
                 v
            Symbol Table
                 |
                 v
 Student Intermediate Representation
                 |
                 v
           LLVM IR (.ll)
                 |
                 v
         LLVM llc Backend
                 |
                 v
      x86-64 Assembly (.s)
                 |
                 v
     GNU Assembler / Linker
                 |
                 v
        Executable Program
```

### Compilation Stages

1. **Lexical Analysis:** Reads the source program and identifies keywords, identifiers, literals, operators, and punctuation.
2. **Syntax Analysis:** Checks grammatical structure and constructs the AST.
3. **Semantic Analysis:** Validates declarations, scopes, function usage, types, and other semantic constraints.
4. **Intermediate Representation Generation:** Converts the AST into the compiler's student-designed IR.
5. **LLVM IR Generation:** Lowers the student IR into textual LLVM IR.
6. **Backend Code Generation:** Invokes LLVM `llc` to generate x86-64 Linux assembly.
7. **Assembly and Linking:** GNU tools can assemble and link the generated assembly into an executable.

---

## Project Structure

```text
C_Minor_Compiler/
├── src/
│   ├── ast_nodes.py
│   ├── codegen.py
│   ├── ir.py
│   ├── ir_generator.py
│   ├── lexer.py
│   ├── llvm_generator.py
│   ├── main.py
│   ├── parser.py
│   ├── semantic.py
│   ├── symbol_table.py
│   └── tokens.py
├── tests/
│   ├── test_cli.py
│   ├── test_ir.py
│   ├── test_ir_generator.py
│   ├── test_lexer.py
│   ├── test_llvm_generator.py
│   ├── test_malformed_inputs.py
│   ├── test_parser.py
│   ├── test_semantic.py
│   └── test_semantic_extra.py
├── examples/
│   ├── hello.cm
│   └── invalid.cm
├── docs/
├── pyproject.toml
├── requirements.txt
└── README.md
```

### Directory Description

| Path | Description |
|---|---|
| `src/` | Compiler implementation |
| `src/lexer.py` | Lexical analysis |
| `src/parser.py` | Syntax analysis and AST construction |
| `src/ast_nodes.py` | AST node definitions |
| `src/semantic.py` | Semantic validation |
| `src/symbol_table.py` | Symbol table and scope management |
| `src/ir.py` | Student intermediate representation |
| `src/ir_generator.py` | AST-to-IR generation |
| `src/llvm_generator.py` | LLVM IR generation |
| `src/codegen.py` | Backend integration and assembly generation |
| `src/main.py` | Command-line interface |
| `tests/` | Automated test suite |
| `examples/` | Sample C Minor programs |
| `docs/` | Project documentation |

---

## Requirements

The following tools are required:

- Python 3.10 or later
- LLVM with the `llc` command-line tool
- GCC or compatible GNU assembler and linker tools
- Linux x86-64 environment
- Git

Ubuntu under Windows Subsystem for Linux (WSL2) is a suitable development environment.

---

## Installation

### 1. Clone the Repository

```bash
git clone https://github.com/bloomingcodeby-iffath/C_Minor_Compiler.git
cd C_Minor_Compiler
```

### 2. Create a Virtual Environment

```bash
python3 -m venv ~/cminor-venv
source ~/cminor-venv/bin/activate
```

### 3. Upgrade pip

```bash
python -m pip install --upgrade pip
```

### 4. Install the Compiler

Install the project in editable mode:

```bash
python -m pip install -e .
```

After installation, the compiler can be invoked using:

```bash
cminorcc
```

### 5. Configure LLVM

Ensure that LLVM and its `llc` executable are installed.

If `llc` is available through `PATH`:

```bash
export LLVM_LLC="$(command -v llc)"
```

Alternatively, configure its full executable path:

```bash
export LLVM_LLC="/path/to/llvm/bin/llc"
```

Verify the backend configuration:

```bash
cminorcc --capabilities
```

### 6. Install Testing Dependency

To run the automated test suite:

```bash
python -m pip install pytest
```

---

## Usage

The compiler provides a command-line interface named `cminorcc`.

### Compile a Source Program

```bash
cminorcc examples/hello.cm
```

By default, the assembly output is generated alongside the input source file:

```text
examples/hello.s
```

### Specify an Output File

```bash
cminorcc examples/hello.cm -o output/hello.s
```

### Select the LLVM Backend

```bash
cminorcc examples/hello.cm --backend llvm
```

### Validate Without Generating Assembly

```bash
cminorcc examples/hello.cm --check
```

This performs lexical, syntax, and semantic validation without proceeding to assembly generation.

### Display Tokens

```bash
cminorcc examples/hello.cm --dump-tokens
```

### Display the Abstract Syntax Tree

```bash
cminorcc examples/hello.cm --dump-ast
```

### Display the Symbol Table

```bash
cminorcc examples/hello.cm --dump-symbols
```

### Display Student Intermediate Representation

```bash
cminorcc examples/hello.cm --dump-ir
```

### Generate LLVM IR

```bash
cminorcc examples/hello.cm --emit-backend-ir
```

### Display Compiler Capabilities

```bash
cminorcc --capabilities
```

### Display Help

```bash
cminorcc --help
```

---

## Example Program

The repository contains a valid example at `examples/hello.cm`.

### Source Code

```c
int main(void) {
    int x = 10;
    int y = 20;

    return x + y;
}
```

### Compile

```bash
cminorcc examples/hello.cm -o hello.s
```

### Assemble and Link

```bash
gcc hello.s -o hello
```

### Execute

```bash
./hello
```

### Check the Exit Status

```bash
echo $?
```

**Expected exit status:**

```text
30
```

The program returns the sum of `10` and `20`.

---

## Supported Language Features

The compiler implements a defined subset of C-like language constructs.

### Data Types

- `int`
- `void` (primarily for function return types)

### Function Support

- Function declarations and definitions
- Integer parameters
- Function calls
- Return statements

### Variables and Expressions

- Integer variable declarations
- Variable assignments
- Integer literals
- Variable references
- Unary expressions
- Binary expressions

### Operators

- Arithmetic operators
- Relational operators
- Equality operators
- Logical AND and OR
- Unary operators
- Assignment operator

### Control Flow

- `if`
- `if-else`
- `while`
- `for`
- `break`
- `continue`
- `return`

### Scope Management

- Function-level scopes
- Nested block scopes
- Local variable declarations
- Parameter declarations
- Scope-aware symbol lookup

### Important Language Restrictions

- A program must define `int main(void)`.
- Integer functions must contain an explicit final top-level `return` statement.
- Function parameters are limited to six integer parameters.
- Only the implemented C Minor language subset is supported.
- Accepting `.c` as a source extension does not imply full ISO C compatibility.

---

## Command-Line Options

| Option | Description |
|---|---|
| `-h`, `--help` | Display help information |
| `-o`, `--output` | Specify the output file path |
| `--backend {llvm}` | Select the LLVM backend |
| `--check` | Perform frontend validation |
| `--dump-tokens` | Display lexer tokens |
| `--dump-ast` | Display the Abstract Syntax Tree |
| `--dump-symbols` | Display the semantic symbol table |
| `--dump-ir` | Display student intermediate representation |
| `--emit-backend-ir` | Generate textual LLVM IR |
| `--capabilities` | Display compiler capabilities |

---

## Backend Information

The compiler currently implements one baseline code-generation backend: LLVM.

| Property | Configuration |
|---|---|
| Selected Backend | LLVM |
| Supported Backends | LLVM |
| Backend Intermediate Representation | LLVM IR (`.ll`) |
| Backend Tool | LLVM `llc` |
| Target Architecture | x86-64 Linux |
| Assembly Output | `.s` |
| Runtime Library | None |

The backend uses the following LLVM configuration:

```bash
llc -O0 -mtriple=x86_64-pc-linux-gnu -filetype=asm
```

The compiler generates LLVM IR from its own intermediate representation. LLVM `llc` then translates that LLVM IR into target assembly.

GNU assembler and linker tools may be used afterward to produce an executable.

---

## Error Handling

The compiler reports errors encountered during:

- Lexical analysis
- Syntax analysis
- Semantic analysis
- LLVM IR generation
- Backend code generation
- Source file handling

### Invalid Program Example

The repository contains `examples/invalid.cm`:

```c
int main(void) {
    int x = unknown;

    return x;
}
```

This program references `unknown` without declaring it.

The compiler should reject this program during semantic analysis and report an appropriate compilation error.

---

## Testing

The project uses `pytest` for automated testing.

### Run All Tests

```bash
pytest -q
```

### Run Tests Verbosely

```bash
pytest -v
```

### Run a Specific Test Module

For example:

```bash
pytest -v tests/test_lexer.py
```

### Test Coverage Areas

The automated test suite includes:

- Lexer functionality
- Lexer error handling
- Parser functionality
- Syntax error handling
- Semantic analysis
- Symbol table behavior
- Student IR generation
- LLVM IR generation
- CLI functionality
- Malformed and mutated input rejection

### Current Test Results

At the current development checkpoint:

| Test Category | Verified result |
|---|---:|
| Complete automated test suite | 233 passed, 5 subtests passed |
| Malformed-input corpus | 100 distinct cases |

**Latest verified result:**

```text
233 passed, 5 subtests passed in 6.76s
```

These results represent the current recorded development test run.

---

## Technologies Used

| Technology | Purpose |
|---|---|
| Python | Compiler implementation |
| LLVM | Backend code generation |
| LLVM `llc` | LLVM IR to assembly translation |
| GCC / GNU Binutils | Assembly and linking |
| pytest | Automated testing |
| Git | Version control |
| GitHub | Repository hosting |
| WSL2 / Ubuntu | Development environment |

---

## Repository

**GitHub Repository:** <https://github.com/bloomingcodeby-iffath/C_Minor_Compiler>

| Property | Value |
|---|---|
| Project Name | C Minor Compiler |
| Implementation Language | Python |
| Code Generation Backend | LLVM |
| Target Architecture | x86-64 Linux |
| Project Type | Compiler Construction |

## Documentation

Detailed project documentation is available in the `docs/` directory:

- [Developer Report](docs/developer_report.md) — architecture, compiler stages, source modules, backend design, testing and known verification limitations.
- [Submission Walkthrough](docs/submission_walkthrough.md) — step-by-step commands for testing, inspecting compiler stages, generating assembly and running the example.
- [Requirements Traceability Register](docs/requirements_traceability.md) — SRS requirement groups and recorded verification evidence.
