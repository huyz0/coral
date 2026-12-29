# STRUCT • Fixed-width records in Blood

2026-12-29 UTC · Coral d7cc4ca7a44ae5936bf6182a5a7c1d7a4df476a5 · [parallel brief](../plans/parallel.md)

**Hold for profiling and runtime support.** If profiles justify it, study
one operation first, decoding an exact four-byte immutable bytes object with
an already compiled standard big-endian unsigned integer format (`>I`).
It tests full unsigned results and tuple construction without mutable exports
or field conversion hooks. Keep packing separate. Nothing here implements a
module, qualifies a match, measures speed or sets port priority.

## Primary evidence and redistribution

Inspected 2026-12-29 at CPython **v3.12.16**. Short IDs below identify Git
blobs within that tag.

- [Library contract](https://github.com/python/cpython/blob/v3.12.16/Doc/library/struct.rst)
  29bce521ee1a and [wrapper](https://github.com/python/cpython/blob/v3.12.16/Lib/struct.py)
  d6bba5886364. The installed wrapper matches the tagged blob.
- [Native implementation](https://github.com/python/cpython/blob/v3.12.16/Modules/_struct.c)
  6532174a0b17, especially prepare_s, get_pylong, s_pack_internal,
  s_pack_into, unpackiter_iternext and cache_struct_converter.
  [Regression source](https://github.com/python/cpython/blob/v3.12.16/Lib/test/test_struct.py)
  c683e5dd6c47. Source inspection and installed binary observations are
  distinct evidence. The extension build was not reconstructed.
- [CPython license](https://github.com/python/cpython/blob/v3.12.16/LICENSE)
  f26bcf4d2de6. These are independent observations and probes. Before
  incorporating wrappers, tests, documentation or translated code, review
  file history and applicable notices, preserve PSF license and copyright
  notices, summarize changes to derivatives and audit included third-party
  material separately. No upstream files vendored.
- Blood **0.0.25** (store #e480e909) [release](https://github.com/anomalyco/blood/releases/tag/v0.0.25),
  [installer](../../scripts/setup-blood.sh), bundled README, share/skill/references/language.md
  and share/skill/examples/bytes.blood. Retain the bundled MIT notice
  for applicable redistributed portions and check THIRD-PARTY-NOTICES.md
  and UNICODE-LICENSE.txt for shipped dependencies.

## Reproduce the reference only

From the repository root with the pinned toolchain, run the single shell
block below. The probes use trusted fixed inputs, no host writes and no
external services. IDs identify observations, including expected exceptions.
The workload hashes are correctness inputs for a future experiment.

```sh
scripts/coral doctor
scripts/coral docs
python3 -IBS - <<'PY'
import hashlib, operator, platform, struct as s, _struct as raw, sys
assert sys.implementation.name == "cpython" and sys.version_info[:3] == (3, 12, 16)
print(sys.version, platform.system(), platform.machine(), sys.byteorder, sys.maxsize)
for m in (s, raw):
    print(m.__name__, hashlib.sha256(open(m.__file__, "rb").read()).hexdigest())
for name in [*s.__all__, "_clearcache"]:
    obj = getattr(s, name)
    assert obj is getattr(raw, name)
    print(name, obj.__module__, getattr(obj, "__text_signature__", None))
print("A", hasattr(raw, "__all__"), s.Struct(format=b">I").format, s._clearcache())
for f in ("bI", "@Ib", "@Ib0I", "=bI", "@l", "=l", "@P", "@n", "@N"):
    print("L", f, s.calcsize(f))
print("P", s.pack("@bI", 1, 2).hex(), s.pack("!I", 2).hex())
events = []
def probe(tag, fn, *args):
    events.clear()
    try:
        result = fn(*args)
    except Exception as e:
        result = (type(e).__module__, type(e).__name__, e.args)
    print(tag, repr(result), events)
for i, fmt in enumerate(("2 I", " I", " >I", "I\0", "=P", "é", "9"*30+"B",
                         "0s0p0I", "2", bytearray(b"B"))):
    probe("F"+str(i), s.calcsize, fmt)
probe("S", s.unpack, "0s0p0I", b"")
probe("T", s.pack, "3s4pc", b"abcd", b"abcd", b"!")
probe("U", s.unpack, ">I", b"12345")
probe("V", s.unpack_from, ">I", b"12345", -3)
probe("W", raw.unpack_from, ">I", b"12345", -6)
probe("X", s.unpack_from, ">I", b"12345", 1 << 80)
probe("Y", s.pack_into, ">I", bytearray(5), 1 << 80, 0)
probe("Z", s.pack_into, ">I", b"", 0)
probe("R", s.pack_into, ">I", b"1234", 0, 1)
probe("N", s.unpack, "2B", memoryview(b"1234")[::2])
probe("H", s.pack, ">e", 65536.)
probe("J", s.iter_unpack, "", b"")
probe("K", s.iter_unpack, ">H", b"abc")
for i, v in enumerate((-1, 255, 256, 1., True)):
    probe("B"+str(i), s.pack, "B", v)
buf = bytearray(b"abcd")
class Index:
    def __init__(self, value):
        self.value = value
    def __index__(self):
        events.append((self.value, buf.hex(), raw.unpack("B", b"!")))
        if self.value != 1.5:  # resize probe only during pack_into
            try:
                buf.append(0)
            except BufferError:
                events.append("pinned")
        if self.value is None:
            raise LookupError("late")
        return self.value
probe("C", s.pack_into, "BB", buf, Index(-3), Index(42), Index(None))
print("D", buf.hex())
probe("E", buf.append, 0)
probe("G", s.pack, "B", Index(1.5))
it = raw.Struct("B").iter_unpack(buf)
print("I1", next(it), operator.length_hint(it))
buf[1] = 9
print("I2", [next(it) for _ in range(4)], operator.length_hint(it))
probe("I3", buf.append, 0)
probe("I4", next, it)
probe("I5", buf.append, 0)
for n in (16, 65536):
    records = [((i*2654435761) % 2**32).to_bytes(4, "big") for i in range(n)]
    reference = sum(int.from_bytes(b, "big") for b in records)
    decode = s.Struct(">I").unpack
    assert sum(decode(b)[0] for b in records) == reference
    print("Q", n, hashlib.sha256(b"".join(records)).hexdigest(), reference)
PY
```

## API and edge-case matrix

Both imports expose the **same** eight public objects. `struct.__all__`
lists them, while `_struct` has no such list. The wrapper also forwards
the docstring and `_clearcache`, with no Python fallback. Ordinary callable
and Struct attribution is `_struct`, while the exception is `struct.error`
(an Exception subclass). Preserve direct imports, object identity, docs,
signature availability and positional restrictions.

| Surface through either module | Bound equivalent and contract | Distinguishing controls |
| --- | --- | --- |
| calcsize(format, /) | Struct(format).size in bytes | Check overflow before allocating, including repeat accumulation, alignment and product. F0–F9 distinguish invalid syntax from encoding and cache key errors. |
| Struct(format) | Accept format keyword, ASCII str or bytes. Read-only format as text and size. | Probe subclasses, weakrefs, reinitialization, sizeof and serialization independently. No published text signature here or on pack and pack_into. |
| pack(format, *values) | pack(*values), positional only, new bytes | Arity before conversion, zero padding, signed limits, first failing field, bytes vs text. |
| pack_into(format, buffer, offset, *values) | pack_into(buffer, offset, *values), positional only, returns None | Writable contiguous export, offsets in bytes from start or negative from end. Test aliasing, unchanged guards around target, failure after mutation (C–E). |
| unpack(format, buffer, /) | unpack(buffer, /), tuple even for one field | Exact byte length, reject trailing bytes (U), reject strided view (N), include unaligned contiguous slices and typed arrays. |
| unpack_from(format, /, buffer, offset=0) | unpack_from(buffer, offset=0), buffer and offset accept keywords | Trailing bytes allowed. Probe exact end, one short, negative underflow and huge offsets (V–Y). |
| iter_unpack(format, buffer, /) | iter_unpack(buffer, /), lazy tuple iterator | Reject zero record size and nonmultiples at construction (J/K). Empty input valid for positive size. Test length hints, mutation, repeated exhaustion, early destruction and cycles. |
| error and _clearcache() | No bound equivalents. Cache reset returns None. | Module functions look up format keys before compiling. Test hash/equality hooks, reentry and lifetime across 100 cached entries then a fresh miss (clear before insertion in tagged source). Explicit Struct construction bypasses this lookup. |

| Layout family | Contract and proposed boundary probes |
| --- | --- |
| Default or @ | Native endian, C widths and per-field alignment relative to record start. No automatic leading or tail padding. Zero repetitions can align the next position even at end. |
| =, <, >, ! | Standard sizes without implicit alignment. Respectively host endian, little, big and network big. Prefix only at start. ASCII whitespace between codes, never between count and code. |
| b/B, h/H, i/I, l/L, q/Q | Standard widths 1, 2, 4, 4, 8 bytes. Generate signed and unsigned min−1, min, zero, max, max+1 and huge integers per mode. Verify exact messages per code, bool acceptance and int subclasses before invoking index conversion. |
| n/N, P | Only native mode. Check signed/unsigned size types, pointer-width conversion including negative values and unsigned readback. Treat P as integer data only. |
| e, f, d | Standard binary16/32/64. Check rounding ties, subnormal edges, signed zeros, infinities, NaN classification and packed bits per host, conversion hooks and overflow (H). Qualify native float behavior separately. |
| ?, x, c | Truth testing may call Python and raise. Nonzero decodes true. Pad consumes no value. Each c takes one length-one bytes value. |
| s, p | Count is field width for one bytes or bytearray input. Test truncation and zero fill. Pascal length byte caps at 255 even if more payload fits. Check widths 0, 1, 255, 256, 257 and malformed length. S returns two empty bytes values, no integer. T yields hex 6162630361626321. |

### Observed distinctions on Linux x86-64 little-endian

- L/P gave sizes 8, 5, 8, 5, 8, 4, 8, 8, 8 in listed order.
  Native bI emitted 0100000002000000, network I emitted 00000002.
  Derive native tables from verified target C sizes and alignments, never
  Blood object layout or host assumptions when cross-compiling. Validate
  each ABI against its own reference, including 32-bit, LLP64, big-endian
  and different double alignment. Those targets remain untested.
- F0/F2/F4 raised `bad char in struct format`, F3 reported embedded
  NUL, F5 UnicodeEncodeError, F6 size overflow as struct.error, F8 a
  trailing count and F9 TypeError from hashing. F1 and F7 returned 4 and 0.
  B0/B2 report `'B' format requires 0 <= number <= 255`. A float
  without index support (B3) raises struct.error. Returning float from
  `__index__` (G) raises TypeError. B1/B4 produce ff and 01.
- V reports insufficient data at −3, W an offset outside the buffer at
  −6. Huge positive offsets give OverflowError on unpack_from (X) and
  IndexError on pack_into (Y). Z reports item count before read-only
  buffer rejection. R raises TypeError and N raises BufferError.
- C acquired a writable export before offset conversion. Offset, first
  field and second field hooks saw 61626364, 61000064 and 612a0064.
  Each reentered unpack successfully and resize failed each time.
  LookupError propagated with argument 'late'. D retained 612a0064
  and E could resize. Whole-record transactional staging would diverge.
- I1/I2 yielded 97 then 9, 0, 100, 0 as singleton tuples, with hints
  4 then 0. Resize still failed at I3. Only after I4 raised StopIteration
  did I5 succeed. Keep exporter and format alive, observe in-place changes
  and release exactly once on exhaustion or teardown, including error
  cleanup on failed construction.

## What Coral would need

- [M2](../plans/m2.md) owns canonical unsigned-to-Python integer promotion,
  byte lengths, checked arithmetic, roots and exception state. The Blood
  release demonstrates borrowed `[u8]` views, indexing, u64 operations and
  Bytes storage. Its guide documents checked arithmetic even in release
  and explicit wrapping operations. Guard every length, offset and count
  before arithmetic or narrowing, translating failures to Python errors.
  Assemble standard fields from bytes to avoid aligned-load assumptions.
  No requirement for new FFI. Float conversion fidelity remains unproven.
- M3 owns binding, iteration and observable callback order. M4 must provide
  typed contiguous exports with byte length, mutability checks, rooting,
  resize exclusion and release on all exits. A lexical Blood borrow alone
  cannot represent an escaping Python iterator or reentrant exporter.
  Keep the lease alive across calls and reacquire short views as needed.
  Investigate aliasing, exporter callbacks, finalization and allocation
  faults before enabling writable paths. Coordinate ABI needs with M6.
- [M5](../plans/m5.md) needs imports, module state and a correct generic
  Coral operation first. Restrict the prospective specialization to exact
  Struct with verified current plan and exact bytes, guarding before effects.
  Fall back before any lookup hook, export or conversion. Once committed,
  propagate errors without replay. Invalidate stale plans on reinitialization.
  Keep a disable switch. Never call host Python from Coral.

## Qualification and one falsifiable experiment

Static inventory in test_struct.py counts 31 StructTest and 7
UnpackIteratorTest test methods including four CPython-only decorators.
Cover format tables, integer random samples (record seed), Pascal fields,
offset wording, issue98248 conversion errors, subclass construction,
shutdown, GC cycles, type immutability, sizeof, iterator lifecycle and
half floats. Review test.support, array, weakref, gc, operator, math,
random, unittest and subprocess helpers before isolated execution.
Track discovery, decorator exclusions and missing dependencies separately.
No upstream tests executed. No Coral struct comparisons, skips claimed
as passes or timings. The inline reference probes sample behavior only.

For each future case record module and bound entry separately, exact types,
bytes, tuple shape, exception class and args, chain, traceback, warnings,
event order and post-call storage. Compare generic, forced Blood and auto
against the oracle. Force misses with bytearray and subclasses, count
fallbacks separately, and require the comparator to detect a changed byte,
duplicate callback and premature release. Reserve a real binary file reader
with unseen records for independent review.

**Hypothesis.** After representative profiles identify material decode cost,
specializing Struct.unpack for >I reduces steady-state time for a record
checksum by at least 5% versus generic Coral. Q defines the frozen
concatenated inputs and sums. Split before timing, bind unpack once and
consume every tuple with the same Python sum expression in each engine.

| Records | SHA-256 | Expected sum |
| ---: | --- | ---: |
| 16 | f5c09766138d0eff67e08c335bfc75c1c610db10d9642b35d4c476a41e624b0b | 30769482488 |
| 65536 | 3763ea49898f4f1d7072316a69aca99423fd14747c38dbf59b02443150119af2 | 140736467533824 |

Use the [performance protocol](../plans/performance.md) with the large
case primary, small and alternating exact/mutable inputs as controls.
Run both imports, CPython and all three Coral modes, JIT off first.
Require identical outputs and confirmed dispatch counts before timing.
Use randomized pairs across three quiet sessions. Require the upper
95% confidence bound of auto/generic elapsed time below 0.95 on the
primary case for support. A lower bound above 0.95 rejects the target,
otherwise a crossing interval is inconclusive. Report cold import, first
call, end-to-end application cost, allocation, peak and retained memory,
binary growth and fallback regressions separately. Even a positive micro
result needs representative profiles, independent review and comparison
with other candidate modules before prioritization.
