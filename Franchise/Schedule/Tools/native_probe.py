"""Read-only US Patch 6 franchise DB inspector and scratch capacity canary.

This is not the runtime mod. The canary is an archive copy, not a save tool.
"""
import argparse
from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from struct import pack_into, unpack_from



TEST_ARCHIVE = "37efb84feef0953bd2d259069bb9b3a96fa25ccc18921b795dd6070630b45aea"
STOCK_ARCHIVE = "14506eb0c7d200a49bfbed9e773a63e31f0fac72a9fd2b6ba2fc5214ee63c2ae"


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def u32(buf, at):
    return unpack_from("<I", buf, at)[0]


def crc_entry(b):
    v = b << 24
    for _ in range(8):
        v = ((v << 1) ^ (0x04C11DB7 if v & 0x80000000 else 0)) & 0xffffffff
    return v


CRC = tuple(crc_entry(b) for b in range(256))


def crc(buf):
    v = 0xffffffff
    for b in buf:
        v = (((v << 8) & 0xffffffff) ^ CRC[(v >> 24) ^ b])
    return v


@dataclass(frozen=True)
class Table:
    start: int
    end: int
    cap: int
    used: int
    size: int
    fields: dict

    def records(self, db, names):
        at = self.start + 40 + 16 * len(self.fields)
        for off in range(at, at + self.used * self.size, self.size):
            value = int.from_bytes(db[off:off+self.size], "little")
            row = {}
            for name in names:
                kind, bit, width = self.fields[name]
                raw = (value >> bit) & ((1 << width) - 1)
                row[name] = (raw.to_bytes(width // 8, "little").split(b"\0", 1)[0].decode("latin1")
                             if kind == 0 else raw)
            yield row


def directory(db):
    need(db[:4] == b"DB\x00\x08" and len(db) >= 28 and u32(db, 8) == len(db),
         "Wrong DB header")
    need(u32(db, 20) == crc(db[:20]), "Wrong DB header CRC")
    end = 24 + u32(db, 16) * 8
    need(24 < end < len(db) - 4 and u32(db, end) == crc(db[24:end]), "Wrong DB directory")
    names = [bytes(db[i:i+4]).decode("ascii") for i in range(24, end, 8)]
    starts = [end + u32(db, i+4) for i in range(24, end, 8)] + [len(db)-4]
    need(len(set(names)) == len(names) and starts[0] >= end, "Duplicate or overlapping tables")
    return end, list(zip(names, starts, starts[1:]))


def read_table(db, start, end):
    need(0 <= start and start + 40 <= end <= len(db)-4, "Wrong table extent")
    size = u32(db, start+8)
    cap, used = unpack_from("<HH", db, start+20)
    count = db[start+28]
    record_start = start + 40 + count * 16
    need(used <= cap and record_start + size * used <= end, "Rows exceed table extent")
    need(u32(db, start+36) == crc(db[start+4:start+36]), "Wrong table header CRC")
    need(u32(db, end) == crc(db[start+40:end]), "Wrong table payload CRC")
    fields = {}
    for off in range(start+40, record_start, 16):
        kind, bit, name, width = unpack_from("<II4sI", db, off)
        key = name.decode("ascii")
        need(key not in fields and bit + width <= size*8, "Invalid DB field")
        fields[key] = (kind, bit, width)
    return Table(start, end, cap, used, size, fields)


def archive_layout(buf):
    need(buf[:4] == b"TERF", "Expected TERF archive")
    hdr = u32(buf, 4)
    data = hdr + u32(buf, hdr+4)
    count = unpack_from("<H", buf, 14)[0]
    need(buf[hdr:hdr+4] == b"DIR1" and buf[data:data+4] == b"DATA"
         and hdr+8+count*8 <= data and data+u32(buf, data+4) == len(buf), "Unexpected TERF layout")
    entries = []
    prev = data + 8
    for i in range(count):
        slot = hdr+8+8*i
        offset, length = unpack_from("<II", buf, slot)
        start = data + offset
        need(start >= prev and start % 64 == 0 and start+length <= len(buf), "Bad TERF member extent")
        prev = start + length
        entries.append((slot, start, length))
    return data, entries


def special_tables(db):
    _, locations = directory(db)
    return {name: read_table(db, start, end) for name, start, end in locations
            if name in {"SCHD", "SCHH", "SEAI", "TEAM"}}


def expand_empty_schedule(archive):
    """Return a disposable-only archive with 16 more reserved active rows."""
    need(sha256(archive).hexdigest() in (STOCK_ARCHIVE, TEST_ARCHIVE), "Unrecognized input archive")
    data, entries = archive_layout(archive)
    need(len(entries) == 12, "Unexpected franchise template catalog")
    slot, offset, length = entries[3]
    db = archive[offset:offset+length]
    dir_end, locations = directory(db)
    schd = special_tables(db)["SCHD"]
    need((schd.cap, schd.used, schd.size) == (269, 0, 12), "Unexpected active table capacity")
    need(schd.end == schd.start + 40 + 16*len(schd.fields) + schd.cap*schd.size,
         "Unexpected active table layout")
    growth = 16 * schd.size
    out = bytearray(db[:schd.end] + bytes(growth) + db[schd.end:])
    pack_into("<H", out, schd.start+20, schd.cap+16)
    pack_into("<I", out, schd.start+36, crc(out[schd.start+4:schd.start+36]))
    pack_into("<I", out, schd.end+growth, crc(out[schd.start+40:schd.end+growth]))
    for i, (_, at, _) in enumerate(locations):
        if at >= schd.end:
            pack_into("<I", out, 28+i*8, at + growth - dir_end)
    pack_into("<I", out, dir_end, crc(out[24:dir_end]))
    pack_into("<I", out, 8, len(out))
    pack_into("<I", out, 20, crc(out[:20]))
    _, updated = directory(out)
    for (name, start, end), (new_name, new_start, new_end) in zip(locations, updated):
        need(name == new_name, "Table order changed")
        if start == schd.start:
            need(read_table(out, new_start, new_end).cap == 285, "Canary capacity did not grow")
        else:
            need(db[start+4:end] == out[new_start+4:new_end], f"Unrelated DB table changed: {name}")

    result = bytearray(archive[:offset] + out + archive[offset+length:])
    pack_into("<I", result, slot+4, len(out))
    pack_into("<I", result, data+4, len(result)-data)
    for later, start, _ in entries[4:]:
        pack_into("<I", result, later, start + growth - data)
    _, new_entries = archive_layout(result)
    for i, ((_, start, size), (_, new_start, new_size)) in enumerate(zip(entries, new_entries)):
        if i != 3:
            need(size == new_size and archive[start:start+size] ==
                 result[new_start:new_start+new_size], "Unrelated archive member changed")
    return bytes(result)


def report(db, label):
    tables = special_tables(db)
    for name in ("SCHD", "SCHH", "SEAI"):
        if name not in tables:
            continue
        tbl = tables[name]
        print(f"{label} {name}: {tbl.used}/{tbl.cap} rows, {tbl.size} bytes/row")
        if name == "SEAI":
            print(list(tbl.records(db, tuple(tbl.fields))))
        else:
            games = Counter((r["SEWT"], r["SEWN"])
                            for r in tbl.records(db, ("SEWT", "SEWN")))
            print("  (native phase, native week) => games:", dict(sorted(games.items())))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("input", type=Path)
    cli.add_argument("--scratch-capacity-copy", type=Path,
                     help="write a NEW .dat under Franchise/Schedule/Build Output only")
    args = cli.parse_args()
    buf = args.input.read_bytes()
    if buf[:4] == b"TERF":
        _, entries = archive_layout(buf)
        for i in (3, 7):
            _, off, size = entries[i]
            report(buf[off:off+size], f"member {i}")
        if args.scratch_capacity_copy:
            output = args.scratch_capacity_copy.resolve()
            allowed = (Path(__file__).resolve().parents[1] / "Build Output").resolve()
            need(output.is_relative_to(allowed) and output.suffix.lower() == ".dat",
                 "Capacity experiments write only a new .dat under Schedule/Build Output")
            result = expand_empty_schedule(buf)
            with output.open("xb") as stream:
                stream.write(result)
            print("Scratch capacity copy:", output, sha256(result).hexdigest())
    else:
        need(not args.scratch_capacity_copy, "A save is never a canary input")
        marker = b"DB\x00\x08"
        start = 0
        found = False
        while (offset := buf.find(marker, start)) >= 0:
            start = offset + len(marker)
            if offset + 24 > len(buf):
                continue
            db = buf[offset:offset+u32(buf, offset+8)]
            try:
                tables = special_tables(db)
            except (ValueError, UnicodeError):
                continue
            if "SEAI" in tables and "SCHD" in tables:
                report(db, f"DB at {offset:#x}")
                found = True
        need(found, "No readable franchise DB found; file was not modified")


if __name__ == "__main__":
    main()
