# Frontend modes for M1-10

Public preparation on `52662a66352924192aaa4eaebd20470bb99fafec`.
Use with [M1-10](../plans/m1.md#m1-10) after M1-09. No Coral comparisons,
queue changes, performance measurements or implementation credit.

## Reproduce on Linux

Set PY to a final CPython 3.12.16 executable. Run from the repository root
with a UTF-8 locale. No installation, network, Blood or shared cache required.

```sh
set -eu
d=tests/frontend/modes
out=$(mktemp -d)
for run in a b; do
    "$PY" -I -B -S "$d/freeze.py" --generate > "$out/$run.json"
    cmp "$out/$run.json" "$d/v1.json"
done
sha256sum "$out/a.json" "$out/b.json" "$d/v1.json"
"$PY" -I -B -S "$d/freeze.py" --controls
printf ' ' >> "$out/b.json"
rc=0
"$PY" -I -B -S "$d/freeze.py" --check "$out/b.json" 2>"$out/error" || rc=$?
test "$rc" = 1
grep -Fx 'noncanonical fixture bytes' "$out/error"
"$PY" -B scripts/coral docs
```

Both regenerations and the [fixture](../../tests/frontend/modes/v1.json)
have SHA-256 `42b2e50514e635836fe53839c5e43778e633d14bf8cbee9c9b6726da4071f337`.
The [checker](../../tests/frontend/modes/freeze.py) defaults to checking the
tracked file against fresh observations. Controls first require a clean
baseline, then require the exact differing path or diagnostic for each
of 11 mutations covering byte columns, comment payload, exception class,
acceptance, flag mask, boolean versus integer, error offset, missing case,
missing CLI records, duplicate JSON keys and noncanonical bytes.

## Contract and observations

The [inputs](../../tests/frontend/modes/sources.py) are original, seed zero,
guided by the tagged [grammar](https://github.com/python/cpython/blob/v3.12.16/Grammar/python.gram),
[AST API](https://github.com/python/cpython/blob/v3.12.16/Lib/ast.py) and
[compile entry point](https://github.com/python/cpython/blob/v3.12.16/Python/bltinmodule.c).
The [shared serializer](../../scripts/frontend_oracle.py) preserves typed
constants, absent attributes and nulls. Match by stable ID and lane.
Input is exact Unicode text including line endings. A feature array means
a tuple argument. Each compile call records its complete options. Public
parse receives only type comments and feature version alongside the source,
filename and mode. It cannot accept arbitrary compiler masks. Code objects
contribute only co_flags and are never executed.

| Lane | Calls | Accepted | Rejected |
| --- | ---: | ---: | ---: |
| parse, ast.parse | 113 | 78 | 35 |
| ast, compile with PyCF_ONLY_AST | 112 | 77 | 35 |
| code, compile without PyCF_ONLY_AST | 112 | 69 | 43 |

All planned calls were observed with zero skips. The unsupported major
tuple in `version-major` has only a parse call because compile takes a
minor integer. Syntax failures retain both endpoints, raw text and filename
including nulls. Keep error offsets separate from AST UTF-8 byte columns.

- **func** covers empty and nonempty function types, expressions, single
  and double stars alone, together and after ordinary arguments, multiline
  CRLF and trailing newlines. Eleven parse and eleven fail, including
  trailing comma, bare star, invalid ordering, slash, parameter annotation,
  missing arrow or result and trailing input. All 22 code requests raise
  ValueError. In `func-full`, FunctionType has no location attributes.
  Its argtypes are plain names at byte ranges [1,3), [6,8), [12,14).
  The returns name spans [19,21). Stars leave no wrapper nodes.
- **entry, expr, lines** compare exec, eval and single on identical text.
  Only exec accepts two assignments. All three reject the function type.
- **version** pairs consecutive minors around async syntax, f-strings,
  numeric separators, reserved async, walrus, positional-only arguments,
  decorators, match, parenthesized with, exception groups, aliases, type
  parameters and quote reuse. These are best-effort gates. Both quote
  reuse probes parse. A 3.9 request rejects match in both AST lanes but
  accepts it in the code lane. A 3.6 request accepts async as a name
  in both AST lanes while code rejects it. Integer, negative, future,
  wrong-type and unsupported-major requests have separate IDs.
- **comment** pairs 17 sources with collection off and on. Check Assign,
  arg, function, for and with fields including async variants, signature
  placement, TypeIgnore tags and near misses. The enabled CRLF assignment
  preserves two trailing spaces and ends at byte 26. The first standalone
  ignore tag in `comment-ignore-1` is a newline. Duplicate signatures,
  annotated and augmented assignments, orphan comments and expression
  comments fail when enabled.
- **flag, combined** pair top-level await in eval and single, async for,
  nested sync function, Barry inequality spellings, future annotations and
  unknown bits. Await may parse before code rejects it. The await flag
  cannot legalize await inside a sync function. The combined row also
  enables type comments and requests 3.12.
- **CLI** records four independent argv, stdin, status and stream results.
  Three successful `python -m ast -a` dumps match API trees, including
  func_type and the CLI default of collecting type comments versus
  `--no-type-comments`. Public ast.parse defaults to ignoring them.
  Ordinary `-c` rejects the fixed function type with exit 1. It is launched
  only after exec compilation confirms SyntaxError. No fixture body runs.

This sample leaves other flag combinations, historical interpreter behavior,
interactive prompts, file decoding, tokenizer records, runtime semantics
and exhaustive grammar coverage open. Keep these probes separate from
the shared frontend schema and private qualification inputs.

## Integration review

Independent review accepted `a510fc3fc61dcea46ee0d2653c3916fbc547e5e0`
for public reference preparation. All 337 API observations and four CLI
results matched. The reviewer checked 1,040 AST nodes and detected all
11 supplied and 20 independent mutations. Feature versions are best effort.
Compiler flag combinations are selective, and successful code compilation
checks flags only. Interactive input and file decoding still need separate
qualification. These counts describe CPython reference coverage only.
