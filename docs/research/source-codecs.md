# Source codecs at the M1 and M5 boundary

Research against Coral `b2b3d44973d465feb1c04bdda40d8ca3005ecb69`
and Linux x86-64 CPython 3.12.16. Keep the [M1-02 gaps](../findings/m1-02.md)
open. The [source corpus](../../tests/source.py) already names `windows`,
`sjis` and three malformed comments. The Shift JIS body there is ASCII.
Use `trail` below to expose both a lexical hazard and a location error.
The main probe covers trusted in-memory inputs. A separate review below
checks CPython file execution. Coral file behavior remains unverified.

## Which result to compare

Use ordinary `compile` for acceptance in this exec profile and a separate
AST-only call for positions. Capture byte-reader tokenization independently.
The [tagged tokenizer](https://github.com/python/cpython/blob/v3.12.16/Parser/tokenizer.c)
and [tokenize.py](https://github.com/python/cpython/blob/v3.12.16/Lib/tokenize.py)
have different entry paths. In particular, detection can fail while compiling
the same bytes succeeds.

- Start byte input in UTF-8 by default. Look for a leading EF BB BF and a
  declaration in a comment on line one, or line two if the first is blank
  or comment-only and has no declaration. The byte reader's `cookie_re`
  looks for lowercase `coding` followed immediately by `:` or `=`, optional
  spaces or tabs, then ASCII letters, digits, underscore, dot or hyphen.
  `alias` accepts a shebang and CRLF with windows-1252. `blank` works too.
  In `after`, `third` and `first` the later declaration cannot rescue E9.
- `bom` and `agree` detect utf-8-sig. The ENCODING token says utf-8.
  The signature consumes three original bytes and no decoded columns.
  Both `compact` (utf8) and `conflict` (cp1252) fail compilation with a BOM.
  Preserve spelling for this check before general registry alias resolution.
  `unknown` raises SyntaxError. Already decoded `text` ignores that same
  unknown cookie. A leading U+FEFF in `text-bom` raises SyntaxError.
- CP1252 maps 80 to U+20AC. Latin-1 would give U+0080. In `undefined`,
  81 inside a comment produces a charmap SyntaxError even though the
  token stream shows U+FFFD. Shift JIS 82 A0 gives the identifier あ.
  83 5C gives ソ, so treating 5C as an escape before decoding loses the
  closing quote. 81 60 gives U+301C in Shift JIS and U+FF5E in CP932.
  Keep those codecs distinct.
- `incomplete` ends in 82 and `illegal` follows 82 with a space. Both
  compile errors report an illegal multibyte sequence at position 21.
  Preserve the observed error even for the truncated input. These and
  `undefined` have location tuple `("probe.py", 0, -1, None)`. The byte
  index embedded in the message is separate from the exception offset.
  `nul` yields SyntaxError for compile and TokenError for tokenize.
- All three original FF comment cases compile. Detection and tokenization
  raise SyntaxError for `comment-first` and `comment-inline`. With a prior
  UTF-8 declaration or a complete statement on line one (`later`),
  tokenization emits a comment containing U+FFFD. `code` and `literal`
  fail compilation, including a hash inside quotes. `type` compiles by
  default but AST-only with type comments raises UnicodeDecodeError.
  Neither blanket replacement nor rejecting the whole buffer reproduces
  these results. Preserve invalid byte ranges until the scanner knows
  whether the active mode consumes the text. Keep strict validation for
  declared legacy codecs separate.

## Three coordinates for the same name

Line two reads `x="€"; y=1` or `x="ソ"; y=1`. All columns below are
zero-based, half-open and relative to that line. AST columns count UTF-8
bytes of decoded text. Token columns count characters.

| Probe | Original bytes of y | Token y | AST y | AST string including quotes |
| --- | --- | --- | --- | --- |
| euro | [7,8) | [7,8) | [9,10) | [2,7) |
| trail | [8,9) | [7,8) | [9,10) | [2,7) |

The original columns follow from the hex input. The intervening character
uses one or two source bytes, one character and three UTF-8 bytes. For
`syntax`, unmatched `)` has line 2 and offset 10, a one-based character
position in this example. Compare exception arguments directly, including
missing fields, source text and end offsets. Deriving them mechanically
from AST columns would lose information.

## Ownership and provenance

[Source.advance](../../src/source.blood) currently advances original bytes
by one for Latin-1 and otherwise by decoded UTF-8 width. CP1252 can use
single-byte accounting on successful decode. Shift JIS needs consumed
widths at scalar boundaries, including when replaying from checkpoints.
Retain the original buffer, physical line endings and normalized LF map.
Do not reconstruct original bytes by re-encoding. Reject interior positions
in a multibyte character, consumed signature or CRLF.

[M1](../plans/m1.md) owns byte versus text dispatch, cookie and BOM rules,
source maps, scanner context and diagnostics. Keep known unsupported
encodings distinct from unknown names and malformed streams. Coordinate a
small deterministic Blood decoding interface with [M5](../plans/m5.md)
that reports consumed bytes, emitted scalars and precise failure ranges.
M5 owns registry lookup, aliases, handlers, incremental state, stream I/O
and public module behavior. Avoid a dependency on Python imports during
bootstrap. CPython belongs only in the oracle. Host locale or an unpinned
system converter cannot establish equivalent mappings or diagnostics.

The tagged [CP1252 wrapper](https://github.com/python/cpython/blob/v3.12.16/Lib/encodings/cp1252.py)
identifies Microsoft's CP1252.TXT and gencodec.py. The
[Shift JIS wrapper](https://github.com/python/cpython/blob/v3.12.16/Lib/encodings/shift_jis.py)
uses _multibytecodec and [_codecs_jp](https://github.com/python/cpython/blob/v3.12.16/Modules/cjkcodecs/_codecs_jp.c).
Before importing code or generated tables, review the
[CPython license and notices](https://github.com/python/cpython/blob/v3.12.16/LICENSE),
individual file headers and the original mapping data terms independently.
Record exact versions, hashes, generator inputs, modifications and required
notices. Verify redistribution rights for each input and output before
vendoring. This note includes no upstream tables or decoder code.

## Proposed differential tests

1. Freeze these IDs and raw bytes. Add all CP1252 byte values and Shift
   JIS lead/trail boundaries, half-width kana, undefined pairs, split
   chunks and final flush. Compare direct strict decoding separately from
   compilation, including error start, end and reason.
2. Cross LF, CR and CRLF with BOM, cookie placement, aliases, mixed case,
   tabs, empty input and missing final newline. Include comments at EOF,
   strings, continuations and type comments. Test actual file ingestion
   separately from BytesIO.readline, which splits on LF.
3. Round-trip every valid map boundary across checkpoints and EOF. Mutate
   a trail width, substitute CP932, move an AST end by one or replace an
   invalid literal byte. Require each wrong result to fail its comparison.
4. Compare full token records, ASTs and diagnostic fields in separate VM
   and native suites. Add independent held-out cases before changing the
   debt assertions or ledger. Keep unimplemented profiles explicit.

## Offline reproduction

Run from the repository root with the pinned interpreter on PATH. The
script compiles fixtures without executing them. JSON lines contain hex
for byte sources and literal text for the two str inputs. Token tuples
omit physical line text. A token error records the exception alone.

```sh
python3.12 -IB - <<'PY' | sha256sum
import ast, io, json, sys, tokenize as t
assert sys.implementation.name == "cpython" and sys.version_info[:5] == (3,12,16,"final",0)
bom = b"\xef\xbb\xbf"
cp = b"# coding: cp1252\n"
sj = b"# coding: shift_jis\n"
utf = b"# coding: utf-8\n"
cases = {
    "windows": cp+b"\xe9=1", "sjis": sj+b"x=1",
    "euro": cp+b'x="\x80"; y=1\r\n',
    "alias": b"#!/bin/python\r\n# coding=windows-1252\r\nx='\x80'\r\n",
    "undefined": cp+b"#\x81\n",
    "trail": sj+b'x="\x83\x5c"; y=1\n',
    "double": sj+b"\x82\xa0=1\n",
    "incomplete": sj+b"#\x82", "illegal": sj+b"#\x82 \n",
    "wave": sj+b"x='\x81\x60'\n", "ms": b"# coding: cp932\nx='\x81\x60'\n",
    "comment-first": b"#\xff\n", "comment-inline": b"x=1 #\xff\n",
    "comment-declared": utf+b"#\xff\n", "later": b"x=1\n#\xff\n",
    "code": b"x=\xff\n", "literal": utf+b"x='#\xff'\n",
    "type": b"x=1 # type: \xff\n", "nul": b"#\0\n",
    "bom": bom+b"x=1", "agree": bom+utf+b"x=1",
    "compact": bom+b"# coding: utf8\nx=1", "conflict": bom+cp+b"x=1",
    "blank": b"\n"+cp+b"\xe9=1", "after": b"x=1\n"+cp+b"\xe9=1",
    "third": b"#\n#\n"+cp+b"\xe9=1", "first": utf+cp+b"\xe9=1",
    "unknown": b"# coding: coral_unknown\n", "syntax": cp+b"x='\x80'; y=)\n",
    "text": "# coding: coral_unknown\nx='€'\n", "text-bom": "\ufeffx=1",
}
def observe(fn):
    try:
        return fn()
    except (SyntaxError, ValueError, t.TokenError, LookupError) as e:
        return [type(e).__name__, e.args]
def reader():
    return io.BytesIO(src).readline
for key, src in cases.items():
    def comp(flags):
        obj = compile(src, "probe.py", "exec", flags, dont_inherit=True)
        return ast.dump(obj, include_attributes=True) if flags else "ok"
    row = dict(id=key, source=src.hex() if isinstance(src, bytes) else src,
               compile=observe(lambda: comp(0)), tree=observe(lambda: comp(ast.PyCF_ONLY_AST)))
    if key == "type":
        row["types"] = observe(lambda: comp(ast.PyCF_ONLY_AST | ast.PyCF_TYPE_COMMENTS))
    if isinstance(src, bytes):
        row["detect"] = observe(lambda: t.detect_encoding(reader())[0])
        row["tokens"] = observe(lambda: [[t.tok_name[z.type], z.string, z.start, z.end]
                                         for z in t.tokenize(reader())])
    print(json.dumps(row, sort_keys=True, ensure_ascii=True, default=repr))
PY
```

Expected stdout digest for the JSON lines on the reference build is
`2dd0099806e654607a38b9a63e5ef3f21fe31687ea1198f8f1c43df3f4477331`.
Omit the pipe to inspect individual records.

## Independent file review

Review of `67b31ca7981bacb42d927b4ab9c20928c8054e87` reproduced all
31 API records. For each of the 29 byte inputs above, the reviewer wrote
the exact bytes to a temporary `probe.py` and ran `python3.12 -IBS probe.py`.
Compare exit status zero with successful ordinary `compile(bytes)`.
Acceptance agreed for 25 inputs. Compilation accepted `comment-first`,
`comment-inline`, `later` and `type`, but file execution rejected all four.
The explicit UTF-8 case `comment-declared` succeeded in both modes.

Keep the two entry points separate in M1-12. Matching acceptance alone
does not establish matching error text or locations. The review grants
no Coral parity credit and leaves mapping redistribution rights unresolved.
