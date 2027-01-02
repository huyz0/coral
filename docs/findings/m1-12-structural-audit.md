# M1-12 structural coverage audit

At `940197a`, source witnesses cover **585/587 grammar alternatives**
and **655/807 AST schema states**. All 244 rules have a source witness,
including all 50 diagnostic rules named `invalid_*`. Two ordered-choice
shadows and 152 constructed states account for the remaining inventory.
They earn zero source credit. These counts describe structural coverage
only. The [M1 plan](../plans/m1.md) and [parity ledger](../parity.md)
retain separate acceptance criteria.

## Grammar and diagnostic alternatives

I regenerated [grammar.tsv](../../tests/frontend/qualification/grammar.tsv)
from the pinned CPython 3.12.16 grammar and compared it byte for byte.
As a separate check, CPython's own `pegen.build.build_parser` returned
the same ordered list of rule names and top-level alternative ordinals.
This unit excludes nested choices, lookaheads and repetitions. Witnesses
associate inputs with alternatives by inspection and differential checks.
They do not measure every PEG transition dynamically.

| Alternative category | Indexed source | Prompt only | Isolated only | Total |
| --- | ---: | ---: | ---: | ---: |
| Ordinary | 407 | 2 | 0 | 409 |
| Inside an invalid rule | 124 | 0 | 2 | 126 |
| Reference to an invalid rule | 49 | 0 | 0 | 49 |
| Inline error | 3 | 0 | 0 | 3 |
| All | 583 | 2 | 2 | 587 |

The TSV marks 38 original seeds. Use the cumulative map returned by
[type_comment_arms.inventory](../../tests/frontend/qualification/type_comment_arms.py)
to interpret its other rows. The first three extensions reach 116, 285
and 402. Two function type comment alternatives and three retry witnesses
bring the index to 407. Four expression comparisons distinguish
`invalid_expression/1` and `invalid_legacy_expression/1` from
`expression/1` and `expression/2`. The successive diagnostic, signature,
display, field, statement and type comment suites reach 475, 507, 541,
555, 578 and 583 respectively. These totals overlap by construction.

For `statement_newline/3` a blank prompt line produces a synthetic
`Pass`. For `statement_newline/4` EOF ends the session without a tree.
The native and VM prompt checks cover 36 sessions with 72 trees,
45 synthetic passes, 51 continuations, 36 exits and 12 refusals.
The 35 separate single-string controls give three trees and 32 refusals.
The inventory stays at 583 without the prompt report.

The [ordered-choice probe](../../tests/frontend/qualification/shadow.md)
explains both exceptions under deterministic retry on a fixed token stream.

* For `invalid_arguments/3`, the earlier `invalid_kwarg/2` raises on
  the shared prefix.
* For `invalid_replacement_field/11`, avoiding alternatives 9 and 10
  requires a colon and a complete format specification with a closing
  brace. That field already matches `fstring_replacement_field/1`.
  A tokenizer error about a missing brace cannot identify action 11.

Across 18 inputs per mode the ordinary trace hits neither action.
Disabling one earlier competitor at a time in disposable parser copies
yields four isolated hits for each action. This evidence concerns the
pinned oracle's ordering. Coral never links those copies.

## AST schema states

CPython's `Parser/asdl.py` parsed both `Parser/Python.asdl` and the
[normalized declarations](../../tests/frontend/3.12.16.asdl) wrapped
in a Python module declaration. Expanding the 19 definitions into
concrete classes, fields and inherited attributes reproduced all 807
ordered [inventory rows](../../tests/frontend/qualification/fields.tsv)
including types and cardinalities. The installed oracle also matched
all 111 concrete classes, bases and field order.

| State | Source | Constructed only | Total |
| --- | ---: | ---: | ---: |
| Concrete class observed | 111 | 0 | 111 |
| Field present, sequence nonempty where applicable | 188 | 0 | 188 |
| Optional field absent | 36 | 1 | 37 |
| Sequence empty | 40 | 33 | 73 |
| Attribute present | 280 | 0 | 280 |
| Attribute absent | 0 | 118 | 118 |
| All | 655 | 152 | 807 |

The set of uncredited rows exactly equals the targets of
[schema_constructed.py](../../tests/frontend/qualification/schema_constructed.py).
The parser supplies both end positions for 59 classes and an integer
for `ImportFrom.level`, including zero for absolute imports. The
[sequence analysis](../../tests/frontend/qualification/schema_gaps.py)
identifies 33 sequences that source syntax requires to be nonempty.
For example, empty braces produce a dictionary and prompt EOF yields
no `Interactive` node. Five constructed trees exercise representation
and serialization against the oracle, with native and VM agreement
and parsed import controls at levels 0, 1 and 3. This establishes
individual state coverage without asserting validity of arbitrary
state combinations or execution of constructed trees.

## Operation span handoff

The [M2 fixtures](../../tests/frontend/qualification/m2.json) preserve
source bytes, including CRLF, and SHA-256 for five programs. I checked
each identifier, source and digest and independently walked AST-only
oracle output child first. All eight binary operations and four calls
matched in order. Positions use one-based lines and zero-based UTF-8
byte columns with exclusive ends.

| Fixture | Operations in fixture order |
| --- | --- |
| unicode | BinOp 1:10–1:17, BinOp 1:5–1:17 |
| crlf | BinOp 2:5–2:12, BinOp 1:6–2:12 |
| multiline | Call 2:4–2:9, Call 3:6–3:11, BinOp 2:4–3:11 |
| same-line | Call 1:5–1:9, Call 1:16–1:20 |
| astral | BinOp 1:8–1:13, BinOp 1:18–1:23, BinOp 1:7–1:24 |

The authored gate checks the native adapter and changes the first
start column of each fixture as a negative control. In this audit,
shifting each start and end column independently by one byte produced
24/24 differences at the expected operation and field. The [M2 plan](../plans/m2.md)
still owns instruction mapping, synthetic operations, span lifetime
after frontend release and retained memory measurement.

## Evidence boundary

The [valid-input comparison](m1-12-valid-inputs.md) used `94e1704`.
Only its write-up, parity and queue differ at `940197a`. I compared the
verification report and separate supplement results from that revision
with the rebuilt inventories. The following command reproduces the
inventory with an existing successful prompt report.

    python3 -ISB -X utf8 tests/frontend/qualification/coverage_summary.py --prompt-report build/prompt.json

The summary reports `gates_run=false`. Run the supplements separately
from `scripts/coral verify`. Prompt and parser tracing require a trusted
CPython 3.12.16 source tree and static test library as described in
the ordered-choice probe. The installed interpreter alone cannot
replace those controls. CPython serves only as an oracle. This audit
adds no qualification for arbitrary diagnostics, runtime behavior,
resource limits or dedicated-host p95 and RSS.
