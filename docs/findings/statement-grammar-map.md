# M1-10 statement grammar map

At Coral `b2b3d44973d465feb1c04bdda40d8ca3005ecb69`, STMT has witnesses for every
`simple_stmt` and `compound_stmt` dispatch arm. The first missing positive
branch to target is a generator call inside an assignment or deletion base.
The largest risk for error tests is conflating successful tree construction
with successful compilation. For example, CPython builds both type variables
in `def f[T,T](): pass` before rejecting the duplicate.

This is a public reference audit for [M1-10](../plans/m1.md#m1-10).
There is no Coral comparison here. A witness means that source exercises the
syntax by inspection. PEG backtracking, lookahead and diagnostic retry paths
are inferred from the grammar, without parser instrumentation.

## How to read the map

Line numbers refer to [CPython v3.12.16 Grammar/python.gram](https://github.com/python/cpython/blob/v3.12.16/Grammar/python.gram).
The tagged bytes have SHA-256 `efc77bdaffa4816c7e98e44396679d97d19a3a357b61d20790806317343fa7e6`.
Use the [ASDL snapshot](../../tests/frontend/3.12.16.asdl) for expected fields.
The following keys resolve into the frozen inputs.

- S uses [STMT stems](../../tests/frontend/statements/sources.py) expanded by
  [inputs](../../tests/frontend/statements/freeze.py) to `stmt-<stem>-exec`
  and `stmt-<stem>-single`. FILES and ignore are exec only.
- M uses [MODES IDs](../../tests/frontend/modes/sources.py), with paired
  suffixes for versions and flags. Compare parse, AST and code separately.
- D uses [DIAG IDs](../../tests/frontend/diagnostics/v1.json). The
  [diagnostic contract](diagnostic-oracle.md) distinguishes API and CLI.
  D uses exec except eval-trailing and await in eval, single-many and
  single-return in single.

The right column names public probes below or states remaining debt.
A missing combination can reuse branches already represented elsewhere.

## Entry and layout

| Grammar | Existing witnesses | Missing observation |
| --- | --- | --- |
| 86–104 file, statements, statement, statement_newline | S empty, trivia, dedent-eof, continued, semicolon, pass, if. M lines-* and D single-many separate multiple lines from one interactive unit. | blank probes in single reject through the string API. Real interactive NEWLINE synthesizing Pass and ENDMARKER exiting remain separate stream tests. |
| 88 eval, 89 func_type, 1102–1117 type_expressions | M expr-*, entry-*, lines-*, func-empty, func-one, func-full, func-prefix-star, func-prefix-kwargs, func-both, func-star, func-kwargs cover empty and all argument orders allowed. M func-comma, func-reverse and D eval-trailing reject. | suite-* compares the same compound input across modes. Keep FunctionType AST-only and the code request's ValueError separate. No statement arm belongs in eval or func_type. |
| 104–106 simple_stmts, 237–240 block | S expression, semicolon, else, layout, decorated give lone, separated, trailing delimiter, inline and indented bodies. D tabs, dedent, missing-suite, missing-colon. | Still vary nested dedent at EOF, comments between clauses and missing indents by clause. |

## Simple statements and targets

| Grammar | Existing witnesses | Missing observation |
| --- | --- | --- |
| 110–124, 140–173, 678–685 assignment before expression | S chain, unpack, tuple, singleton, group, empty-list, empty-tuple, norm, ann, ann-value, ann-group, ann-attr, ann-index, yield-rhs, tc-assign, aug-group, aug-attr, aug-index and aug-* span chained, annotated, yield and all augmented operators. S expression is a call. D assignment rejects a binary target. | expr-list exercises starred tuple as a statement. ann-list and aug-list fail at parse. double-star constructs Store nodes then fails at compile. |
| 1032–1097 star_targets, single_target, t_primary and del_targets | S store covers chained attribute, slice and ordinary call. S delete and delete-empty cover nested Del, group, tuple, list, attribute and subscript. | generator-base and del-generator reach line 1071's genexp suffix. Only the last attribute or subscript changes context. del-call rejects the terminal call. |
| 174–193 flow, scope and assertions | S pass, return, nonlocal (also tuple return), global, yield, raise, raise-value, raise-cause, assert, assert-msg, while and while-else cover break and continue inside loops. D return, single-return, yield, break, continue, global-after-use, missing-binding, module-nonlocal. | Vary starred return and yield values and scope boundaries through nested definitions inside loops. |
| 195–229 imports | S import, from, relative, dots, star cover dotted aliases, relative levels, grouped trailing comma, ungrouped names and star. S future starts with the directive in exec and single. Only S future-file (exec) places a docstring before it. D late-future. | relative-star combines two known arms. comma is a parse failure. local-star and unknown-future fail later. |

## Compound statements and definitions

| Grammar | Existing witnesses | Missing observation |
| --- | --- | --- |
| 357–390 if, elif, else, while, for | S if, else, elif (recursive), while, while-else, for, for-else, async-for, tc-for, tc-async. | walrus ends elif without else and binds in conditions. iter uses a starred iterable list. bad-for fails at the target. |
| 392–408 with and with_item | S with, with-group, async-with cover both spellings in sync and async, with and without as. M comment-with-* and comment-async-with-* toggle comments. | The fixtures lack a paired test. `with (a,b): pass` gives two items, while `with (a,b) as x: pass` gives one tuple manager with x in Store context. An internal as alone selects the grouped arm. group-comment also tests a trailing comma and rejects TYPE_COMMENT there. See bad-with for an invalid target. |
| 412–436 try and handlers | S finally, except, except-all, group-one, group-all cover finally alone, regular and starred handlers, optional bindings, bare except, else and finally. M version-group-*. D except-star rejects return. | mixed and bare-group fail early. order and group-break require later checks. Still vary else and finally independently in both handler families. |
| 242–283 decorators, raw class and function definitions | S class, class-empty, class-bases, class-generic, func, decorated, async-def, async-for. M version-decorator-* already uses a subscript. | decorator uses named_expression directly. Compare the decorator's line 1 byte span [1,13) with the class start at line 2 byte 0. |
| 285–352 parameters, 1119–1122 func_type_comment | S slash, slash-default, slash-more, decorated, func, defaults, keyword, kwargs witness both slash endings per family and all five parameter shapes. S variadic and variadic-more cover starred annotation endings. S tc-param, tc-func, tc-suite and M comment-duplicate-*. D bare-star, duplicate-arg, duplicate-kwonly. | slash-tail ends at ordinary varargs. kw-tail ends kwargs with comma. arg-comments collects both variadic comments. default fails before duplicate-name checks. |
| 628–660 type_alias and type_params | S chain uses soft names as targets. S alias, alias-pair, alias-bound, alias-pack, alias-spec, class-generic, decorated, async-def cover plain, bound, constrained, trailing comma, pack and ParamSpec forms. M version-alias-* and version-params-*. | decorator combines all three kinds in a class. pack-bound, pack-constraints, spec-bound and spec-constraints exercise distinct explicit grammar errors. type-default rejects later-version syntax. dup-type fails only in code. |
| 266–283, 381–402, 678–680 async contexts | S async-def, async-for, async-with. M version-async-*, flag-await-*, flag-async-for-*, flag-sync-*, combined. D await and async-return. | async-gen accepts yield with await. async-from rejects yield from during compilation. with-* isolates top-level async with under both flag settings in exec and single. |

## Match

| Grammar | Existing witnesses | Missing observation |
| --- | --- | --- |
| 442–476 subject, case, guard, open, as and OR | S soft, guard, one, open, or, pattern-or give single and tuple subjects, optional tail, guarded capture, grouped OR with as and equal bindings. | subject starts with a star and binds in the guard. as-wild fails early. wild and or-bind fail later. |
| 477–567 closed alternatives | S literal covers signed numbers, both complex signs, strings, bytes and singletons. S or covers nested attribute and group. S sequence, one, open cover empty and populated list and tuple, capture and wildcard stars. D pattern-capture duplicates a name. | stars fails after parsing. Also vary literal concatenation and a capture before an OR alternative. |
| 570–596 mapping | S map, map-literal include empty, rest alone, items with and without rest, dotted keys, literals and singletons. | keys exercises subtraction in a complex key and bytes. dup-key collides through equality of True and 1. |
| 598–624 class | S class-pattern has empty, positional, keyword and mixed forms including dotted name. | pos-after violates ordering. dup-field builds the tree then fails compilation. |

## Independent qualification order

1. Freeze private variants before inspecting the candidate. Start with root
   selection and target contexts, then suites and clause attachment. Compare
   full trees, missing fields and half-open UTF-8 byte ranges. Mutate a context
   and a multibyte end column independently. Require the comparator to catch both.
2. Exercise decorators, parameter endings, generics, imports and patterns.
   Pair one-token changes around lookahead and cuts. Compare source bytes
   across exec and single with CRLF, trailing comments and multiline handlers.
3. Cross the above with [MODES](frontend-modes.md) feature boundaries,
   especially a generic class under 3.11 and 3.12, comment collection and
   top-level await. Feature versions are best effort and code flags have
   different semantics. Keep [STMT](statement-oracle.md) token checks separate.
4. Preserve AST success on contextual failures. Track targeted retries
   (1185–1213, 1225–1252, 1278–1288, 1294–1379) separately from scope and
   code errors. Missing colon and indentation variants for individual clauses,
   malformed imports and parameter separators still need an exhaustive sweep.
   Hand the full exception fields, original line text, offsets and CLI checks
   to M1-11. Leave unsupported and untested cases explicit.

## Reproduce the public probes

From the repository root with final CPython 3.12.16, run the shell block.
It prints the frozen case inventory, then independent AST and code observations.
`++` accepts both, `--` raises SyntaxError in both, and `+-` accepts only the tree.
The absence assertion checks exact mode and bytes across the API inventories.
The grammar comparison above distinguishes equivalent spellings manually.
No probe body executes. These examples are public and unsuitable as private holdouts.

```sh
python3 -I -S -B -X utf8 - <<'PY'
import ast, base64, json, sys
from pathlib import Path
assert sys.implementation.name == "cpython" and sys.version_info[:] == (3,12,16,"final",0)
seen = set()
for suite in ("statements", "modes", "diagnostics"):
    for row in json.loads(Path(f"tests/frontend/{suite}/v1.json").read_bytes())["cases"]:
        src = row["source"].encode() if suite == "modes" else base64.b64decode(row["source_b64"])
        seen.add((row["mode"], src))
        print(suite, row["id"], row["mode"], repr(src))

def probe(name, source, expect="++", mode="exec", flags=0):
    assert (mode, source.encode()) not in seen, name
    outcome = ""
    for mask in (ast.PyCF_ONLY_AST, 0):
        try:
            obj = compile(source, "<map>", mode, flags | mask, True, 0)
        except SyntaxError as e:
            print(name, mask, type(e).__name__, e.args)
            outcome += "-"
        else:
            print(name, mask, ast.dump(obj, include_attributes=True) if mask else obj.co_flags)
            outcome += "+"
    assert outcome == expect, (name, outcome)

probe("expr-list", "x, *xs")
probe("generator-base", "f(i for i in xs).a = v")
probe("del-generator", "del f(i for i in xs)[0]")
probe("double-star", "a, *b, *c = t", "+-")
probe("aug-list", "a,b += t", "--")
probe("del-call", "del f()", "--")
probe("ann-list", "a,b: T", "--")
probe("walrus", "if x := f(): pass\nelif y := g(): pass\n")
probe("iter", "for i in x, *xs: pass")
probe("bad-for", "for f() in xs: pass", "--")
probe("two-items", "with (a,b): pass")
probe("tuple-manager", "with (a,b) as x: pass")
probe("internal-as", "with (a as x): pass")
probe("bad-with", "with a as f(): pass", "--")
probe("group-comment", "with (a as b,): # type: T\n pass", "--", flags=ast.PyCF_TYPE_COMMENTS)
probe("mixed", "try: pass\nexcept E: pass\nexcept* F: pass", "--")
probe("bare-group", "try: pass\nexcept*: pass", "--")
probe("order", "try: pass\nexcept: pass\nexcept E: pass", "+-")
probe("group-break", "while x:\n try: pass\n except* E: break", "+-")
probe("async-gen", "async def f():\n yield await g()")
probe("async-from", "async def f():\n yield from xs", "+-")
probe("decorator", "@d := factory\nclass C[T, *Ts, **P]: pass\n")
probe("slash-tail", "def f(a, /, b=1, *args): pass")
probe("arg-comments", "def f(\n *xs, # type: T\n **kw # type: K\n): pass", flags=ast.PyCF_TYPE_COMMENTS)
probe("kw-tail", "def f(*, x, **kw,): pass")
probe("default", "def f(x=1,y): pass", "--")
probe("pack-bound", "type A[*Ts: X] = X", "--")
probe("pack-constraints", "type A[*Ts: (X,Y)] = X", "--")
probe("spec-bound", "type A[**P: X] = X", "--")
probe("spec-constraints", "type A[**P: (X,Y)] = X", "--")
probe("dup-type", "def f[T,T](): pass", "+-")
probe("type-default", "type A[T=int] = T", "--")
probe("relative-star", "from . import *")
probe("comma", "from m import x,", "--")
probe("local-star", "def f(): from m import *", "+-")
probe("unknown-future", "from __future__ import xyz", "+-")
probe("subject", "match *xs,:\n case (x,) if ok := x: pass")
probe("keys", "match x:\n case {1-2j: a, b'b': b}: pass")
probe("wild", "match x:\n case _: pass\n case 0: pass", "+-")
probe("or-bind", "match x:\n case [a] | [b]: pass", "+-")
probe("dup-key", "match x:\n case {1:a,True:b}: pass", "+-")
probe("dup-field", "match x:\n case C(a=y,a=z): pass", "+-")
probe("pos-after", "match x:\n case C(a=y,z): pass", "--")
probe("as-wild", "match x:\n case 1 as _: pass", "--")
probe("stars", "match x:\n case [*a,*b]: pass", "+-")
for mode in ("exec", "eval", "single"):
    probe("suite-"+mode, "if x: pass\n", "--" if mode == "eval" else "++", mode)
for mode in ("exec", "single"):
    for flag in (0, ast.PyCF_ALLOW_TOP_LEVEL_AWAIT):
        probe(f"with-{mode}-{flag}", "async with cm: pass\n", "++" if flag else "+-", mode, flag)
for src in ("", "\n", "# c\n"):
    probe("blank-"+repr(src), src, "--", "single")
PY
```
