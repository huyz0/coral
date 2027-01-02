"""Optional function type parameter lists in the pinned pre-default grammar."""
from pathlib import Path
import json
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import engine
from probe import ROOT, observe, oracle, require
from test_parser import build_adapter


def cases():
    for params in ("T: int = str", "T: int =", "T: A | B = C", "T: int, U: float = str",
                   "T: (X, Y) = int", "T: list[int] = tuple", "*Ts = int", "**P = str",
                   "T: X = Y = Z", "T: (x:=1) = x"):
        yield params, False
    for params in ("T: = str", "T:", "T:, U", "T: +", "T: **", "T: | int",
                   "T: *s", "T: int *", "T: int str", "T: int ="):
        yield params, False
    for params in ("T: int", "T: A | B", "T: int, U: float", "T: (X, Y)", "T: list[int]",
                   "*Ts", "**P", "T: dict[str, list[int]]"):
        yield params, True


def check(stage, exe):
    checks = []
    for mode in ("exec", "single"):
        for prefix in ("def f", "async def π"):
            for params, valid in cases():
                raw = f"{prefix}[{params}](): pass\n".encode()
                row, requests, wires = observe(exe, stage/"case.py", "definition", params, mode, raw)
                require(row["parsed"] == row["compiled"] == valid, row)
                require(row["ast"] == row["code"] == ("match" if valid else "rejected"), row)
                require(row["syntax"] == row["diagnostic"] == "match", row)
                checks.append((requests, wires))
    require(len(checks) == 112, "type parameter inventory")
    for prefix in ("def f", "async def λ"):
        for tail in ("T: list[](arg): pass", "T: # gap\n ](arg): pass", "T: list[", "T: A",
                     "T: int = x", "T: int,", "T: list[X]", "T: # gap\n int = str](): pass"):
            raw = f"{prefix}[{tail}\n".encode()
            row, requests, wires = observe(exe, stage/"case.py", "cutoff", tail, "exec", raw)
            require(row["ast"] == row["code"] == "rejected", row)
            require(row["syntax"] == row["diagnostic"] == "match", row)
            checks.append((requests, wires))
    require(len(checks) == 128 and engine.vm(checks, 6) == 256, "type parameter retry inventory")
    return dict(inputs=112, cutoff=16, native=256, vm=256)


if __name__ == "__main__":
    oracle.reference()
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as tmp:
        stage = Path(tmp)
        print(json.dumps(check(stage, build_adapter(stage))))
