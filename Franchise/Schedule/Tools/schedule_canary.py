"""Build an archive-only Week 18 feasibility canary, never a release payload.

The actual mod must attach to New Franchise and rollover separately. This
tool tests the table encoding before designing an in-memory adapter.
"""
import argparse
from collections import Counter, defaultdict
import csv
from hashlib import sha256
from pathlib import Path
from struct import pack_into

from native_probe import archive_layout, crc, expand_empty_schedule, need, special_tables, u32
from plan import opening, resolve


def save_db(save):
    need(save[:4] == b"DB\x00\x08", "Expected a disposable Franchise .fra")
    return save[:u32(save, 8)]


def runtime_ids(db):
    teams = special_tables(db)["TEAM"]
    roster = ((r["TDNA"], r["TGID"]) for r in teams.records(
        db, ("TDNA", "TGID", "LGID", "DGID", "TTYP"))
        if r["LGID"] == 0 and r["DGID"] < 8 and r["TTYP"] == 0)
    ids = resolve(roster)
    need(set(ids.values()) == set(range(32)), "Expected Patch 6 native schedule IDs")
    return ids


def decode_stock(db, ids):
    rows = special_tables(db)["SCHH"]
    mascots = {i: t for t, i in ids.items()}
    return tuple(("PRE" if row["SEWT"] == 0 else "REG", row["SEWN"]+1,
                  mascots[row["GATG"]], mascots[row["GHTG"]])
                 for row in rows.records(db, ("SEWT", "SEWN", "GATG", "GHTG"))
                 if row["SEWT"] in (0, 25))


def adjust(row, table, fields):
    value = int.from_bytes(row, "little")
    for name, data in fields.items():
        _, bit, width = table.fields[name]
        need(0 <= data < (1 << width), f"Value outside native {name} field")
        mask = ((1 << width) - 1) << bit
        value = (value & ~mask) | (data << bit)
    return value.to_bytes(table.size, "little")


def replace_slots(db, table_name, games, ids):
    db = bytearray(db)
    table = special_tables(db)[table_name]
    need(table.size == 12 and table.used == 332, f"Unexpected {table_name} layout")
    start = table.start + 40 + 16*len(table.fields)
    names = ("SEWT", "SEWN", "SGNM")
    decoded = list(table.records(db, names))
    native = [bytes(db[start+i*12:start+(i+1)*12]) for i in range(table.used)]
    buffers = defaultdict(list)
    playoffs = []
    for row, raw in zip(decoded, native):
        phase, week, slot = (row[key] for key in names)
        if phase in (0, 25):
            buffers[phase, week].append((slot, raw))
        else:
            need(17 <= week <= 21, "Unexpected native postseason week")
            playoffs.append(adjust(raw, table, {"SEWN": week+1}))
    need(len(playoffs) == 12, "Unexpected postseason placeholders")
    new_games = defaultdict(list)
    for phase, week, away, home in games:
        new_games[(0 if phase == "PRE" else 25), week-1].append((away, home))

    def encode(phase, week):
        picks = new_games[phase, week]
        donor = sorted(buffers.get((phase, week), []))
        # A 16-game native week supplies missing kickoff slots when this week
        # was a shorter bye week in stock. Native time/day fields stay intact.
        if len(donor) < len(picks):
            donor = sorted(buffers[phase, 16 if phase == 25 else 0])
        need([slot for slot, _ in donor[:len(picks)]] == list(range(len(picks))),
             "Unexpected native slot numbering")
        return [adjust(raw, table, {"GATG": ids[away], "GHTG": ids[home], "SEWN": week})
                for (_, raw), (away, home) in zip(donor, picks)]

    rows = [row for week in range(18) for row in encode(25, week)]
    rows += playoffs
    rows += [row for week in range(3) for row in encode(0, week)]
    need(len(rows) == table.used, "Schedule record count changed")
    stop = start + table.used*table.size
    db[start:stop] = b"".join(rows)
    pack_into("<I", db, table.end, crc(db[table.start+40:table.end]))
    reread = special_tables(db)[table_name]
    actual = Counter((r["SEWT"], r["SEWN"], r["GATG"], r["GHTG"])
                     for r in reread.records(db, ("SEWT", "SEWN", "GATG", "GHTG"))
                     if r["SEWT"] in (0, 25))
    expected = Counter((0 if p == "PRE" else 25, w-1, ids[a], ids[h])
                       for p, w, a, h in games)
    need(actual == expected, "Serialized schedule differs from canonical CSV")
    return bytes(db)


def archive_ids(archive, stock_db):
    """Infer template-to-runtime ID conversion from matching untouched slots."""
    _, entries = archive_layout(archive)
    _, off, length = entries[3]
    source_db = archive[off:off+length]

    def slots(db, table):
        names = ("SEWT", "SEWN", "SGNM", "GATG", "GHTG")
        return {(r["SEWT"], r["SEWN"], r["SGNM"]): (r["GATG"], r["GHTG"])
                for r in special_tables(db)[table].records(db, names)
                if r["SEWT"] == 25}

    native = slots(stock_db, "SCHD")
    template = slots(source_db, "SCHH")
    need(len(native) == 256 and native.keys() == template.keys(), "Baseline slot layout differs")
    resolved = {}
    for key, pair in native.items():
        for native_id, source_id in zip(pair, template[key]):
            need(resolved.setdefault(native_id, source_id) == source_id, "Inconsistent team-ID conversion")
    need(set(resolved) == set(resolved.values()) == set(range(32)), "Expected bijective ID conversion")
    return {team: resolved[i] for team, i in runtime_ids(stock_db).items()}


def canary(archive, stock_save, games):
    ids = archive_ids(archive, save_db(stock_save))
    result = bytearray(expand_empty_schedule(archive))
    _, entries = archive_layout(result)
    for index, tag in ((3, "SCHH"), (7, "SCHD")):
        _, at, size = entries[index]
        db = replace_slots(result[at:at+size], tag, games, ids)
        need(len(db) == size, "Unexpected canary member size")
        result[at:at+size] = db
    return bytes(result)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("template", type=Path)
    p.add_argument("disposable_stock_save", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    output = args.output.resolve()
    local = (Path(__file__).resolve().parents[1] / "Build Output").resolve()
    need(output.is_relative_to(local) and output.suffix == ".dat",
         "Use a new .dat in Schedule/Build Output; never output to the installed archive")
    with (Path(__file__).resolve().parents[1] / "Assets/2026.csv").open(newline="") as source:
        games = opening(
            (r["phase"], r["week"], r["away"], r["home"]) for r in csv.DictReader(source))
    result = canary(args.template.read_bytes(), args.disposable_stock_save.read_bytes(), games)
    with output.open("xb") as f:
        f.write(result)
    print("Verified development matchups and capacity:", sha256(result).hexdigest())


if __name__ == "__main__":
    main()
