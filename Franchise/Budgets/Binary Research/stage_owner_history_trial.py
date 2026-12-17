"""Build an OTIS.OWIS-only rollover fixture from the pinned Owner Mode trial."""
import argparse
import json
from hashlib import sha256
from pathlib import Path
from struct import pack_into
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "Rosters"))
from build_roster import member, records, unpack
from db_reader import crc, need
from stage_salaries import patch_archive

PINS = (
    "c95f9acf47d5def16f5998d7df9f9fc26eaff4dbf08b6305ffca14fac7b6400a",
    "5107cf0528e5ee4278f6123e8815bd188eab714a05422b1082a949104745eb00",
)


def digest(data):
    return sha256(data).hexdigest()


def widen(db):
    tables = unpack(db)
    t = tables["OTIS"]
    need(t.size == 12 and t.fields["OWIS"] == (3, 52, 15), "Unexpected OTIS layout")
    need(tables["OWMI"].fields["OWRI"] == (3, 64, 17), "Requires matching shared-revenue trial")
    pad = 3 << 67
    fields = t.fields | {"OWIS": (3, 52, 17)}
    occupied = 0
    for _, offset, width in fields.values():
        bits = ((1 << width) - 1) << offset
        need(not occupied & bits and offset + width <= t.size * 8, "Overlapping OTIS field")
        occupied |= bits
    start = t.start + 40
    row = start + 16 * len(fields)
    physical_rows, rem = divmod(t.end - row, t.size)
    need(rem == 0 and t.used <= physical_rows <= t.cap, "Unexpected serialized OTIS row count")
    for at in range(row, t.end, t.size):
        need(not (int.from_bytes(db[at:at + t.size], "little") & pad), "OTIS padding is in use")
    desc, = (at for at in range(start, row, 16) if db[at + 8:at + 12] == b"OWIS")
    result = bytearray(db)
    pack_into("<I", result, desc + 12, 17)
    pack_into("<I", result, t.end, crc(result[start:t.end]))
    result = bytes(result)
    need(result[:desc + 12] == db[:desc + 12] and result[desc + 16:t.end] == db[desc + 16:t.end]
         and result[t.end + 4:] == db[t.end + 4:], "Unexpected edits outside width and checksum")
    need(unpack(result)["OTIS"].fields == fields and records(result, "OTIS") == records(db, "OTIS"),
         "OTIS attributes or existing values changed")
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("fixture", type=Path)
    p.add_argument("out", type=Path)
    a = p.parse_args()
    archive, fixture = a.archive.read_bytes(), a.fixture.read_bytes()
    need((digest(archive), digest(fixture)) == PINS, "Fixture or template hash mismatch")
    new_member = widen(member(archive, 3))
    patched = patch_archive(archive, {3: new_member})
    need(member(patched, 3) == new_member, "Archive readback mismatch")
    save = widen(fixture)
    outputs = {"Trial-DB_TEMPLATES.dat": patched, "OwnerHistWideY2.fra": save}
    a.out.mkdir(parents=True, exist_ok=False)
    for n, data in outputs.items():
        dest = a.out / n
        dest.write_bytes(data)
        need(dest.read_bytes() == data, "Disk readback mismatch")
    receipt = {n: digest(data) for n, data in outputs.items()}
    receipt.update(archive_before=PINS[0], fixture_before=PINS[1],
                   historical_income_units_expected=45904)
    (a.out / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
