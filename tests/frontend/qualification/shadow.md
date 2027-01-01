# Two ordered-choice shadows in CPython 3.12.16

This is a test of the pinned parser's choice order. It adds **zero source
witnesses**. Successes in a modified parser cannot demonstrate that Coral
or an ordinary CPython parse reaches the same action.

## Reproduction

Use the pinned Linux x86-64 toolchain and a separate trusted source tree
from Python-3.12.16.tgz, SHA-256
`710c3e75dac8b2f258d9cd0f76e5c4c2e9175fac9e249c98901552f7cf33b7dd`.
With Clang 19.1.7 selected, build the static oracle in that source tree.

    CFLAGS="-O0 -g0" ./configure --without-ensurepip
    make -j2 libpython3.12.a

From a bootstrapped Coral checkout, set CPYTHON_SOURCE to the absolute
path to that tree. Use CPython 3.12.16 on PATH.

    scripts/coral doctor
    mkdir -p build
    nice -n 15 python3 -ISB -X utf8 tests/frontend/qualification/shadow.py "$CPYTHON_SOURCE"

The probe checks the generated parser and grammar hashes. It instruments
a temporary copy of the generated parser under build, linked with the
test-only field oracle. It never writes the upstream tree or installed
interpreter. Neither parser executes the fixtures. The unmodified
interpreter supplies the reference messages through AST-only compilation.

Each of three modes parses the same 18 sources. Events prefixed with
`0:` report successful alternatives on the ordinary pass and `1:`
reports them with invalid rules enabled. The trace records entry to a
matched action, even when that action then raises. A `skip:` event
means the probe disabled one earlier branch before its condition ran.
Multiple skips can occur on backtracking. The normal mode disables
nothing and must agree with the installed oracle. Each other mode
disables exactly one competitor during retry, retaining the ordinary
first pass and the original target conditions and actions.

## Why the alternatives are shadowed

The arguments below concern deterministic ordered PEG matching on a
fixed token stream, with the same retry state and normal semantic
actions. They assume no resource failure or inconsistent memoization.
Finite traces alone cannot prove these assumptions for all inputs.

### invalid_arguments/3

The generated parser enters this rule from arguments/2 after trying
arguments/1. For the target to match, the argument list must start
with a name followed by an equals sign, an expression and comprehension
clauses. A positional argument cannot consume that prefix because of
the equals sign. The keyword path in args therefore tries kwargs. Its
keyword alternatives try invalid_kwarg before normal keyword parsing.
On retry invalid_kwarg/2 matches precisely the same prefix as
invalid_arguments/3. The former raises, stopping the parser before it
can reach the latter. The kwargs path in invalid_arguments/1 is also
an earlier competitor.

The normal trace identifies invalid_kwarg/2 on simple, asynchronous,
filtered and nested comprehensions. Only the keyword experiment skips
that branch and records invalid_arguments/3 on all four. The diagnostic
text stays identical. A grouped generator and ordinary keyword remain
valid. Missing values, constant keywords and an ungrouped positional
generator retain their distinct actions.

### invalid_replacement_field/11

Suppose the final action matches. After the common expression, optional
debug sign and optional conversion, the next token cannot be a close.
Since /9 did not match, it must be a colon. Since /10 did not match,
the format-spec sequence following that colon must end immediately at
a close. This would satisfy fstring_replacement_field/1 before /2 could
enter the invalid rule. The generated parser also checks its error
indicator before the retry, so a raised semantic error does not provide
a route around that ordering.

An outer dangling plus forces retry after a complete field. The normal
trace records the ordinary field on both passes. Only the field
experiment skips the ordinary field on retry and records /11 for empty
and nonempty specs, conversion and debug variants. A direct close still
fails the target lookahead. The /9 and /10 competitors retain their own
actions. An unterminated field gives the same missing-brace text with
neither target present. The separate field_retries.py tokenizer probe
identifies its origin at Parser/tokenizer.c line 2451.
