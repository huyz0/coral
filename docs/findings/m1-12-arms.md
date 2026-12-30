# M1-12 grammar witnesses and source schema limits

The pinned CPython 3.12.16 inventory has **115/587 witnessed alternatives**.
The original 38 remain separate. This supplement tried 78 previously
untraced ordinary alternatives and qualified 77. The 472 untraced include
294 ordinary (one attempted but deferred), 49 retry references, 126
diagnostic and three inline errors. These are source witnesses for PEG
alternatives. They do not measure internal parser branches or execution.

## Reproduction and selection

Run `scripts/coral verify` including `qualification-arms`. For the individual
observations run `python3 -ISB tests/frontend/qualification/arms.py --observations`
after building the release executable. The last stderr line is the detail
JSON. The summary and its detail fingerprint must match
[arms.json](../../tests/frontend/qualification/arms.json).
Regenerate the unchanged index with the existing
[extractor](../../tests/frontend/qualification/grammar.py) on
[python.gram](https://github.com/python/cpython/blob/v3.12.16/Grammar/python.gram)
(SHA-256 `efc77bdaffa4816c7e98e44396679d97d19a3a357b61d20790806317343fa7e6`).

Each [case](../../tests/frontend/qualification/arm_cases.py) fixes the
rule, one-based ordinal, upstream line, exact spelling, tree selector and
required result. Use both syntax and tree shape. For example a normal
argument list at line 820 distinguishes Call from the generator shorthand,
the non-parenthesized with at 396 excludes 394, and positional plus
keyword subpatterns at 610 exclude the keyword-only form at 603.
Operators use the corresponding AST operator and operand position.
Comprehensions, control flow, handlers, definitions, type parameters
and patterns have separate cases. The semantic mutant must change the
selector. Neither incidental subrules nor invalid syntax routes earn credit.

All 234 exec sources are distinct within the supplement, with no byte
overlap found against the authored inventory and debug/name range controls.
Each of the 78 positives and 78 valid mutants matches tokens and the
whole AST. Of 78 negatives, 76 fail parsing and two yield complete
trees before failing compilation (async for and async with). Native
trees use the CPython oracle including fields and byte spans. Each of
158 successful parses also rejects a perturbed end column in the comparator.
The VM must reproduce the entire verified serialization on those 158
AST requests. VM classification and diagnostic checks cover all 468
requests against native, including the known mismatch. Each engine
matches 466/468 oracle results. File and command each match 77/78 negative
runs including exit and both streams. No skips or unsupported requests.

The sole deferred case is `assignment_expression/1` at line 699.
`(size := n)` and `(size == n)` match but `(size := )` lacks a structured
syntax error in both masks and yields generic CLI refusals. Keep the
negative and investigate error selection separately.

## Schema

The existing 111 classes and **655/807 field and attribute states**
remain observed. The [gap audit](../../tests/frontend/qualification/schema_gaps.py)
checks the exact ASDL and field index and classifies each of 152 absent
states for source compilation only. None receives observation credit.

* 118 absent end positions and one absent ImportFrom.level are optional
  integers in ASDL. CPython's generated C-to-Python conversion boxes
  integers even when zero. See [asdl_c.py](https://github.com/python/cpython/blob/v3.12.16/Parser/asdl_c.py#L1019)
  and the attribute conversion around lines 1303–1382.
  [Import construction](https://github.com/python/cpython/blob/v3.12.16/Parser/action_helpers.c#L1606)
  counts dots starting from zero.
* The other 33 are empty sequences excluded by the source productions
  listed per field in the audit. Suites require statements, empty braces
  yield Dict, a single pattern collapses instead of creating MatchOr,
  and an interactive newline produces Pass or exits without a module
  (grammar lines 99–106 and [interactive exit](https://github.com/python/cpython/blob/v3.12.16/Parser/pegen.c#L12)).

For these absent states the resulting classification is 152 unreachable
from this source parser, zero awaiting examples and zero known unsupported
source states. Constructed AST objects and combinations of reachable
fields are outside this classification. This does not establish general
ASDL parity.

## Remaining work

Next target parameter and argument partitions, slicing and target
productions with discriminating controls. Retry rules need stronger
evidence than the final error message. Keep the installed mutations
at 460/475 distinct matches, grouped targets and deletion diagnostics,
codec, numeric, depth and resource gaps open. The named-lookup memory
trigger and dedicated quiet-host tail study remain open. This test-only
change adds no runtime support. M1-12 remains active.
