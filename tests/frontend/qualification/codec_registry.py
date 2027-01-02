"""Linux 3.12.16 stock codec names, cookie probes and alias spellings."""
from collections import Counter
import codecs
import encodings
import encodings.aliases
import io
import itertools
import json
from pathlib import Path
import pkgutil
import subprocess
import sys
import tempfile
import tokenize
import warnings

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1]))
import engine
import further
import source
from probe import ROOT, invoke, observe, oracle, require
from test_parser import build_adapter

# utf_8_sig is normalized by the cookie parser before codec lookup.
BASIC = {"utf-8": "λ", "utf-8-sig": "λ", "iso8859-1": "é", "ascii": "A",
         "cp1252": "€", "cp1251": "Я", "iso8859-15": "€", "shift_jis": "あ", "big5": "中"}
CJK = {"big5hkscs", "cp932", "cp949", "cp950", "euc_jis_2004", "euc_jisx0213",
       "euc_jp", "euc_kr", "gb18030", "gb2312", "gbk", "johab", "shift_jis_2004", "shift_jisx0213"}
SHIFT = {"hz", "iso2022_jp", "iso2022_jp_1", "iso2022_jp_2", "iso2022_jp_2004",
         "iso2022_jp_3", "iso2022_jp_ext", "iso2022_kr"}
REGISTRY = HERE/"codec_registry.tsv"
SINGLE = {line.split("\t")[0] for line in (ROOT/"scripts/single_byte_maps.tsv").read_text().splitlines()[1:]}


def codec(label):
    try:
        entry = codecs.lookup(label)
    except LookupError:
        return "unavailable"
    return entry.name if entry._is_text_encoding else "nontext"


def outcome(operation):
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            operation()
    except (SyntaxError, LookupError, UnicodeError, tokenize.TokenError) as error:
        return type(error).__name__
    return "ok"


def inventory():
    modules = {item.name for item in pkgutil.iter_modules(encodings.__path__)}
    aliases = dict(encodings.aliases.aliases)
    for label in sorted(modules | aliases.keys()):
        raw = f"# coding:{label}\nx=1\n".encode()
        yield (label, "module" if label in modules else "-", aliases.get(label, "-"), codec(label),
               outcome(lambda: source.compile_case(raw)),
               outcome(lambda: list(tokenize.tokenize(io.BytesIO(raw).readline))))


def manifest(rows):
    return ("label\tmodule\talias_target\tlookup\tcompile\ttokenize\n" +
            "".join("\t".join(row)+"\n" for row in rows))


def spellings(rows):
    labels = set()
    for label, _, _, name, *_ in rows:
        if name in BASIC:
            labels.update("".join(parts) for parts in itertools.product(
                *(("-_." if char == "_" else char) for char in label)))
    require(len(labels) == 221, "spelling inventory")
    for label in sorted(labels):
        name = codec(label)
        if name == "unavailable":
            yield label, b"# coding:" + label.encode() + b"\nx=1\n", False
            continue
        text = BASIC[name].encode("utf-8" if name == "utf-8-sig" else name)
        head = f"# lead\r\n# coding:{label}\r\nx='".encode()
        yield label, head + text + b"'\r\n", True
        bad = {"ascii": b"\xff", "cp1251": b"\x98", "cp1252": b"\x81", "shift_jis": b"\x80",
               "big5": b"\x80", "iso8859-1": b"\0", "iso8859-15": b"\0"}.get(name, b"\xff")
        yield label, head + bad + b"'\r\n", False


def registry_test(rows, first):
    # Test source selection directly. Unsupported decoders stay outside
    # positive coverage, even when the cookie probe happens to be ASCII.
    from special_codecs import NAMES
    checks = []
    for label, _, _, name, *_ in rows:
        raw = list(f"# coding:{label}\nx=1\n".encode())
        if name in NAMES:
            try:
                bytes(raw).decode(name)
            except UnicodeError:
                checks.append(f"assert (try source_bytes({raw})) is .Err(.InvalidSequence(_))")
            else:
                checks.append(f"assert (try source_bytes({raw})) is .Ok(s) && s.encoding is .Special({NAMES.index(name)})")
        elif name in BASIC or name in SINGLE or name in CJK or name in SHIFT:
            checks.append(f"assert (try source_bytes({raw})).is_ok()")
        else:
            error = "UnknownEncoding" if name in {"nontext", "unavailable"} else "UnsupportedEncoding"
            checks.append(f"assert (try source_bytes({raw})) is .Err(.{error})")
    return f'test "registry {first}" {{\n' + "\n".join(checks) + "\n}"


def check(stage, exe):
    rows = list(inventory())
    require(REGISTRY.read_text() == manifest(rows), "stock codec registry changed")
    require(len(rows) == 446, "registry size")
    results, records = Counter(), []
    for label, raw, valid in spellings(rows):
        path = stage/"case.py"
        row, _, _ = observe(exe, path, "codec", label, "exec", raw)
        require(row["parsed"] == row["compiled"] == valid, row)
        require(row["ast"] == row["code"] == ("match" if valid else "rejected"), row)
        require(row["syntax"] == row["diagnostic"] == "match", row)
        if valid:
            require(row["tokens"] == "match", row)
            records.append((raw, further.token_wire(exe, path, raw)[0]))
            results["valid"] += 1
        else:
            require(invoke(exe, path, "records")[0] == "refused", row)
            results["negative"] += 1
    require(results == dict(valid=202, negative=221), results)
    adapter = (ROOT/"tests/frontend/parser_adapter.blood").read_text()
    start = adapter.index("@derive(std.Json)\nstruct PublicToken")
    code = adapter[start:adapter.index("namespace coral.parser_test", start)]
    suite = [registry_test(rows[i:i+12], i) for i in range(0, len(rows), 12)]
    suite.extend(further.record_test(records[i:i+4], i) for i in range(0, len(records), 4))
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as tmp:
        folder = Path(tmp)
        engine.run_vm(folder, "namespace coral\n"+code+"\n".join(suite), len(suite))
        result = subprocess.check_output(
            [ROOT/".toolchain/blood", "test", "src/eval_inventory_tests.blood",
             "--engine", "native", "--json"], cwd=folder, timeout=240, env=source.runner.environment())
        source.runner.blood_counts(json.loads(result), "native", len(suite))
    return dict(results, labels=len(rows), records=sum(len(json.loads(w)) for _, w in records))


if __name__ == "__main__":
    oracle.reference()
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as temp:
        stage = Path(temp)
        print(json.dumps(check(stage, build_adapter(stage))))
