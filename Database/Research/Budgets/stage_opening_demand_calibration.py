"""Build the opening demand calibration trial. Never writes to the game."""
import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

if (Path(__file__).resolve().parents[3] / 'Rosters').is_dir():
    sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'Rosters'))
from build_roster import archive, member, records, unpack
from db_reader import need
from stage_miami_cap_probe import edit_table

NORMAL = "1c76883382b761511fc9e752b8bd1b378da08308617a8dbf3d2d576fd20d34fd"
SALARY1 = "9e17b9f3b35266229539e64cb857ca33ad318d8fd5cda6e9839ff9f7413ff242"
CEILING = 55_000_000
GROUPS = (
    ("QB", (0,)), ("HB", (1,)), ("FB", (2,)), ("WR", (3,)),
    ("TE", (4,)), ("OT", (5,9)), ("OG", (6,8)), ("C", (7,)),
    ("DE", (10,11)), ("DT", (12,)), ("OLB", (13,15)), ("MLB", (14,)),
    ("CB", (16,)), ("FS", (17,)), ("SS", (18,)), ("K", (19,)), ("P", (20,)),
)
# SIDO in $M for native tiers 5–9. Roster salary by OVR is a reference,
# not a lookup for the engine's exact tier or final ask. Sparse upper
# groups use judgment and do not extrapolate from one player.
CURVES = {
    0: (2.6,5.5,11,25,39), 1: (1.8,3.2,5,8.5,12),
    3: (2.2,4.2,8,15,25), 4: (2,4,6,8,10),
    5: (3.5,5,10,16,22), 6: (2,3.8,6.5,10,15), 7: (2,3.3,5,8,12),
    8: (2.4,4,7.5,13,20), 9: (2.2,3.8,6.5,11,17),
    10: (1.7,2.7,4.5,7,11), 11: (2.1,3.6,6.5,9.2,13),
    12: (2.4,4,6.5,11,17), 13: (1.8,3,4.5,8,13),
    14: (1.8,2.8,4.5,7.5,12),
}
def sha(b):
    return sha256(b).hexdigest()

def edit(r):
    g,t = r["PDRP"],r["SRRI"]
    if g not in CURVES or t < 5:
        return {}
    base = max(r["SMID"],r["SIDO"],round(CURVES[g][t-5]*1_000_000))
    ceiling = min(CEILING,max(r["SMAD"],round(base*1.35/100_000)*100_000))
    bonus_pct = (15,20,24,28,32) if g == 0 else (14,17,21,25,28)
    bonus = max(r["SBID"],round(base*bonus_pct[t-5]/1_000_000)*10_000)
    need(r["SMID"]<=base<=ceiling and bonus<=base,"Band out of range")
    return dict(SIDO=base,SBID=bonus,SMAD=ceiling)

def patch(db):
    orig=records(db,"SADP")
    need(len(orig)==170 and {(r["PDRP"],r["SRRI"]) for r in orig}==
         {(g,t) for g in range(17) for t in range(10)},"Unexpected demand grid")
    rules=records(db,"SLRI")
    need(len(rules)==1 and rules[0]["SCAD"]==301_200_000 and
         rules[0]["SMAD"]==14_000_000,"Unexpected opening cap/ceiling")
    after=edit_table(edit_table(db,"SADP",edit),"SLRI",lambda _:{"SMAD":CEILING})
    allowed=bytearray(db)
    for k in ("SADP","SLRI"):
        table=unpack(db)[k]
        pos=table.start+40+16*len(table.fields)
        allowed[pos:pos+table.used*table.size]=after[pos:pos+table.used*table.size]
        allowed[table.end:table.end+4]=after[table.end:table.end+4]
    need(after==allowed,"Unexpected write outside approved rows/CRCs")
    rows=[]
    actual=records(after,"SADP")
    need(actual==[r|edit(r) for r in orig] and
         records(after,"SLRI")==[rules[0]|{"SMAD":CEILING}],"Field readback mismatch")
    for g in CURVES:
        upper=sorted((r for r in actual if r["PDRP"]==g and r["SRRI"]>=5),key=lambda r:r["SRRI"])
        for k in ("SIDO","SBID","SMAD"):
            v=[r[k] for r in upper]
            need(v==sorted(v),"Decreasing upper demand curve")
    for r,s in zip(orig,actual,strict=True):
        if r!=s:
            rows.append(dict(group=GROUPS[r["PDRP"]][0],tier=r["SRRI"],
                     **{prefix+k:d[k] for prefix,d in (("before_",r),("after_",s))
                        for k in ("SIDO","SBID","SMAD")}))
    return after,rows

def market(b):
    p=records(b,"PLAY")
    rows=[]
    for name,group in GROUPS:
        for lo in range(50,100,5):
            cohort=[x for x in p if x["TGID"]<32 and x["PCON"] and x["PPOS"] in group
                    and lo<=x["POVR"]<lo+5]
            samples=[x["PTSA"]*10000/x["PCON"] for x in cohort]
            rows.append(dict(group=name,ovr_low=lo,ovr_high=lo+4,n=len(cohort),
                             signed_median_apy=round(median(samples)) if samples else ""))
    return rows

def write_csv(p,rows):
    with p.open("x",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

def run(normal,save,out):
    b,s=normal.read_bytes(),save.read_bytes()
    need((sha(b),sha(s))==(NORMAL,SALARY1),"Input hash differs")
    y=records(member(b,9),"SAYR")
    need(len(y)==30 and {(r["SCIP"],r["SLIP"]) for r in y}=={(8,8)},
         "Annual inflation differs")
    one,rows=patch(member(b,3))
    two,other_rows=patch(member(b,6))
    need(rows==other_rows,"Archive copies disagree on the demand edit")
    control,save_rows=patch(s)
    need(save_rows==rows,"Opening save does not match the template inputs")
    # All other archive members are verified byte-exact by archive().
    payload=archive(b,{3:one,6:two})
    need(member(payload,3)==one and member(payload,6)==two,"Archive readback")
    out.mkdir(parents=True,exist_ok=False)
    files={"Trial-DB_TEMPLATES.dat":payload,"DemandCalY1.fra":control}
    for fname,blob in files.items():
        path=out/fname
        path.write_bytes(blob)
        need(path.read_bytes()==blob,"Disk readback")
    write_csv(out/"demand-diff.csv",rows)
    write_csv(out/"roster-market.csv",market(s))
    result=dict(normal=NORMAL,control=SALARY1,changed_bands_per_copy=len(rows),
                cap=301_200_000,annual_offer_ceiling=CEILING,cap_growth=8,
                demand_growth=8,**{n:sha(d) for n,d in files.items()})
    (out/"receipt.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(result,indent=2))

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("normal","save","output"):
        parser.add_argument(name,type=Path)
    args=parser.parse_args()
    run(args.normal,args.save,args.output)
