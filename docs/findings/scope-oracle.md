# Scope observations for M1-11

Of 60 inputs that built an AST, **36 failed full compilation**. Of those,
23 also failed the public symbol-table call. The other 13 include loop
jumps across a definition boundary. Keep all three observations separate
when evaluating [M1-11](../plans/m1.md#m1-11) and future M3 scope work.

## Reproduction

Run from the repository root with CPython 3.12.16 final. The
[generator](../../tests/frontend/scopes/freeze.py) defaults to replay.
Only `--emit` prints fresh fixture bytes.

```sh
set -eu
dir=tests/frontend/scopes
tmp=$(mktemp -d)
python3 -IB "$dir/freeze.py" --controls
for i in 1 2; do
    python3 -IB "$dir/freeze.py" --emit > "$tmp/$i"
    cmp "$dir/v1.json" "$tmp/$i"
done
sha256sum "$dir/v1.json" "$tmp/1" "$tmp/2"
python3 -IB scripts/check_docs.py
```

Both regenerations and [v1.json](../../tests/frontend/scopes/v1.json)
had SHA-256 `e2aae53977777d18cdcf9dbf4525b5bf8ef75cf0b79fc6299e31e51a2d90b9d4`.
Replay compared 62 cases across three APIs with zero differences, skips
or unsupported observations. All 14 in-memory mutations failed at the
intended path, including a one-byte end shift for π, a boolean in place
of a line number, changed closure flags, acceptance, stage and diagnostics.

## What the stages mean

The [inputs](../../tests/frontend/scopes/sources.py) are original public
examples and bounded variants (seed zero). They address the nested flow
gap in the [grammar map](statement-grammar-map.md) at Coral
`7a0f0287b2d9cf186ffb5577e6e4ff905fd7a0c4`. After stripping outer whitespace,
no source repeated one in [STMT](statement-oracle.md), [DIAG](diagnostic-oracle.md)
or [MODES](frontend-modes.md). This check allows related syntax.

Each call starts independently from the same Unicode text and synthetic
filename in exec mode, even after rejection. Both compile calls disable
inherited flags and use optimization zero. Only the AST call sets
`PyCF_ONLY_AST`. Public `symtable.symtable` takes source, filename and mode.
Stage labels identify the first rejecting API in this comparison order.
They imply no internal phase boundaries for CPython or Coral.

| Stage | AST | symtable | compile | Cases | Examples |
| --- | --- | --- | --- | ---: | --- |
| ast | reject | reject | reject | 2 | bad-decl, bad-walrus |
| symtable | accept | reject | reject | 23 | global-barrier, nonlocal-annotation, walrus-later |
| compile | accept | accept | reject | 13 | break-function, continue-else, group-jump, duplicate-pattern |
| accept | accept | accept | accept | 24 | break-local, continue-outer, late, starred, walrus-nonlocal |

* The [shared tree serializer](../../scripts/frontend_oracle.py) records
  fields, contexts, typed constants, nulls, missing attributes and locations.
  AST lines start at one. Columns are zero-based UTF-8 byte offsets with
  exclusive ends. In `closure`, π spans bytes 10 to 12 on a CRLF line.
* Symbol tables preserve child order, block name, type, line, nesting,
  optimization and all 11 public Symbol predicates keyed by identifier.
  In `inlined` the lambda appears directly under f. In `generator` an
  intervening genexpr owns x. In `walrus-nonlocal` both g and its genexpr
  report n as assigned, free and nonlocal. The snapshots omit unstable
  table IDs, symbol iteration order, namespace object links and private flags.
* Each rejection retains category, message, filename, text, both line and
  offset pairs, print_file_and_line and exception args (tuples as arrays).
  Preserve offsets verbatim, including nulls, independently of AST columns.
  For example `global-read` has null text and offsets 9 and 21 in both
  rejecting calls.

## Coverage limits

The loop pairs contrast nested functions, async functions and classes with
a fresh inner loop and with an outer loop still active in an inner else.
Directive pairs vary parameters, prior assignment, annotation, read, delete
and pattern capture. Other examples cover class lookup, normalized names,
import bindings, list, set, dict and generator comprehensions, assignment
expressions, async restrictions and exception groups.

This sample omits exhaustive directive ordering, generic type scopes,
other modes and flags, byte decoding, warnings, tokens, CLI rendering and
bytecode comparisons. No fixture body ran. There are no Coral observations,
builds, performance measurements or changes to qualification totals here.

## Integration review

Independent review accepted `4e54261080a4c7de92f381f32698e2bf0b9a6ba2`
as reference data. The reviewer matched all three API results for 62 fixtures
and 30 additional cases and caught 14 supplied and 26 independent mutations.
The coordinator compared all 62 sources with the 142 [HANDLERS](handler-oracle.md)
records. No source bytes matched after trimming surrounding whitespace.
This check leaves similar syntax possible. The observations establish neither
CPython internal pass order nor Coral compatibility.
