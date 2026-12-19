"""Read-only x86 inspection, VA arguments. Run from research folder with python -B."""

from pathlib import Path
import struct, re, hashlib
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

root = Path("../../..")
exe = (root / "Borderless Window/Game/mainapp.exe").read_bytes()
session = root / "Gameplay/Kickoff/Local/Session-20261214-194319"
code = (session / "kickoff-before.text.bin").read_bytes()
data = (session / "kickoff-before.data.bin").read_bytes()
b = bytes(0x400000) + exe[:4096] + code + exe[0x40A000:0x494000] + data
for payload, digest in [
    (exe, "d809321038aefa0e0ceba439475820293f5dc17a5096a52d4f0e5dd4f133cfeb"),
    (code, "71629155da1f3f07d1f9d0698216883abcb178c61fa063d21dc652f4e7d8e208"),
    (data, "a917a8b1979431f3628e67e6eac3334745d8eb61efc42c4a0c3f03519fee81e9"),
]:
    if hashlib.sha256(payload).hexdigest() != digest:
        raise ValueError("Image or capture changed")
cs = Cs(CS_ARCH_X86, CS_MODE_32)


def u(a):
    return struct.unpack_from("<I", b, a)[0]


def f(a):
    return struct.unpack_from("<f", b, a)[0]


def refs(v):
    t = struct.pack("<I", v) if type(v) == int else v.encode()
    return [m.start() + 0x401000 for m in re.finditer(re.escape(t), b[0x401000:])]


def calls(v):
    return [i for i in range(0x401000, 0x809000) if b[i] == 232 and (i + 5 + u(i + 1)) % 2**32 == v]


def hx(seq):
    print(" ".join("%x" % i for i in seq))


def ins(a, l=3000):
    return cs.disasm_lite(b[a : a + l], a)


def d(a, l=300, pat="", stop=False):
    for i, z, m, o in ins(a, l):
        o = (
            o.replace(" ptr ", " ")
            .replace("0x", "")
            .replace("dword ", "")
            .replace("esp + ", "sp+")
            .replace(" + ", "+")
            .replace(" - ", "-")
        )
        if m == "push" and z == 5 and all(32 <= j < 127 for j in b[i + 1 : i + 5]):
            o = b[i + 1 : i + 5].decode()
        if re.search(pat, m + " " + o):
            print("%x" % i, m, o)
        if stop and m == "ret":
            break


def cc(*aa):
    for a in aa:
        print(hex(a), end=": ")
        hx(calls(a))


import sys

sys.path.insert(0, str(root / "Rosters"))
from db_reader import directory, read_table, active_records, archive_layout

stock = root / "Borderless Window/Game/data0"
stream = (stock / "StreamedData.db").read_bytes()


def rows(k, src=stream):
    _, a, e = next(x for x in directory(src)[1] if x[0] == k)
    t = read_table(src, a, e)
    return list(active_records(src, t, t.fields, k))


def sql(a):
    return re.sub(
        r"'(....)'",
        lambda m: m[1][::-1],
        b[a : a + 800]
        .split(b"\0")[0]
        .decode("ascii", "replace")
        .encode("ascii", "replace")
        .decode(),
    ).strip()


def template(n, base=stock):
    t = (base / "DB_TEMPLATES.dat").read_bytes()
    _, a, l = archive_layout(t)[1][n]
    return t[a : a + l]
