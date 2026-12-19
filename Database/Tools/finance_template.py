"""Compose finance schemas into the current Week 18 template, without installing.

Only the ten validated owner/contract tables move. Financial values, demand
tuning, roster tables and the awards table remain from the release base.
"""
import argparse
import hashlib
import json
from pathlib import Path
from struct import pack_into
import sys

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO / "Rosters"), str(Path(__file__).resolve().parent)]
from build_roster import member, records, unpack
from db_reader import archive_layout, crc, free_chain
from template_capacity import award_slots

MEMBER = 3
BASE = "484d470f3eaac0038032a0818d07b61e1f583184f5143b0f3f7247183306e426"
DONOR = "624c268ade5ab74cede166913f9b26b60ef4b6ce62652561497b78fef87d7e4e"
CONTRACTS = ("PLAY", "FAPL", "PSTA", "SIOF", "PLRS", "RFPL", "RFST", "DROS")
OWNER = ("OWMI", "OTIS")
FIELDS = {name: {"PSBO": (13, 17), "PTSA": (16, 18)} for name in CONTRACTS}
FIELDS.update({"OWMI": {"OWRI": (15, 17)}, "OTIS": {"OWIS": (15, 17), "OWES": (15, 17)}})


def sha(blob):
    return hashlib.sha256(blob).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


PROTECTED_SHA256 = "f02c3d2d5330ef14e2e6b0dfc3e3b78ed904e2144bc32e14c74d254e268349e2"

def protected_tables_digest(source):
    """Exact hash of the ten validated wide table bodies, independent of the roster."""
    db = member(source, MEMBER)
    tables = unpack(db)
    for name, widths in FIELDS.items():
        t = tables[name]
        require(all(t.fields[k][2] == v[1] for k, v in widths.items()),
                "Unexpected finance width: "+name)
        require(not free_chain(db,t,name), "Unexpected finance free list: "+name)
    return sha(b"".join(db[tables[k].start+4:tables[k].end+4] for k in sorted(FIELDS)))

def compose(base, donor):
    require(sha(base) == BASE and sha(donor) == DONOR, "Finance inputs do not match verified pins")
    require(award_slots(base) == 133, "Missing Week 18 awards expansion")
    _, spans = archive_layout(base)
    _, start, size = spans[MEMBER]
    left = member(base, MEMBER)
    right = member(donor, MEMBER)
    result = bytearray(left)
    a, b = unpack(left), unpack(right)
    for name, widths in FIELDS.items():
        old, new = a[name], b[name]
        require((old.used, old.cap, old.end-old.start, set(old.fields)) ==
                (new.used, new.cap, new.end-new.start, set(new.fields)), "Unexpected table shape: "+name)
        require({key: (old.fields[key][2], new.fields[key][2]) for key in widths} == widths,
                "Unexpected finance widths: "+name)
        require(not free_chain(left, old, name) and not free_chain(right, new, name),
                "Unexpected deleted records in template: "+name)
        require(records(left, name) == records(right, name),
                "Donor changes stored values: "+name)
        old_rows = old.start+40+16*len(old.fields)
        new_rows = new.start+40+16*len(new.fields)
        require(left[old_rows:old.end] == right[new_rows:new.end],
                "Donor changes row bytes or trailing data: "+name)
        result[old.start+4:old.end+4] = right[new.start+4:new.end+4]
    tables = unpack(result)
    changed = {name for name, t in a.items()
               if left[t.start+4:t.end+4] != result[t.start+4:t.end+4]}
    require(changed == set(FIELDS), "Unexpected scope: "+repr(changed))
    for name in FIELDS:
        t = tables[name]
        require(t.fields == b[name].fields and t.size == b[name].size and
                not free_chain(result, t, name) and records(result, name) == records(left, name),
                "Widened table failed readback: "+name)
    require(len(result) == size, "Unexpected archive member resize")
    out = base[:start]+result+base[start+size:]
    require(archive_layout(out) == archive_layout(base) and award_slots(out) == 133,
            "Archive layout or award capacity changed")
    for i in range(len(spans)):
        require(member(out, i) == (result if i == MEMBER else member(base, i)),
                "Unexpected change to archive member "+str(i))
    return bytes(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("base", "donor", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    base, donor = args.base.read_bytes(), args.donor.read_bytes()
    result = compose(base, donor)
    args.output.mkdir(parents=True, exist_ok=False)
    path = args.output / "DB_TEMPLATES.dat"
    with path.open("xb") as f:
        f.write(result)
    require(path.read_bytes() == result, "Candidate readback differs")
    receipt = {"state": "offline-candidate-only", "base": sha(base), "donor": sha(donor),
               "candidate": sha(result), "awplCapacity": 133, "changedTables": list(FIELDS),
               "runtimeRequired": "Merged owner revenue/cash production gameplay runtime"}
    (args.output / "receipt.json").write_text(json.dumps(receipt, indent=2)+"\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
