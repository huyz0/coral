# M1-12 — contextual missing-comma diagnostics

On eddbd9a, the bytes API reports plain syntax at the second parameter
in `def z(x=1 b=2): pass`. CPython 3.12.16 suggests a comma over
`1 b`. In `def z(x b=2): pass` it points at `b` with plain syntax.
The parser now records the disjunction completed by the expression
grammar. For a complete stream, require that operand at the failure,
an enclosing delimiter and a second expression. Lambda bodies and
conditional alternatives keep their own starts. Parameter and import
names cannot supply the operand. A bare name followed by a string and
leading soft keywords are excluded. An expression spanning a physical
line boundary can also change the displayed line terminator.
Partial scanner retries retain the previous path.

## Accounting against the published parent

Of 475 distinct invalid edits, 396 already matched. Both compile masks
now match 443. The 20 missed suggestions are fixed, including eight
call sites, seven dictionaries, four function definitions and one tuple
subscript. Of 46 plain syntax controls, 27 lost an incorrect suggestion
and now match. The other 19 and all 13 remaining error cases are unchanged.
Of those 32 failures, 15 lack a diagnostic, 14 differ first in message,
two in source text and one in category. Counting paths gives 446/478,
up from 399/478. All 682 distinct installed originals and 208 distinct
valid edits retain their previous results. No installed source was run.

The two full 1,372-row observation vectors differ only on those 47 edits.
Each changed syntax and compile record now agrees with the oracle,
including class, arguments, offsets, text and end range. The original
102 deletion histories are unchanged. Full original matches within them
rose from 23 to 70 and reduced matches from 20 to 64 (64 of 96 distinct).
Every remaining reduction still has its pinned signature. The private
reproduction lists each transition by key and digest. These results
explain the updated stdlib and reduction fingerprints. The original
authored fingerprint is unchanged.

## Focused coverage and witnesses

[comma_ranges](../../tests/frontend/qualification/recovery.py) contains
244 requests on 124 byte strings. Both roots for statements and all four
for expression forms are exercised. There are 148 AST-only and 118
ordinary exceptions, 96 successful AST/token comparisons and 78 successful
ordinary compilations. The 46 eligible refusals match file and command
output separately, including empty stdout after a print prefix. The VM
compares 440 records with native. The earlier 360-source adjacency study
now matches 180 valid neighbors and 180 ordinary exceptions (previously
36 exceptions). These sets overlap.

Zero-based positive examples below have a paired deletion at the next
index. The links are syntax witnesses by inspection, without PEG branch
instrumentation. See [grammar](../../tests/frontend/qualification/grammar.tsv)
and [fields](../../tests/frontend/qualification/fields.tsv).

| Index | Production | Present ASDL fields |
| --- | --- | --- |
| 0, 12 | default, param_with_default, param_maybe_default | arguments.defaults, arguments.kw_defaults |
| 24 | kwarg_or_starred | Call.keywords, keyword.value |
| 48 | kvpair | Dict.keys, Dict.values |
| 72 | slices | Subscript.slice |
| 144 | lambdef | Lambda.body |
| 168, 180 | param_no_default, import_from_as_names | arguments.args, ImportFrom.names |

Examples 25 and 49 exercise invalid_expression diagnostics. The separate
pinned index still has 561 untraced alternatives and 152 unobserved field
states. No new AST classes or execution capabilities are claimed.

## Malformed type aliases and soft keywords

In the rejected 649aea4 revision, the missing separator in
`type T[A B]=int` lost the published suggestion. The corrected retry
recognizes the soft-keyword alias alternative as a subscription and
requires it to reach the same failure token. A ParamSpec blocks that
interpretation. A named bound can also introduce a bracket display in
a class or alias. Existing bound expressions keep their own start.
Function parameters and import names do not gain a subscription retry.
For adjacent expressions following a soft keyword, the keyword itself
is excluded from the span.

The [alias_ranges tests](../../tests/frontend/qualification/recovery.py)
cover 193 requests on 97 byte strings. Both masks check offsets 8–11 in
example 0. Example 1 witnesses type_alias, type_params and type_param_seq
with TypeAlias.type_params present. Example 44 covers type_param_bound,
TypeVar.bound, TypeVarTuple.name and ParamSpec.name. These are additional
examples for existing field states. The tests include 139 AST-only and
119 ordinary exceptions, 54 valid trees and token streams, 50 ordinary
successes, 50 file and 50 command comparisons, and 362 VM records.

An independent implementation-side matrix of 34,884 byte strings
found 1,261 published exact records lost by 649aea4 per mask in each
of exec and single. The correction restored all four sets and retained
every exact record of both previous builds on this matrix. This is an
authored probe, separate from the reviewer's private inputs. The earlier
44,824-template union also retained every published exact diagnostic.
The 1,430 AST-only and 1,113 ordinary losses of previously correct
messages in otherwise incorrect records no longer occur on that union.

## Limits

On a broader 12,480-source sweep, ordinary exec matched 10,076/12,440
invalid inputs, up from 4,666. There were no prior exact losses, but
104 changed records still differ. Examples include `f(match x z)`
and soft keyword lookahead. Competing errors, the 120 AST-only and 100
ordinary retry discrepancies, 606 single-mode end-offset differences
per mask, Unicode escapes, codecs, numeric and resource limits, wrapper
and scope behavior, and the 10,000-addition case remain open. Startup
benchmarks do not qualify the cumulative p95 on this shared host.
Retain the dedicated-host requirement and sustained 5% trigger. M1-12
remains active.

## Independent review of b4c65db

The reviewer replayed the rejected proposal's 3,886 API regressions
across 1,943 source and mode pairs. All matched after correction, as did
977 files and 977 commands. The blind set covered 29,651 distinct byte
strings and 118,604 mode requests. All 2,151 successful ASTs matched.
There were no losses of previously exact records in the tested sets.

Message quality still regressed on 1,580 distinct ordinary exec inputs
across overlapping studies. The published range was already wrong.
For example, in `f(A\t"v" 4)` the reference suggests a comma at offsets
5–10. The base suggested one at 3–8 and the correction reports plain
invalid syntax at 5–8. Neither version matched stderr on those 1,580
files or commands. Both kept stdout empty. Track chained operands and
incomplete soft keywords separately. In the original template union,
2,456 AST-only and 1,901 ordinary records changed but remain wrong.
Do not add these overlapping counts.

The installed set retains 686 modules and 208 valid edits. It now matches
443 of 475 distinct invalid edits, including all 20 targeted suggestions
and 27 of the 46 plain syntax controls previously missed. Keep the other
19 plain errors and 13 other failures in qualification. Check whole
diagnostics and individual message and range changes on each follow-up.
