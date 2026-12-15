"""Scratch-only proof of the missing OTIW keys. Never edits an existing save.

The archive candidate reserves space, and the newly named test fixture adds
the 32 missing keys. This is not a native population or rollover fix.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from struct import pack_into

from native_probe import archive_layout, crc, directory, need, read_table
from schedule_canary import adjust

EXPANDED_ARCHIVE = "44d0529639227e9af730998de4ec107e530eba8e4e04b99daaa0abb531758776"


def expand_otiw(db, *, fixture=False):
    dend, locs = directory(db)
    start, end = next((s, e) for name, s, e in locs if name == "OTIW")
    old = read_table(db, start, end)
    rows_start = start + 40 + 16 * len(old.fields)
    need((old.cap, old.used, old.size) == (672, 672 if fixture else 0, 16),
         "Unexpected capacity/row layout")
    need(end == rows_start + 672 * old.size, "Unexpected payload layout")
    if fixture:
        keys = Counter((row["SEWN"], row["TGID"])
                       for row in old.records(db, ("SEWN", "TGID")))
        need(keys == Counter((week, team) for week in range(21) for team in range(32)),
             "Missing or duplicate stock team/week keys")
        last_teams = [r["TGID"] for r in old.records(db, ("SEWN", "TGID"))
                      if r["SEWN"] == 20]
        inserted = b"".join(adjust(bytes(old.size), old, {"SEWN": 21, "TGID": team})
                            for team in last_teams)
    else:
        inserted = bytes(32 * old.size)
    delta = len(inserted)
    out = bytearray(db[:end] + inserted + db[end:])
    pack_into("<HH", out, start + 20, 704, 704 if fixture else 0)
    pack_into("<I", out, start + 36, crc(out[start+4:start+36]))
    pack_into("<I", out, end + delta, crc(out[start+40:end+delta]))
    for idx, (_, at, _) in enumerate(locs):
        if at >= end:
            pack_into("<I", out, 28+idx*8, at+delta-dend)
    pack_into("<I", out, dend, crc(out[24:dend]))
    pack_into("<I", out, 8, len(out))
    pack_into("<I", out, 20, crc(out[:20]))
    for (name, s, e), (name2, s2, e2) in zip(locs, directory(out)[1], strict=True):
        need(name == name2, "Table order changed")
        if name == "OTIW":
            t = read_table(out, s2, e2)
            need((t.cap, t.used) == (704, 704 if fixture else 0), "Wrong output counts")
            need(out[rows_start:end] == db[rows_start:end], "Changed prior OTIW records")
            if fixture:
                added = list(t.records(out, t.fields))[672:]
                need({x["TGID"] for x in added} == set(range(32))
                     and all(x["SEWN"] == 21 and not any(v for k, v in x.items()
                             if k not in ("SEWN", "TGID")) for x in added),
                     "Wrong added keys or initial values")
        else:
            # The preceding block's CRC occupies the first four bytes here.
            skip = 4 if s in (dend, end) else 0
            need(db[s+skip:e] == out[s2+skip:e2], f"Unexpected change to {name}")
    return bytes(out)


def reserve_capacity(archive):
    need(sha256(archive).hexdigest() == EXPANDED_ARCHIVE, "Unexpected scratch archive")
    data, entries = archive_layout(archive)
    slot, offset, length = entries[3]
    expanded = expand_otiw(archive[offset:offset+length])
    delta = len(expanded) - length
    need(delta % 64 == 0, "TERF member alignment would change")
    out = bytearray(archive[:offset] + expanded + archive[offset+length:])
    pack_into("<I", out, slot+4, len(expanded))
    pack_into("<I", out, data+4, len(out)-data)
    for later, start, _ in entries[4:]:
        pack_into("<I", out, later, start+delta-data)
    for i, ((_, s, l), (_, s2, l2)) in enumerate(zip(entries, archive_layout(out)[1], strict=True)):
        if i != 3:
            need(archive[s:s+l] == out[s2:s2+l2], f"Unexpected archive member change: {i}")
    return bytes(out)


def main():
    root = Path(r"F:\Madden 05\_FranchiseScheduleScratch")
    local = Path(__file__).with_name("Local")
    donor = root / "Saves/Saved/Schedule2026SB.fra"
    original = donor.read_bytes()
    _, locs = directory(original)
    t = next(read_table(original, a, b) for n, a, b in locs if n == "SEAI")
    season = list(t.records(original, ("SERW", "SEWN", "SEWT")))
    need(season == [{"SERW": 18, "SEWN": 21, "SEWT": 125}], "Expected disposable 2026 SB fixture")
    fixture = expand_otiw(original, fixture=True)
    archive = reserve_capacity((local / "DB_TEMPLATES-week18-mapped-canary.dat").read_bytes())
    for name, payload in (("DB_TEMPLATES-week18-otiw-canary.dat", archive),
                          ("ScheduleOTIWSB.fra", fixture)):
        with (local / name).open("xb") as output:
            output.write(payload)
        print(name, sha256(payload).hexdigest())


if __name__ == "__main__":
    main()
