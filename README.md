# Coral

An experimental, standalone implementation of Python in [Blood](https://github.com/anomalyco/blood). CPython is the **behavioral oracle**, not an embedded interpreter or a runtime dependency.

## Current status · M1 frontend in progress

Coral parses complete bounded print modules before evaluation, including comments and line continuations. The [coverage ledger](docs/parity.md) separates token support, AST comparison and executable behavior. F-string evaluation remains unsupported.

Coral evaluates a small, explicit subset: top-level `print(expression)` statements, decimal integers with magnitude up to 10^9, unary plus/minus, multiplication, addition, subtraction and parentheses. It does not yet implement Python's full numeric semantics, grammar, exceptions, side effects, object model, standard library or C extension ABI. Unsupported statements and out-of-range intermediate values are rejected; these errors are not yet CPython-compatible. Do not use Coral in production or execute untrusted programs.

## Reproducible development

- Blood compiler: **0.0.25**, from the official Anomaly release; its package workspace pins the version.
- Reference: **CPython 3.12.16** (the exact version available at initialization). Keep a single pinned reference initially; track newer Python versions in separate lanes.
- Release build requires Clang >=16 (see upstream Blood build requirements).
- The runtime lives in `src/*.blood`. Python is permitted only for testing and development tooling; no runtime delegation to CPython.

Linux x86_64 toolchain download (project local; verifies the pinned release digest):
```sh
./scripts/setup-blood.sh
```

With the toolchain installed:
```sh
.toolchain/blood check
.toolchain/blood test --engine vm
python3 scripts/oracle.py
```

For the native CLI once Clang is available:
```sh
./scripts/build.sh
./build/coral -c 'print((2 + 3) * 4)'
python3 scripts/oracle.py --native build/coral
```

The harness runs exact CPython to generate expected stdout for deterministic positive cases, then compiles and executes those expectations as Blood tests. Native mode adds byte-for-byte stdout/stderr/exit-status comparisons. The generated test file is temporary, not production runtime code. No CPython installation is modified.

## Next milestones

1. M1: Tokenizer (UTF-8, newline/indentation, comments, literal forms), CPython token oracle, complete Python 3.12 PEG grammar/AST parity (incremental grammar coverage).
2. M2: Bytecode or internal IR, values, arbitrary-precision int, float, bool/None, string and bytes, exceptions and source ranges; differential unit and CLI tests. Distinguish semantics from unsupported cases.
3. M3: Lexical scope, control flow, functions/closures, calls, arguments, iterators, generators and traceback semantics.
4. M4: Class/descriptor/object protocols, containers, identity, cycles, lifetime/GC strategy validated against the pinned language; introspection and import machinery.
5. M5: Standard library parity measured by module/class/function and the upstream regression test suite, OS abstraction, packaging/import behavior.
6. M6: C extension compatibility as a separate explicit workstream; concurrency, async, signal, subprocess and platform behavior.
7. M7: Reproducible CPython performance comparisons (startup, memory, interpreter throughput, allocation, I/O); do not trade compatibility for speed without documenting it.

No milestone is declared complete merely because a subset of regression tests passes. Record exact coverage, failures, skips and unsupported semantics.

### Bootstrap verification (2026-12-29)

On Linux x86_64 with Blood 0.0.25 and Debian Clang 19.1.7:
- `blood check`: pass.
- Two authored Blood tests: pass in VM and native mode (including explicit unsupported/limit rejection).
- Deterministic oracle suite: 115/115 positive cases match CPython 3.12.16 in the Blood VM and release CLI.
- File-mode smoke: two print statements produced identical output to CPython.

The 115 samples are deliberately bounded to M0 arithmetic. Unsupported syntax, failure behavior, full test-suite parity, stdlib, ABI, and performance remain unqualified. The cloud build uses a project-local Clang installation; `scripts/build.sh` selects that installation if present, otherwise uses the system Clang.

## Development handbook

Coral aims for **100% CPython compatibility and very high performance**. See the [roadmap](docs/plan.md), [measured scope](docs/parity.md), [performance plan](docs/plans/performance.md) and [AI workflow](docs/workflow.md). Start with the [docs index](docs/README.md) for research, findings and worker assignments.

After toolchain setup, run from the repository root:

```sh
scripts/coral doctor
scripts/coral docs
python3 scripts/check_docs.py --ready
scripts/coral check
scripts/coral verify
scripts/coral bench
```

Use `check` for quick feedback and `verify` for native and oracle checks. The startup benchmark is separate. See [agent guidance](AGENTS.md) before claiming work.
