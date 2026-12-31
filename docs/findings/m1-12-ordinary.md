# M1-12 ordinary syntax and Windows-1252 source files

Base 84c73a3. Blood 0.0.25, Clang 19.1.7 and the CPython 3.12.16
offline oracle on Linux. Run `scripts/coral verify` for both new gates.
The [M1 criteria](../plans/m1.md) still require independent qualification.

## Ordered alternatives

Regenerate [grammar.tsv](../../tests/frontend/qualification/grammar.tsv)
from the [pinned grammar](https://github.com/python/cpython/blob/v3.12.16/Grammar/python.gram)
with `tests/frontend/qualification/grammar.py`. Its input SHA256 is
`efc77bdaffa4816c7e98e44396679d97d19a3a357b61d20790806317343fa7e6`.
The [inventory](../../tests/frontend/qualification/ordinary_cases.py)
names each rule, ordinal, upstream line, mode, field path, expected
value and three distinct sources. Run the
[checker](../../tests/frontend/qualification/ordinary.py) with
`--observations` to inspect the lexical evidence and individual outcomes.

These are structural witnesses by inspection of ordered syntax.
No CPython branch counters were collected. A source can traverse many
productions. Credit only the named occurrence, including when the
same production also occurs inside its operand. Each positive has a
competing valid source that changes the selected AST value, and a
rejected neighbor. Public token records preserve punctuation absent
from the tree. The checker also mutates ranges and token columns,
requires the competing tree to differ and rejects prior source reuse.
The native and VM tests compare the whole positive and mutant trees,
including all attributes and byte columns. They also check context,
flags and exception records against the pinned oracle. VM serialization
is compared with native only after independent native oracle checks.

| Family | New witnesses | Evidence for the selected occurrence |
| --- | ---: | --- |
| Statements, declarations, imports | 24 | Module versus Interactive root, semicolon list, newline and indent records, nested statement line, alias occupancy, parameter boundary and starred annotation |
| Patterns | 31 | Case subtree in pattern position, mapping key versus value, capture versus wildcard, signed real and imaginary operands, grouped OR tokens versus tuple |
| Expressions | 34 | Eval root versus assignment RHS, comma shape, second link in a comparison chain and outer operator at each precedence boundary |
| Lambda parameters | 13 | Slash, star, comma or colon at the named parameter plus positional-only, default and keyword-only fields |
| Targets and function types | 15 | Load receiver inside a Store target, exact next token at the base atom, Del context and all seven argument layouts under FunctionType |

For example, the witness for bitwise_or/2 is a complete eval expression
whose outer operator is XOR. Replacing it with OR selects the other
outer alternative. No inference about additional operators within
that expression is credited. FunctionType drops both kinds of star,
so the seven witnesses independently check the full argument token
layout, plus the changed arity and all argument spans. A single-entry
group pattern loses parentheses, so the check for closed_pattern/5
requires the exact parenthesized OR sequence in the case position.

Across 117 triples there are 228 exec, 96 eval, 21 func_type and six
single inputs. The same released parser behavior is visible on base
and candidate. Each engine checks 234 whole trees, 2,429 token records
and 681 requests including both masks where supported. All 76 negative
exec programs have exact status and both streams in file and command
lanes. The [prior evidence](m1-12-keys.md) remains a separate gate.

The ledger moves from 284 to 401 of 587. Of 186 uncredited alternatives,
126 are diagnostic, 49 retry references and three inline errors. The
remaining eight ordinary entries have specific evidence requirements.

* assignment_expression/1 retains its original unsuccessful negative
  control. Do not replace it with a convenient new triple.
* statement_newline/3 and /4 concern interactive blank and end input.
  A normal compiled single statement does not prove either behavior.
* func_type_comment/1 and /3 need comment-enabled controls distinguishing
  a separate comment line and an inline comment.
* expression_without_invalid/1 through /3 belong to error recovery.
  A valid expression tree does not identify the retry path.

Schema stays at 655/807. The 152 source-parser exclusions are unchanged.

## Byte source and execution boundaries

The [source reader](../../src/source.blood) implements the Windows-1252
C1 mapping in Blood. Bytes outside 0x80 through 0x9F retain their scalar
values. The five undefined bytes 81, 8D, 8F, 90 and 9D in hexadecimal
fail strict decoding. One source byte can occupy three UTF-8 bytes.
Verify original, decoded, normalized, scalar and UTF-8 positions across
checkpoints and CRLF. The existing Windows source-map refusal now has
a positive round-trip check. Two additional cases cover checkpoint
crossing and undefined input. Shift-JIS and three strict malformed
comment probes remain gaps in the 48-case map suite.

The [codec gate](../../tests/frontend/qualification/western.py) checks
all high bytes individually plus aliases, normalization, BOM conflicts,
LF and CRLF, second-line declarations, wrong codec spellings, neighboring
encodings and embedded NUL. Byte compilation diagnoses undefined input
at the translated byte position. File loading applies its own declaration
boundary and encoding error. A command string has already been decoded.

| Native comparison | Base | Candidate |
| --- | ---: | ---: |
| Valid AST and token streams | 2/145 | 145/145 |
| Valid ordinary compile requests | 2/140 | 140/140 |
| AST-mask exception or absence | 148/168 | 163/168 |
| Compile exception or absence | 143/163 | 158/163 |
| Negative file outcomes | 3/23 | 18/23 |
| Applicable command outcomes | 1/1 | 1/1 |

VM checks all 145 complete trees and token streams plus 331
classification and diagnostic wires against native. Five embedded-NUL
sources still lack structured diagnostics in both masks and disagree
on file stderr. No credit for these refusals. A separate file test
covers 24 arithmetic and pass cases plus 84 invalid tails with empty
stdout across four spellings and three newline styles. All 108 match
CPython on the candidate. The base refused the codec. These fixed
programs stay within M0. No execution capability for other syntax is
implied. There is no external codec service or runtime Python call.

Of 371 original authored rows (370 distinct), only codec-cp1252 changes.
Its two trees and public token records now match. This leaves 86/87
distinct parsed ASTs and 40/51 public token inputs exact. Shift-JIS
remains the refused valid codec. The byte input sets overlap other
tests and are counted within each lane only.

## Further valid-input probes and next work

In a separate 53-source valid native grid both masks and token records
matched on 33 before and 35 after. Four of eight codec samples still
refuse (cp1251, Shift-JIS, ISO-8859-15 and Big5). Five of nine formatted
strings refuse a name combined with a field, format spec, debug marker
or doubled brace. Each of grouping, nested lists and unary minus matched
at 63, 127 and 128 and refused at 129, 175 and 200. All six flat additions
through 200 matched. All 12 numeric trees matched including a 4,300-digit
decimal, large nondecimal integers and a subnormal float. The test adapter
converts decimal spellings for comparison. This is no proof of runtime
numeric parity. The separate resource probes retain their original
stack and output limits, including the 10,000-addition differences.

Next isolate the nesting limit in the three recursive families at
both stack budgets, measure valid and malformed inputs through the
oracle boundary and preserve CPU, memory and atomic refusal controls.
Handle longer flat chains separately from recursion. Keep the scanner
conflicts, 14 reduced differences including the pending later dictionary,
nested malformed keys, 88 stress misses, 684 independent changed misses,
160 earlier supplemental changes, missing-else ordering with deletion,
234 encoding and 59 competing errors open. Independent inventories
overlap and are not additional successes. M1-12 stays active.

## Paired startup smoke

Linux shared cloud. Alternate warm-cache CLI launches, capturing exit
and both streams. Discard 20 pairs per workload and retain 240. The
eight matched-output median ratios range from 0.9871 to 1.0164. All
paired bootstrap 95% intervals from 1,000 resamples include one.
Examples in microseconds follow.

| Input | Median parent / candidate | p95 parent / candidate |
| --- | ---: | ---: |
| M0 command | 713 / 718 | 865 / 921 |
| Dictionary diagnostic | 699 / 690 | 884 / 888 |
| UTF-8 file | 634 / 637 | 819 / 785 |
| Latin-1 file | 642 / 639 | 782 / 862 |
| ASCII file, 4 KiB comment | 694 / 695 | 1445 / 1682 |

Several p95 increases exceed 5%. Leave the shared-host dictionary
signal, dedicated tail and RSS work open. Windows-1252 command-line
file loading now completes arithmetic where the parent refused.
Candidate medians were 649 microseconds with a one-byte comment
payload and 673 with 4 KiB of high bytes. The two changed-output
groups are excluded from matched timing comparisons. The release
binary grew from 2,035,056 to 2,037,488 bytes.

## Independent review of 668ad3b

The reviewer verified 117 distinct structural alternatives across 351
new inputs. Each alternative has two matching trees and token streams
and a syntax rejection. These are structural witnesses. Dynamic PEG
branch execution remains unmeasured.

Fresh byte-source probes gained 756 exact trees and 755 exact compile
results with no previously exact losses observed. Of the 756 trees,
696 had exact token streams, 52 had oracle tokenization exceptions
and eight CR-only inputs retained token refusals. A separate 2,575-file
study gained 346 successes and 662 exact failures. Eight changed long
input failures still have the wrong diagnostic. Keep embedded NUL,
the dotted windows.1252 spelling, and malformed operators open.

The earlier worker attempts exposed duplicate ledger names, stale token
counts and a VM grouping issue. The independent harness repeated a
token check for a context-invalid yield after assuming every parsed
row carried tokens. The handoffs preserve these attempts. All six
independent project gates passed on the final candidate.

Maintain 82/96 reduced matches and 655/807 observed schema states.
Keep 88 stress, 684 independent and 160 supplemental changed misses,
nested malformed keys, scanner ordering, 234 encoding and 59 competing
errors open. These studies overlap. Prior valid-input and runtime gaps
remain. Release size increased 2,432 bytes. Shared-host measurements
leave dedicated p95 and RSS investigation open.
