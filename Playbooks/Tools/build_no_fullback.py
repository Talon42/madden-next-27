"""Build a collision-checked fullback-free Patch 6 playbook archive."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256
from io import StringIO
from pathlib import Path
from struct import pack_into, unpack_from
import csv
import os
import sys

ROOT = Path(__file__).resolve().parents[2]
RESEARCH = ROOT / "Database/Research/Progression"
STOCK = ROOT / "Borderless Window/Game/data0/GAMEDATA.dat"
PIN = "17b53274d0ac18a31be6282fa8412a4eef9c11d89123e6a4b59b8d6ea97cd8e6"
FB = 2
TE = 4
HB = 1
PREFERENCE = ((TE, 2), (TE, 1), (HB, 2), (HB, 3), (HB, 1))
# Stock layouts required by the played kickoff allocator's safety gate.
KICKOFF_LAYOUTS = {
    (32,33,65,66,209,225,241,258,289,336,337),
    (33,65,81,97,113,129,145,161,177,336,337),
    (17,32,48,49,50,51,52,64,65,336,337),
}
sys.path[:0] = [str(ROOT / "Database/Tools"), str(ROOT / "Rosters"), str(RESEARCH)]
from table_codec import export_csv, import_csv
from db_reader import directory
os.chdir(RESEARCH)
from inspect_coach_rules import decode_playbook, table


def roles(data):
    base, overlay = {}, {}
    for tag, ids, target in [
        ("SETP", ("SETL", "poso"), base),
        ("SPKG", ("SPF_", "poso"), overlay),
    ]:
        for row in table(data, tag):
            key = (tag, *(row[f] for f in ids))
            assert key not in target, key
            target[key] = (row["EPos"], row["DPos"])
    subs = defaultdict(dict)
    packages = defaultdict(dict)
    for key in base:
        subs[key[1]][key[2]] = key
    for key in overlay:
        packages[key[1]][key[2]] = key

    setups = {}
    for set_id, slots in subs.items():
        setups[set_id, None] = tuple(slots.values())
    for row in table(data, "SPKF"):
        s, p = row["SETL"], row["SPF_"]
        if s not in subs or p not in packages:
            continue
        slots = subs[s]
        extra = packages[p]
        setups[s, p] = tuple(extra.get(i, key) for i, key in slots.items())
    return base | overlay, setups


def play_roles(data):
    """Designated rushers and positive-weight receiving options by set/slot."""
    plays = {r["PLYL"]: r for r in table(data, "PLYL")}
    carries, routes = set(), set()
    for r in table(data, "PLRD"):
        p = plays.get(r["PLYL"])
        if p and p["PLYT"] in (12, 13, 14, 15, 16):
            carries.add((p["SETL"], p["vpos"]))
    for r in table(data, "PLPD"):
        p = plays.get(r["PLYL"])
        if p:
            for i in range(1, 6):
                if r[f"per{i}"] > 0:
                    routes.add((p["SETL"], r[f"rcv{i}"]))
    return carries, routes

def kickoff_layout(values, keys):
    return tuple(sorted(16*p + r-1 for p,r in (values[k] for k in keys)))


def assignment(values, setups, carries, routes, keep=frozenset()):
    pending = {k for k, v in values.items() if v[0] == FB and k not in keep}
    neighbors = defaultdict(set)
    forbidden = defaultdict(set)
    carry_keys, heavy_route_keys = set(), set()
    for (set_id, _), keys in setups.items():
        if not pending.intersection(keys):
            continue
        heavy = sum(values[k][0] == TE for k in keys) >= 2
        for k in set(keys) & pending:
            if (set_id, k[2]) in carries:
                carry_keys.add(k)
            if heavy and (set_id, k[2]) in routes:
                heavy_route_keys.add(k)
            neighbors[k].update(x for x in keys if x != k and x in pending)
            forbidden[k].update(values[x] for x in keys if x not in pending)
    result = {}
    back_order = ((HB, 2), (HB, 3), (HB, 1), (TE, 2), (TE, 1))
    prefer_back = carry_keys | heavy_route_keys
    choices = {k: [v for v in (back_order if k in prefer_back else PREFERENCE)
                   if v not in forbidden[k]] for k in pending}
    def search():
        remaining = pending - result.keys()
        if not remaining:
            return True
        candidates = {
            k: [v for v in choices[k] if all(result.get(z) != v for z in neighbors[k])]
            for k in remaining
        }
        k = min(remaining, key=lambda x: (len(candidates[x]), x not in carry_keys, x not in heavy_route_keys, -len(neighbors[x]), x))
        for v in candidates[k]:
            result[k] = v
            if search():
                return True
            del result[k]
        return False
    if not search():
        raise ValueError("Cannot assign the former fullback without an occupied depth rank")
    return result, carry_keys, heavy_route_keys


def mod_book(data, retain_kickoff=False):
    pre, contexts = roles(data)
    kickoff = {c for c,keys in contexts.items() if kickoff_layout(pre, keys) in KICKOFF_LAYOUTS}
    keep = {k for c in kickoff for k in contexts[c] if pre[k][0] == FB} if retain_kickoff else set()
    if keep:
        assert not any(keep.intersection(keys) for c,keys in contexts.items() if c not in kickoff)
    edits, carries, heavy_routes = assignment(pre, contexts, *play_roles(data), keep)
    assert all(edits[k][0] == HB for k in carries | heavy_routes), "A rush/route context resolved outside the backfield"
    result = data
    touched = set()
    for tag, id1 in (("SETP", "SETL"), ("SPKG", "SPF_")):
        reader = csv.DictReader(StringIO(export_csv(result, None, tag)))
        rows = list(reader)
        count = 0
        for row in rows:
            key = (tag, int(row[id1]), int(row["poso"]))
            if key in edits:
                pos, rank = edits[key]
                assert int(row["EPos"]) == FB
                row["EPos"], row["DPos"] = pos, rank
                count += 1
        if not count:
            continue
        sheet = StringIO(newline="")
        writer = csv.DictWriter(sheet, fieldnames=reader.fieldnames, lineterminator="\r\n")
        writer.writeheader()
        writer.writerows(rows)
        result, changes = import_csv(result, None, tag, sheet.getvalue())
        assert count <= len(changes) <= count * 2
        assert {c.column for c in changes} <= {"EPos", "DPos"}
        touched.add(tag)
    assert directory(result) == directory(data)
    assert {t for t,a,b in directory(result)[1] if result[a+4:b+4] != data[a+4:b+4]} == touched
    final, after = roles(result)
    assert after == contexts and final == pre | edits
    assert {k for k,(pos,_) in final.items() if pos == FB} == keep
    if retain_kickoff:
        assert {c for c,keys in contexts.items() if kickoff_layout(final, keys) in KICKOFF_LAYOUTS} == kickoff
    for keys in contexts.values():
        # Many packages already have duplicate symbolic ranks (e.g. dynamic
        # specialty roles). A new assignment must not add another duplicate.
        for k in keys:
            if k in edits:
                assert all(final[x] != final[k] for x in keys if x != k)
    return result, edits, contexts, carries, heavy_routes


def archive_members(raw):
    u32 = lambda i: unpack_from("<I", raw, i)[0]
    assert raw[:4] == b"TERF"
    count = unpack_from("<H", raw, 14)[0]
    d = u32(4)
    c = d+u32(d+4)
    p = c+u32(c+4)
    assert (raw[d:d+4], raw[c:c+4], raw[p:p+4]) == (b"DIR1", b"COMP", b"DATA")
    assert count == 79 and p+u32(p+4) == len(raw)
    assert d+8+count*8 <= c and c+8+count*8 <= p
    parts=[]
    end=p+8
    for i in range(count):
        off, size = unpack_from("<II", raw, d+8+i*8)
        codec, expanded = unpack_from("<II", raw, c+8+i*8)
        start=p+off
        assert start%128==0 and end<=start and start+size<=len(raw)
        assert codec!=0 or size==expanded
        end=start+size
        parts.append((codec, expanded, raw[start:end]))
    return d,c,p,parts


def rebuild(raw, edited):
    d,c,p,old = archive_members(raw)
    # Preserve the opaque header and pre-first-member padding, and copy
    # unchanged compressed payloads verbatim. Codec zero is native raw storage.
    first = unpack_from("<I", raw, d+8)[0]
    out = bytearray(raw[:p+first])
    def pad():
        out.extend(bytes((-len(out)) % 128))
    for i, (codec, expanded, data) in enumerate(old):
        if i in edited:
            data=edited[i]
            assert len(data)==expanded
            codec=0
        pad()
        pack_into("<II",out,d+8+i*8,len(out)-p,len(data))
        pack_into("<II",out,c+8+i*8,codec,expanded)
        out.extend(data)
    pad()
    pack_into("<I",out,p+4,len(out)-p)
    final=bytes(out)
    assert archive_members(final)[3]==[
        (0,len(edited[i]),edited[i]) if i in edited else v
        for i,v in enumerate(old)
    ]
    return final


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Scratch GAMEDATA.dat under Playbooks/Test Builds only")
    parser.add_argument("--retain-kickoff-roles", action="store_true",
                        help="Keep only the three played kickoff allocator layouts")
    args=parser.parse_args()
    raw=STOCK.read_bytes()
    assert sha256(raw).hexdigest()==PIN
    changed={}
    stats=Counter()
    assignments=Counter()
    _,_,_,members=archive_members(raw)
    for i,(codec,size,data) in enumerate(members):
        if codec==0:
            assert data[:3]!=b"DB\x08", "Unsurveyed raw database"
            continue
        assert codec==5
        src=decode_playbook(i)
        tags={n for n,*_ in directory(src)[1]}
        if not ({"SETP","SPKG"} & tags):
            assert i in (77,78) and "OPTM" in tags, i
            continue
        assert {"SETP","SPKG","SPKF"}<=tags
        revised, edits, contexts, carriers, heavy_routes=mod_book(src, args.retain_kickoff_roles)
        if args.retain_kickoff_roles:
            post, _ = roles(revised)
            stats["kickoff_contexts"] += sum(kickoff_layout(post, keys) in KICKOFF_LAYOUTS
                                             for keys in contexts.values())
            stats["kickoff_legacy_slots"] += sum(pos==FB for pos,_ in post.values())
        stats['carrier_rows'] += len(carriers)
        stats['carrier_rows_hb2'] += sum(edits[k] == (HB,2) for k in carriers)
        stats['carrier_rows_other_hb'] += sum(edits[k][0] == HB and edits[k][1] != 2 for k in carriers)
        stats['heavy_route_rows'] += len(heavy_routes)
        stats['heavy_route_rows_hb'] += sum(edits[k][0] == HB for k in heavy_routes)
        stats["playbooks_checked"]+=1
        stats["base_sets"]+=sum(p is None for _,p in contexts)
        stats["package_contexts"]+=sum(p is not None for _,p in contexts)
        if edits:
            changed[i]=revised
            stats["modified_playbooks"]+=1
            stats.update(k[0] for k in edits)
            assignments.update(edits.values())
    assert stats["playbooks_checked"]==67 and changed
    if args.retain_kickoff_roles:
        assert (stats["kickoff_contexts"], stats["kickoff_legacy_slots"]) == (48,64)
    built=rebuild(raw,changed)
    print("Counts:",dict(stats))
    print("Replacement position/rank:",dict(sorted(assignments.items())))
    print("Archive bytes:",len(built),"SHA256:",sha256(built).hexdigest())
    if args.output:
        approved=(ROOT/"Playbooks/Test Builds").resolve()
        # The root changes working directory for the existing decoder.
        out=(ROOT/args.output).resolve() if not args.output.is_absolute() else args.output.resolve()
        if not out.is_relative_to(approved) or out.name!="GAMEDATA.dat":
            raise ValueError("Write only a new Playbooks/Test Builds/.../GAMEDATA.dat")
        out.parent.mkdir(parents=True,exist_ok=True)
        with out.open("xb") as f:f.write(built)
        assert out.read_bytes()==built


if __name__=="__main__":
    main()
