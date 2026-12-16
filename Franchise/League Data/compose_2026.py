"""Compose 2026 league-data edits against exact Madden Next 27 test archives."""
import argparse
from collections import Counter
import csv
from hashlib import sha256
import json
from pathlib import Path
from struct import pack_into
import sys

PINNED = {
    "DB_TEMPLATES.dat": "2f58dcbbd1654020e97b1afffd485f187aad7d5e3e1ad7a16b4fef8d5e7da4f6",
    "DB_TEAMS.dat": "3e6b0e155e3dba33f09d8ec86b6c40e78c50513be58df7e33ffd2fd5c3fe19f3",
    "StreamedData.db": "db8e2a6d46b0913062811a5bd616979c6a5de946e1fcae5b0c933ac249d5ad77",
}
TABLES = {"TEAM", "COCH", "STAD", "CITY", "OWCI", "CTLC", "CTLG"}
TAG = {"OAK": "LV", "SD": "LAC", "STL": "LAR"}
def digest(b):
    return sha256(b).hexdigest()
def csv_rows(p):
    with p.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def data(b):
    return {n: read_table(b,s,e) for n,s,e in directory(b)[1] if n in TABLES}

def identity(tables, stage):
    td=tables.get("TEAM",[])
    dataset={r["team_key"]:r for r in csv_rows(stage/"Teams/Identity/teams-2026.csv")}
    assert len(dataset)==32
    edits={}
    for idx,r in enumerate(td):
        # The first two representations use original team IDs 1..32.
        # Require both a current NFL ID and the exact expected nickname/legacy alias.
        if not (1 <= r["TGID"] <= 32 and r["TGID"]==r["TOID"]):
            continue
        key=TAG.get(r["TSNA"],r["TSNA"])
        if key not in dataset:
            raise ValueError(f"Unmapped active TEAM: {r['TSNA']}")
        row=dataset[key]
        expected={row["nickname"],"Redskins"} if key=="WAS" else {row["nickname"]}
        if r["TDNA"] not in expected:
            raise ValueError(f"Unanticipated active TEAM: {key} {r['TDNA']}")
        changed={"TLNA":row["brand_location"],"TDNA":row["nickname"]}
        if key=="WAS":
            changed["TMNC"]="Commanders"
        # TSNA stays a legacy lookup key in this pass.
        changed={f:v for f,v in changed.items() if r[f]!=v}
        if changed: edits[idx]=changed
    result={"TEAM":edits}
    # The streamed frontend has two named logo lookups. Preserve each resource
    # number and any historical lookups (e.g. "All Redskins" or "91 Redskins").
    for table, field in (("CTLC","TDNA"),("CTLG","CTDN")):
        if table not in tables: continue
        exact=[i for i,r in enumerate(tables[table]) if r[field]=="Redskins"]
        assert len(exact)==1, (table, exact)
        result[table]={exact[0]:{field:"Commanders"}}
    return result

def overlay(*plans):
    result={}
    for plan in plans:
        for tab, rows in plan.items():
            for i, fields in rows.items():
                row=result.setdefault(tab,{}).setdefault(i,{})
                clash=row.keys() & fields.keys()
                if clash: raise ValueError(f"Overlapping contribution {tab}[{i}] {clash}")
                row.update(fields)
    return result

def patch(b, scope, stage, modules, history):
    tabs=data(b)
    tables={n:list(t.records(b,t.fields)) for n,t in tabs.items()}
    contrib=[identity(tables,stage)]
    if modules and "COCH" in tables: contrib.append(modules["coach"].plan(tables,stage))
    if modules and scope=="DB_TEMPLATES.dat:5": contrib.append(modules["market"].plan(tables,stage))
    return apply(b,scope,history,overlay(*contrib))

def apply(b,scope,history,changes):
    tabs=data(b)
    tables={n:list(t.records(b,t.fields)) for n,t in tabs.items()}
    out=bytearray(b)
    for name, indices in changes.items():
        if not indices: continue
        tab=tabs[name]
        row0=tab.start+40+16*len(tab.fields)
        for index, fields in indices.items():
            if not 0<=index<tab.used: raise ValueError((name,index))
            off=row0+tab.size*index
            val=int.from_bytes(out[off:off+tab.size],"little")
            for field,new in fields.items():
                old=tables[name][index][field]
                if old==new: continue
                kind,bit,width=tab.fields[field]
                if kind==0:
                    encoded=new.encode("latin1")
                    if not len(encoded)<width//8: raise ValueError((field,new,width))
                    encoded=int.from_bytes(encoded,"little")
                else: encoded=int(new)
                if not 0<=encoded<1<<width: raise ValueError((field,new,width))
                mask=((1<<width)-1)<<bit
                val=(val&~mask)|(encoded<<bit)
                tables[name][index][field]=new
                history.append(dict(scope=scope,table=name,row=index,field=field,old=old,new=new))
            out[off:off+tab.size]=val.to_bytes(tab.size,"little")
        pack_into("<I",out,tab.end,crc(out[tab.start+40:tab.end]))
    out=bytes(out)
    after=data(out)
    assert all(list(after[n].records(out,t.fields))==tables[n] for n,t in tabs.items())
    # Compare every unrelated table, including its own header and payload CRCs.
    for n,s,e in directory(b)[1]:
        if not changes.get(n):
            assert b[s+4:e+4]==out[s+4:e+4], (scope,n)
    return out

def main():
    ap=argparse.ArgumentParser()
    for n in ("repo","install","stage","out"): ap.add_argument(n,type=Path)
    ap.add_argument("--identity-only",action="store_true")
    a=ap.parse_args()
    sys.path.insert(0,str(a.repo/"Rosters"))
    global read_table, directory, archive_layout, crc
    from db_reader import read_table, directory, archive_layout, crc
    from current_roster import verify_pair
    d=a.install/"data0"
    incoming={n:(d/n).read_bytes() for n in PINNED}
    if {n:digest(b) for n,b in incoming.items()}!=PINNED:
        raise ValueError("Live archive drift; refresh mapping and pins before composing")
    mods={}
    if not a.identity_only:
        franchise=Path(__file__).resolve().parent.parent
        sys.path[:0]=[str(franchise/"Coaches"),str(franchise/"Stadiums")]
        import coach_plan, plan_venues
        mods={"coach":coach_plan,"market":plan_venues}
    res={}; hist=[]
    for n,b in incoming.items():
        if n=="StreamedData.db":
            res[n]=patch(b,n,a.stage,mods,hist); continue
        out=bytearray(b)
        for i,(_,s,l) in enumerate(archive_layout(b)[1]):
            if (n=="DB_TEMPLATES.dat" and i==5) or (n=="DB_TEAMS.dat" and i<32):
                part=patch(b[s:s+l],f"{n}:{i}",a.stage,mods,hist)
                assert len(part)==l
                out[s:s+l]=part
            else:
                assert b[s:s+l]==out[s:s+l]
        res[n]=bytes(out)
    new_roster,*_=verify_pair((res["DB_TEMPLATES.dat"],res["DB_TEAMS.dat"]))
    prev,*_=verify_pair((incoming["DB_TEMPLATES.dat"],incoming["DB_TEAMS.dat"]))
    oldtables={n:(s,e) for n,s,e in directory(prev)[1]}
    newtables={n:(s,e) for n,s,e in directory(new_roster)[1]}
    for n in ("PLAY","DCHT"):
        s,e=oldtables[n]; s1,e1=newtables[n]
        assert prev[s+4:e+4]==new_roster[s1+4:e1+4]
    # Guard global cross-format home market references where they were not explicitly changed.
    changed=Counter((x["table"],x["field"]) for x in hist)
    assert changed["TEAM","TDNA"]==3
    assert changed["TEAM","TLNA"]==9
    a.out.mkdir(parents=True,exist_ok=False)
    for n,b in res.items(): (a.out/n).write_bytes(b)
    (a.out/"MaddenNext27.ros").write_bytes(new_roster)
    (a.out/"receipt.json").write_text(json.dumps({"before":PINNED,
        "after":{n:digest(b) for n,b in res.items()},
        "roster_sha256":digest(new_roster),
        "source_hashes":{str(p.relative_to(a.stage)):digest(p.read_bytes()) for p in sorted(a.stage.rglob("*.csv"))},
        "changes":hist},indent=2),encoding="utf-8")
    for (t,f),i in sorted(changed.items()): print(t,f,i)
    print("Archive readback, unchanged tables and roster consistency passed")
if __name__=="__main__": main()
