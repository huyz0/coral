# M1-12 missing suite indentation before malformed literals

On 7f7d775 the file `b"# coding:utf-8\nif v:\n'\xff'\nf\"}\""`
reported a Unicode syntax error. CPython 3.12.16 reports a missing block
on line three. Its range starts at column one and ends at column two.
An undeclared file rejects the invalid byte before it delivers this line.
The compile-bytes API can instead reach the missing block in either case.

After the file-reader checks, ask the parser to confirm the missing
indent at the first literal following the header. Limit the token stream
to that boundary. Keep a pending earlier field, malformed header or
immediate closing delimiter on its existing path. The range for an ordinary
string uses original byte length against replacement text. An f-string
starts at its prefix and opening quote. If a dedent appears first, keep
its zero-based offset and no end highlight. Only exec and single roots
enter this check. Valid source loading and execution are unchanged.

## Reproduction and counts

Run scripts/coral verify for the [indentation cases](../../tests/frontend/qualification/recovery.py)
and scripts/coral qualify for installed edits. The base fails the first
compile-bytes control. The new group has 256 mode requests over 228 byte
strings. All 240 rejections match both compile masks. Sixteen valid
neighbors match tokens, trees, spans and flags. All 512 VM requests agree
with native. File checks match all 220 negative exec inputs with empty
stdout. The four representable negative commands also match.

The original 192-file subset improved from 48 exact to 192. For each
reader the cases combine six literals, two malformed sequences and four
competing suffixes. Retain the 48 default reader matches. Each of direct
UTF-8, BOM and second-line declaration gained 48.

The wider authored file study improved from 1,296 to 2,304 exact of
2,304. The 11,520-source exploratory API matrix improved from 14,922 to
20,544 of 46,080 AST-only requests and 12,666 to 18,288 of 34,560
ordinary requests. All changed results matched. These samples overlap.

## Limits

The wider matrix includes invalid expression and function-type roots,
nonliteral first tokens such as `b"if v:\nx='\xff'\nf'}'"` and competing
scanner errors. The change does not implement general parser recovery.
Keep the separate f-string and open-delimiter differences, invalid Unicode
escapes, named escapes, codec, resource and quiet-host p95 follow-ups open.
M1-12 remains active.

## Independent review of 8e3199b against 7f7d775

The reviewer replayed the 192 missing-indentation cases with the prior
72 bracket and 104 encoded-source cases. All 368 native exec inputs matched
and all 736 VM observations agreed. The missing-indentation cases also
improved under single mode. Eval and function-type differences remain.

Across 22,040 fresh sources and 44,081 mode requests, each compile mask
gained 3,063 exact diagnostic results. No previously exact result was lost.
There were still 11,652 AST-only and 8,243 ordinary differences. All 559
successful reference ASTs matched in the separate native comparison.

On the fresh nonzero-exit sample, file matches rose from 4,411 to 4,773
of 5,458. Commands stayed at 1,407/1,537. Command checks excluded 3,960
unrepresentable inputs. Coral still refused 112 files and 73 commands
that ran successfully on CPython. Keep execution coverage separate.

The authored and installed inventories retained their fingerprints,
including 396/475 exact diagnostics on distinct invalid installed edits.
The 2,304-case indentation study differs from the prior bracket study
of the same size. That study still has 96 differences involving f-string
chunks or unclosed delimiters at EOF. Address these before a separate
Unicode escape investigation. Grammar, schema, scope, tokenization,
numeric limits and execution remain open.
