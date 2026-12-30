# M1-12 malformed UTF-8 in completed literal tokens

Base bbfd497. CPython 3.12.16 is the offline oracle. In a file with a
UTF-8 declaration or byte-order mark the tokenizer can reach a malformed
literal before a later unpaired f-string brace. For example, the file
`b"# coding:utf-8\n'\xff'\nf\"}\""` requires a SyntaxError pointing
to the string on line two. The base returned a generic refusal. A default
file instead rejects the undeclared byte before delivering that line.
The compile-bytes interface can reach the string even without a declaration.

A failed literal region can leave the refill cursor behind the last
completed token. Use the scanner's recorded lone close when deciding
whether the failure came first. Keep the existing completed-prefix and
pending-field checks. On a single physical line distinguish text literals,
bytes literals (ASCII required) and f-string middle tokens (a direct
UnicodeDecodeError with the original byte object). Keep display columns
separate from original byte positions. Do not execute repaired literals.

## Checks

Run `scripts/coral verify` for the [authored gate](../../tests/frontend/qualification/recovery.py)
and `scripts/coral qualify` for installed edits. The new group has 186
distinct exec inputs. Eighteen valid neighbors compare AST fields, spans,
flags and tokens. Each API lane compares all 168 rejected inputs, including
six competing errors. File checks require exact status and stderr and empty
stdout even after a print prefix. Invalid bytes cannot enter the command
lane. The VM compares 372 requests against native. Twelve additional valid
arithmetic files test LF and CRLF with default, direct, BOM, indirect,
Latin-1 and ASCII readers. The base adapter fails the missing-error control.

Separate exploratory sweeps overlap these cases and do not contribute to
the gate totals. The independent 104-file inventory needs reviewer replay.
No private inputs were used.

| File survey | Base exact refusals | Candidate exact refusals | Valid inputs outside refusal count |
|---|---:|---:|---:|
| Direct UTF-8 | 230/494 | 458/494 | 34 |
| BOM | 230/494 | 458/494 | 34 |
| Default | 494/494 | 494/494 | 34 |
| Indirect utf8 | 528/528 | 528/528 | 0 |

All 2,010 negative files refused with empty stdout. The 72 remaining
differences involve a later unmatched closing bracket. Replacing the
f-string in the example above with `]` makes CPython report that bracket.
Coral reports the earlier literal. Keep scanner retry policy separate.

In the prior 12,500-source API matrix, exact diagnostic records increased
from 21,630 to 34,310 of 50,000 AST-only comparisons and from 18,385 to
31,065 of 37,500 ordinary comparisons. Both include 750 reference successes
checked only for absent diagnostics. No previous exact record was lost.
Of the remaining differences, 9,240 and 3,400 respectively changed without
matching. Examples include an earlier invalid root in function-type mode
and competing errors inside a replacement field. Multiline literal bodies,
format-specifier byte ranges, broader parser recovery, codecs, resource
limits and quiet-host p95 qualification remain open. Keep M1-12 active.

## Independent review of 985c2e2 against bbfd497

The reviewer reproduced the previous 104 generic file refusals. Exact
diagnostics improved from zero to 57 of 77 files with encoding declarations
and 21 of 27 with a byte-order mark. All 26 remaining errors have wrong
escape-relative byte positions. Four also give a different decoder reason.
Next isolate the byte ranges CPython passes to the decoder inside escapes,
including named Unicode and incomplete hexadecimal escapes. Check both
ends of each range, the reported reason and earlier competing errors.
Then address closing brackets and missing indentation separately.

The fresh sample contained 12,053 distinct sources and 24,107 mode requests.
Both diagnostic comparisons gained 617 exact results. No previous exact
result was lost in the sample. Another 766 AST-only and 521 ordinary
results changed but still differ. Of 1,434 successful reference parses,
1,244 native trees matched and 190 were refused. The reviewer also
replayed the 1,328 prior blockers in each lane.

The independent file failure sample improved from 2,122 to 2,226 exact
outcomes out of 3,027. Command failures stayed at 629/695. Valid execution
matched on 89/388 files and 53/171 commands. Malformed UTF-8 and NUL
cannot be tested as ordinary UTF-8 command arguments. In a separate
competing-error sample the exact count rose from 792 to 1,392 of 1,536,
leaving 144 absent-indentation differences. The samples overlap.

The authored and installed inventories retained their fingerprints.
Exact diagnostics for distinct invalid installed edits remain at 396/475.
Runtime, grammar, schema, scope and numeric coverage remain open.
