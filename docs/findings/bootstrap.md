# Bootstrap findings

Base [26f1e81](https://github.com/huyz0/coral/commit/26f1e8110e2af6c324c0fa86d4864af7573973b1) on Linux x86-64. The [documented baseline](../../README.md) covers two authored tests and 15 fixed + 100 seeded positive programs. Their positive results apply only to bounded arithmetic. The [generator](../../scripts/oracle.py) excludes non-ASCII and dollar signs, compares VM output via generated assertions and checks native stdout, stderr and status via `-c`. Changes to this corpus must not silently discard the original examples.

## Six probes outside the aggregate

I compared the existing release binary against CPython 3.12.16. Repeat from the repository root after `scripts/coral verify`. These are an exploratory sample, with a control that overlaps the baseline. Do not add six to its denominator.

```sh
python3 -I - <<'PY'
import subprocess, sys
assert sys.implementation.name == 'cpython' and sys.version_info[:3] == (3,12,16)
for s in ['print(0)', 'print(1) # ok', 'x = 1', 'print(10**2)',
          'print(1000000000 + 1 - 1)', 'print(01)']:
    for cmd in [[sys.executable, '-I'], ['./build/coral']]:
        p = subprocess.run([*cmd, '-c', s], capture_output=True, timeout=5)
        print(s, cmd[0], p.returncode, p.stdout, p.stderr)
PY
```

| Program | CPython | Coral | Follow-up |
|---|---|---|---|
| `print(0)` | `0\n` | identical | control |
| `print(1) # ok` | `1\n` | rejected | M1-03 scanning and M1-08 integration |
| `x = 1` | success, silent | rejected | M1-10 parse then M3 binding |
| `print(10**2)` | `100\n` | rejected | M1-09 parse then M2 numeric dispatch |
| `print(1000000000 + 1 - 1)` | `1000000000\n` | rejected | M2 promote an intermediate even if final value fits |
| `print(01)` | status 1, SyntaxError with location | rejected with generic error | M1-11 diagnostic |

Every Coral rejection had status 1, empty stdout and `blood failure: coral.EvalError\n` on stderr. Totals for this CLI sample only are one exact match, four valid unsupported cases, one mismatch on invalid input, zero skipped. Neither status alone nor catching a Blood error establishes exception fidelity.

## Where to intervene

[The evaluator](../../src/coral.blood) splits physical lines, recognizes a literal print prefix and evaluates while descending. It buffers the whole result. A future runtime exception after a successful print must preserve earlier output, whereas a later syntax error prevents any execution of that module. Test both `print(1)\n1/0` and `print(1)\nif` before moving output to the instruction loop. File input currently reads text, so encoding detection must move before decoding.

## Why the frontend needs three oracles

```sh
python3 -I - <<'PY'
import ast, io, tokenize
src = 'é = 1\n'
print(list(tokenize.tokenize(io.BytesIO(src.encode()).readline)))
print(ast.dump(ast.parse(src), include_attributes=True))
print(ast.dump(ast.parse('return 1')))
try:
    compile('return 1', '<case>', 'exec', dont_inherit=True)
except SyntaxError as e:
    print(e.msg)
PY
```

On the pin the identifier spans character columns [0,1) and AST byte columns [0,2). The digit begins at character 4 and byte 5. Parsing returns a Return node, while compilation reports `'return' outside function`. Both probes exercise CPython alone. Transfer them to [M1](../plans/m1.md) before asserting Coral coverage.
