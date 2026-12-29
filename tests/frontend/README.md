# Frontend reference fixtures

Run from the repository root on CPython 3.12.16.

```sh
python3 -I scripts/frontend_oracle.py
python3 -I tests/frontend/test_oracle.py -v
python3 -I scripts/frontend_oracle.py --generate > build/regenerated.json
cmp tests/frontend/v1.json build/regenerated.json
```

Create `build/` first on a fresh checkout. The tests repeat generation in two
fresh processes and compare both byte streams to the checked-in fixture.
The default command compares the frozen fixture to live observations. It
emits JSON counts and fails for missing cases, differences or unsupported
results. This tests the reference only. Coral has no frontend adapters yet.

## Version 1

The immutable inputs live in `SOURCES` in the script. They include the six
[bootstrap probes](../../docs/findings/bootstrap.md), Unicode, return scope,
empty input, CRLF and a missing final newline. Seed 0 means hand-written.
The schema, producer (reference interpreter) and seed apply to every case.
The ID binds canonical base64 bytes, filename, mode, compiler flags and
optimization. Preserve these fields when filling adapter results. Never
interpolate decoded bytes into test code.

Each case has three outcomes. Successful compilation means acceptance only.
The independent parse uses the same arguments plus `PyCF_ONLY_AST`. Both
disable inherited flags. No code object runs. Rejections must match category,
message, filename, text and all diagnostic coordinates including nulls.
For example, return outside a function parses successfully and fails compilation.

AST nodes carry named fields in schema order and attributes. Missing values
use `{"missing":true}`, distinct from JSON null. Constants use a type name
and Python repr. AST columns count UTF-8 bytes. Public byte-reader tokens
include ENCODING, exact operator names, text, start/end pairs and original
line strings. Token columns count characters. Both use exclusive ends.
A rejected compilation requires an explicit token skip with reason
`compile rejected`. Diagnostic offsets stay in CPython's own units.

## Adapter contract

Pass a complete envelope with the same inputs and independent observations.
The producer field identifies the reference target. The engine label identifies
the adapter. For example, to exercise the comparison path with the fixture
as a stand-in, run

```sh
python3 -I scripts/frontend_oracle.py --compare tests/frontend/v1.json --engine replay --case unicode
```

Case order and JSON object order are immaterial. Array order matters.
Selection limits outcome comparison after checking all IDs, inputs and
outcome presence. Omit `--case` for qualification. An unavailable accepted
lane can report `{"status":"unsupported","reason":"no parser"}`. This
counts separately and fails the command. Reporting unsupported on an
expected rejection counts as different. The two token skips are excluded
from matches. These counts say nothing about runtime execution support.
