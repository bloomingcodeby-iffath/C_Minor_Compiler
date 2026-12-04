# C Minor Compiler — Requirements Traceability Register

**Baseline:** C Minor Compiler SRS 1.0, 9 October 2026  
**Latest verified automated test run:** 233 passed, 5 subtests passed in 6.76s  
**Malformed-input corpus:** 100 distinct cases

## Verification status

- **Pending:** Requirement has not yet been individually verified against its exact SRS wording and evidence.
- A passing test suite does not automatically prove every SRS requirement.
- No requirement is marked Complete without requirement-specific evidence.

## Requirement register

| Requirement IDs | Requirement area | Available evidence | Status |
|---|---|---|---|
| CM-SCP-001–007 | Scope and ownership | README.md; project source inspection | Pending |
| EXT-001–010 | External tools | README.md; `--capabilities`; toolchain inspection | Pending |
| CM-LANG-001–006 | Language definition | tests/test_parser.py; tests/test_semantic.py | Pending |
| CM-LEX-001–007 | Lexical analysis | tests/test_lexer.py; tests/test_malformed_inputs.py | Pending |
| CM-SYN-001–005 | Syntax and AST | tests/test_parser.py | Pending |
| CM-SEM-001–007 | Semantic analysis | tests/test_semantic.py; tests/test_semantic_extra.py; tests/test_malformed_inputs.py | Pending |
| CM-EXP-001–008 | Expressions | tests/test_parser.py; tests/test_ir_generator.py; tests/test_llvm_generator.py | Pending |
| CM-STM-001–006 | Statements and control flow | tests/test_parser.py; tests/test_ir_generator.py; tests/test_llvm_generator.py | Pending |
| CM-IR-001–004 | Student intermediate representation | tests/test_ir.py; tests/test_ir_generator.py | Pending |
| OPT-IR-001 | Optional IR optimization | Optional requirement; implementation inspection needed | Not assessed |
| CM-CG-001–009 | Code generation and backend | tests/test_llvm_generator.py; codegen.py inspection | Pending |
| CM-CLI-001–005 | Command-line interface | tests/test_cli.py; README.md | Pending |
| CM-DIA-001–004 | Diagnostics | tests/test_cli.py; lexer/parser/semantic error handling; codegen.py | Pending |
| CM-NFR-001–005 | Non-functional requirements | resource-limit tests; tests/test_malformed_inputs.py | Pending |
| CM-VER-001–006 | Verification and validation | 230-test run; malformed-input corpus; positive and negative end-to-end evidence | Pending |
| CM-DEL-001–006 | Project deliverables | README.md; repository inspection | Pending |
| CM-CHG-001–003 | Change management | Git history and repository inspection | Pending |
| OPT-EXT-001–005 | Optional extensions | Feature inspection | Not assessed |

## Recorded automated test evidence

| Evidence ID | Test source | Recorded result |
|---|---|---|
| EV-001 | Complete pytest suite | 223 passed in 8.80s |
| EV-002 | tests/test_malformed_inputs.py | 100 distinct malformed/mutated inputs |
| EV-003 | tests/test_lexer.py | Included in EV-001 |
| EV-004 | tests/test_parser.py | Included in EV-001 |
| EV-005 | tests/test_semantic.py and tests/test_semantic_extra.py | Included in EV-001 |
| EV-006 | tests/test_ir.py and tests/test_ir_generator.py | Included in EV-001 |
| EV-007 | tests/test_llvm_generator.py | Included in EV-001 |
| EV-008 | tests/test_cli.py | Included in EV-001 |

## Important verification limitations

1. The 100 malformed-input cases exercise lexical, syntactic, and semantic rejection. They do not individually establish backend execution correctness.
2. The 230 passing tests do not, by themselves, prove all compulsory SRS requirements.
3. CM-VER-001 requires requirement-level traceability, including expected result, observed result, and evidence.
4. CM-VER-003 and CM-VER-004 require end-to-end execution evidence and reproducible tool/version records.
5. CM-VER-006 requires the complete acceptance conditions and deliverables to be checked.
6. Requirements remain Pending until their exact SRS wording and corresponding implementation/evidence have been inspected.

## Next action

Complete a requirement-by-requirement audit against the SRS 1.0 baseline. Update each row with its exact expected behavior, observed result, evidence reference, and final status.

## Additional acceptance evidence — 4 December 2026

| Evidence ID | Verification | Observed result |
|---|---|---|
| EV-009 | Positive end-to-end: C Minor source → compiler → LLVM backend → assembly → GNU assembler/linker → executable | PASS; program returned expected exit status 30 |
| EV-010 | Negative end-to-end: undeclared variable in source | PASS; NAME_ERROR reported with file, line and column; no assembly generated |
| EV-011 | Backend failure using invalid executable path | PASS; BackendError raised; existing assembly preserved; temporary assembly cleaned |
| EV-012 | Backend process failure using controlled executable returning status 7 | PASS; command and exit status reported; existing assembly preserved; temporary assembly cleaned |
| EV-013 | Latest complete automated regression suite | PASS; 223 passed in 8.80s |


| EV-014 | Lexer regression tests: preprocessing directives, LF/CRLF line splicing, non-ASCII rejection, and directive position | PASS; 19 lexer tests passed |
| EV-015 | Complete automated regression suite after lexer regression tests | PASS; 230 passed in 8.59s |

### Lexer audit notes

- CM-LEX-005: Dedicated tests cover `#`, `%:`, and directive position after whitespace/comments.
- CM-LEX-006: Dedicated tests cover LF and CRLF line-splicing rejection.
- Non-ASCII character rejection has a dedicated regression test.
- Other CM-LEX requirements remain pending individual comparison with the SRS.


### Final regression evidence — 4 December 2026

| Evidence ID | Verification | Observed result |
|---|---|---|
| EV-016 | AST source-span smoke test across Program, FunctionDecl, Block, VarDecl, ReturnStmt, BinaryExpr, Variable, and IntegerLiteral | PASS; start/end positions and offsets populated; program span covered source offsets 0–43 |
| EV-017 | Complete automated regression suite after AST source-span changes | PASS; 230 passed in 6.60s |
| EV-018 | Final positive end-to-end execution after source-span changes | PASS; compiler, assembler, and linker exit status 0; executable returned 30 |
| EV-019 | Final negative end-to-end compilation | PASS; NAME_ERROR with file, line 2, column 13; compiler exit status 1; no assembly generated |

**Latest verified automated test run:** 233 passed, 5 subtests passed in 6.76s.

**Acceptance note:** The source-span smoke test is recorded as manual evidence; a dedicated exhaustive source-span test for every AST node has not yet been established. Requirement-level traceability and full SRS acceptance remain Pending.


### Additional semantic and CLI evidence — 4 December 2026

| Evidence ID | Verification | Observed result |
|---|---|---|
| EV-020 | Function declaration-before-use regression tests | PASS; calls without a prior declaration rejected; recursion and mutual recursion with prior prototypes accepted; 11 semantic extra tests passed |
| EV-021 | CLI and semantic regression tests after diagnostic classification update | PASS; 24 passed, 5 subtests passed in 7.01s |
| EV-022 | Complete automated regression suite after all current changes | PASS; 233 passed, 5 subtests passed in 6.76s |

**Latest verified automated test run:** 233 passed, 5 subtests passed in 6.76s.

**Acceptance note:** EV-020 verifies the function declaration-order rule and its regression cases. Full requirement-level SRS traceability remains incomplete.
