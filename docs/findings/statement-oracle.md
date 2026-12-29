# STMT · Public statement references for M1-10

Frozen on base `d7cc4ca7a44ae5936bf6182a5a7c1d7a4df476a5` before statement implementation.
M1-09 remains active. Consume after all four increments pass. This preparation
changes no queue, gate or Coral match count.

## Reproduce from the repository root

Use isolated final CPython 3.12.16. The generator requires only the standard
library, the [read-only oracle](../../scripts/frontend_oracle.py) and the
[authored inputs](../../tests/frontend/statements/sources.py). No network,
Blood build or execution of fixture code is involved.

```sh
set -eu
d=tests/frontend/statements
out=$(mktemp -d)
for run in a b; do
    python3 -I -B "$d/freeze.py" --generate > "$out/$run.json"
    cmp "$out/$run.json" "$d/v1.json"
done
sha256sum "$out/a.json" "$out/b.json" "$d/v1.json"
python3 -I -B "$d/freeze.py"
rc=0
python3 -I -B "$d/freeze.py" --mutate 2>"$out/mutation.log" || rc=$?
test "$rc" = 1
grep -Fx 'statement-fixture stmt-semicolon-single ast.tree.fields.body[1].fields.targets[0].attributes.end_col_offset: expected 12, got 11' "$out/mutation.log"
```

Both fresh generations and the [frozen envelope](../../tests/frontend/statements/v1.json)
had SHA-256 `4a641ce954c72cad2f2b6f10938280e825d8960a764aafa05658d5696be94326`.
Replay matched 218/218 independently for AST, compile and tokens with zero
differences, unsupported, skipped or untested in each. There are 112 exec
and 106 single cases, 3,475 token records and 1,406 located AST nodes.
Each mode includes all 28 statement, eight pattern and three type parameter
concrete AST classes. The in-memory mutation shortened the four-byte name
on the second assignment by one byte. Only this AST differed, with 217
matches remaining. The frozen file was unchanged.

## Contract

The [generator](../../tests/frontend/statements/freeze.py) uses the
[v1 schema](../../tests/frontend/README.md) with seed zero. Stable IDs are
`stmt-<stem>-<mode>` and filenames enclose the ID in angle brackets.
Decode source_b64 to recover original UTF-8 including physical CRLF.
Each byte input goes separately through compile and compile with PyCF_ONLY_AST,
both with dont_inherit=True and optimize=0. Flags are zero except for
the 15 type-comment observations using PyCF_TYPE_COMMENTS (4096).
Interactive is the single root and Module the exec root.

Recursive fields retain contexts, typed constants, nulls and missing
attributes. AST locations are half-open, with one-based lines and zero-based
UTF-8 byte columns. Both endpoints are checked for physical bounds and valid
UTF-8 boundaries. Public tokenize byte-reader records preserve character
columns, exact types, spelling and physical lines independently. In particular,
the semicolon fixture's second target starts at byte 8 and ends at byte 12,
while its character columns are 7 and 8. A consumer can compare a complete
adapter envelope with oracle.check using a fresh reference per call.

## Grammar map

Inputs are original examples based on the
[tagged grammar](https://github.com/python/cpython/blob/v3.12.16/Grammar/python.gram)
(SHA-256 `efc77bdaffa4816c7e98e44396679d97d19a3a357b61d20790806317343fa7e6`)
and [ASDL](../../tests/frontend/3.12.16.asdl).
Stems below apply in both modes unless marked file only. These are intended
alternatives illustrated by accepted inputs. No parser branch tracing was used.

| Production and alternative | Stems |
| --- | --- |
| file, statements, missing final newline, explicit join | empty, trivia, dedent-eof, continued, future-file (file only) |
| statement_newline simple and compound, simple_stmts fast path and separated list | pass, if, semicolon, else |
| simple_stmt expression and soft keyword names | expression, chain, soft |
| assignment annotated name, grouped target, attribute, subscription, chained and yield RHS | ann, ann-value, ann-group, ann-attr, ann-index, chain, yield-rhs |
| star_targets single, open, tuple/list, grouped, starred and chained primary | norm, singleton, tuple, unpack, group, empty-list, empty-tuple, store |
| augassign all 13 operators and single_target variants | aug-add through aug-floordiv in AUGMENTED, aug-group, aug-attr, aug-index, yield-rhs |
| del_targets name, group, tuple, list, attribute and slice | delete, delete-empty |
| assert optional message, raise bare/value/cause | assert, assert-msg, raise, raise-value, raise-cause |
| global, nonlocal, return empty/tuple, yield bare/value/from | global, nonlocal, return, yield |
| block inline/indented, if with and without else, recursive elif | if, else, elif, layout |
| while, break, continue, sync/async for, loop else | while, while-else, for, for-else, async-for, tc-async |
| sync/async with grouped or plain, with_item alias or absent | with, with-group, async-with |
| try finally, typed and bare handlers, except* with and without binding, else/finally | finally, except, except-all, group-one, group-all |
| class_def bare, empty arguments, bases, decorated generic | class, class-empty, class-bases, class-generic |
| function_def plain, decorated, async, returns | return, decorated, async-def |
| parameters slash with/without defaults, comma or close, regular, defaults-only, star-only | slash, slash-default, slash-more, decorated, func, defaults, keyword |
| star_etc ordinary, starred annotation, bare star and kwargs only | func, variadic, variadic-more, keyword, kwargs |
| type_alias plain/generic, type_param unbounded, bound, constraints, tuple and parameter spec | alias, alias-pair, class-generic, alias-bound, alias-pack, alias-spec |
| assignment, for, with, function inline/next-line and parameter type comments | tc-assign, tc-for, tc-with, tc-async, tc-func, tc-suite, tc-param, ignore (ignore file only) |
| import_name dotted aliases, import_from absolute, relative, module omitted, grouped, star, future | import, from, relative, dots, star, future, future-file (last file only) |
| match_stmt scalar and comma subject, guard, capture, wildcard, group, value, as and OR | soft, guard, open, one, or, pattern-or |
| literal_pattern signed, complex both signs, strings and singletons | literal |
| sequence_pattern empty and populated, open_sequence_pattern, star capture and wildcard | sequence, open, one |
| mapping_pattern empty, rest only, items with/without rest, literal and attribute keys | map, map-literal |
| class_pattern empty, positional, keyword and mixed | class-pattern |

## Limits

Valid public samples cover selected alternatives. Remaining debt includes
interactive blank/EOF handling, non-UTF-8 encodings, further primary chains
and parameter-comment placements, flag combinations, feature versions,
eval and func_type. Expression qualification and private holdouts remain
separate. Invalid syntax and contextual compile failures belong to DIAG.
No Coral statement adapter, diagnostics, runtime behavior or performance
was measured here. The coordinator owns any future runner or index changes.

## Integration review

Independent review accepted `0ac1b86ee3e732b43603a1837ebb9c37e27cc892`
for reference use. It added 30 observations and detected all 14 comparator
mutations. The reviewer completed verification in stages after native build
SIGKILLs and an oracle failure under storage pressure. That review required
retries. Run the explicit replay above separately from `scripts/coral verify`.

The coordinator reproduced both snapshots and the UTF-8 mutation. A separate
walk of each mode's compiled ASTs collected the operator classes of all
`AugAssign` nodes and matched all 13 concrete `ast.operator` classes. Replacing
`@=` with `+=` in memory removed `MatMult` in both modes. Repeat that set check
when refreshing the corpus. Regenerating both sides can hide this loss even
when all 218 cases still agree. These results measure reference consistency
only. M1-10 still depends on expression qualification.
