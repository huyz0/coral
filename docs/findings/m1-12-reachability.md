# M1-12 source reachability controls

Base `30ae4fb`. The [new control](../../tests/frontend/qualification/reachability.py)
checks three boundaries of the [structural audit](m1-12-structural-audit.md)
and [interface audit](m1-12-interface-audit.md). Source credit stays
585/587 grammar alternatives and 655/807 AST states. The public token
inventory retains all 70 labels, including eight outside the byte-stream
API. No historical denominator changes.

Use Blood 0.0.25, Clang 19.1.7 and the isolated CPython 3.12.16 oracle.
Prepare the trusted CPython source tree and static library following
[the trace setup](../../tests/frontend/qualification/shadow.md). From
the Coral root run

    scripts/coral doctor
    python3 -ISB -X utf8 tests/frontend/qualification/reachability.py "$CPYTHON_SOURCE"

The control pins the upstream files it analyzes. Its checks rely on the
reviewed helper implementations for that release. They are specific to
the pinned grammar and C code. The instrumented CPython copies parse
fixtures only. No test executes fixture programs.

## Constructed states

For AST-only source entry points, CPython's `_PyPegen_run_parser`
discards the diagnostic retry's return value. Only successful first-pass
constructions need lower bounds. The test reads the upstream ASDL and
grammar with CPython's own parsers and checks the following invariants
against the exact [constructed targets](../../tests/frontend/qualification/schema_constructed.py).

* Each optional integer from the ASDL goes through `ast2obj_int` and
  attribute assignment in `Python/Python-ast.c`. Conversion boxes the
  integer with `PyLong_FromLong`, including zero. Failure aborts tree
  conversion. This accounts for 59 classes with two end coordinates each
  and `ImportFrom.level`, or 119 absent states.
* Across 33 sequence fields, the test checks 45 constructor argument
  bindings. It looks up the field's argument index on the oracle class,
  follows the grammar variable through successful alternatives and checks
  a minimum length of one. Repetition with `+`, separated gathers and
  singletons establish the base cases. Flattening a positive number of
  nonempty statements preserves the lower bound. Prompt EOF returns
  null, while blank input creates a singleton pass statement.
* The name and comparison helpers allocate one result per input.
  Boolean construction prepends a value. Singleton OR patterns return
  the pattern directly. Decorator helpers reuse the original body and
  the future-import helper forwards the names unchanged. The grammar
  constructor census checks that the top-level walk covered each
  relevant call, including the indirect import.

The 46 exec inputs contain a present integer or a nonempty sequence
opposite 151 of the 152 constructed-only targets. A separate oracle
`single` parse of `pass` checks the remaining `Interactive.body`.
The existing prompt gate checks real session behavior. These bounds
exclude manually supplied ASTs and transformations after parsing.

## Ordered parser choices

The test checks the order and matching prefixes in the parsed PEG.
On retry, the keyword branch's `invalid_kwarg/2` raises on the same
prefix needed by `invalid_arguments/3`. For replacement fields, the
last three guards share the prefix through optional conversion. Reaching
`invalid_replacement_field/11` requires a non-close, a colon to avoid
alternative 9, and a complete format spec ending at a close to avoid
alternative 10. This already satisfies `fstring_replacement_field/1`.

The fixed-token and deterministic retry assumptions in the
[ordered-choice analysis](../../tests/frontend/qualification/shadow.md)
still apply. The new controls vary nested comprehension clauses, async
iteration, debug markers and conversions. All 16 ordinary traces match
the oracle messages and earlier competitors with zero target hits.
Disabling one competitor per experiment exposes eight keyword and
eight replacement-field actions. These remain isolated evidence.

## Public token labels

The boundary is the union of `type` and `exact_type` yielded by
`tokenize.tokenize` on byte streams. The test enumerates direct token
returns, checks the remaining dynamic paths and reconciles all three C
punctuation tables with the 48 exact spellings. The iterator normalizes
operators to OP and the Python layer supplies ENCODING and exact kinds.

| Excluded labels | Reason on this entry point |
| --- | --- |
| N_TOKENS, NT_OFFSET | Count and nonterminal boundary constants have no token emissions. |
| SOFT_KEYWORD | The scanner yields NAME for soft keyword spellings. Context belongs to the parser. |
| ASYNC, AWAIT | The C iterator maps both to NAME with extra tokens enabled. |
| TYPE_COMMENT, TYPE_IGNORE | Only the parser sets the type-comment flag. Public iteration yields COMMENT. |
| ERRORTOKEN | The C iterator exits with an exception before yielding a record. |

Five malformed streams raise TokenError with no excluded labels in the
prefix. The 46 valid programs produce all 62 remaining labels, including
EXCLAMATION in a formatted string. Native and VM comparisons each match
46 full trees and 46 public streams containing 533 records, with zero
differences, unsupported inputs or skips. The native comparator also
rejects a changed tree endpoint and token column for every input. VM
checks use the verified native serialization. This supplement does not
resolve historical scanner refusals, other tokenizer interfaces or
runtime and resource qualification.
