# How far does itertools.islice advance its input?

Research for [M5](../plans/m5.md) · 2026-12-29 UTC · Coral
`b2b3d44973d465feb1c04bdda40d8ca3005ecb69`

A caller can observe the position of a shared iterator after **each** pull.
For example, slicing positions 2 through 8 with stride 4 returns 2 and 6
from a fresh iterator over `range(10)`. Stopping there leaves 7 next.
Asking the slice for exhaustion consumes 7 and 8, leaving 9. Comparing
only the two outputs misses the distinction. No port or priority decision
is supported by these reference observations.

## Sources and scope

Inspected CPython **v3.12.16** on the date above.

- The [library contract](https://github.com/python/cpython/blob/v3.12.16/Doc/library/itertools.rst#L418)
  explains selection. Its approximate Python example is insufficient for
  construction timing, error translation, reference release and overflow.
- The [built-in type](https://github.com/python/cpython/blob/v3.12.16/Modules/itertoolsmodule.c#L1548-L1761)
  implements construction, traversal, advancement, reduction and restoration
  directly. Module access and direct import expose the same type. There is
  no separate Python wrapper or private accelerator to compare here.
  See also [number protocols](https://github.com/python/cpython/blob/v3.12.16/Objects/abstract.c)
  and [integer conversions](https://github.com/python/cpython/blob/v3.12.16/Objects/longobject.c).
- The [upstream tests](https://github.com/python/cpython/blob/v3.12.16/Lib/test/test_itertools.py#L1324)
  include range comparisons, open bounds and short sources. Other
  `test_islice` groups near lines 1791, 2116 and 2332 cover examples,
  cycles and iterator protocols. Inspected source only. Future isolated
  regression work also needs the test support package and warning controls.
- Blood [0.0.25](https://github.com/anomalyco/blood/releases/tag/v0.0.25),
  [project pin](../../scripts/setup-blood.sh), bundled README and
  `share/skill/references/language.md` (ownership and numbers sections).
  These describe language facilities, without establishing Coral behavior.
- Original probes below. Before adapting upstream material, review the
  [PSF terms](https://github.com/python/cpython/blob/v3.12.16/LICENSE),
  retain applicable licenses and notices, document derivative changes
  and audit third-party files. Check the bundled MIT and third-party
  notices for any redistributed Blood components.

## Constructor and validation order

Write M for the target's `sys.maxsize`. For the base type, supply
`(iterable, stop)` or `(iterable, start, stop[, step])` positionally.
Keyword and arity errors are TypeError before conversion. The immutable
type permits subclassing. Test subclasses with custom initializers
separately because the native keyword guard checks the initializer slot.

| Stage | Accepted | Failure on this pin |
| --- | --- | --- |
| Start | omitted or None means 0, otherwise 0 through M | Conversion failure is cleared and recorded as invalid. Stop conversion still runs. |
| Stop | None leaves the end open, otherwise 0 through M | Conversion failure or explicit -1 immediately gives the stop-specific ValueError, even with invalid start. |
| Joint check | valid start and stop | Negative start or stop below -1 gives the general indices ValueError before step conversion. |
| Step | omitted or None means 1, otherwise 1 through M | Failed conversion, zero and negatives give the step ValueError. |
| Source | acquire an iterator once, even for stop zero | Propagate acquisition errors immediately. Construction itself requests no items. |

Bounds use the index protocol and signed `Py_ssize_t` conversion.
True and False act as 1 and 0. Floats and objects with only `__int__`
do not qualify. A raising `__index__` can leave visible effects even
though its exception is replaced. The bind traces below distinguish
messages, conversion order and absence of iterator acquisition on error.
Also test strict int subclass returns, warnings promoted to errors,
sequence fallback via `__getitem__`, and invalid iterator returns.

## Pulls, exceptions and ownership

The slice iterates as itself. Its successful source count excludes
external pulls. It discards items up to the target **before** checking
stop. It then either ends or takes one item and returns that very object.
The next target advances by step, capped at a finite stop. For ordinary
full consumption with a sufficiently long source and finite bounds,
the source advances by `max(start, stop)`, independent of stride.

| Bounds after source | What to check on a fresh zero-based stream |
| --- | --- |
| `(5, 2)` or `(5, 5)` | First request discards five, produces nothing. No sixth probe. |
| `(0,)` | No source pull, including on repeated requests. |
| `(4,)` on two items | Two successes and one failed request. A source ending exactly at a stop of two would see no failed request. |
| `(1, 7, 2)` | Take 1, consume 2 externally, then drain the slice for 4 and 6. External next gives 8. |
| `(2, 6)` with failure at 1 or 2 | Skipping and selecting both propagate the failure once. Later requests on the slice see exhaustion even if the source can resume. |

Direct `next` can expose the source's StopIteration payload on the first
failure. Subsequent exhaustion has empty arguments. A loop can hide this.
Compare type, arguments, chaining and traceback separately from list output.

The slice owns the acquired iterator. It can still keep it alive after
returning the final selected item. Exhaustion or a failed pull clears
the field before releasing it. Dropping a partial slice releases its
reference without draining the rest. Other owners, including tracebacks,
can prolong lifetime. Do not force-close a shared generator. Check
generator cleanup on last release, GC traversal of cycles, weak references
to the source, and release after allocation failure.

Discarded objects can run finalizers before the successful count advances
(`skip` below observes zero). The source can also call back into its slice.
In `nested`, stop is one. The outer request enters the source, a nested
request obtains 1, then the outer request returns 0 without rechecking
the limit. A blanket busy error or a reserved index changes the trace.
Keep roots live across callbacks, publish coherent state, and avoid
exclusive borrows across user code. Nested exhaustion, mutation of the
source type, resurrection, signal delivery and concurrent access need
separate safety review. No assumption of atomicity follows from this probe.

## Integer boundaries and saved state

The native target update adds through an unsigned type and checks for
a decrease after conversion back to signed, or overshoot of a finite stop.
It assigns the stop field in either case. On this Linux x86-64 build
that field is **-1 for an open end**. With `range(7)` and step M:

| Start | Stop | Output | Explanation |
| --- | --- | --- | --- |
| 0 | None | `[0]` | M fits. The next request drains the short source. |
| 1 | 5 | `[1]` | The overflow target becomes 5, leaving 5 next externally. |
| 1 | None | `[1, 2]` | The target becomes -1, permitting an immediate pull, then becomes M-1. |

This last observation differs from mathematical slicing. Do not generalize
it across versions or ABIs. Model a target-width checked addition and
explicit sentinel transition in any experiment. Blood checks ordinary
addition even in release mode. Neither a trap nor saturating at M matches
the last row. Retest on 32-bit targets, LLP64 and other compilers with
their own M. Avoid inferring width from C long. Actual successful counts
beyond M and extreme injected states remain unqualified.

On this pin reduction and restoration issue DeprecationWarning.
The live reduction carries the dynamic type, constructor arguments
(iterator, next target, stop or None, step), and successful count.
After exhaustion the arguments become an empty list iterator and zero,
with state zero. Restoration uses integer conversion via
`PyLong_AsSsize_t`, rejecting an index-only object with TypeError and
oversized state with OverflowError. It assigns the count without a
nonnegative check. Restrict tests to trusted local data. A normal partial
pickle resumes at 3 then 5 in the probe. The open overflow case serializes
a negative target and reconstruction fails validation. Compare shallow
copy aliasing, deep copy, protocols, unpicklable sources and warning
filters independently before claiming any serialization support.

## Experiments gated on profiles

Require [M2](../plans/m2.md) integers and errors, [M3](../plans/m3.md)
iteration, suspension and recovery, [M4](../plan.md) lifetime and type
protocols, and M5 import and serialization support. Keep CPython solely
as the oracle. Compare generic Coral dispatch with a possible Blood
advance loop for exact built-in iterator representations. A separate
hypothesis is that application cost lies in producing or consuming
items and neither dispatch nor skipping warrants specialization.

A range cursor shortcut would have to preserve shared cursor updates,
large-integer ranges, failure and interruption points, tracing and saved
state. Exact type alone cannot prove all of these. Avoid jumping over
observable pulls. Guard representation, instrumentation and subclass
behavior before effects. On a miss, use generic Coral. After a callback
or committed pull resume with updated state or propagate the exception,
never retry the slice. Blood's affine ownership alone cannot express
Python aliasing and cyclic reachability. Require runtime handles and
independent review of cleanup on every exit.

Proposed inputs, all untimed. Use fresh sources each time.

| Workload | Shape and observable sink |
| --- | --- |
| Page of record IDs | Iterate `range(100000)`, bounds (99900, 99920, 1). Compare the ordered page and residual cursor after one result and after draining separately. Repeat with a tuple and a logging generator. |
| Sensor sampling | Generate (i, i % 97) for i in range(65536), bounds (3, 65536, 64). Compare all pairs and final source position. Contrast dense step 1 and a short eight-item source. |
| Streaming preview | Take ten from `itertools.count()`, then observe the eleventh externally. Repeat with a finite generator raising at index 7 and with abandonment after one item. Never drain an unbounded input. |
| Fallback and retention | Alternate exact ranges and custom iterators, then use only custom sources. Keep partially consumed slices alive, release in batches and compare event order and surviving roots. Include the nested and failure controls. |

Before measurement, freeze inputs, hashes, expected traces and a private
held-out application such as paginated log export. Mutate one expected
remaining position to prove the comparison rejects correct outputs with
wrong consumption. Profile the application first. Follow the
[performance protocol](../plans/performance.md) for CPython, generic
Coral, forced Blood and automatic selection. Record hits and misses,
source pulls and results per second separately, first call, warm runs,
end-to-end latency, allocations, peak and retained memory and binary
growth. Separate adaptive modes. Reject semantic drift or replay, keep
a disable path, and leave the choice open absent reproducible application
benefit with acceptable regression costs.

## Reproduce the observations

From the checkout root on CPython 3.12.16, run the following twice.
The Linux x86-64 stdout SHA-256 was
`e23bec1e8aeade830de88a7b3f188b879fbf2a950b507db241e2150b0834a11d`.
Build and platform differences can affect finalization and diagnostics.
The test uses only locally constructed pickle data.

```sh
sed -n '/^```python$/,/^```$/p' docs/research/itertools-islice.md | sed '1d;$d' | python3 -IB - | sha256sum
```

```python
import gc, itertools, pickle, sys, warnings, weakref
from itertools import islice as S
assert sys.implementation.name == 'cpython' and sys.version_info[:3] == (3,12,16)
M = sys.maxsize
print(sys.platform, M, S is itertools.islice)
events = []
class Index:
    def __init__(self, k, n):
        self.k, self.n = k, n
    def __index__(self):
        events.append(self.k)
        if self.n is None:
            raise RuntimeError('index')
        return self.n
class Source:
    def __init__(self, size=10, fail=None):
        self.i, self.size, self.fail = 0, size, fail
    def __iter__(self):
        events.append('iter')
        return self
    def __next__(self):
        i = self.i
        events.append(i)
        self.i += 1
        if i == self.fail:
            raise LookupError(i)
        if i >= self.size:
            raise StopIteration('end')
        return i
def call(f):
    try:
        return f()
    except Exception as e:
        return type(e).__name__, e.args
for k, args in enumerate([(), (1,2,3,4), (-1,), (-2,), (M+1,),
        (M,None,M), (M+1,4), (1,None,M+1), (None,None,False),
        (True,4,True), (1.0,), (Index('a',None),Index('b',-1),Index('c',1)),
        (Index('a',None),Index('b',3),Index('c',1)),
        (Index('a',0),Index('b',3),Index('c',None)),
        (Index('a',0),Index('b',3),Index('c',1))]):
    events.clear()
    print('bind', k, call(lambda: type(S(Source(),*args)).__name__), events)
print('keyword', call(lambda: S([],stop=1)))
for args, size, fail in [((2,9,4),10,None), ((5,2),10,None), ((0,),10,None),
        ((None,None,None),2,None), ((4,),2,None), ((2,6),8,1), ((2,6),8,2),
        ((1,5,M),7,None), ((1,None,M),7,None), ((0,None,M),7,None)]:
    events.clear()
    a = Source(size, fail)
    s = S(a,*args)
    print('pull', args, size, fail, iter(s) is s, list(events))
    for _ in range(5):
        events.clear()
        print(call(lambda: next(s)), list(events))
    print('external',call(lambda: next(a)))
a = iter(range(10))
s = S(a,1,7,2)
print('alias',next(s),next(a),list(s),next(a))
for fail in (None,0):
    a = Source(fail=fail)
    ref = weakref.ref(a)
    s = S(a,1)
    del a
    print('live',call(lambda: next(s)),ref() is not None,
          call(lambda: next(s)),ref() is not None)
a = Source()
a.s = S(a,None)
ref = weakref.ref(a)
del a
gc.collect()
print('cycle',ref() is None)
class Reenter(Source):
    def __next__(self):
        x = super().__next__()
        if x == 0:
            events.append(('nested',next(s)))
        return x
events.clear()
a = Reenter()
s = S(a,1)
print('nested',next(s),next(s,'done'),events)
warnings.simplefilter('ignore',DeprecationWarning)
class Item:
    def __del__(self):
        events.append(('drop',s.__reduce__()[2]))
events.clear()
s = S(map(lambda i: Item() if not i else i, range(3)),1,2)
print('skip',next(s),events)
for step in (2,M):
    s = S(range(7),1,None,step)
    next(s)
    with warnings.catch_warnings(record=True) as log:
        warnings.simplefilter('always')
        cls,args,cnt = s.__reduce__()
        print('state',args[1:],cnt,log[0].category.__name__)
    print('restore',call(lambda:list(pickle.loads(pickle.dumps(s)))),list(s))
    cls,args,cnt = s.__reduce__()
    print('empty',list(args[0]),args[1:],cnt)
print('set',call(lambda:s.__setstate__(Index('state',1))),
      call(lambda:s.__setstate__(M+1)))
```
