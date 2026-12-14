import os
import sys
import subprocess
import tempfile
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent

DEFAULT_CODE = """int main(void) {
    int x = 10;
    int y = 20;
    return x + y;
}"""


def run_compiler(path, *args):
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src")

    return subprocess.run(
        [sys.executable, "-m", "main", str(path), *args],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=30
    )


def compile_code(source):
    results = {}

    with tempfile.TemporaryDirectory() as directory:
        temp = Path(directory)
        source_path = temp / "main.cm"
        source_path.write_text(source, encoding="utf-8")

        check = run_compiler(source_path, "--check")

        if check.returncode != 0:
            return False, {"Error": check.stderr or check.stdout}

        results["Validation"] = check.stdout

        commands = {
            "Tokens": ["--dump-tokens"],
            "AST": ["--dump-ast"],
            "Symbol Table": ["--dump-symbols"],
            "Student IR": ["--dump-ir"]
        }

        for name, args in commands.items():
            result = run_compiler(source_path, *args)
            results[name] = result.stdout if result.returncode == 0 else result.stderr

        llvm_path = temp / "output.ll"
        result = run_compiler(
            source_path,
            "--emit-backend-ir",
            "-o", str(llvm_path)
        )

        if result.returncode == 0 and llvm_path.exists():
            results["LLVM IR"] = llvm_path.read_text(encoding="utf-8")
        else:
            results["LLVM IR"] = result.stderr or result.stdout

    return True, results


st.set_page_config(
    page_title="C Minor Compiler",
    page_icon="💻",
    layout="wide"
)

st.title("C Minor Compiler")
st.caption("Compile and explore your C Minor programs.")

st.divider()

with st.form("compiler_form"):
    source = st.text_area(
        "Source Code",
        value=DEFAULT_CODE,
        height=320
    )
    compile_button = st.form_submit_button(
        "▶ Compile",
        type="primary",
        use_container_width=True
    )

if compile_button:
    if not source.strip():
        st.warning("Please enter source code.")
        st.session_state.pop("compiler_results", None)
    else:
        try:
            with st.spinner("Compiling..."):
                success, results = compile_code(source)

            st.session_state["compiler_results"] = results
            st.session_state["compiler_success"] = success

        except subprocess.TimeoutExpired:
            st.error("Compilation timed out.")
        except Exception as error:
            st.error(f"Compilation error: {error}")

if "compiler_results" in st.session_state:
    results = st.session_state["compiler_results"]
    success = st.session_state["compiler_success"]

    st.divider()
    st.subheader("Compilation Results")

    if success:
        st.success("Compilation successful!")
    else:
        st.error("Compilation failed!")

    names = list(results.keys())
    tabs = st.tabs(names)

    for tab, name in zip(tabs, names):
        with tab:
            output = results[name]
            if output and output.strip():
                st.code(output, language="text")
            else:
                st.info("No output available.")
