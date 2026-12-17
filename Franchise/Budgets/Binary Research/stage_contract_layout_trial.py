"""Stage a row-stride-only franchise test. Never write to the game installation."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack_into
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "Rosters"))
from build_roster import archive, member, records, unpack
from db_reader import crc, directory, need, u32
from free_slots import free_chain

SIZES = {"PLAY": (136, 140), "FAPL": (28, 32)}
PINS = ("1c76883382b761511fc9e752b8bd1b378da08308617a8dbf3d2d576fd20d34fd",
        "9e17b9f3b35266229539e64cb857ca33ad318d8fd5cda6e9839ff9f7413ff242")


def sha(blob):
    return sha256(blob).hexdigest()


def change_stride(db, forward):
    index, spans = directory(db)
    out = bytearray(db[:index+4])
    old_tables = unpack(db)
    need(SIZES.keys() <= old_tables.keys(), "Missing franchise trial tables")
    for i, (name, start, end) in enumerate(spans):
        dest = len(out) - 4
        pack_into("<I", out, 28 + i*8, dest - index)
        if name not in SIZES:
            out.extend(db[start+4:end+4])
            continue
        t = old_tables[name]
        old, new = SIZES[name] if forward else SIZES[name][::-1]
        need(t.size == old and u32(db, start+12) == old*8-1, "Unexpected row header: "+name)
        free_chain(db, t, name)
        need(all(b+w <= min(old,new)*8-1 for _,b,w in t.fields.values()), "Field overlaps native status: "+name)
        first = start + 40 + len(t.fields)*16
        if first == end:
            need(not t.used, "Sparse table contains live rows")
            physical = 0
        else:
            physical = t.cap
            trailing = end - (first + physical*old)
            need(trailing in ((32,) if name == "PLAY" else (0,56)), "Unknown payload tail: "+name)
        out.extend(db[start+4:first])
        pack_into("<II", out, dest+8, new, new*8-1)
        pack_into("<I", out, dest+36, crc(out[dest+4:dest+36]))
        for p in range(first, first+physical*old, old):
            row = bytearray(db[p:p+old])
            deleted = row[-1] & 128
            row[-1] &= 127
            if forward:
                row.extend(bytes(new-old))
            else:
                need(not any(row[new:]) and not row[new-1] & 128, "Expanded bytes no longer zero")
                del row[new:]
            row[-1] |= deleted
            out.extend(row)
        out.extend(db[first+physical*old:end])
        out.extend(crc(out[dest+40:]).to_bytes(4, "little"))
    pack_into("<I", out, 8, len(out))
    pack_into("<I", out, 20, crc(out[:20]))
    pack_into("<I", out, index, crc(out[24:index]))
    new_tables = unpack(out)
    need(tuple(old_tables)==tuple(new_tables), "Table directory changed")
    for name, old in old_tables.items():
        new = new_tables[name]
        need((new.fields,new.used,new.cap)==(old.fields,old.used,old.cap), "Field schema or row counts changed")
        if name in SIZES:
            need(free_chain(out,new,name)==free_chain(db,old,name),"Free slots changed: "+name)
            need(new.size == SIZES[name][int(forward)] and records(out,name)==records(db,name),
                 "Changed decoded values or incorrect stride: " + name)
        else:
            need(out[new.start+4:new.end+4]==db[old.start+4:old.end+4],
                 "Unrelated table bytes changed: "+name)
    return bytes(out)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for n in ("archive","fixture","out"):
        p.add_argument(n,type=Path)
    a = p.parse_args()
    original, fixture = a.archive.read_bytes(), a.fixture.read_bytes()
    need((sha(original),sha(fixture))==PINS,"Unexpected normal archive or Salary1 source")
    initial = member(original,3)
    widened = change_stride(initial,True)
    wide_fixture = change_stride(fixture,True)
    need(change_stride(widened,False)==initial and change_stride(wide_fixture,False)==fixture,
         "Stride-only reverse was not byte-exact")
    trial = archive(original,{3:widened})
    need(member(trial,3)==widened,"Archive member readback mismatch")
    a.out.mkdir(parents=True,exist_ok=False)
    receipt={"archive_before":PINS[0],"fixture_before":PINS[1],"sizes":SIZES}
    for name,blob in {"Trial-DB_TEMPLATES.dat":trial,"ContractLayoutY1.fra":wide_fixture}.items():
        dest=a.out/name
        dest.write_bytes(blob)
        need(dest.read_bytes()==blob,"Output readback mismatch")
        receipt[name]=sha(blob)
    (a.out/"receipt.json").write_text(json.dumps(receipt,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(receipt,indent=2))


if __name__ == "__main__":
    main()
