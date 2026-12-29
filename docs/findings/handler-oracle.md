# Handler references for M1-10 and M1-11

These public [inputs](../../tests/frontend/handlers/sources.py) extend the
[statement map](statement-grammar-map.md) at
`7a0f0287b2d9cf186ffb5577e6e4ff905fd7a0c4`. They target
[CPython 3.12.16 try and handler productions](https://github.com/python/cpython/blob/v3.12.16/Grammar/python.gram#L412-L436)
and the [ASDL fields](../../tests/frontend/3.12.16.asdl).
All 142 mode and byte pairs are distinct from the frozen
[STMT](statement-oracle.md), [DIAG](diagnostic-oracle.md) and
[MODES](frontend-modes.md) inventories at this base.

## Reproduce

From the repository root, set PY to final CPython 3.12.16. The standalone
[checker](../../tests/frontend/handlers/freeze.py) imports the existing
[oracle](../../scripts/frontend_oracle.py) read-only. It compiles trusted
sources in an empty temporary directory and never executes a fixture.

```sh
set -eu
d=tests/frontend/handlers
tmp=$(mktemp -d)
for run in a b; do
    "$PY" -I -S -B -X utf8 "$d/freeze.py" --generate > "$tmp/$run.json"
    cmp "$tmp/$run.json" "$d/v1.json"
done
sha256sum "$tmp/a.json" "$tmp/b.json" "$d/v1.json"
"$PY" -I -S -B -X utf8 "$d/freeze.py" --controls
"$PY" -I -S -B -X utf8 "$d/freeze.py" --check "$tmp/a.json"
```

Both generations and [v1.json](../../tests/frontend/handlers/v1.json) have
SHA-256 `a1c0efb91437542cf81bb4f3a766083cb1f962a43d5034da6de35f00afe089db`.
Default replay checks the entire frozen file. After a clean replay, 17
in-memory controls require the intended mismatch path or error, including a
one-byte shift of the handler end and a cut inside a four-byte name, context,
binding, node kind, stage, both acceptance lanes, diagnostic fields, malformed
inventory and noncanonical bytes. No CI setup is required.

## Measured outcomes

Each `handler-<stem>-<mode>` uses its ID in angle brackets as filename.
Seed zero denotes authored examples and fixed combinations. Decode source_b64
for original UTF-8 bytes. Two independent compile calls use dont_inherit=True,
optimize=0 and flags zero, adding PyCF_ONLY_AST only for the AST lane.
Stage describes this observable boundary. Internal parser retries, scope
checks and code generation passes are unobserved.

| Stage | AST | Code | exec | single |
| --- | --- | --- | ---: | ---: |
| valid | accept | accept | 23 | 20 |
| compile-only-rejection | accept | reject | 10 | 10 |
| ast-rejection | reject | reject | 38 | 41 |

Replay matched 142/142 records with zero differences, skips or unsupported
reference calls. The 63 trees include 39 Try, 32 TryStar and 74 ExceptHandler
nodes. Compare every recursive field and attribute, preserving list order,
nulls and missing fields. All 810 located nodes use one-based lines and
half-open UTF-8 byte columns. Errors retain concrete category, msg, filename,
text, lineno, offset, end_lineno and end_offset in the original API units.

## Coverage by stem

- Both plain and star families cross none, else, final and both with a
  multiline tuple, a gap comment, CRLF and two operations on one line.
  In star-both the handler spans (2, 0) through (6, 24). The decomposed
  alias normalizes to the string é. The target 𝑥 becomes x with Store
  context and spans bytes [4, 8) on line 6. Multi tests repeated handlers.
- Mixed-forward and mixed-reverse fail during AST construction. Bare-before
  and bare-twice build trees before code rejects the default handler order.
  Bare-star, no-clause, no-handler, orphan clauses, late handlers, repeated
  tails and else-after-final cover invalid placement. Colon and indent
  variants isolate try, typed, bare, starred, else and finally headers.
- Comma, attr, tuple, empty-as and keyword fail early. Debug and global
  bindings fail only in code. Nonlocal captures the handler binding in a
  nested function. Await-handler and async-handler vary enclosing scope.
- Outer-break, outer-continue and nested-return compile for ordinary
  handlers only. Inner-loop and inner-def keep transfers inside the starred
  suite. Star-tail-return exercises transfers in sibling clauses.
  Inner-plain and nested-eof permit different handler families on separate
  try nodes. Nested-eof lacks a final newline and both trailing cases add
  another statement. These three pass exec and fail both single calls.

This sample excludes token streams, alternate flags and encodings, interactive
prompt behavior, CLI rendering, warnings, execution, binding cleanup and
exception group dispatch. Grammar coverage is selective. There are no Coral
comparisons, performance measurements or qualification claims.

## Integration review

Independent review accepted `e53774f3f39a70acc57eb1b35acc0a27f3bfc1ce`
for CPython reference use. The reviewer checked 810 located nodes, replayed
123 separate cases and detected 17 supplied and 21 independent mutations.
No source and mode pair overlapped STMT, DIAG, MODES or the root frontend
records. Coral parsing and exception handling remain untested by this corpus.
