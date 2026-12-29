# DIAG · Public M1-11 diagnostic references

Prepared on `d7cc4ca7a44ae5936bf6182a5a7c1d7a4df476a5` for the
[parallel brief](../plans/parallel.md). No interpreter or gate changes.
These are original trusted examples based on the [M1 cases](../plans/m1.md),
the [tagged grammar](https://github.com/python/cpython/blob/v3.12.16/Grammar/python.gram)
and manual boundary variations. The [generator](../../tests/frontend/diagnostics/oracle.py)
defines all inputs and four single-edit mutations. No candidate output feeds
generation. This is public regression data, separate from qualification.

## Reproduction

From the repository root on Linux x86-64 with procfs, CPython 3.12.16 final
and a UTF-8 environment, run the following commands.

```sh
d=tests/frontend/diagnostics
python3 -I -S -B -X utf8 "$d/test_oracle.py"
python3 -I -S -B -X utf8 "$d/oracle.py" --generate | sha256sum
```

The test regenerates twice in fresh processes, compares both byte streams to
[v1.json](../../tests/frontend/diagnostics/v1.json), then checks every field.
Both SHA-256 digests were
`c0264965ea71d5f44234a9283324b0a38d8eabc5f676fcbc248196a95123fd58`.
Three temporary changes each produced exit 1 at the intended path. They
changed the compile offset of `return` from 1 to 2, the AST category of
`tabs` from TabError to IndentationError and one byte of `join-space`
command stderr. A supplied `--check` file provides expectations only.

## Evidence

Each ID binds exact base64 bytes, mode and filename. Seed zero denotes
authored inputs. Independent compile calls use optimization zero, no inherited
flags and either PyCF_ONLY_AST or zero. Each rejection retains the concrete
exception class, args, msg, filename, text, lineno, offset, end_lineno,
end_offset and print_file_and_line. JSON null, zero and negative values
remain distinct. Do not translate error offsets to AST columns.

| Stage | Count | AST only | Compile | Examples |
|---|---:|---|---|---|
| decode | 4 | reject | reject | BOM conflict, cookie, malformed bytes |
| scan | 12 | reject | reject | tab ambiguity, dedent, joins, leading zero |
| parse | 11 | reject | reject | missing suite, Unicode CRLF, multiline comma, f-string |
| scope | 7 | accept | reject | nonlocal, duplicate parameters, walrus rebinding |
| compile | 11 | accept | reject | return, break, await, except*, pattern capture |
| valid | 3 | accept | accept | zero-ok, join-ok, arg-ok |

All 48 records replayed identically. The fourth mutation, `arg-still-duplicate`,
remains a scope rejection. Stage names assign investigation to a frontend
area. Only the AST versus full compile boundary is measured directly.
For example, invalid byte decoding can surface during literal processing.
No private pass or first-pass retry location is inferred from final errors.

## CLI boundary

Only trusted exec rejections reach a subprocess. File mode uses the same
bytes under the literal path `/proc/self/cwd/diag.py` in a private working
directory. API observations use a separate empty directory so contextual
errors cannot fetch unrelated source text. Command mode preflights decoded
text as `<string>` both as supplied and with the appended newline, in that
order. Each subprocess gets only LC_ALL=C.UTF-8 and TZ=UTC, the options
above, closed input via /dev/null and captured pipes. UTF-8 decoding preserves
all output bytes on round trip, including whitespace and literal filenames.

All 41 file and 38 command launches returned 1 with empty stdout. Two eval,
two single and three valid cases omit both CLI forms. Two byte inputs cannot
be UTF-8 arguments and the unknown cookie compiles as decoded command text,
so all three omit command execution. File and command rendering can differ.
For `return`, only file stderr contains the source and underline.

This sample does not exhaust codecs, grammar diagnostics, flags, warnings
or platforms. No Coral comparisons, throughput or parity credit. M1-11
requires M1-10 and may need M3 scope analysis. Keep that gate open.

## Integration review

Independent review accepted `7cddb833ab73c9a7cb34969b3e3233a5699093f0`
for reference use. It confirmed all 48 records, 41 file and 38 command
observations, 20 independent probes and 11 detected comparator mutations.
After interrupted attempts the reviewer completed verification with the
checkout and compiler cache on disk.

Public `tokenize` completed for `leading-zero`, `closer`, `invalid-char`,
`invalid-utf8` and `second-cookie` despite AST rejection. Keep these labels
for investigation only. They establish neither internal failure stages nor
Coral parity. M1-11 remains open.
