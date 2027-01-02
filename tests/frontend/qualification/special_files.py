"""Check file diagnostics for decoded NULs and unpaired surrogate units."""
from pathlib import Path
import json
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import single_byte
import single_tables
from probe import ROOT, oracle, require


def cases():
    for name, invalid in (
        ("utf7", (b"+2AA-", b"+AAA-")),
        ("unicode_escape", (br"\ud800", br"\x00", br"\ud800\udc00")),
        ("raw_unicode_escape", (br"\u0000", br"\udc00")),
    ):
        for sep in (b"\n", b"\r\n"):
            header = b"#coding:"+name.encode()+sep
            for body in invalid:
                for lead in (b"", b"#", b"#abc"+sep+b"#"):
                    yield header+lead+body+sep+b"print(6*7)"+sep


def checks(stage):
    for i, raw in enumerate(cases()):
        expected = single_byte.launch(stage, [sys.executable, "-ISB"], raw)
        actual = single_byte.launch(stage, [ROOT/"build/coral"], raw)
        require(expected[:2] == [1, ""] and expected == actual, (raw, expected, actual))
        error = bytes.fromhex(expected[2]).replace(bytes(stage)+b"/sample.py", b"sample.py")
        yield f"""
test "special file {i}" {{
    let bytes = std.enc.hex_decode_vec("{raw.hex()}")?
    assert file_header(mut bytes).is_none()
    let result = try file_source(bytes)
    let .Err(reason) = result else {{ assert false; return }}
    let recovered: Option<Source> = .None
    let issue = decode_issue(bytes, reason, "sample.py", true, mut recovered)
    let .Some(d) = issue else {{ assert false; return }}
    let expected = std.enc.hex_decode_vec("{error.hex()}")?
    assert d.render() == std.text.from_utf8_slice(expected)?
}}
"""


if __name__ == "__main__":
    oracle.reference()
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as tmp:
        suite = list(checks(Path(tmp)))
    require(len(suite) == 42, "file cohort")
    single_tables.run_tables(suite)
    print(json.dumps({"native_files": len(suite), "native_render": len(suite), "vm_render": len(suite)}))
