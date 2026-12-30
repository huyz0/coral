# M1-12 — debug text in format specifications

On 9b30290 the debug Constant in `f'{x:{w}{k=}}'` contained `k=`.
CPython 3.12.16 returns `w}{k=` with UTF-8 columns 9 through 11
(exclusive). The text can begin before the AST extent.

The reference [tokenizer](https://github.com/python/cpython/blob/v3.12.16/Parser/tokenizer.c)
updates the current f-string's expression buffer on punctuation.
The [parser action](https://github.com/python/cpython/blob/v3.12.16/Parser/action_helpers.c)
gets the spelling from the delimiter and the span from the field.
Coral now stores these offsets separately within one formatted string.
Adjacent spec fields can reuse spelling. Literal text followed by a field
starts another capture. A doubled opening brace resets capture between
the two bytes, including across token refills. Conversion, colon and
closing punctuation have distinct effects on the captured end.

The only production file changed is src/strings.blood. No named
formatted escapes, scanner changes, global recovery or execution changes.

## Differential boundaries

The [debug inventory](../../tests/frontend/qualification/recovery.py)
covers 25 expressions in four modes. All 100 native ASTs and token
streams and 75 ordinary compile trees match. The VM checks 175
classifications and diagnostic records. The [Blood tests](../../src/strings_tests.blood)
also check four Constant texts and byte extents directly. With a line
break immediately after the second opening brace in `{w}{k=}`,
the oracle's tokenize API raises SystemError about a negative size.
The separate seven AST and compile requests all match. No token credit
for that source.

These products overlap. Count each mode, byte string and flag tuple
once within each row. A refusal on a valid source earns no credit.

| Study | Parent exact | Current exact |
| --- | ---: | ---: |
| Debug fields, raw prefixes, conversions, comments and physical lines | 1,472/3,982 | 3,982/3,982 |
| Disclosed sibling product, 192 rows | 7/185 | 96/185 |
| Sibling product with a plain literal | 7/96 | 96/96 |
| 196 earlier sources with names removed | 0/343 | 343/343 |
| Same with ordinary Q substituted | 490/882 | 882/882 |
| Same with a hex escape substituted | 490/882 | 882/882 |
| Previous 228-request experimental inventory, valid ASTs | 80/192 | 84/192 |

All 100 previously disclosed named sibling losses across 33 sources
still refuse. This is the parent behavior. The deduplicated non-name
controls and earlier analogues yield 497 exact requests. The historical
228-request product retains 108 valid refusals. Of 3,768 context
requests, 3,404 still refuse valid inputs, 28 match and 336 previously
accepted invalid inputs now refuse. Replacing names with plain text
gives 919 exact results in 1,255 requests, up from 903. The 336
remaining refusals lack a structured exception.

A debug field two specs deep such as `f'{x:{y:{k=}}}'` raises
ValueError in the oracle. Coral refuses locally. The error message
and class remain missing. There are 350 such distinct requests in the
combined deep product. Keep this discrepancy separate from exact
trees. A competing-error grid retained 1,110 exact diagnostics and
500 pre-existing differences. Keep earlier mixed failures, including
117/672 malformed files, open. All 9,615 prior API regressions and
435 prior malformed files are retained as separate controls.

## Coverage and cost

Eight more grammar alternatives have inspected witnesses. Debug row 0
covers the formatted string, both middle alternatives, the replacement,
conversion, full spec and literal spec. Row 1 covers a replacement within
a spec. This makes 38/587, leaving 371 ordinary, 49 retry references,
126 diagnostic and three inline errors unmapped. There is no automatic
PEG trace. Schema stays at 655/807 with 118 absent end attributes,
absent ImportFrom.level and 33 empty lists unobserved.

Release size rose from 2,141,936 to 2,142,896 bytes. Median Linux
child peak RSS across 11 launches for the adjacent-field refusal was
1,536 and 1,544 KiB respectively. The private replay times three
runs of 200 randomized pairs per workload after 11 warmups, with
2,000 stratified bootstrap resamples. Only print executes. Keep the
ordinary lookup trigger and dedicated-host tail study open.

M1-12 remains active. Retain the 15 installed discrepancies,
3,564 grouped-target cases, 1,580 degraded messages, 10,000-addition
gap and broader diagnostic, codec, numeric, wrapper, scope and resource
limitations. Revisit formatted names and sibling compositions separately.

## Independent review of b5efcce

Across 22,407 observations, all 9,688 previously exact trees stayed
exact and 1,506 became exact. Another 1,657 valid requests still failed.
The separate composition study corrected 2,360 trees. The populations
overlap. The reviewer found no newly accepted incorrect tree.

Deep debug fields still lack the structured ValueError. In the fresh
study, 146 incorrect SyntaxError records became generic refusals.
In a separate precedence study, 612 incorrect records changed but
still differed. Of these, 600 lost a misleading diagnostic and 12
retained the wrong SyntaxError category with changed text. Neither
transition counts as an exact match.

Across 600 paired launches per workload, the reviewer measured a
3.09% increase in debug refusal latency (95% interval 2.32–4.20%)
and 2.57% for adjacent fields (1.56–3.52%). These shared-host results
leave dedicated-host p95 and ordinary Unicode lookup costs open.
