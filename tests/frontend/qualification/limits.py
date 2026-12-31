"""Linux stack and output boundaries. Isolate both compilers, execute only fixed print arithmetic."""
import json
from pathlib import Path
import resource
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from probe import ENV, ROOT, FAILURE, limits, oracle, require
from test_parser import build_adapter

REFERENCE = """
import sys
try:
    compile(open(sys.argv[1], 'rb').read(), 'depth', 'exec', int(sys.argv[2]), dont_inherit=True)
except (SyntaxError, RecursionError, MemoryError) as error:
    print(type(error).__name__)
else:
    print("accepted")
"""


def cases():
    for n in (128, 129, 199, 200, 201):
        yield "group", n, b"("*n+b"x"+b")"*n
        yield "list", n, b"["*n+b"x"+b"]"*n
        yield "unary", n, b"-"*n+b"x"
    for n in (99, 100, 101):
        yield "suite", n, b"".join(b" "*i+b"if x:\n" for i in range(n))+b" "*n+b"pass\n"
    for n in (1024, 2048, 10000):
        yield "addition", n, b"x"+b"+x"*n


def run(command, stack):
    def restrict():
        limits()
        _, hard = resource.getrlimit(resource.RLIMIT_STACK)
        resource.setrlimit(resource.RLIMIT_STACK, (stack << 20, hard))
    try:
        p = subprocess.run(command, env=ENV, stdin=subprocess.DEVNULL, capture_output=True,
                           preexec_fn=restrict, timeout=10)
        return (p.returncode, p.stdout, p.stderr)
    except subprocess.TimeoutExpired:
        return ("timeout", b"", b"")


def recursion(mask):
    phase = "ast construction" if int(mask) & 1024 else "compilation"
    msg = "maximum recursion depth exceeded during " + phase
    return dict(stage="resource", status="rejected", category="RecursionError", msg=msg, args=[msg])


def classify(result, native, mask=None):
    status, out, err = result
    if result == FAILURE and native:
        return "refused"
    if status or err:
        return f"exit-{status}" if status else "stderr"
    if not native:
        return out.decode().strip()
    wire = json.loads(out)
    if mask is not None and wire == recursion(mask):
        return "RecursionError"
    return "accepted" if wire["valid"] else "context"


def check(exe, path):
    rows, output = [], []
    for stack in (4, 8):
        for shape, n, raw in cases():
            path.write_bytes(raw)
            for flags in ("1024", "0"):
                ref = classify(run([sys.executable, "-ISB", "-c", REFERENCE, path, flags], stack), False)
                obs = classify(run([exe, path, "frontend", "exec", "12", flags], stack), True, flags)
                rows.append([stack, shape, n, int(flags), ref, obs])
        for n in (1, 256, 2048, 20000):
            path.write_bytes(b"print((2+3)*4)\n"*n)
            result = run([ROOT/"build/coral", path], stack)
            require(result == (0, b"20\n"*n, b""), f"output drift {stack}/{n}/{result[0]}")
            output.append([stack, n, len(result[1])])
    return dict(stack_mib=[4, 8], address_mib=512, depth=rows, prints=output)


if __name__ == "__main__":
    oracle.reference()
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as tmp:
        folder = Path(tmp)
        adapter = build_adapter(folder)
        result = check(adapter, folder/"limits.py")
        from chains import boundaries
        boundaries(adapter, folder/"flat.py", run, recursion)
        print(json.dumps(result, indent=2))
        require(result == json.loads(Path(__file__).with_suffix(".json").read_text()), "limit drift")
