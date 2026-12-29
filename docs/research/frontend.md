# Research notes for a standalone frontend

Decisions proposed for [M1](../plans/m1.md). Reproduce the [two small experiments](../findings/bootstrap.md) before changing location or diagnostic behavior. The reference is CPython 3.12.16 with default flags unless a fixture records a different mode. The linked 3.12 manuals can move within the series. Resolve disputes against the installed pin and tagged source, recording the exact bytes and flags.

## What to compare

| Evidence | Consequence for Coral |
|---|---|
| [Lexical analysis](https://docs.python.org/3.12/reference/lexical_analysis.html) describes encoding declarations, physical versus logical lines, indentation and Unicode identifiers. | Keep original bytes, decoded spelling and logical line map. Normalize identifier identity separately from its source span. An expanded tab column serves the indentation stack only. |
| [tokenize](https://docs.python.org/3.12/library/tokenize.html) distinguishes generic OP from exact operator kinds and warns about invalid inputs. | Capture the byte reader's complete records including encoding and comments on valid inputs. Keep a separate parser view that skips trivia. Do not infer invalid-input behavior from a tokenizer exception. |
| [AST schema and location attributes](https://docs.python.org/3.12/library/ast.html) distinguish optional fields, sequences and UTF-8 offsets. | Serialize by field name and order, with explicit type tags for bytes, bool, int, complex and ellipsis. Retain absent versus null. Avoid an unstable pretty-printed tree comparison. |
| [compile](https://docs.python.org/3.12/library/functions.html#compile) and [AST parsing limits](https://docs.python.org/3.12/library/ast.html#ast.parse) separate parse success from contextual legality. | Run both in the same mode on identical input. A bad return scope can have an AST and still fail compilation. Preserve each result. |
| [Grammar notation](https://docs.python.org/3.12/reference/grammar.html) and [tagged grammar with actions](https://github.com/python/cpython/blob/v3.12.16/Grammar/python.gram) distinguish ordered alternatives, cuts, lookahead and diagnostic productions. | Inventory alternatives, precedence and diagnostic passes. Model branch commitment explicitly. A fallback after a cut can accept the wrong program. |
| [PEP 701](https://peps.python.org/pep-0701/) formalizes f-string expression handling. | Use a mode stack and route embedded expressions through the ordinary grammar. Test nested format specifications and quote reuse. |
| [Blood 0.0.25](https://github.com/anomalyco/blood/releases/tag/v0.0.25) is pinned by the [project installer](../../scripts/setup-blood.sh). | Prototype ownership, enum dispatch, source-buffer lifetime and deep recursion under both Blood VM and native compilation before choosing representation. Pin compiler upgrades separately from parser changes. |

## Architecture experiment

Retain one immutable source buffer per compilation. Compare storing integer offsets into it with eagerly copying each lexeme. Measure retained memory after dropping the compilation context, tokenization time on repeated identifiers and correctness on CRLF plus non-ASCII source. If offsets retain whole files via a tiny persisted constant, copy or intern that value at the lifetime boundary. Keep all guest state independent of CPython.

For the first expression slice compare a hand-written precedence parser against direct transcription of ordered grammar choices into Blood functions. Both must consume the same token API and emit identical canonical trees, including malformed-prefix diagnostics. Include long operator chains, nested parentheses, malformed comprehensions and repeated assignment prefixes. Record parse steps, depth, temporary bytes and backtracks. Prefer the smallest design satisfying the gates. If backtracking grows rapidly, benchmark selective memoization by rule, position and parser mode. Full memoization is a separate memory tradeoff. Do not execute the upstream parser or generated C inside Coral.

## Patterns taken from lucene-rust

Inspected revision `0fe1234c2f58f877521ed188665f4a9f3670e72a`. The mapping distinguishes current bootstrap tools from planned qualification.

| Reference | Coral adaptation | Remaining blind spot |
|---|---|---|
| [Agent orientation](https://github.com/zeroio/lucene-rust/blob/0fe1234c2f58f877521ed188665f4a9f3670e72a/AGENTS.md) and [scripts/lr](https://github.com/zeroio/lucene-rust/blob/0fe1234c2f58f877521ed188665f4a9f3670e72a/scripts/lr) | Route agents to focused instructions and a single `scripts/coral` entry point. Use short feedback before full verification. | Successful local commands describe only one platform. |
| [Port anchor](https://github.com/zeroio/lucene-rust/blob/0fe1234c2f58f877521ed188665f4a9f3670e72a/docs/lucene-port-anchor.md) and [ledger](https://github.com/zeroio/lucene-rust/blob/0fe1234c2f58f877521ed188665f4a9f3670e72a/docs/parity.md) | Pin the oracle. Track observable behaviors by mode and platform, update evidence with code and reconcile against upstream inventories. | One implementation can cover many productions. A file count cannot measure behavior. |
| [Mechanical gates](https://github.com/zeroio/lucene-rust/blob/0fe1234c2f58f877521ed188665f4a9f3670e72a/docs/mechanical-gates.md) | Demonstrate each check with a failing mutation and document what it misses. | A healthy runner still needs an independent corpus review. |
| [Port workflow](https://github.com/zeroio/lucene-rust/blob/0fe1234c2f58f877521ed188665f4a9f3670e72a/.agents/skills/port-workflow/SKILL.md) | Match reference behavior, then measure and optimize each slice. Keep generic and specialized execution comparable. | Transcribing CPython's C structure into Blood would constrain representation and ownership prematurely. Benchmark against actual programs. |
