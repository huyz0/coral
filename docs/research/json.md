# JSON string escaping in Blood

2026-12-29 UTC · Coral `52662a66352924192aaa4eaebd20470bb99fafec` · [M2](../plans/m2.md) and [M5](../plans/m5.md)

**Defer until application profiles justify a port.** First isolate
`_json.encode_basestring_ascii` for exact immutable ASCII strings. It can
serve both keys and values and has one owned, printable ASCII result. It
avoids recursive containers, codecs, number formatting and hook dispatch.
Count how often real payloads reach it before widening eligibility. The
decoder needs an explicit diagnostic policy even for a single quoted string.

## Evidence boundary

Examined the following sources on the date above. IDs are Git blob prefixes
in CPython **v3.12.16**. Installed Python files matched all four tagged blobs.

- [json](https://github.com/python/cpython/tree/v3.12.16/Lib/json)
  `__init__.py` ed2c74771ea8, `decoder.py` 5e5effeac025,
  `scanner.py` 090897515fe2, `encoder.py` 3595ca7e8168.
  [Native module](https://github.com/python/cpython/blob/v3.12.16/Modules/_json.c)
  c90de05b046b0040, especially ascii_escape_unicode, scanstring_unicode,
  scanner and encoder call slots. Installed extension observed separately,
  build provenance beyond the interpreter version unverified.
- [Regression inventory](https://github.com/python/cpython/tree/v3.12.16/Lib/test/test_json)
  uses fresh accelerated and blocked imports. Prioritize test_scanstring
  (surrogates, bad escapes, overflow), test_unicode, test_speedups (private
  calls and truth conversion), test_decode (numeric and bytes boundaries),
  test_fail (truncation) and test_recursion (cycles and nesting). Inspected
  sources only. Run upstream suites separately in isolation when supported.
- [Blood 0.0.25](https://github.com/anomalyco/blood/releases/tag/v0.0.25)
  per [workspace](../../workspace.blood) and installed
  `share/skill/references/language.md` lines 102 and 407–433. Documentation
  only. No compiler runs or runtime dependency changes.
- Original observations and checks. Before incorporating code, translations
  or tests into Apache-2.0 Coral, audit file history and notices, retain
  applicable [CPython license](https://github.com/python/cpython/blob/v3.12.16/LICENSE)
  and copyright text and summarize derivative changes. Check separate
  third-party terms. For Blood redistribution review bundled MIT notice,
  THIRD-PARTY-NOTICES.md and UNICODE-LICENSE.txt. No upstream files imported.

## What an implementation must preserve

| Public surface | Observable behavior and dependencies |
| --- | --- |
| `load(fp)`, `loads(s)` | Read via fp.read(). Text with an initial BOM fails at 0. bytes and bytearray use BOM or zero-pattern detection for UTF-8/16/32 and surrogatepass. Invalid UTF-8 can raise UnicodeDecodeError before scanning. Keep byte offsets separate. |
| `JSONDecoder.decode`, `raw_decode(s, idx=0)` | decode skips JSON whitespace and rejects trailing data. raw_decode starts at idx without skipping and returns the first end index, exclusive. Preserve custom cls and overridden methods. |
| String scan | Accept escaped quote, backslash, slash, b/f/n/r/t and exactly four hex digits per Unicode escape. Combine adjacent escaped high and low surrogates into one supplementary character. Preserve lone halves and a literal high followed by an escaped low as separate code points. A malformed second escape still fails. strict=False permits raw U+0000–001F, without relaxing escape syntax. |
| Numbers and objects | Default -0 becomes integer 0, -0.0 retains sign. parse_int and parse_float receive original lexemes including exponent case. Preserve default integer conversion limits. parse_constant handles NaN and signed infinities (Infinity, -Infinity), excluding booleans and null. Duplicate names overwrite values in first insertion order. object_pairs_hook gets ordered duplicates and supersedes object_hook. Both operate inside out, including empty objects. |
| `dumps`, `JSONEncoder.encode` | Quote strings. Escape quote, backslash and controls, leave slash alone. Use short named control escapes when available. ensure_ascii=True escapes DEL and above with lowercase four-digit hex, including two escapes for supplementary characters. False can return lone surrogates, so writing to a text stream can fail separately. |
| Container encoding | Distinguish bool from int. Keys can collide after string conversion. skipkeys drops unsupported keys, sorting mixed keys may raise. Preserve separators, indentation, default conversions, custom classes and allow_nan=False errors. Track active ancestors for circular checks, allow repeated siblings. |
| `dump`, `JSONEncoder.iterencode` | Iteration exposes chunk boundaries and write failures. In partial, two writes precede the failing default callback. The wrapper can encode a top-level string directly. One-shot encoding with indent=None can use make_encoder. Streaming and indentation use Python traversal which may still call native string helpers. |

Private import obligations are separate. Preserve module and type identity,
argument binding, coercion, result shapes and exception paths even when a
public wrapper would reject or transform the call.

| _json entry | Direct contract to qualify |
| --- | --- |
| `encode_basestring_ascii(s)`, `encode_basestring(s)` | Single positional string, quoted ASCII or Unicode text respectively. bytes fail. Check str subclasses separately. |
| `scanstring(s, end, strict=True)` | Positional only. end is just after opening quote. Returns text and index following closing quote. Negative end raises ValueError. Test index overflow and strict truth callbacks independently. |
| `make_scanner(context)` | Type _json.Scanner. Callable (string, idx) can raise StopIteration(idx) on a miss. raw_decode translates that into JSONDecodeError. Preserve context attribute reads, numeric hooks, key memoization and cleanup. |
| `make_encoder(markers, default, encoder, indent, key_separator, item_separator, sort_keys, skipkeys, allow_nan)` | Type _json.Encoder. Callable (obj, _current_indent_level) returns chunks, a one-element tuple in chunks below. Verify large outputs separately. Preserve flag truth tests and custom encoder callbacks. |

### Diagnostic decision

The reference build normally imports _json. Target that behavior even on
Coral's generic path when emulating the accelerated configuration. Keep the
blocked-import profile separate. Using the unmodified pure scanner as a
fallback would make diagnostics depend on optimization eligibility.

JSONDecodeError stores msg, doc and zero-based code point pos. Count LF
before pos for one-based lineno and compute one-based colno from the last
LF. Keep the original decoded document alive. The astral character in extra
counts once, yielding (7, 2, 2). hex points at the u (2), badlow at the
second u (8), unclosed at the opening quote (2). Two differences in the
shared cases follow. Both inputs have a quote, é and 😀 before the fault.

| ID | Native msg and (pos, line, column) | Blocked import |
| --- | --- | --- |
| escape | `Invalid \escape` (3, 1, 4) | `Invalid \escape: 'q'` (4, 1, 5) |
| control | `Invalid control character at` (3, 1, 4) | `Invalid control character '\t' at` (4, 1, 5) |

### Runtime boundaries

- M2 should expose checked lengths, a code point cursor with a separate
  byte offset, owned text construction capable of isolated surrogates,
  canonical numeric conversion and structured failures. Blood str assumes
  UTF-8. Lossy decoding would change values. The documented strict
  std.json.Cursor offers borrowed raw spans and owned UTF-8 strings with
  std.json.Bad. That contract alone cannot guarantee hooks, surrogate
  fidelity, nonfinite tokens or Python error locations. No external parser
  or CPython linkage proposed.
- For the first trial guard exact type, proven ASCII representation and
  selected helper before work. Scan safe runs as borrowed bytes, append
  spans and escapes to std.bytes.Bytes, check size arithmetic (at most
  6n + 2 bytes here) and return owned text. Never let an arena view escape.
  Compare pre-sizing against growth later. A Unicode expansion needs up
  to 12 bytes per code point plus quotes overall. Do not split UTF-8 or
  combine adjacent surrogate code points during encoding.
- M3 calls, exceptions and iteration plus M4 identity, GC, mutable
  containers and subclasses gate full traversal. Root input, partial
  results, memo, markers, iterator and pending exception across callbacks.
  Record progress after each effect. late already called two hooks when
  syntax fails. reenter must propagate the original exception once.
  Test mutation, same-decoder reentry, cleanup and forced misses before
  optimizing. Never restart after a hook or write. M5 still needs imports,
  re, codecs, I/O, json.tool and package behavior independently of M6 ABI.

## Proposed experiment

The shell block generates short unique ASCII fields (1024), long multilingual
strings (16) and dense control, quote, backslash and lone-surrogate inputs
(32). Each input and output digest frames UTF-8 surrogatepass bytes with
an unsigned eight-byte big-endian length per item. The latter two groups
force fallback in the initial trial. Also test exact ASCII escape-heavy
controls, empty strings, subclasses and allocation failures. Compare every
result and event with the pinned oracle before timing. Include forced misses
and a deliberately corrupted result to validate the comparison.

Later compare generic, forced Blood and automatic on the same data under
the [performance protocol](../plans/performance.md). Count hits and misses,
measure import, first call, throughput, allocation, peak and retained memory
and binary size separately. Use nested event records with repeated keys for
public dumps and reserve a distinct application export for independent
qualification. Reject if faster primitive results fail to improve end-to-end
time beyond run variation or regress fallback workloads beyond agreed
budgets. Profile loads separately with escaped keys, duplicates, hooks and
late invalid suffixes before considering a scanner.

## Reproduce on CPython only

Set and export PY to the absolute pinned interpreter path. Run this block
in a POSIX shell, capturing stdout unchanged. Each process starts isolated
with site and bytecode writes disabled. Native means CPython with _json.
Pure blocks it before importing json. Expected SHA-256 of 82 LF-ended lines
is `730cd98c67dbc6f8f2871c726ceaa573193d88eb5174647ffa35248f25c578c8`
on Linux x86-64. Of 35 shared observations, 33 agree and two differ.
Six direct observations apply only to native. Three dataset digest pairs
agree across modes. No planned probes skipped. Exceptions are observations,
not pass counts. No Coral comparisons, upstream suite runs, timings or
compatibility credit. Unchecked areas include tracebacks, resource limits,
full signature and subclass behavior, malformed codec matrices and fuzzing.

```sh
set -eu
for mode in native pure; do
  "$PY" -I -B -S - "$mode" <<'PY'
import sys, hashlib
assert sys.implementation.name == 'cpython' and sys.version_info[:3] == (3,12,16)
mode = sys.argv[1]
if mode == 'pure':
    sys.modules['_json'] = None
import json as j
assert all((x is None) == (mode == 'pure') for x in (
    j.decoder.c_scanstring, j.scanner.c_make_scanner, j.encoder.c_make_encoder,
    j.encoder.c_encode_basestring, j.encoder.c_encode_basestring_ascii))
events = []
def case(label, f, *a, **kw):
    events.clear()
    try:
        out = ('ok', f(*a, **kw))
    except j.JSONDecodeError as e:
        out = ('JSONDecodeError', e.msg, e.doc, e.pos, e.lineno, e.colno)
    except (ValueError, TypeError, RuntimeError, StopIteration) as e:
        out = (type(e).__name__, e.args)
    print(mode, label, ascii((out, events)))
for name, doc in [
    ('paired', r'"\ud83d\ude00"'), ('lone', r'"\ud800x\udfff"'),
    ('mixed', '"\ud800' + r'\udc00"'), ('slash', r'"\\u0041\/"'),
    ('hex', r'"\u12x4"'), ('badlow', r'"\ud800\u00xz"'),
    ('escape', '"é😀\\q"'), ('control', '"é😀\t"'),
    ('unclosed', ' ["é\\'), ('extra', '["😀"]' + '\n é'),
    ('comma', '[1,]'), ('exponent', '1e+'), ('bom', '\ufeff{}'),
    ('bytesbom', b'\xef\xbb\xbf{}'), ('utf16', bytearray(b'[\0]\0')),
    ('pass', b'"\xed\xa0\x80"'), ('utf8', b'"\xff"'),
    ('duplicates', '{"a":0,"b":1,"a":2}'), ('special', '[-0,-0.0,NaN,Infinity,-Infinity]')]:
    case(name, j.loads, doc)
case('loose', j.loads, '"a\x00b"', strict=False)
case('raw', j.JSONDecoder().raw_decode, 'é "😀" rest', 2)
case('leading', j.JSONDecoder().raw_decode, ' 1')
for flag in (True, False):
    case('ascii'+str(flag), j.dumps, '"/\\\b\f\n\r\t\x00\x1f\x7fñ😀\ud800', ensure_ascii=flag)
case('finite', j.dumps, float('inf'), allow_nan=False)
case('prettyfinite', j.dumps, float('inf'), allow_nan=False, indent=2)
case('keys', j.dumps, {1:2,'1':3,(4,):5}, skipkeys=True)
case('sort', j.dumps, {1:2,'1':3}, sort_keys=True)
def hook(tag):
    def record(x):
        events.append((tag, x))
        return (tag, x)
    return record
doc = '{"a":{"b":-0},"a":[1.20E+3,NaN,true,null]}'
opts = dict(parse_int=hook('i'), parse_float=hook('f'),
            parse_constant=hook('c'), object_hook=hook('o'))
case('pairs', j.loads, doc, object_pairs_hook=hook('p'), **opts)
case('object', j.loads, doc, **opts)
case('late', j.loads, '[{},1,]', **opts)
def fail(x):
    events.append(j.loads('42'))
    raise RuntimeError('stop')
case('reenter', j.loads, '[1,2]', parse_int=fail)
loop = []
loop.append(loop)
case('cycle', j.dumps, loop)
case('repeat', j.dumps, [loop[:0]] * 2)
class Sink:
    def write(self, s):
        events.append(s)
case('partial', j.dump, [1,object()], Sink(), default=fail)
if mode == 'native':
    import _json as c
    case('direct', c.scanstring, '😀"a"!', 2)
    case('negative', c.scanstring, '"a"', -1)
    case('keyword', c.scanstring, '"a"', 1, strict=False)
    case('wrong', c.encode_basestring_ascii, b'a')
    case('miss', c.make_scanner(j.JSONDecoder()), '!', 0)
    enc = c.make_encoder({}, None, c.encode_basestring_ascii, None, ':', ',', False, False, True)
    case('chunks', enc, [1,2], 0)
def digest(seq):
    h = hashlib.sha256()
    for s in seq:
        b = s.encode('utf-8', 'surrogatepass')
        h.update(len(b).to_bytes(8,'big') + b)
    return h.hexdigest()
for label, unit, size, count in [('short','field',1,1024),
    ('long','abé😀',4096,16), ('dense','"\\\n\x00\ud800',256,32)]:
    data = [unit * size + str(i) for i in range(count)]
    encoded = [j.encoder.encode_basestring_ascii(s) for s in data]
    assert encoded == [j.dumps(s) for s in data]
    print(mode, label, count, digest(data), digest(encoded))
PY
done
```
