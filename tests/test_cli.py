import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MAIN = ROOT / "src" / "main.py"


class TestCLI(unittest.TestCase):

    def run_cli_without_source(self, *arguments):
        env = os.environ.copy()
        env["PYTHONPATH"] = str(ROOT / "src")

        return subprocess.run(
            [sys.executable, str(MAIN), *arguments],
            capture_output=True,
            text=True,
            cwd=ROOT,
            env=env,
        )

    def run_cli(self, source, *arguments):
        with tempfile.NamedTemporaryFile(
            mode="w",
            suffix=".cm",
            encoding="utf-8",
            delete=False,
        ) as file:
            file.write(source)
            source_path = file.name

        try:
            env = os.environ.copy()
            env["PYTHONPATH"] = str(ROOT / "src")

            return subprocess.run(
                [sys.executable, str(MAIN), source_path, *arguments],
                capture_output=True,
                text=True,
                cwd=ROOT,
                env=env,
            )
        finally:
            os.unlink(source_path)

    def test_valid_program_check(self):
        result = self.run_cli(
            "int main(void) { return 10; }",
            "--check",
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("Compilation check successful.", result.stdout)

    def test_dump_symbols(self):
        result = self.run_cli(
            "int main(void) { int x = 5; return x; }",
            "--dump-symbols",
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("function: int main()", result.stdout)
        self.assertIn("variable: int x", result.stdout)


    def test_dump_ir(self):
        result = self.run_cli(
            "int main(void) { return 10; }",
            "--dump-ir",
        )

        self.assertEqual(result.returncode, 0)
        self.assertIn("function int main()", result.stdout)
        self.assertIn("ret", result.stdout)


    def test_check_and_dump_modes_are_rejected(self):
        for option in (
            "--dump-tokens",
            "--dump-ast",
            "--dump-symbols",
            "--dump-ir",
            "--emit-backend-ir",
        ):
            with self.subTest(option=option):
                result = self.run_cli(
                    "int main(void) { return 5; }",
                    "--check",
                    option,
                )
                self.assertEqual(result.returncode, 2)
                self.assertIn(
                    "--check cannot be combined",
                    result.stderr,
                )

    def test_semantic_error(self):
        result = self.run_cli(
            "int main(void) { return unknown; }",
            "--check",
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Undeclared variable", result.stderr)

    def test_syntax_error(self):
        result = self.run_cli(
            "int main(void) { return 10 }",
            "--check",
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Compilation failed:", result.stderr)


    def test_dump_tokens(self):
        result = self.run_cli(
            "int main(void) { return 10; }",
            "--dump-tokens",
        )

        self.assertEqual(result.returncode, 0)
        self.assertIn("TOKEN LIST", result.stdout)
        self.assertIn("Token(INT, 'int'", result.stdout)
        self.assertIn("Token(IDENTIFIER, 'main'", result.stdout)
        self.assertIn("Token(EOF", result.stdout)

    def test_dump_ast(self):
        result = self.run_cli(
            "int main(void) { return 10; }",
            "--dump-ast",
        )

        self.assertEqual(result.returncode, 0)
        self.assertIn("ABSTRACT SYNTAX TREE", result.stdout)
        self.assertIn("Program", result.stdout)
        self.assertIn("FunctionDecl: int main", result.stdout)
        self.assertIn("Block", result.stdout)
        self.assertIn("ReturnStmt", result.stdout)
        self.assertIn("IntegerLiteral: 10", result.stdout)

    def test_dump_tokens_and_ast_together(self):
        result = self.run_cli(
            "int main(void) { return 10; }",
            "--dump-tokens",
            "--dump-ast",
        )

        self.assertEqual(result.returncode, 0)
        self.assertIn("TOKEN LIST", result.stdout)
        self.assertIn("ABSTRACT SYNTAX TREE", result.stdout)


    def test_source_size_limit_rejected(self):
        source = "//" + ("x" * (32 * 1024))
        result = self.run_cli(source, "--check")

        self.assertEqual(result.returncode, 1)
        self.assertIn("LIMIT_ERROR", result.stderr)
        self.assertIn("32 KiB", result.stderr)

    def test_source_line_length_limit_rejected(self):
        source = (
            "int main(void) { return 0; }\n"
            "//" + ("x" * 2047)
        )
        result = self.run_cli(source, "--check")

        self.assertEqual(result.returncode, 1)
        self.assertIn("LIMIT_ERROR", result.stderr)
        self.assertIn("line 2", result.stderr)
        self.assertIn("2048 characters", result.stderr)

    def test_version_option(self):
        result = self.run_cli_without_source("--version")

        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout.strip(), "cminorcc 0.1.0")
        self.assertEqual(result.stderr, "")

    def test_capabilities_option(self):
        result = self.run_cli_without_source("--capabilities")

        self.assertEqual(result.returncode, 0)
        self.assertIn("Compiler version: 0.1.0", result.stdout)
        self.assertIn("C Minor language specification: SRS 1.0", result.stdout)
        self.assertIn("Python version:", result.stdout)
        self.assertIn("Supported backends: llvm", result.stdout)
        self.assertIn("Target triple: x86_64-pc-linux-gnu", result.stdout)
        self.assertIn("System V AMD64", result.stdout)
        self.assertRegex(
            result.stdout,
            r"LLVM llc version: LLVM version \d+\.\d+\.\d+",
        )
        self.assertIn("GCC version:", result.stdout)
        self.assertIn("C preprocessing: Disabled", result.stdout)
        self.assertIn("Optional language extensions: None", result.stdout)
        self.assertIn("Parameters per function: 6 (enforced)", result.stdout)
        self.assertIn("Source size: 32 KiB (enforced)", result.stdout)


if __name__ == "__main__":
    unittest.main()
