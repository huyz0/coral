"""Exercise public tokenization independently of parser validity."""
import json
from pathlib import Path
import sys
import tempfile
import tokenize

sys.path.insert(0, str(Path(__file__).resolve().parent))
import engine
import further
from probe import ROOT, invoke, oracle, require, tokens
from test_parser import build_adapter


def cases():
    for i in [*range(1, 32), 127]:
        if i not in (9, 10, 12, 13):
            yield b"x"+bytes([i])+b"\n", "InvalidCharacter"
    for text in ("1e-", "1e+", "1__2", "0xZZ"):
        yield text.encode(), "Literal"
    for text in ("1e", "1e_", "1E", "1ex", "1.2e", "1.2eZ", "01e", "1e!", "1e-1", "1e+1",
                 "001a", "01_00", "0b11foo", "$", "?", "!", "123abc", "a🌊b", "🌊=1",
                 "return 1", "print(01)"):
        yield (text+"\n").encode(), None


def check(stage, exe):
    path = stage/"case.py"
    refused, records = [], []
    for raw, failure in cases():
        if not failure:
            records.append((raw, further.token_wire(exe, path, raw)[0]))
            continue
        try:
            tokens(raw)
        except tokenize.TokenError:
            pass
        else:
            raise ValueError(raw)
        path.write_bytes(raw)
        require(invoke(exe, path, "records")[0] == "refused", raw)
        refused.append(f'test "public refusal {len(refused)}" {{ '
                       f'assert (try scan(token_source({list(raw)})?)) is .Err(.{failure}) }}')
    adapter = (ROOT/"tests/frontend/parser_adapter.blood").read_text()
    start = adapter.index("@derive(std.Json)\nstruct PublicToken")
    code = adapter[start:adapter.index("namespace coral.parser_test", start)]
    groups = [further.record_test(records[i:i+2], i) for i in range(0, len(records), 2)]
    require((len(records), len(refused)) == (21, 32), "selection drift")
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as tmp:
        engine.run_vm(Path(tmp), "namespace coral\n"+code+"\n".join(groups+refused),
                      len(groups)+len(refused))
    return dict(streams=len(records), records=sum(len(json.loads(w)) for _, w in records),
                refusals=len(refused))


if __name__ == "__main__":
    oracle.reference()
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as tmp:
        stage = Path(tmp)
        print(json.dumps(check(stage, build_adapter(stage))))
