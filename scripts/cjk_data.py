"""Generate the East Asian source decoder tables from glibc 2.41 iconv.

Run python3 -ISB scripts/cjk_data.py index-gb18030-ranges.txt
No CPython legacy decoder is used. Sources, version differences and
independent differential checks are described in the source fidelity report.
"""
import ctypes as c
import hashlib
from pathlib import Path
import re
import sys

NAMES = ("big5hkscs", "cp932", "cp949", "cp950", "euc_jis_2004", "euc_jisx0213",
         "euc_jp", "euc_kr", "gb18030", "gb2312", "gbk", "johab", "shift_jis_2004",
         "shift_jisx0213")
ROOT = Path(__file__).resolve().parents[1]
LIB = c.CDLL(None)
LIB.gnu_get_libc_version.restype = c.c_char_p
LIB.iconv_open.restype = c.c_void_p
LIB.iconv_open.argtypes = [c.c_char_p, c.c_char_p]
LIB.iconv.argtypes = [c.c_void_p, c.POINTER(c.c_char_p), c.POINTER(c.c_size_t),
                      c.POINTER(c.c_char_p), c.POINTER(c.c_size_t)]
LIB.iconv.restype = c.c_size_t
LIB.iconv_close.argtypes = [c.c_void_p]


def slots(name):
    yield from range(256)
    for lead in range(128, 256):
        for trail in range(64, 256):
            yield lead*256+trail
    if name.startswith("euc_j"):
        for row in range(161, 255):
            for cell in range(161, 255):
                yield 0x8f0000+row*256+cell


def system_table(name):
    glibc = name.replace("_2004", "x0213").replace("euc_", "euc-")
    handle = LIB.iconv_open(b"UTF-32LE", glibc.encode())
    if handle == c.c_void_p(-1).value:
        raise ValueError("missing mapping " + glibc)
    buf = c.create_string_buffer(24)
    result = {}
    try:
        for n in slots(name):
            raw = n.to_bytes(max(1, (n.bit_length()+7)//8))
            if len(raw) > 1 and raw[0] in result:
                continue
            ptr, size = c.c_char_p(raw), c.c_size_t(len(raw))
            out, left = c.cast(buf, c.c_char_p), c.c_size_t(len(buf))
            LIB.iconv(handle, c.byref(ptr), c.byref(size), c.byref(out), c.byref(left))
            # Flush deferred combining characters and reset for the next slot.
            LIB.iconv(handle, None, None, c.byref(out), c.byref(left))
            if not size.value and left.value < len(buf):
                result[n] = buf.raw[:len(buf)-left.value].decode("utf-32le")
    finally:
        LIB.iconv_close(handle)
    return result


def mapping(name):
    table = system_table(name)
    holes = set()
    overrides = {}
    if name in ("big5hkscs", "cp950", "gbk"):
        holes.add(128)
    if name == "big5hkscs":
        # HKSCS-2004 predates the additional 2008 row 87 assignments.
        holes.update(range(0x877a, 0x87e0))
        overrides.update({0xa15a: 0x2574, 0xa1c3: 0xffe3, 0xa1c5: 0x2cd,
                          0xa1fe: 0xff0f, 0xa240: 0xff3c, 0xa2cc: 0x5341, 0xa2ce: 0x5345})
    if name == "cp932":
        overrides.update({128: 128, 160: 0xf8f0, 253: 0xf8f1, 254: 0xf8f2, 255: 0xf8f3})
    if name == "cp950":
        # Preserve the original Big5 kana block instead of private use.
        text = (ROOT/"src/multibyte_data.blood").read_text()
        data = re.search(r'fn big5_pairs\(\) -> str \{ "([0-9a-f]+)"', text)[1]
        for n in range(0xc6a1, 0xc900):
            lead, trail = divmod(n, 256)
            if 64 <= trail <= 254:
                i = ((lead-161)*191+trail-64)*4
                point = int(data[i:i+4], 16)
                if point:
                    overrides[n] = point
                else:
                    holes.add(n)
    if name.startswith("euc_jis"):
        # JIS X 0212 supplies unassigned JIS X 0213 plane two cells.
        table = {**{k: v for k, v in system_table("euc_jp").items() if k > 65535}, **table}
        overrides.update({0xa1bd: 0x2015, 0xa2d6: 0x2985, 0xa2d7: 0x2986})
    if name.startswith("euc_j"):
        overrides[0x8fa2b7] = 0x7e
    if name in ("euc_jp", "euc_kr"):
        holes.update(range(128, 160))
    if name == "euc_kr":
        holes.update((0xa2e8, 0xa4d4))  # a4d4 introduces a Hangul composition
    if name == "euc_jisx0213":
        holes.update((0xaea1, 0xaffe, 0xcfd4, 0xcffe, 0xf4a7, *range(0xfefa, 0xfeff)))
        overrides[0x8ffdbb] = 0x9b1d
    if name.startswith("shift_jis"):
        overrides.update({0x815c: 0x2015, 0x815f: 0x5c, 0x81b0: 0x7e,
                          0x81d4: 0x2985, 0x81d5: 0x2986})
    if name == "shift_jisx0213":
        holes.update((0x879f, 0x889e, 0x9873, 0x989e, 0xeaa5, *range(0xeff8, 0xeffd)))
        overrides[0xfc5a] = 0x9b1d
    if name == "gb18030":
        # GB 18030-2000 private use positions later reassigned by revisions.
        keys = (*range(0xa6d9, 0xa6e0), 0xa6ec, 0xa6ed, 0xa6f3)
        overrides.update({key: 0xe78d+i for i, key in enumerate(keys)})
        overrides.update({0xa8bc: 0xe7c7, 0xfe59: 0xe81e, 0xfe61: 0xe826, 0xfe66: 0xe82b,
                          0xfe67: 0xe82c, 0xfe6d: 0xe832, 0xfe7e: 0xe843, 0xfe90: 0xe854, 0xfea0: 0xe864})
    if name == "johab":
        holes.add(0xd9e8)
        overrides.update({0x5c: 0x5c, 0x8441: 0x3000})
        # Standalone leading consonants share the compatibility jamo
        # forms of their trailing counterparts.
        overrides.update({0x8442: 0x3131, 0x8443: 0x3132, 0x8445: 0x3134, 0x8448: 0x3137,
                          0x8449: 0x3139, 0x8451: 0x3141, 0x8453: 0x3142, 0x8455: 0x3145,
                          0x8456: 0x3146, 0x8457: 0x3147, 0x8458: 0x3148, 0x8459: 0x314a,
                          0x845a: 0x314b, 0x845b: 0x314c, 0x845c: 0x314d, 0x845d: 0x314e})
    for k in holes:
        table.pop(k, None)
    table.update({k: chr(v) for k, v in overrides.items()})
    return table


def main(path):
    if LIB.gnu_get_libc_version() != b"2.41":
        raise ValueError("require glibc 2.41")
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != "874c6b6f6f74cf7d427ad228d5b41ddd9354fffd92a2259bf429f86e6baa7a1e":
        raise ValueError("unexpected WHATWG GB18030 ranges")
    ranges = [tuple(int(v, 0) for v in row.split()) for row in data.splitlines()
              if row.strip() and not row.startswith(b"#")]
    assert len(ranges) == 207
    print("namespace coral\n\n// Generated by scripts/cjk_data.py. Do not edit.")
    packed = "".join(f"{pos:06x}{point:06x}" for pos, point in ranges)
    print('fn gb_ranges() -> str { "'+packed+'" }')
    pairs = []
    packed_cells = []
    overflow = {}
    for i, name in enumerate(NAMES):
        table = mapping(name)
        cells = []
        for key in slots(name):
            value = table.pop(key, "")
            if len(value) == 2:
                if value not in pairs:
                    pairs.append(value)
                code = 0x110000+pairs.index(value)
            else:
                code = ord(value) if value else 0
            # Surrogates cannot be decoder results. Use their slots for
            # supplementary scalars and two-scalar combination indices.
            if 0xd800 <= code <= 0xdfff:
                raise ValueError("surrogate in source mapping")
            if code > 0xffff:
                code = overflow.setdefault(code, 0xd800 + len(overflow))
                if code > 0xdfff:
                    raise ValueError("CJK overflow table exhausted")
            cells.append(f"{code:04x}")
        if table:
            raise ValueError((name, table))
        print(f"fn cjk_{name}() -> u64 {{ {len(packed_cells)} }}")
        packed_cells.extend(cells)
    print('fn cjk_cells() -> str { "'+"".join(packed_cells)+'" }')
    print('fn cjk_overflow() -> str { "'+"".join(f"{n:06x}" for n in overflow)+'" }')
    print('fn cjk_combinations() -> str { "'+"".join(f"{ord(c):06x}" for pair in pairs for c in pair)+'" }')


if __name__ == "__main__":
    main(Path(sys.argv[1]))
