# M1-12 flat operator chains

Base `17cd18dc302158be028741fd1e262085a5fefea6`. Linux x86-64,
CPython 3.12.16 offline oracle, Blood 0.0.25 and Clang 19.1.7.

## Cause and scope

A left-associated addition sequence has a deep left spine. Coral already
builds it in an arena, walks context and arithmetic iteratively and emits
a flat ID table. The raw parser can still serialize 10,000 additions.
CPython can finish parsing and then run out of C recursion entries during
conversion to Python AST objects or compilation. The Python recursion
limit and the number of terms in the input do not model this distinction.

The new post-parse pass measures path height from previously appended
operands. A call or unary operator contributes an edge. Parentheses and
sibling operands do not. The pass skips arenas too small to reach the
boundary. Otherwise it uses one integer per expression and linear work in
nodes and child references, without recursive calls. The adapter exposes
a one-argument RecursionError. The CLI checks before output, including
on the full grammar fallback. Partial streams retain their existing
ordering. Unknown features in the directive prefix precede compilation.

First failing operator counts in fresh isolated processes for a bare sum
or the same sum inside a positional call follow. Tests use the first
top-level compile(bytes, ...) in a child. A warmed call site can shift
the observed boundary by one. These budgets describe that pinned entry
point, without changing process limits or promising arbitrary caller depth.

| Entry | Bare | Call |
|---|---:|---:|
| exec or single AST | 9995 | 9994 |
| exec or single compiler | 9996 | 9995 |
| eval AST | 9996 | 9995 |
| eval compiler | 9997 | 9996 |
| command or file compilation | 9999 | 9998 |

## Evidence

Run `scripts/coral qualify` and `python3 -ISB tests/frontend/probe_operator_depth.py`
after the native build. The stack inventory moves from 80/84 to 84/84
**acceptance classifications**, including 16 paired refusals without
exception parity credit. Four new matches require the correct resource
exception and phase. The limits test also compares both sides of the
boundaries under 4 and 8 MiB stacks, checks three large trees per budget
node by node including UTF-8 spans and operator order, and distinguishes
wide comparisons, Boolean sequences and independent statements. The VM
tests exercise both 10,000-addition frontend failures. The fixed two-print
CLI controls include success, atomic compilation failure through 25,000
additions, malformed input and competing errors. Raw parser depth and
M0 execution remain separate.

The private handoff freezes 428 paired observations across both budgets.
For API classification, 48 accepted wires were byte-stable and 260 gained
the expected resource record. The remaining 28 malformed requests get
generic adapter refusal with no diagnostic credit. Command results moved
from 22 to 36 of 46, file results from 8 to 22 of 46. Each lane still
refuses ten compilable bare expressions outside M0. Fourteen malformed
file outcomes still differ in long-line rendering. No previously exact
outcome was lost in this grid.

A second grid covers twelve binary operators, wrappers, precedence,
independent statements and a 40,000-addition extreme. Each stack budget
moves from 78 to 198 of 202 classifications. The four misses are chains
inside an if suite or a function return, at 9,994 additions for AST and
9,995 for ordinary compilation. Enclosing statements spend additional
entries. Arbitrary nested suites, comprehensions, object conversion,
optimizer effects and resource failures outside these shapes remain open.

The 598 paired nesting records and 22 historical logs (apart from build
tags) are unchanged. The 53-source grid retains 44 whole matches and
the 96 reductions retain 82. No new grammar or schema credit. See
[nesting](m1-12-nesting.md) for remaining refusals and diagnostic debt.

## Shared-host measurements

Matched release file output for 9,997 additions over 240 alternating
pairs had median wall 2.198 to 2.255 ms, ratio 1.026 (paired bootstrap
95% interval 1.014 to 1.046). The release grew from 2,056,496 to
2,058,928 bytes. For a 9,900-addition AST with equal serialized bytes,
120 pairs measured median wall 17.302 to 17.453 ms, child CPU 9.446 to
9.645 ms and sampled VmHWM 6,854 to 6,864 KiB. The latter samples a
blocked output pipe and can miss later peaks. AST p95 was 21.412 to
22.655 ms. Continued deletion measured median 698 to 702 microseconds
and p95 994 to 1,050 microseconds. Tail investigation, including the
earlier 13.3% increase, and dedicated memory qualification remain open.

## Caller context and independent review of cd404c9

Acceptance covers a fresh top-level request and the file and command
entry points. The same source can cross a different boundary after
CPython specializes a call. The generic builtin call consumes a C
recursion entry. The specialized direct call avoids it. The frontend
has no caller opcode or thread recursion state. Runtime work must
supply actual caller context. Counting requests cannot reproduce
specialization, callbacks or independent sites.

The independent reviewer reproduced all 504 worker matrix records.
The table gives classification matches per stack budget (4 and 8 MiB).
Each context reuses the same requests. Gains and losses compare the
candidate with 17cd18d. These observations check acceptance or the
exception class and message. They do not measure whole-tree equality.

| Context | Parent | Candidate | Gains | Losses |
| --- | ---: | ---: | ---: | ---: |
| Fresh | 84/252 | 252/252 | 168 | 0 |
| Repeated or primed | 168/252 | 168/252 | 84 | 84 |
| C callback | 0/252 | 168/252 | 168 | 0 |
| Extra flags, fresh | 6/20 | 20/20 | 14 | 0 |
| Extra flags, repeated | 10/20 | 16/20 | 10 | 4 |
| Independent XOR, fresh | 21/63 | 63/63 | 42 | 0 |
| Independent XOR, warmed | 42/63 | 42/63 | 21 | 21 |
| Independent XOR, sorted callback | 0/63 | 42/63 | 42 | 0 |

The 84 warmed losses in the worker matrix were accepts. Separately,
100 of 1,882 private API observations changed with caller context per
budget. Coral lost 83 previously matching accepts and one syntax
classification against that warmed oracle. Keep the 18 fresh wrapper
misses separate. Each CLI mode improved from 3/6 to 6/6. Do not add
overlapping counts or extrapolate fresh results to warmed execution.

Review resumed the original running replay after a temporary disconnect.
The reviewer corrected staging, NUL handling in the harness and opcode
sampling after the second dispatch. Original interruptions and corrected
runs remain in the private handoffs. No compiler limit changed.

Preserve the four extended suite and return misses, long malformed
rendering, generic refusals, 24 previous valid refusals and historical
diagnostic, codec and formatted-string gaps. M1-12 remains active.
