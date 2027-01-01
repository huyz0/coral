# M1-12 · Grammar inventory and prompt boundaries

The 587 ordered alternatives have two distinct evidence categories.
**585** have structural source witnesses, including two through the
interactive parser. **Two** have only isolated action tests. Neither
isolated action receives source credit. This is an inventory by
inspection with focused traces, not a count of dynamic PEG hits.

The [schema evidence](m1-12-schema-diagnostics.md) covers 655 states
from source and 152 additional states from constructed trees. The
[summary](../../tests/frontend/qualification/coverage_summary.py)
requires these sets to be disjoint and total 807. It does not execute
gates or establish parser behavior by itself.

## Evidence by route

Start with the [475 earlier witnesses](m1-12-schema-diagnostics.md).
Each addition below uses the pinned grammar line and an alternative
identifier. The exec gates compare syntax and ordinary compilation
separately, then compare VM records with native after oracle checks.

| Accepted revision | Supplement | Added | Cumulative |
| --- | --- | --- | --- |
| 9f09a83 | [Signatures](../../tests/frontend/qualification/signature_arms.py) | 32 | 507 |
| c7c567c | [Displays and calls](../../tests/frontend/qualification/display_arms.py) | 34 | 541 |
| f7af02c | [Replacement fields](../../tests/frontend/qualification/field_retries.py) | 14 | 555 |
| 44736f2 | [Statements](../../tests/frontend/qualification/statement_arms.py) | 23 | 578 |
| 510b4fc | [Type comments](../../tests/frontend/qualification/type_comment_arms.py) | 5 | 583 |
| 86c4118 | [Prompt](../../tests/frontend/qualification/prompt.py) | 2 | 585 |

Signatures distinguish slash ordering, required parameters after
defaults, bare and repeated stars, and inline type parameter errors.
The display checks use call argument order and comprehension ranges
to distinguish retries. The statement checks cover annotated targets,
imports, patterns, with headers and mixed handlers. Four regressions
in mixed exception lists on 4da850e required a corrected retry and
four additional controls before acceptance.

Type comments use explicit flags. A dedented body after a header
comment can select the general missing-block rule. Two function
comments compete with that rule until an indent is visible. A bare
star with a comment has a separate error. The normal CLI does not
enable these flags. The five witnesses do not imply CLI parity.

The [prompt API](../../src/prompt.blood) consumes decoded physical
lines. At a fresh prompt a blank line can create an Interactive tree
with a synthetic Pass. An empty read instead ends the session. Neither
event is inferred from string-mode single compilation. A failed
candidate swallowed the next command after an open group containing
a definitive error. The correction checks the parsed prefix before
requesting another line. It preserves a following blank or expression
after `(pass`. All five original failures, 172 challenges, 90 fresh
sessions and two separate 12-session sets passed review. Repeated
parsing can take quadratic work. Pending input has no separate size
limit. Exact diagnostics, persistent compiler flags and execution
across commands remain open.

## Isolated actions

See the [ordered-choice analysis](../../tests/frontend/qualification/shadow.md).
In ordinary parsing invalid_kwarg/2 raises before invalid_arguments/3.
A complete format specifier can satisfy the ordinary field before
invalid_replacement_field/11. Other malformed suffixes are intercepted
by earlier alternatives. A tokenizer error can have identical text.

The test-only trace uses 18 sources in three modes. Four actions for
each target were observed only when its earlier competitor was disabled
in a disposable oracle. Independent review compared 391 further inputs,
with two additional Unicode controls unavailable. No ordinary trace hit
either target. These findings depend on the ordered matching assumptions
in the analysis. Do not change the parser or remove inventory rows to
turn those isolated actions into source coverage.

## Independent challenges

Keep these studies separate. Counts below concern the reviewed change
against its own parent. They can overlap earlier inventories.

* Signature diagnostics matched all 216 frozen inputs in both lanes.
  On another 819 syntax inputs, 704 matched, 74 lacked records and 41
  differed. Three missing records became incorrect, including an
  incomplete lambda default after a slash.
* Calls and displays matched 313/352 syntax and 290/328 ordinary
  records. Another 626 syntax inputs had 436 matches, 146 missing
  and 44 different. The new error on `(True) = 3` lacks the equality
  suggestion.
* Field diagnostics matched 269/384 syntax and 265/384 ordinary
  records. Six missing records per lane became incorrect on truncated
  debug or conversion fields. Twelve scanner refusals remain in the
  supplement. Of 1,760 independent trace inputs, 91 missing-brace
  messages came solely from the tokenizer. Four non-ASCII conversion
  controls excluded from that trace stayed in the native comparison.
* The corrected statements matched 144/144 and separately 212/228
  in each lane. Fourteen records remained missing and two differed.
  Type comments matched 104/120 per typed lane, with 16 missing.
  Default diagnostics matched 120/120.

M1-12 remains active. Retain the [prior debt](m1-12-retry-arms.md),
including warnings, codecs, caller limits, runtime and diagnostic gaps,
and dedicated-host p95 and peak RSS qualification.

## Reproduction

Use the [exact replay installation](m1-12-expression-retries.md) for
the frozen library. Run `scripts/coral verify` and `scripts/coral qualify`.
Prepare the pinned test-only static CPython oracle as described in the
[trace instructions](../../tests/frontend/qualification/shadow.md).
Only test adapters link the oracle. No CPython runtime is needed by Coral.

    set -eu
    q=tests/frontend/qualification
    for test in retry_arms expression_retries diagnostic_arms schema_constructed \
                signature_arms display_arms statement_arms type_comment_arms \
                named_fields single_byte multibyte
    do
        python3 -ISB -X utf8 "$q/$test.py"
    done
    python3 -ISB -X utf8 "$q/field_retries.py" "$CPYTHON_SOURCE"
    python3 -ISB -X utf8 "$q/shadow.py" "$CPYTHON_SOURCE"
    python3 -ISB -X utf8 "$q/prompt.py" "$CPYTHON_SOURCE" >build/prompt.json
    python3 -ISB -X utf8 "$q/coverage_summary.py" --prompt-report build/prompt.json

The prompt report must come from the same revision. Its counts alone
cannot authenticate the run. Without that report the summary withholds
the two prompt witnesses.

## Integration evidence

On c363ab1 the pinned library replay and all 14 supplements above
passed. The prompt JSON SHA-256 was
`a1695dee1986ae594fe63915db05ca3cb8ff3ef2cc94a9c39c02e931c41c732a`.
Two subsequent test corrections left the Blood sources and supplements
unchanged. Earlier overlapping attempts reached the diagnostics, VM
oracle or named-field timeouts. The final serial verify on d4ad79f
passed all 32 steps with the original budgets.

* The statement test now requires the exact CPython refusal when a
  positional class pattern follows a keyword pattern. All 56 file and
  command launches remain. An initial print must produce no output.
* On both 4 and 8 MiB stacks, only nesting index 30 changed relative
  to 2fab343. Inside 150 nested calls, a missing value after `k=`
  now gives the exact message and offsets 301–303 on both masks.
  The test checks both records before comparing the new fingerprint.
  Indices 31 and 32 still lack both diagnostics. All 33 inputs and
  40 dictionary-key controls remain. Independent review found eight
  gains among 64 further controls, 53 unchanged and three oracle
  MemoryErrors.

After verify, the [same startup protocol and input hashes](m1-12-expression-retries.md)
on d4ad79f gave the following milliseconds on shared Linux x86-64.
Blood 0.0.25 used release mode with Clang 19.1.7. One warmup pair
preceded ten alternating pairs with output checked. Ratios divide
CPython's median by Coral's median.

| Input | Coral median (range) | CPython 3.12.16 median (range) | Ratio |
| --- | --- | --- | --- |
| print(0) | 2.451 (1.444–5.273) | 27.237 (20.473–32.441) | 11.11 |
| 100 prints | 2.713 (1.641–7.339) | 28.572 (19.762–314.474) | 10.53 |

These include process startup and I/O. Neither exercises diagnostic
retry or interactive buffering. The wide ranges preclude a performance
conclusion. Dedicated latency and memory measurements remain open.
