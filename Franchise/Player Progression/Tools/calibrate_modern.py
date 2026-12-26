"""Build the modern-sim progression candidate; never edits the installed game."""
from __future__ import annotations

import argparse
import csv
import struct
from hashlib import sha256
from io import StringIO
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "Database/Tools"), str(ROOT / "Rosters")]
from db_reader import crc, directory, free_chain, read_table
from table_codec import CellChange, export_csv, import_csv

SOURCE_SHA = "85553b48171bb01990bf58166c9586d8a8700426cd2a71c37b908518e398ed0a"
# Ordered by pre-award OVR band: 90+, 82-89, 76-81, 70-75.
QB = ((6, 12), (10, 20), (10, 19), (8, 17))
OL = ((3, 8), (4, 9), (4, 9), (3, 7))


def increments(group, tier):
    if not 0 <= tier <= 3:
        return 0, 0
    if group == 0:
        return QB[tier]
    if group in (5, 6, 7):
        return OL[tier]
    return 0, 0


def tweak_threshold(row):
    mid, top = increments(int(row["PDRP"]), int(row["PRGR"]))
    row["PL2P"] = int(row["PL2P"]) + mid
    row["PL3P"] = int(row["PL3P"]) + top
    assert 0 <= int(row["PLSP"]) < int(row["PL1P"]) <= row["PL2P"] <= row["PL3P"] < 256


def tweak_loss(row):
    if int(row["PLEV"]) != 4:
        return
    group = int(row["PDRP"])
    # Leave the unsigned PLSP cutoff alone. Ease the actual penalty one
    # attribute point, without removing loss or awarding a positive package.
    if group == 12:
        assert int(row["PGAW"]) == 30
        row["PGAW"] = 31  # signed -2 -> -1
    if group in (13, 14):
        assert int(row["PGTK"]) == 29
        row["PGTK"] = 30  # signed -3 -> -2


def build(source):
    if sha256(source).hexdigest() != SOURCE_SHA:
        raise ValueError("Incorrect modern run StreamedData.db input")
    result = source
    all_changes = {}
    for name, fn, permitted, expected in (
        ("PLLO", tweak_threshold, {"PL2P", "PL3P"}, 96),
        ("PWRA", tweak_loss, {"PGAW", "PGTK"}, 18),
    ):
        rd = csv.DictReader(StringIO(export_csv(result, None, name)))
        rows = list(rd)
        for row in rows:
            fn(row)
        out = StringIO(newline="")
        writer = csv.DictWriter(out, fieldnames=rd.fieldnames, lineterminator="\r\n")
        writer.writeheader()
        writer.writerows(rows)
        result, changes = import_csv(result, None, name, out.getvalue())
        assert len(changes) == expected and {c.column for c in changes} <= permitted
        all_changes[name] = changes
    assert len(source) == len(result) and directory(source) == directory(result)
    for name, start, end in directory(source)[1]:
        if name not in all_changes:
            assert source[start+4:end+4] == result[start+4:end+4], name
    return result, all_changes


FIRST_TRIAL_SHA = "07038f566c0ada524ba47cffa7b53fd0b8e09a4638ef108bce6278c3047c1653"


def build_ol_packages(source):
    """Refine small/medium blocking gains from the approved first-test binary."""
    if sha256(source).hexdigest() != FIRST_TRIAL_SHA:
        raise ValueError("Incorrect first modern progression trial input")
    reader = csv.DictReader(StringIO(export_csv(source, None, "PWRA")))
    rows = list(reader)
    for row in rows:
        group, tier, level = (int(row[k]) for k in ("PDRP", "PRGR", "PLEV"))
        # 82-89: small and medium keep AWR/STA only. 76-81: small only.
        if group in (5, 6, 7) and ((tier == 1 and level in (1, 2)) or (tier == 2 and level == 2)):
            for field in ("PGPB", "PGRB"):
                assert int(row[field]) == 1
                row[field] = 0
    out = StringIO(newline="")
    writer = csv.DictWriter(out, fieldnames=reader.fieldnames, lineterminator="\r\n")
    writer.writeheader()
    writer.writerows(rows)
    result, changes = import_csv(source, None, "PWRA", out.getvalue())
    assert len(changes) == 18 and {c.column for c in changes} == {"PGPB", "PGRB"}
    assert len(source) == len(result) and directory(source) == directory(result)
    for name, start, end in directory(source)[1]:
        if name != "PWRA":
            assert source[start+4:end+4] == result[start+4:end+4], name
    return result, {"PWRA": changes}



OL_TRIAL_SHA = "ad0ca753e3beb9954bde530c00571666d9c752ad4b1fd5ba2a59f1536322c67a"
SECONDARY_TABLES = ("PTCB", "PTFS", "PTSS")


def secondary_weight(period, term, value):
    """Signed native score weight. Preserve preseason, playoffs, and personal stats."""
    if period in (1, 2, 3):
        if term in (14, 15, 20, 25):  # Opponent high score, yards, first downs.
            return max(value, -2)
        if term == 27:  # Opponent passing TDs add a separate team penalty.
            return max(value, -1)
    return value


def secondary_loss(group, level, tackle):
    return -1 if group in (13, 14) and level == 4 and tackle == -2 else tackle


def build_secondary(source):
    if sha256(source).hexdigest() != OL_TRIAL_SHA:
        raise ValueError("Incorrect source: expected ModernProgressionOLTrial.db")
    result = source
    all_changes = {}
    for name in (*SECONDARY_TABLES, "PWRA"):
        reader = csv.DictReader(StringIO(export_csv(result, None, name)))
        rows = list(reader)
        expected = 0
        for row in rows:
            if name == "PWRA":
                column, bits = "PGTK", 5
            else:
                column, bits = "PSTP", 6
            raw = int(row[column])
            sign = 1 << (bits - 1)
            value = (raw ^ sign) - sign
            if name == "PWRA":
                new = secondary_loss(int(row["PDRP"]), int(row["PLEV"]), value)
            else:
                new = secondary_weight(int(row["PPRD"]), int(row["PSTT"]), value)
            if new != value:
                expected += 1
                assert value < new <= -1
                row[column] = new % (1 << bits)
        out = StringIO(newline="")
        writer = csv.DictWriter(out, fieldnames=reader.fieldnames, lineterminator="\r\n")
        writer.writeheader()
        writer.writerows(rows)
        result, changes = import_csv(result, None, name, out.getvalue())
        assert expected and len(changes) == expected and {c.column for c in changes} == {column}
        if name == "PWRA":
            assert expected == 12
        all_changes[name] = changes
    assert len(source) == len(result) and directory(source) == directory(result)
    for name, start, end in directory(source)[1]:
        if name not in all_changes:
            assert source[start+4:end+4] == result[start+4:end+4], name
    return result, all_changes



DB_TRIAL_SHA = "a85a02ee5a7692434c5a8fccf1fe3d6a039d2b12ee8bcca72027cec5062d860c"
QB_REWARD_TRIAL_SHA = "243df86e47a599b3ff0a8f202a04ca78b54588a14fab881caef7945b4316be99"
# Match exact trial rows, not approximate column positions. Native SPAD order
# is SAOR; SPAI 31/35/42 are agility, catching and tackling.
CB_BOUNDS = {
    8929: (31, "SPAA", 90, 91),
    8930: (31, "SPAM", 91, 92),
    8967: (35, "SPAA", 70, 76),
    9037: (42, "SPAA", 69, 75),
}


def refine_db_trial(source, *, corner_draft=False):
    """Build an isolated test, or add CB ranges on the verified QB-only arm."""
    accepted = (DB_TRIAL_SHA, QB_REWARD_TRIAL_SHA) if corner_draft else (DB_TRIAL_SHA,)
    if sha256(source).hexdigest() not in accepted:
        raise ValueError("Incorrect source: expected a pinned secondary or QB trial DB")
    name = "SPAD" if corner_draft else "PWRA"
    reader = csv.DictReader(StringIO(export_csv(source, None, name)))
    rows = list(reader)
    touched = set()
    for row in rows:
        if corner_draft:
            key = int(row["SAOR"])
            if key not in CB_BOUNDS:
                continue
            field, col, old, new = CB_BOUNDS[key]
            assert int(row["PDRP"]) == 12 and int(row["SPAI"]) == field
            assert int(row[col]) == old
            row[col] = new
            assert 0 <= int(row["SPAM"]) <= int(row["SPAA"]) <= 99
        else:
            group, tier, level = (int(row[k]) for k in ("PDRP", "PRGR", "PLEV"))
            if group != 0 or tier not in (1, 2) or level not in (1, 2):
                continue
            key = (tier, level)
            col = "PGAW"
            old = int(row[col])
            assert 1 <= old <= 3
            row[col] = max(0, old - 2)
        assert key not in touched
        touched.add(key)
    assert len(touched) == 4
    out = StringIO(newline="")
    writer = csv.DictWriter(out, fieldnames=reader.fieldnames, lineterminator="\r\n")
    writer.writeheader()
    writer.writerows(rows)
    result, changes = import_csv(source, None, name, out.getvalue())
    assert len(changes) == 4 and {c.column for c in changes} == (
        {"SPAM", "SPAA"} if corner_draft else {"PGAW"}
    )
    assert len(source) == len(result) and directory(source) == directory(result)
    for other, start, end in directory(source)[1]:
        if other != name:
            assert source[start+4:end+4] == result[start+4:end+4], other
    return result, {name: changes}



BALANCE_PROGRESS_SOURCE = "3b9517fc131bad77fb56bdcc3536c248d5c17d5caa2751db737ac3097016f867"

def progression_balance_value(name,key,col,old, cutoff=0):
    g=key[0] if name in ('PLLO','PWRA') else (8 if name=='PTDE' else 9)
    strength=1 if g in (5,6,7,11,12,13) else 2
    if name=='PLLO':
        g,q,_=key
        if col not in ('PL1P','PL2P','PL3P'):return old
        j=('PL1P','PL2P','PL3P').index(col)
        if g in (5,6,7) and q<=2: return old+(2,4,6)[j]*strength
        if g==3 and q in (0,1,2,3): return old+(1,3,4)[j]*strength
        if g==0 and q<=1: return old+(1,2,3)[j]*strength
        if g==2 and q>=1: return old+(2,4,6)[j]*strength
        if g==15 and q<=2: return old+(1,2,3)[j]*strength
        if g==16 and q in (1,2,3,4): return max(1,old-(2,3,4)[j]*strength)
        if g in (8,9,10,11,12,13,14) and q in (1,2,3):
            step=(1,1,1) if g in (10,11) else (1,1,2)
            return max(cutoff+1,old-step[j]*strength)
    if name=='PWRA':
        g,l,q=key
        if g in (8,9) and l==4 and col=='PGTK':return min(-1,old+strength)
        if g in (8,9) and q in (1,2,3) and l in (0,1) and col=='PGTK':return old+strength
        if g==8 and q in (1,2,3) and l==2 and col=='PGTK':return old+1
        if g in (12,13,14) and q in (1,2,3) and l in (0,1) and col in ('PGCT','PGTK'):
            return old+(2 if l==0 else 1)*strength
        if g==2 and q in (1,2,3,4,5) and l in (0,1,2) and col in ('PGAW','PGPB','PGRB'):
            return max(0,old-strength)
        if g in (5,6,7) and q in (2,3,4,5) and l in (0,1) and col in ('PGPB','PGRB','PGAW'):
            return max(0,old-strength)
        if g==16 and q in (1,2,3,4) and l in (0,1) and col=='PGKA':return old+strength
    if name in ('PTDE','PTDT'):
        _,p,t=key
        if p in (1,2,3):
            if t in (14,15,20,25): return max(old,-3 if strength==1 else -2)
            if t==2 and name=='PTDT':return old+strength
            if t==2 and name=='PTDE':return old+1
            if t==3 and name=='PTDE':return old+2
    return old


def build_progression_balance(source):
    """Progression only: keep draft recipes, aging and every unrelated byte."""
    if sha256(source).hexdigest() != BALANCE_PROGRESS_SOURCE:
        raise ValueError("Expected ModernProgressionQBCBDraftTrial.db")
    shapes = (
        ("PLLO", ("PDRP", "PRGR", "PCPH"), ("PL1P", "PL2P", "PL3P"), 0),
        ("PWRA", ("PDRP", "PLEV", "PRGR"),
         tuple("PGAW PGCT PGCA PGTA PGKA PGBT PGTK PGPB PGRB PGKR PGSA".split()), 5),
        ("PTDE", ("PSIT", "PPRD", "PSTT"), ("PSTP",), 6),
        ("PTDT", ("PSIT", "PPRD", "PSTT"), ("PSTP",), 6),
    )
    result, changes = source, {}
    for table, keys, fields, bits in shapes:
        reader = csv.DictReader(StringIO(export_csv(result, None, table)))
        rows = list(reader)
        expected = 0
        for row in rows:
            key = tuple(int(row[k]) for k in keys)
            old = {f: int(row[f]) for f in fields}
            threshold = int(row.get("PLSP", 0))
            def decode(v):
                return (v ^ (1 << (bits - 1))) - (1 << (bits - 1)) if bits else v
            proposed = {f: progression_balance_value(table, key, f, decode(v), threshold)
                        for f, v in old.items()}
            if table == "PLLO" and proposed != old:
                for a, b in zip(("PLSP", "PL1P", "PL2P"), fields):
                    proposed[b] = max(proposed[b], threshold + 1 if a == "PLSP" else proposed[a])
                assert threshold < proposed["PL1P"] <= proposed["PL2P"] <= proposed["PL3P"] < 256
            for f, v in proposed.items():
                if bits:
                    assert -(1 << (bits - 1)) <= v < (1 << (bits - 1))
                    v %= 1 << bits
                if v != old[f]:
                    expected += 1
                    row[f] = v
        out = StringIO(newline="")
        writer = csv.DictWriter(out, fieldnames=reader.fieldnames, lineterminator="\r\n")
        writer.writeheader()
        writer.writerows(rows)
        result, touched = import_csv(result, None, table, out.getvalue())
        assert expected and len(touched) == expected and {c.column for c in touched} <= set(fields)
        changes[table] = touched
    assert len(source) == len(result) and directory(source) == directory(result)
    for table, start, end in directory(source)[1]:
        if table not in changes:
            assert source[start+4:end+4] == result[start+4:end+4], table
    return result, changes


def build_fb_free_draft(source):
    """Change only the five native draft-quota rows on the balanced candidate."""
    if sha256(source).hexdigest() != "2ca7374bccd72f015aeba2a0fea9216a77fc31026124ba3e335d6ab8e9642298":
        raise ValueError("Expected ModernProgressionBalanceTrial.db")
    plan={2:(4.4,0.0),3:(8.3,9.1),4:(4.4,5.6),12:(6.0,6.8),16:(8.3,9.9)}
    as_uint=lambda value:struct.unpack("<I",struct.pack("<f",value))[0]
    as_float=lambda value:struct.unpack("<f",struct.pack("<I",value))[0]
    reader=csv.DictReader(StringIO(export_csv(source,None,"DRPB")))
    rows=list(reader)
    assert {int(r["PPOS"]) for r in rows}==set(range(21))
    assert len(rows)==21 and abs(sum(as_float(int(r["PPER"])) for r in rows)-100)<1e-4
    applied=set()
    for row in rows:
        pos=int(row["PPOS"])
        if pos in plan:
            old,new=plan[pos]
            assert int(row["PPER"])==as_uint(old)
            row["PPER"]=as_uint(new)
            applied.add(pos)
            print(f"DRPB PPOS {pos}: {old:.1f}% -> {new:.1f}%")
    assert applied==plan.keys() and abs(sum(as_float(int(r["PPER"])) for r in rows)-100)<1e-4
    first,end=next((a,b) for name,a,b in directory(source)[1] if name=="DRPB")
    schema=read_table(source,first,end)
    kind,bit,width=schema.fields["PPER"]
    assert kind==4 and width==32 and bit%8==0 and not free_chain(source,schema,"DRPB")
    row_offset=first+40+16*len(schema.fields)+bit//8
    payload=bytearray(source)
    changes=[]
    touched=set(range(end,end+4))
    for row in rows:
        i=int(row["_row"])
        assert 0<=i<schema.used
        pos=int(row["PPOS"])
        if pos not in plan:
            continue
        at=row_offset+i*schema.size
        prior=int.from_bytes(source[at:at+4],"little")
        assert prior==as_uint(plan[pos][0])
        struct.pack_into("<I",payload,at,row["PPER"])
        touched.update(range(at,at+4))
        changes.append(CellChange(i,"PPER",prior,row["PPER"]))
    struct.pack_into("<I",payload,end,crc(payload[first+40:end]))
    result=bytes(payload)
    assert all(a==b or i in touched for i,(a,b) in enumerate(zip(source,result)))
    assert len(changes)==5 and {c.column for c in changes}=={"PPER"}
    assert len(source)==len(result) and directory(source)==directory(result)
    for table,start,end in directory(source)[1]:
        if table!="DRPB":
            assert source[start+4:end+4]==result[start+4:end+4],table
    readback=list(csv.DictReader(StringIO(export_csv(result,None,"DRPB"))))
    assert [(int(r["PPOS"]),int(r["PPER"])) for r in readback]==[(int(r["PPOS"]),int(r["PPER"])) for r in rows]
    return result,{"DRPB":changes}


WEEK18_BASELINE = "9ee733a015c751fccaf184e32e0edd526602a9351f1aee26f3bc8d10a3435721"


def build_week18_candidate(source, include_corners=False):
    """Hold the test archive fixed except for the selected PWRA cells."""
    if sha256(source).hexdigest() != WEEK18_BASELINE:
        raise ValueError("Expected the pinned pre-test StreamedData.db")
    plan = {(10, 4, tier, "PGTK"): (30, 31) for tier in range(6)}
    if include_corners:
        for level in (0, 1):
            for tier in (1, 2):
                old = 2 if (level, tier) == (0, 2) else 1
                for stat in ("PGCT", "PGTK"):
                    plan[(12, level, tier, stat)] = (old, old + 1)
    table = "PWRA"
    reader = csv.DictReader(StringIO(export_csv(source, None, table)))
    rows = list(reader)
    applied = set()
    for row in rows:
        key = tuple(int(row[field]) for field in ("PDRP", "PLEV", "PRGR"))
        for col in ("PGTK", "PGCT"):
            cell = (*key, col)
            if cell in plan:
                old, new = plan[cell]
                assert cell not in applied and int(row[col]) == old
                row[col] = str(new)
                applied.add(cell)
    assert applied == plan.keys()
    out = StringIO(newline="")
    writer = csv.DictWriter(out, fieldnames=reader.fieldnames, lineterminator="\r\n")
    writer.writeheader()
    writer.writerows(rows)
    result, touched = import_csv(source, None, table, out.getvalue())
    assert len(touched) == len(plan) and len(result) == len(source)
    assert directory(source) == directory(result)
    a, z = next((a, z) for tag, a, z in directory(source)[1] if tag == table)
    assert source[:a] == result[:a] and source[z+4:] == result[z+4:]
    readback = list(csv.DictReader(StringIO(export_csv(result, None, table))))
    values = lambda rs: [{k: v for k, v in r.items() if k != "_identity"} for r in rs]
    assert values(readback) == values(rows)
    return result, {table: touched}



OL_ROUTINE_BASELINE = "3e8216dea8ba00c7ba547533fb76a54d65c76fa04c45c41573b0f2e2ccc2e11e"


def build_ol_routine_gate(source):
    """Raise just the smallest OL positive-award threshold in the 82-89 band."""
    if sha256(source).hexdigest() != OL_ROUTINE_BASELINE:
        raise ValueError("Expected the pinned OLB/CB progression trial")
    table = "PLLO"
    reader = csv.DictReader(StringIO(export_csv(source, None, table)))
    rows = list(reader)
    checked = set()
    for row in rows:
        group, tier, phase = (int(row[k]) for k in ("PDRP", "PRGR", "PCPH"))
        if group not in (5, 6, 7) or tier != 1:
            continue
        key = (group, phase)
        assert key not in checked
        checked.add(key)
        cutoff, low, mid, top = (int(row[k]) for k in ("PLSP", "PL1P", "PL2P", "PL3P"))
        new_low = min(mid - 1, (170 * low + 50) // 100)
        assert cutoff < low < new_low < mid < top
        row["PL1P"] = str(new_low)
    assert checked == {(g, h) for g in (5, 6, 7) for h in (0, 1, 2)}
    out = StringIO(newline="")
    writer = csv.DictWriter(out, fieldnames=reader.fieldnames, lineterminator="\r\n")
    writer.writeheader()
    writer.writerows(rows)
    result, touched = import_csv(source, None, table, out.getvalue())
    assert len(touched) == 9 and {x.column for x in touched} == {"PL1P"}
    assert directory(source) == directory(result) and len(source) == len(result)
    a, z = next((a, z) for tag, a, z in directory(source)[1] if tag == table)
    assert source[:a] == result[:a] and source[z+4:] == result[z+4:]
    readback = list(csv.DictReader(StringIO(export_csv(result, None, table))))
    values = lambda records: [{k: v for k, v in r.items() if k != "_identity"} for r in records]
    assert values(readback) == values(rows)
    return result, {table: touched}



FIXED_TRIAL_BASE = "5f7ce0a54be4d63da4306e4ddf6ad3d9448f4b132cccad7981c7fb95882a6397"
FIXED_PP={0:(20,32,43),1:(9,15,20),3:(14,19,24),4:(12,17,21),
 5:(19,25,29),6:(19,26,32),7:(18,25,31),8:(8,11,15),9:(7,10,13),
 10:(8,11,15),11:(9,13,18),12:(6,9,11),13:(6,8,11),14:(5,8,13),
 15:(11,15,19),16:(33,37,41)}
FIXED_PRIMARY={0:('PTHA','PAWR'),1:('PCAR','PBTK'),3:('PCTH','PAWR'),4:('PCTH','PRBK'),
5:('PPBK','PRBK'),6:('PRBK','PPBK'),7:('PPBK','PRBK'),8:('PTAK','PAWR'),9:('PTAK','PAWR'),
10:('PTAK','PCTH'),11:('PTAK','PAWR'),12:('PAWR','PCTH'),13:('PAWR','PTAK'),14:('PTAK','PAWR'),
15:('PKAC','PAWR'),16:('PAWR','PKAC')}
def fixed_positive_rewards(w):
    out={k:r.copy() for k,r in w.items()}
    for (g,l,q),b in out.items():
        if g not in FIXED_PRIMARY or l>2:continue
        f,h=FIXED_PRIMARY[g]
        if q==1 and l in (1,2) and g in (0,1,3,4,5,6,7):
            b['PAWR']=0
        if q==1 and l==0:
            if g in (5,6,7):b['PAWR']=min(b['PAWR'],3)
            if g not in (15,16):
                b[f]=max(2,b[f])
                b[h]=max(1,b[h])
        if q==0 and l==0 and g not in (15,16):
            b[f]=max(3,b[f])+1
            b[h]=max(2,b[h])
        if q==0 and l==2 and g in (0,1,3,4,5,6,7):
            b['PAWR']=0
    return out


FIXED_DEV = dict(zip(
    "PGAW PGCT PGCA PGTA PGKA PGBT PGTK PGPB PGRB PGKR PGSA".split(),
    "PAWR PCTH PCAR PTHA PKAC PBTK PTAK PPBK PRBK PKRT PSTA".split(),
))


def build_fixed_cutoff_trial(source):
    """Standardize positive cutoffs and apply the screened, narrower rewards."""
    if sha256(source).hexdigest() != FIXED_TRIAL_BASE:
        raise ValueError("Expected SIM-014 (OL routine gate) source")
    result, changes = source, {}
    for table, keys in (
        ("PLLO", ("PDRP", "PRGR", "PCPH")),
        ("PWRA", ("PDRP", "PLEV", "PRGR")),
    ):
        reader = csv.DictReader(StringIO(export_csv(result, None, table)))
        rows = list(reader)
        key = lambda row: tuple(int(row[k]) for k in keys)
        if table == "PLLO":
            for row in rows:
                group, _, _ = key(row)
                if group in FIXED_PP:
                    low, mid, top = FIXED_PP[group]
                    assert int(row["PLSP"]) < low < mid < top
                    row.update(PL1P=str(low), PL2P=str(mid), PL3P=str(top))
            allowed = {"PL1P", "PL2P", "PL3P"}
        else:
            before = {key(row): {f: (int(row[k]) ^ 16) - 16
                                  for k, f in FIXED_DEV.items()} for row in rows}
            after = fixed_positive_rewards(before)
            for row in rows:
                group, level, _ = k = key(row)
                assert (group in FIXED_PP and level < 3) or after[k] == before[k]
                for col, field in FIXED_DEV.items():
                    n = after[k][field]
                    assert -16 <= n < 16
                    row[col] = str(n & 31)
            allowed = set(FIXED_DEV)
        out = StringIO(newline="")
        writer = csv.DictWriter(out, fieldnames=reader.fieldnames, lineterminator="\r\n")
        writer.writeheader()
        writer.writerows(rows)
        prior = result
        result, touched = import_csv(result, None, table, out.getvalue())
        assert touched and {c.column for c in touched} <= allowed
        assert directory(prior) == directory(result) and len(prior) == len(result)
        a, z = next((a, z) for tag, a, z in directory(result)[1] if tag == table)
        assert prior[:a] == result[:a] and prior[z+4:] == result[z+4:]
        readback = list(csv.DictReader(StringIO(export_csv(result, None, table))))
        strip = lambda records: [{k: v for k, v in row.items() if k != "_identity"}
                                 for row in records]
        assert strip(readback) == strip(rows)
        changes[table] = touched
    return result, changes



def build_ol_award_trial(source):
    """Reduce only low/mid OL awareness awards at 82-89 OVR."""
    if sha256(source).hexdigest() != FIXED_TRIAL_BASE:
        raise ValueError("Expected SIM-014 (OL routine gate) source")
    table = "PWRA"
    reader = csv.DictReader(StringIO(export_csv(source, None, table)))
    rows = list(reader)
    edited = set()
    for row in rows:
        group, level, tier = (int(row[k]) for k in ("PDRP", "PLEV", "PRGR"))
        if group in (5, 6, 7) and level in (1, 2) and tier == 1:
            assert row["PGAW"] == "3" and (group, level) not in edited
            row["PGAW"] = "1"
            edited.add((group, level))
    assert edited == {(g, l) for g in (5, 6, 7) for l in (1, 2)}
    out = StringIO(newline="")
    writer = csv.DictWriter(out, fieldnames=reader.fieldnames, lineterminator="\r\n")
    writer.writeheader()
    writer.writerows(rows)
    result, touched = import_csv(source, None, table, out.getvalue())
    assert len(touched) == 6 and {c.column for c in touched} == {"PGAW"}
    assert directory(source) == directory(result) and len(source) == len(result)
    a, z = next((a, z) for tag, a, z in directory(source)[1] if tag == table)
    assert source[:a] == result[:a] and source[z+4:] == result[z+4:]
    readback = list(csv.DictReader(StringIO(export_csv(result, None, table))))
    strip = lambda records: [{k: v for k, v in row.items() if k != "_identity"}
                             for row in records]
    assert strip(readback) == strip(rows)
    return result, {table: touched}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("source", type=Path)
    ap.add_argument("--output", type=Path)
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--ol-packages", action="store_true", help="refine the first modern trial")
    mode.add_argument("--secondary", action="store_true", help="build the offline-tested secondary trial")
    mode.add_argument("--qb-rewards", action="store_true", help="build the isolated QB reward trial")
    mode.add_argument("--cb-draft", action="store_true", help="build the isolated CB draft trial")
    mode.add_argument("--progression-balance", action="store_true", help="build the progression-only balance trial")
    mode.add_argument("--fullback-draft", action="store_true", help="apply the zero-FB quota distribution to the pinned balance candidate")
    mode.add_argument("--olb-loss", action="store_true", help="isolated OLB tackle-loss candidate")
    mode.add_argument("--olb-cb-trial", action="store_true", help="OLB loss and selective CB positive awards")
    mode.add_argument("--ol-routine-gate", action="store_true", help="raise the lowest 82-89 OL award threshold")
    mode.add_argument("--fixed-cutoff-trial", action="store_true", help="build the fixed-cutoff and diminishing-reward test candidate")
    mode.add_argument("--ol-award-trial", action="store_true", help="reduce low/mid 82-89 OL awareness awards only")
    args = ap.parse_args()
    if args.ol_award_trial:
        builder = build_ol_award_trial
    elif args.fixed_cutoff_trial:
        builder = build_fixed_cutoff_trial
    elif args.ol_routine_gate:
        builder = build_ol_routine_gate
    elif args.olb_loss or args.olb_cb_trial:
        builder = lambda source: build_week18_candidate(source, args.olb_cb_trial)
    elif args.fullback_draft:
        builder = build_fb_free_draft
    elif args.progression_balance:
        builder = build_progression_balance
    elif args.qb_rewards or args.cb_draft:
        builder = lambda source: refine_db_trial(source, corner_draft=args.cb_draft)
    else:
        builder = build_secondary if args.secondary else build_ol_packages if args.ol_packages else build
    result, changes = builder(args.source.read_bytes())
    for table, entries in changes.items():
        print(table, len(entries), "changed fields")
    print("Candidate SHA256:", sha256(result).hexdigest())
    if args.output:
        target = args.output.resolve()
        approved = (ROOT / "Franchise/Player Progression/Native Research/Evidence Data").resolve()
        if not target.is_relative_to(approved) or target.suffix != ".db":
            raise ValueError("Output must be a new .db in Progression/Evidence Data")
        with target.open("xb") as file:
            file.write(result)
        assert target.read_bytes() == result


if __name__ == "__main__":
    main()
