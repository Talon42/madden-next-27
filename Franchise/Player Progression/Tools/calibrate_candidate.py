"""Build the first joint draft/progression candidate from the pinned stock stream DB.

Read-only unless --output is given. Does not edit an installed game or stage a release.
"""
import argparse
import csv
import hashlib
from io import StringIO
from pathlib import Path
import sys
from collections import defaultdict

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "Database" / "Tools"), str(ROOT / "Rosters")]
from table_codec import export_csv, import_csv, read
from db_reader import directory

STOCK = "7f4d8f547df2ff494a1cf0d5cf6c9b422d0acbe5acfdf956759d794dae177c2b"
POSITIONS = "QB HB FB WR TE T G C DE DT OLB MLB CB FS SS K P".split()
FIELDS = "PSTR PAGI PSPD PACC PAWR PCTH PCAR PTHP PTHA PKPR PKAC PBTK PTAK PPBK PRBK PINJ PSTA PTGH PJMP PKRT".split()
# Raw stock range displacement. Physical/role-specific priors, not OVR edits.
# Candidate strength is constrained by the positional career sensitivity fit.
DRAFT = [
    {"PSTR":4,"PAGI":4,"PSPD":5,"PACC":12,"PAWR":-7,"PTHP":3,"PTHA":1,"PBTK":10},
    {"PSTR":6,"PAGI":2,"PSPD":4,"PACC":3,"PAWR":-2,"PCAR":1,"PBTK":-2,"PPBK":4},
    {"PSTR":3,"PAGI":4,"PSPD":2,"PACC":3,"PAWR":-3,"PCTH":6,"PCAR":3,"PBTK":-2,"PRBK":-1},
    {"PSTR":7,"PAGI":2,"PSPD":2,"PACC":3,"PAWR":-2,"PCTH":-1,"PBTK":6,"PJMP":3},
    {"PSTR":2,"PAGI":3,"PSPD":6,"PACC":6,"PAWR":-1,"PCTH":4,"PBTK":1,"PPBK":-1,"PRBK":-2},
    {"PSTR":-1,"PAGI":6,"PSPD":17,"PACC":4,"PAWR":8,"PPBK":2,"PRBK":3},
    {"PAGI":7,"PSPD":10,"PAWR":6},
    {"PAGI":9,"PSPD":14,"PACC":3,"PAWR":6,"PRBK":2},
    {"PSTR":2,"PAGI":4,"PSPD":3,"PACC":6},
    {"PSTR":2,"PAGI":2,"PSPD":2,"PACC":5,"PAWR":-1,"PTAK":-3},
    {"PSTR":1,"PAGI":2,"PSPD":3,"PACC":3,"PAWR":-1,"PCTH":3},
    {"PSTR":-1,"PAGI":3,"PSPD":4,"PACC":2,"PAWR":1},
    {"PSTR":4,"PAGI":1,"PSPD":2,"PACC":4,"PAWR":-1,"PCTH":1,"PJMP":2},
    {"PSTR":2,"PAGI":1,"PSPD":2,"PACC":3,"PAWR":-1,"PCTH":2,"PTAK":-1,"PJMP":2},
    {"PSTR":2,"PAGI":2,"PSPD":2,"PACC":2,"PAWR":-1,"PCTH":1,"PTAK":-2,"PJMP":3},
    {"PAWR":-2,"PKPR":3,"PKAC":1},
    {"PAWR":-2,"PKPR":1,"PKAC":1},
]
# Positive threshold multipliers by low (<76) and upper (>=76) tier.
# T is handled separately: 18/21/24 is too high for the observed starter median 12.
THRESHOLDS = [(.8,.9),(1.22,.88),(.95,.88),(1.18,1),(.8,1),(.6,.8),(.8,.9),(.75,.9),
              (1.22,1.12),(1.22,1),(1.20,1.10),(1.22,1),(1.10,.85),(1.20,.85),(1.10,1),(.8,1.12),(1.20,1.20)]


def translated_bounds(rows, delta):
    # Preserve ordered nonempty ranges, gaps and weights. Translate normally;
    # gently compress at 0/99 rather than wrap or collapse an entire band.
    limits = sorted({int(r["SPAM"]) for r in rows} | {int(r["SPAA"])+1 for r in rows})
    m = {v: min(100 - (len(limits)-1-i), max(i, v+delta)) for i,v in enumerate(limits)}
    for r in rows:
        low, high = int(r["SPAM"]), int(r["SPAA"])
        r["SPAM"], r["SPAA"] = m[low], m[high+1]-1
        assert 0 <= r["SPAM"] <= r["SPAA"] <= 99


def build(source):
    if hashlib.sha256(source).hexdigest() != STOCK:
        raise ValueError("Expected the pinned unmodified stock progression StreamedData.db")
    result = source
    csvs = {}
    for table in ("SPAD", "PLLO", "PWRA"):
        rows = list(csv.DictReader(StringIO(export_csv(source,None,table))))
        if table == "SPAD":
            groups=defaultdict(list)
            for r in rows:
                g,i=int(r["PDRP"]),int(r["SPAI"])
                if 0<=g<17 and 30<=i<=49 and FIELDS[i-30] in DRAFT[g]:
                    groups[g,i].append(r)
            for (g,i),selected in groups.items():
                translated_bounds(selected,DRAFT[g][FIELDS[i-30]])
        elif table == "PLLO":
            for r in rows:
                g,t,phase=int(r["PDRP"]),int(r["PRGR"]),int(r["PCPH"])
                factor=THRESHOLDS[g][0 if t>=3 else 1]
                # Preserve elite scarcity: don't ease 90+ thresholds; cap increases.
                if t==0:factor=min(1.15,max(1.,factor))
                if factor==1:continue
                old=[int(r[k]) for k in ("PL1P","PL2P","PL3P")]
                factors=(.60,.67,.75) if g==5 and t>=3 else (.80,.88,.92) if g==5 and t in (1,2) else (factor,)*3
                new=[]
                for i,(v,f) in enumerate(zip(old,factors)):
                    floor=int(r["PLSP"])+1 if i==0 else new[-1]+int(old[i]>old[i-1])
                    new.append(max(floor,int(v*f+.5)))
                for k,v in zip(("PL1P","PL2P","PL3P"),new):r[k]=v
        else:
            # Bound unusually large positive awareness spikes. Leave every other
            # package field, the negative level, and zero-award behavior unchanged.
            for r in rows:
                l=int(r["PLEV"]);v=int(r["PGAW"])
                if l in (0,1,2) and 0<v<16:r["PGAW"]=min(v,(8,6,4)[l])
        f=StringIO(newline="");w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows);csvs[table]=f.getvalue()
        result,delta=import_csv(result,None,table,csvs[table]); print(table,len(delta),"cells changed")
    oldloc=directory(source)[1];newloc=directory(result)[1]
    assert len(source)==len(result) and oldloc==newloc
    for name,a,b in oldloc:
        if name not in csvs:assert source[a+4:b+4]==result[a+4:b+4],name
    for table,allowed in {"SPAD":{"SPAM","SPAA"},"PLLO":{"PL1P","PL2P","PL3P"},"PWRA":{"PGAW"}}.items():
        orig=read(source,None,table);new=read(result,None,table);assert orig.columns==new.columns
        for before,after in zip(orig.rows,new.rows,strict=True):
            assert all(before[k]==after[k] for k in before if k not in allowed)
    return result,csvs


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("source",type=Path);ap.add_argument("--output",type=Path)
    a=ap.parse_args();result,_=build(a.source.read_bytes());print("Candidate SHA256",hashlib.sha256(result).hexdigest())
    if a.output:
        target=a.output.resolve();assert target.is_relative_to(ROOT.parent) and target.suffix==".db"
        with target.open("xb") as f:f.write(result)


if __name__=="__main__":main()
