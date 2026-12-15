
#!/usr/bin/env python3
"""Build only the final Xbox EVTX label tokens against clean US Patch 6."""
import argparse
from hashlib import sha256
from pathlib import Path
from struct import pack_into, unpack_from

BASE_SHA256 = "14506eb0c7d200a49bfbed9e773a63e31f0fac72a9fd2b6ba2fc5214ee63c2ae"
MEMBER_START, MEMBER_LENGTH = 0x8DD00, 98376
TABLE_START, TABLE_END, FIRST = 0xAB30, 0xC294, 0xAB88
TOKENS = [
    (b"1", 0xA1), (b"2", 0xA2), (b"3", 0xA3), (b"4", 0xA4),
    (b"5", 0xA5), (b"6", 0xA6), (b"7", 0xA7), (b"8", 0xA8),
    (b"Select", 0xA9), (b"Start", 0xAB),
]


def need(condition, message):
    if not condition:
        raise ValueError(message)


def read_u32(buf, off):
    return unpack_from("<I", buf, off)[0]


def crc(buf):
    acc = 0xFFFFFFFF
    for b in buf:
        acc ^= b << 24
        for _ in range(8):
            acc = ((acc << 1) ^ (0x04C11DB7 if acc & 0x80000000 else 0)) & 0xFFFFFFFF
    return acc


def verify_db(db):
    need(db[:4] == b"DB\x00\x08" and read_u32(db, 8) == len(db), "Wrong DB header")
    need(read_u32(db, 20) == crc(db[:20]), "Wrong DB header checksum")
    end = 24 + 8 * read_u32(db, 16)
    need(read_u32(db, end) == crc(db[24:end]), "Wrong DB directory checksum")
    offsets = [end + read_u32(db, i + 4) for i in range(24, end, 8)]
    need(TABLE_START in offsets and TABLE_END in offsets, "Wrong EVBN table limits")
    for start, stop in zip(offsets, offsets[1:] + [len(db) - 4]):
        need(read_u32(db, stop) == crc(db[start + 40:stop]), f"Wrong DB table checksum at {start:#x}")


def build(raw, physical_xidi=False):
    need(sha256(raw).hexdigest() == BASE_SHA256, "Expected clean US Patch 6 DB_TEMPLATES.dat")
    header = raw.index(b"DIR1", 16, 512)
    data = raw.index(b"DATA", header, 1024)
    need(raw[:4] == b"TERF" and raw.find(b"COMP", header, data) < 0, "Wrong DB archive format")
    entry = header + 8 + 4 * 8
    start, length = data + read_u32(raw, entry), read_u32(raw, entry + 4)
    need((start, length) == (MEMBER_START, MEMBER_LENGTH), "Wrong DB archive layout")
    db = bytearray(raw[start:start + length])
    verify_db(db)
    need((db[0xAB60:0xAB64], db[0xAB70:0xAB74], db[0xAB80:0xAB84]) == (b"EVBT", b"EVDT", b"EVTX"),
         "Wrong controller label schema")
    need(read_u32(db, TABLE_START + 8) == 20 and FIRST + 295 * 20 == TABLE_END,
         "Wrong controller table records")
    allow = set(range(TABLE_END, TABLE_END + 4))
    for base, first_id, entries in ((0xBCCC, 0x580, TOKENS), (0xC154, 0x500, TOKENS[:8])):
        for i, (stock, token) in enumerate(entries):
            pos = base + 20 * i
            need(db[pos:pos + len(stock) + 1] == stock + b"\0", f"Unexpected label at {pos:#x}")
            need(unpack_from("<H", db, pos + 15)[0] == first_id + i, f"Unexpected action ID at {pos:#x}")
            if physical_xidi and i < 3:
                token = (0xA3, 0xA1, 0xA2)[i]
            db[pos:pos + 2] = bytes([token, 0])
            allow.update((pos, pos + 1))
    pack_into("<I", db, TABLE_END, crc(db[TABLE_START + 40:TABLE_END]))
    verify_db(db)
    need(all(i in allow for i, (a, b) in enumerate(zip(raw[start:start+length], db)) if a != b),
         "Unrelated DB bytes changed")
    return raw[:start] + db + raw[start + length:]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("baseline", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--physical-xidi", action="store_true")
    a = p.parse_args()
    result = build(a.baseline.read_bytes(), a.physical_xidi)
    with a.output.open("xb") as out:
        out.write(result)
    print("Patch 6 Xbox label archive:", sha256(result).hexdigest())


if __name__ == "__main__":
    main()
