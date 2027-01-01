# M1-12 · Diagnostic grammar and constructed trees

[PR #1](https://github.com/huyz0/coral/pull/1) landed at `2fab343`.
The fetched tree matched the accepted head `293c35a`. That revision
restored the [frozen library replay](m1-12-expression-retries.md).

## Two routes through the AST inventory

The [field inventory](../../tests/frontend/qualification/fields.tsv)
has 807 entries. All have evidence across two disjoint routes. Source
parsing still demonstrates **655/807**. These comprise 111 classes,
264 field states and 280 attribute states. The statement tests compare
complete trees before crediting source observations.

The other **152/807** are [unreachable from source](m1-12-arms.md).
The new [constructed tests](../../tests/frontend/qualification/schema_constructed.py)
compare hand-built Blood trees against CPython 3.12.16 AST constructors.
They cover 118 absent end coordinates, one absent import level and
33 empty sequences. For example, an empty Interactive body can be
constructed even though a prompt blank produces a Pass. No constructed
tree is compiled or executed. These comparisons establish representation
and serialization only. They do not validate arbitrary tree combinations,
a public constructor API or execution semantics.

The former unsigned integer in [ImportFrom](../../src/ast.blood)
could not represent an absent level. The field is now optional.
The [parser](../../src/imports.blood) always supplies a level including
zero. A parsed control checks absolute and relative levels 0, 1 and 3.
Four more trees check an empty Interactive, both end coordinates
missing, and each coordinate independently missing. Each missing or
empty state is challenged by deleting the member and by changing its
value. Native compares to the independent oracle and the VM reproduces
the five native serializations.

## Diagnostic alternatives

The [64 pairs](../../tests/frontend/qualification/diagnostic_cases.py)
add 40 diagnostic arms and 24 retry references to the previous 411
structural witnesses. There are **475/587** in total. The 112 remaining
are 84 diagnostics, 23 retry references, three inline errors and
statement_newline/3 and /4. Grammar lines and unique sources are checked
against the existing index. No dynamic PEG counts are inferred.

Each exec input has a distinct repair. For example, a valid starred
handler before a second malformed starred handler selects the starred
loop. Adding the missing colon and suite exposes a TryStar. The
[supplement](../../tests/frontend/qualification/diagnostic_arms.py)
checks public tokens on both versions, the full repaired tree, and
syntax and ordinary compilation records. Each invalid file and command
must match the oracle's streams and status.

## Reproduction and independent review

Use the [pinned installation](m1-12-expression-retries.md). Run
`scripts/coral verify` and `scripts/coral qualify`, then run
`python3 -ISB -X utf8` on schema_constructed.py and diagnostic_arms.py
under tests/frontend/qualification. Keep the previous supplements.

Independent review accepted `2000fbd` and `722935d`. Replacing absent
level with zero failed in three variants. Message, offset, end and
duplicate witness mutations failed. Both adapters produced identical
results for 916 frozen inputs. Syntax had 561 exact, 244 different and
111 missing records. Normal compilation had 432 exact, 169 different
and 111 missing records among 712 applicable inputs. A separate 80
exec inputs had 43 exact, three different and 34 missing per lane.
All 484 previously adverse records stayed unchanged. Preserve the
[earlier diagnostic and resource studies](m1-12-retry-arms.md), codec,
runtime, warning and dedicated-host p95 and RSS debt. M1-12 stays active.
