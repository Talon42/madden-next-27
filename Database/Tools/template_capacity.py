"""Installer-only expansion of the franchise player-award table."""
from struct import pack_into

from table_codec import archive_layout, crc, directory, free_chain, read_table

MEMBER = 3
CAPACITY = 133


def find_awpl(db):
    for key, start, end in directory(db)[1]:
        if key == "AWPL":
            return read_table(db, start, end)
    raise ValueError("Franchise template is missing AWPL")


def award_slots(source):
    _, entries = archive_layout(source)
    _, start, size = entries[MEMBER]
    return find_awpl(source[start:start + size]).cap


def expand_awards(source):
    """Reserve award slots; preserve rows, other tables and 64-byte alignment."""
    data, entries = archive_layout(source)
    field, base, size = entries[MEMBER]
    db = source[base:base + size]
    dend, locations = directory(db)
    old = find_awpl(db)
    first, end = old.start, old.end
    start = first + 40 + 16 * len(old.fields)
    if old.cap == CAPACITY:
        if ((old.used, old.size, len(old.fields)) != (0, 76, 22)
                or end-start != CAPACITY*76 or free_chain(db,old,"AWPL")
                or any(db[start:end])):
            raise ValueError("Unexpected expanded AWPL template layout")
        return source
    if ((old.cap, old.used, old.size, len(old.fields)) != (85, 0, 76, 22)
            or end - start != 85 * 76 or free_chain(db, old, "AWPL")):
        raise ValueError("Unexpected AWPL template layout; refusing to change capacity")
    delta = (CAPACITY - old.cap) * old.size
    if delta % 64:
        raise ValueError("AWPL expansion would misalign the next archive member")
    updated = bytearray(db[:end] + bytes(delta) + db[end:])
    pack_into("<H", updated, first + 20, CAPACITY)
    pack_into("<I", updated, first + 36, crc(updated[first + 4:first + 36]))
    pack_into("<I", updated, end + delta, crc(updated[first + 40:end + delta]))
    for i, (_, a, _) in enumerate(locations):
        if a >= end:
            pack_into("<I", updated, 28 + 8 * i, a + delta - dend)
    pack_into("<I", updated, dend, crc(updated[24:dend]))
    pack_into("<I", updated, 8, len(updated))
    pack_into("<I", updated, 20, crc(updated[:20]))
    for (key, a, b), (new_key, c, d) in zip(locations, directory(updated)[1], strict=True):
        t = read_table(updated, c, d)
        if key != new_key:
            raise ValueError("DB table order changed")
        if key != "AWPL" and updated[c + 4:d] != db[a + 4:b]:
            raise ValueError(f"AWPL expansion touched unrelated table {key}")
        if key == "AWPL" and ((t.cap, t.used, t.size, t.fields) != (CAPACITY, 0, old.size, old.fields)
                              or free_chain(updated, t, key) or updated[start:end] != db[start:end]
                              or any(updated[end:end + delta])):
            raise ValueError("AWPL capacity or row verification failed")
    out = bytearray(source[:base] + updated + source[base + size:])
    pack_into("<I", out, field + 4, len(updated))
    pack_into("<I", out, data + 4, len(out) - data)
    for at, start, _ in entries[MEMBER + 1:]:
        pack_into("<I", out, at, start + delta - data)
    for i, ((_, a, n), (_, b, q)) in enumerate(zip(entries, archive_layout(out)[1], strict=True)):
        if i != MEMBER and source[a:a + n] != out[b:b + q]:
            raise ValueError(f"AWPL expansion changed unrelated member {i}")
    if award_slots(out) != CAPACITY:
        raise ValueError("AWPL capacity read-back failed")
    return bytes(out)


FANTASY_CAPACITY = 4096


def expand_fantasy_draft(source):
    """Reserve the native Fantasy Draft pool before a new franchise is created.

    FDPL is an empty sparse template: the engine allocates its row capacity
    at runtime, so only the capacity and header CRC change. The eligible
    opening roster is member 5, club IDs 1-32 plus the free-agent bank 1009.
    """
    from db_reader import active_records

    _, entries = archive_layout(source)
    _, base, length = entries[MEMBER]
    db = source[base:base + length]
    locations = {key: (a, b) for key, a, b in directory(db)[1]}
    t = read_table(db, *locations["FDPL"])
    if (t.cap not in (2200, FANTASY_CAPACITY) or t.used != 0 or t.size != 36
            or t.end != t.start + 40 + 16 * len(t.fields)
            or free_chain(db, t, "FDPL")):
        raise ValueError("Unexpected FDPL template layout")
    _, a, length5 = entries[5]
    roster = source[a:a + length5]
    play = read_table(roster, *next((s, e) for k, s, e in directory(roster)[1] if k == "PLAY"))
    eligible = [p["PGID"] for p in active_records(roster, play, ("PGID", "TGID"), "PLAY")
                if p["TGID"] in {*range(1, 33), 1009}]
    if len(eligible) != len(set(eligible)) or len(eligible) > FANTASY_CAPACITY:
        raise ValueError("Invalid or oversized Fantasy Draft player pool")
    if t.cap == FANTASY_CAPACITY:
        return source
    out = bytearray(source)
    offset = base + t.start
    pack_into("<H", out, offset + 20, FANTASY_CAPACITY)
    pack_into("<I", out, offset + 36, crc(out[offset + 4:offset + 36]))
    if archive_layout(out) != archive_layout(source):
        raise ValueError("Fantasy Draft reserve changed archive layout")
    changed = {i for i, (a, b) in enumerate(zip(source, out, strict=True)) if a != b}
    if not changed <= set(range(offset + 20, offset + 22)) | set(range(offset + 36, offset + 40)):
        raise ValueError("Fantasy Draft reserve changed unrelated data")
    fixed = out[base:base + length]
    checked = read_table(fixed, *locations["FDPL"])
    if (checked.cap, checked.used, checked.fields) != (FANTASY_CAPACITY, 0, t.fields):
        raise ValueError("Fantasy Draft reserve readback failed")
    return bytes(out)
