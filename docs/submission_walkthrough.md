# C Minor Compiler — Submission Walkthrough

Run all commands from the project root in WSL/Linux.

## 1. Activate the environment
```bash
cd /mnt/c/Users/IFFATH/Desktop/C_Minor_Compiler
source .venv-linux/bin/activate
```

## 2. Check tools
```bash
python --version
python -m pytest --version
llc --version
gcc --version
```

## 3. Run tests
```bash
PYTHONPATH="$PWD/src" python -m pytest --timeout=5 -q
```

Latest recorded result: **233 passed, 5 subtests passed in 6.76s**.

## 4. Inspect CLI
```bash
PYTHONPATH="$PWD/src" python -m main --help
PYTHONPATH="$PWD/src" python -m main --version
PYTHONPATH="$PWD/src" python -m main --capabilities
```

## 5. Inspect tokens, AST and symbols
```bash
PYTHONPATH="$PWD/src" python -m main examples/hello.cm --dump-tokens
PYTHONPATH="$PWD/src" python -m main examples/hello.cm --dump-ast
PYTHONPATH="$PWD/src" python -m main examples/hello.cm --dump-symbols
PYTHONPATH="$PWD/src" python -m main examples/hello.cm --check
```

## 6. Inspect intermediate representations
```bash
PYTHONPATH="$PWD/src" python -m main examples/hello.cm --dump-ir
PYTHONPATH="$PWD/src" python -m main examples/hello.cm --emit-backend-ir -o /tmp/hello.ll
sed -n "1,180p" /tmp/hello.ll
```

The student IR and LLVM textual IR are separate compiler representations.

## 7. Generate assembly and execute
```bash
PYTHONPATH="$PWD/src" python -m main examples/hello.cm -o /tmp/hello.s
gcc -c /tmp/hello.s -o /tmp/hello.o
gcc -no-pie /tmp/hello.o -o /tmp/hello
/tmp/hello
status=$?
echo "Program exit status: $status"
```

Expected process exit status: **30**.

## 8. Invalid program demonstration
```bash
PYTHONPATH="$PWD/src" python -m main examples/invalid.cm
echo "Compiler exit status: $?"
```

Compilation is expected to fail because the example references an undeclared variable.

## 9. Function declaration regression tests
```bash
PYTHONPATH="$PWD/src" python -m pytest --timeout=5 -q tests/test_semantic_extra.py
```

These tests cover undeclared-before-use function calls, recursion and mutual recursion with prior prototypes.

## 10. Final documentation checks
```bash
cat docs/requirements_traceability.md
git diff --check
git status --short
```

Explain the compiler stages, source modules and remaining SRS verification limitations during the demonstration.
