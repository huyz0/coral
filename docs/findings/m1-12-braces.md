# M1-12 lone closing braces in f-strings

Base 8991459. The reference is CPython 3.12.16, including the tokenizer's
literal f-string mode and the syntax exception returned by compile.
The [preceding slice](m1-12-recovery.md) supplied no diagnostic for
`f'}'`. The scanner already rejected the literal. Record the offending
byte only after excluding doubled braces and field terminators. Report
`f-string: single '}' is not allowed` at line 1, column 3 with an equal
end position and no trailing newline in the source text. Columns count
Unicode characters. Execution support and accepted syntax do not change.

Reuse completed logical lines and pending field errors before selecting
the brace. A default-encoding file checks the entire physical line for bad
bytes first. A later bad line can follow a completed scanner error.
The bytes API can instead report the brace before a bad byte on its own
line. The diagnostic path keeps the requested root in either case and
does not execute repaired text.

## Evidence

Run `scripts/coral verify` for the [focused checks](../../tests/frontend/qualification/recovery.py)
and `scripts/coral qualify` for installed edits. The new inventory has 143
distinct mode and byte pairs across 83 byte strings. It includes doubled
braces, raw and triple quotes, nested strings and replacement fields,
format widths, Unicode, CRLF, earlier syntax errors and malformed bytes.
The base adapter fails the first exact comparison on a missing diagnostic.

| Interface | Exact | Scope |
|---|---:|---|
| Native AST-only | 48 valid, 95 invalid | Trees with UTF-8 spans and full exceptions in four modes |
| Native ordinary compile | 36 valid, 77 invalid | Classification, flags and full exceptions in three modes |
| Public tokens | 48 comparisons | Repeated across modes for the valid inputs |
| VM | 256 requests | Classification, flags and diagnostic bytes against native |
| File and command | 41 and 28 | Refusal, stderr and empty stdout, including a preceding print |

Thirteen malformed byte strings have no command representation.
Keep these comparisons separate from the earlier inventories.
In both installed exception lanes the two repaired inputs bring the
result to 399/478 paths and 396/475 distinct invalid edits. There are
63 differing and 16 absent diagnostics. All 102 historical reductions
are retained, with 20/96 distinct reduced matches. Nineteen histories
match on both sides, four only before reduction and one only afterwards.

## Boundaries

The archived syntax-only sweep matched 4,032/4,032 lone-brace errors.
A further 4,032 valid cases kept the same diagnostic result. The separate
mixed-error sweep rose from 572 to 8,310 exact exceptions out of 10,800,
including all 2,754 reference lone-brace errors. Neither sweep lost an
exact result. These grids overlap. Of the 2,490 remaining mismatches,
2,402 changed without becoming exact. They receive no matching credit.

For example, `f'{x+}}'` needs a field-expression error, `a =; f'}'` needs
the earlier statement error, and a completed try suite followed by a
malformed f-string may need a missing-handler error. The scanner cannot
resolve every competing production. Keep general parser recovery,
compiler diagnostics, codecs, resource and depth limits, grammar and
schema gaps, unsupported runtime inputs and quiet-host p95 qualification
open. M1-12 remains active.

## Earlier malformed strings

Review of e2bfb22 found a regression when a bad UTF-8 byte in a string
preceded a malformed field and a lone close. For example, compiling the
bytes `b"'\xff'\nf\"{x!d}}\""` in exec mode should report the decode error
on the first line. Returning an optional prefix error could leave no
diagnostic. When the first non-comment bad byte precedes the close, discard
only the later brace diagnostic and continue through the existing decoder.
The source remains rejected.

The separate malformed-prefix gate in verify covers 48 byte strings
across exec, single and eval. Four literal forms, three malformed byte
sequences, LF and CRLF and two replacement errors give 144 exact results
per API lane. The VM checks 288 requests. All 48 file comparisons match.
The bytes are unrepresentable as UTF-8 command arguments.

A separately generated 12,500-source matrix compares diagnostic records
only. The AST-only lane includes function types. Ordinary compile uses
three modes. Both include 750 successful reference inputs with no
diagnostic. Exact results were 21,630/50,000 and 18,385/37,500 respectively,
up from 20,190 and 17,065 on main. Each lane restores 4,380 previously
exact records lost by the rejected candidate. Neither comparison lost a
published match. The wider matrix includes unrelated unsupported forms
and competing syntax errors. It is independent of private review probes.

## Independent review of c35ca82 against 8991459

The correction recovered all 1,328 requests per compile mask lost on
the rejected candidate. On 8,492 fresh source and mode pairs, all 191
successful ASTs matched. Exact exceptions increased by 759 for AST-only
and 642 for ordinary compilation. No previously exact result was lost
in these checks. Tokenizer refusals and oracle token errors (28 each)
remain separate from successful AST comparisons.

Keep these CLI samples separate because they can overlap.

| Sample | Exact file observations | Exact command observations |
| --- | ---: | ---: |
| Original worker | 557/560 | 320/320 |
| Prior independent | 2,700/3,634 | 2,483/3,410 |
| Fresh independent | 2,526/2,861 | 176/217 |

The three original file differences predate the change and concern
multiline first-error selection with invalid UTF-8. The fresh command
sample excludes 2,644 inputs unsuitable for UTF-8 arguments. The worker
matrix still has 28,370 AST-only and 19,115 ordinary differences, including
480 and 120 changed results respectively that remain wrong. The installed
inventory has 79 distinct invalid diagnostics outstanding, and 20 of 96
distinct reduced inputs now match. Keep M1-12 active and retain the
dedicated-host p95 follow-up. The benchmark only checks startup here.
