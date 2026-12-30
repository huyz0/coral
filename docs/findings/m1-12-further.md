# M1-12 ordered grammar witnesses, second supplement

On 2778949 this coverage-only supplement adds **167 witnessed ordinary
alternatives** across 169 attempts in 82 rules. It preserves the original
38 entries and the [first 77 additions](m1-12-arms.md). The cumulative
total is **282/587**. The 305 untraced alternatives comprise 127 ordinary,
49 retry references, 126 diagnostic and three inline errors. The ordinary
remainder includes the earlier assignment-expression deferral and two
new deferrals. These are source-level witnesses by inspection. They
measure neither internal PEG branch hits nor evaluator support.

| New sources by intended production | Attempted | Credited |
| --- | ---: | ---: |
| Expressions, displays, comprehensions, primaries and arguments | 39 | 39 |
| Augmented assignment operators | 13 | 13 |
| Store, intermediate Load, augmented and deletion targets | 27 | 27 |
| Statements, imports, suites and handlers | 27 | 25 |
| Functions, lambdas, classes and type parameters | 35 | 35 |
| Match subjects and patterns | 28 | 28 |

## Evidence

Run `scripts/coral verify`. The new `qualification-further` step follows
the existing `qualification-arms` check. After building the release,
`python3 -ISB tests/frontend/qualification/further.py --observations`
prints the summary on stdout and emits the observation JSON as its last
stderr line. Compare the summary and fingerprint to
[further.json](../../tests/frontend/qualification/further.json).
The [harness](../../tests/frontend/qualification/further.py) pins the
previous report and uses the same checked [grammar index](../../tests/frontend/qualification/grammar.tsv).
Regenerate that index with `grammar.py` and a local copy of
[CPython 3.12.16 python.gram](https://github.com/python/cpython/blob/v3.12.16/Grammar/python.gram)
with SHA-256 `efc77bdaffa4816c7e98e44396679d97d19a3a357b61d20790806317343fa7e6`.

Every [row](../../tests/frontend/qualification/more_cases.py) names
one ordinary alternative by rule, one-based ordinal and upstream line.
Its exact source and AST selector together distinguish the production.
The competitor must parse and compile, change that selector and fail
comparison against the original tree. Each negative must fail compilation.
No competitor, negative, incidental subrule or fallback chain adds credit.
The 507 exec byte strings are distinct within this set and checked for
overlap with prior arm sources, authored inputs and recovery controls.

Use ordered choice when auditing the rows.

* Lines 799–805 distinguish unary signs from powering. In `+δ ** n`
  the outer operator is UAdd. In `base ** -index` the right operand
  carries USub. The generator call at 819 has no separate argument-list
  parentheses. A single slice at 829 forbids a following comma. A
  comma forces the tuple path at 830, even for one index.
* At 996 a positional expression cannot consume a leading keyword
  assignment. An initial keyword goes through 998. At 1004 a starred
  item can precede a double-starred mapping. A final single-star item
  precludes that second group and selects 1005. A leading double star
  forces 1006, including for a later explicit keyword at 1021.
* Plain assignments use star_targets at 151. Augmented assignments
  require single_target at 153. Parentheses around a lone target take
  1055 before the tuple rule at 1056. In `pick(t for t in bag).x`
  the generator call at 1071 is a Load receiver with a following dot.
  Only its final attribute is Store. The independent deletion cases
  distinguish parenthesized targets from commas and Del from Load.
* Parameters at 290–297 depend on a slash, defaults before it, and
  the first argument kind. At 311 a plain annotation can finish the
  regular vararg before 313 is tried. A leading star in the annotation
  instead requires 313. A bare star followed by a comma selects 315.
  Lambda parameters at 868–875 end at a colon. A trailing comma in
  a type parameter list belongs to 643.
* A comma at the match subject or outer case selects 448 or 460.
  The wildcard cannot satisfy the capture lookahead at 529. A signed
  real followed by a sign and imaginary part cannot finish the first
  literal arm at 489. Mapping keys instead use literal_expr at 498–500.
  A keyword subpattern needs an equals sign, excluding a complete
  positional pattern at 601. No alternative is credited on AST class
  alone where the same class has multiple possible spellings.

## Results and limits

The 169 positives and 169 semantic competitors all compiled. Ten
negatives parsed before a context failure, including await, yield,
nonlocal and function-local import-star cases. The other 159 failed
parsing. All 348 successful parses matched the complete native AST
including fields and UTF-8 spans, and 3,953 public token records matched
including spelling and positions. For every stream the comparator
rejected both a perturbed statement end column and a token end column.
The VM reproduced each oracle-verified native AST and token serialization,
plus all 1,014 native classification and diagnostic records.

Each engine matches 1,010/1,014 oracle requests. File and command each
match 167/169 negatives including exit and both streams. No cases were
skipped. Both masks and CLI lanes disagree on the negative controls
for `raise_stmt/2` and `except_block/2`. In a try statement ending in
`except: raise Failure(` or `except (A,B`, CPython reports an unclosed
parenthesis. Coral reports a missing handler. Keep both alternatives
untraced until the controls pass. No unsupported positives in this
selected set. Independent valid probes outside it still refuse named
escapes combined with fields, format specs or doubled braces.

The source schema remains 655/807 observed. The 152 source-parser
exclusions receive no credit. Retain the [installed edit result](m1-12-close.md)
of 475/475 with 208 valid edits and 76/96 distinct reduced matches.
Remaining work includes the 20 reductions, grouped targets, deletion
and normalized-name diagnostics, valid unsupported combinations, codec,
numeric, recursion and long-chain limits. Shared-host tail increases and
lookup memory still require investigation. M1-12 remains active.

## Independent review of 576b209

Review checked all 587 ordinals and source lines against the pinned
grammar. Each positive used the selected alternative exactly once at
the inspected token extent. Removing that alternative prevented a
complete derivation in 164 cases. Five could use later productions
after removal. The unmodified grammar's ordered choices establish
which alternative those examples exercise.

The separate 660-input review sample matched 434 trees. Of 1,309 API
observations, 1,061 matched, 144 lacked a diagnostic and 104 had the
wrong message. Keep these 248 discrepancies separate from the 507
fixture sources. They include exception lists, mixed handler types,
starred assignment and conditional expressions missing an else.

The first independent schema run missed 22 observable counterparts
and failed its completeness assertion. Including earlier private probes
satisfied the unchanged check. Neither that replay nor the grammar
evidence increases the observed schema count. This review qualifies
coverage evidence only and makes no runtime or performance claim.
