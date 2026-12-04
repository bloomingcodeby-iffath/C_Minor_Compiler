import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from ir_generator import generate_ir
from llvm_generator import generate_llvm, LLVMGenerationError


class BackendError(Exception):
    """Raised when backend code generation fails."""
    pass


def generate_backend_ir(program):
    """
    Convert the AST into student IR and then LLVM IR.
    """
    try:
        ir_module = generate_ir(program)
        llvm_ir = generate_llvm(ir_module)
        return llvm_ir

    except (LLVMGenerationError, Exception) as error:
        raise BackendError(
            f"LLVM IR generation failed: {error}"
        ) from error


def resolve_llc(llc_path=None):
    """
    Locate the LLVM llc executable.

    Priority:
    1. Explicit llc_path argument
    2. LLVM_LLC environment variable
    3. llc available on PATH
    """
    candidate = (
        llc_path
        or os.environ.get("LLVM_LLC")
        or shutil.which("llc")
    )

    if not candidate:
        raise BackendError(
            "LLVM llc was not found. Add llc to PATH or set "
            "the LLVM_LLC environment variable."
        )

    candidate = str(candidate)

    if not Path(candidate).is_file():
        raise BackendError(
            f"LLVM llc executable not found: {candidate}"
        )

    return candidate


def write_backend_ir(program, output_path):
    """
    Generate LLVM IR and atomically write it to a .ll file.
    """
    output_path = Path(output_path)

    if not output_path.parent.is_dir():
        raise BackendError(
            f"Output directory does not exist: {output_path.parent}"
        )

    llvm_ir = generate_backend_ir(program)
    temporary_path = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            suffix=".ll",
            prefix=f".{output_path.name}.",
            dir=output_path.parent,
            delete=False,
        ) as temporary_file:
            temporary_path = Path(temporary_file.name)
            temporary_file.write(llvm_ir)

        os.replace(temporary_path, output_path)

    except OSError as error:
        raise BackendError(
            f"Could not write LLVM IR: {error}"
        ) from error

    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)

    return output_path


def compile_to_assembly(program, output_path, llc_path=None):
    """
    Generate LLVM IR and invoke llc to produce x86-64 assembly.

    The final output is replaced only after successful backend execution.
    """
    output_path = Path(output_path)

    if not output_path.parent.is_dir():
        raise BackendError(
            f"Output directory does not exist: {output_path.parent}"
        )

    compiler = resolve_llc(llc_path)
    llvm_ir = generate_backend_ir(program)

    assembly_temp = None

    try:
        # Keep LLVM IR temporary files separate from final output.
        with tempfile.TemporaryDirectory(
            prefix="cminor_backend_"
        ) as temporary_directory:

            llvm_path = Path(temporary_directory) / "module.ll"
            llvm_path.write_text(
                llvm_ir,
                encoding="utf-8",
            )

            # Create a temporary assembly file in the output directory.
            with tempfile.NamedTemporaryFile(
                suffix=".s",
                prefix=f".{output_path.name}.",
                dir=output_path.parent,
                delete=False,
            ) as temporary_file:
                assembly_temp = Path(temporary_file.name)

            command = [
                compiler,
                "-O0",
                "-mtriple=x86_64-pc-linux-gnu",
                "-filetype=asm",
                str(llvm_path),
                "-o",
                str(assembly_temp),
            ]

            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                check=False,
            )

            if result.returncode != 0:
                details = result.stderr.strip() or result.stdout.strip()

                raise BackendError(
                    "LLVM backend failed; "
                    f"command={command!r}; "
                    f"exit status={result.returncode}"
                    + (f":\n{details}" if details else ".")
                )

        # LLVM 23 may emit .prefalign, which GNU assembler does not
        # recognize. Convert those directives to equivalent alignment.
        assembly = assembly_temp.read_text(encoding="utf-8")

        assembly = re.sub(
            r"(?m)^[ \t]*\.prefalign\b.*$",
            "\t.p2align 4",
            assembly,
        )

        assembly_temp.write_text(
            assembly,
            encoding="utf-8",
        )

        # Atomic replacement: preserve the old output on failure.
        os.replace(assembly_temp, output_path)

    except BackendError:
        raise

    except (OSError, subprocess.SubprocessError) as error:
        raise BackendError(
            f"Could not generate assembly: {error}"
        ) from error

    finally:
        if assembly_temp is not None:
            assembly_temp.unlink(missing_ok=True)

    return output_path
