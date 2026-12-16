"""Aggregate negotiation evidence only. Read saves without writing game data."""
from collections import defaultdict
from statistics import median, correlation
from audit_budget import records
from inventory import ROOT, GROUPS, POSITIONS
from pathlib import Path
import csv

OUT = Path(__file__).resolve().parent
roles = ["HC", "OC", "DC", "ST"]
def save(name):
    return (ROOT / "Saves/Saved" / (name + ".fra")).read_bytes()

def report(name, header, rows):
    with (OUT / (name+".csv")).open("w",newline="",encoding="utf-8") as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow(header.split())
        w.writerows(rows)

def bands(db):
    return {r["COPS"]:r for r in records(db,"SACP")}

def keyed(db,table):
    rows=records(db,table)
    mapped={(r["CCID"],r["COPS"]):r for r in rows}
    assert len(rows)==len(mapped)
    return mapped

def pos(r):
    return next(i for i,g in enumerate(GROUPS) if r["PPOS"] in g)

def within(rows,fields):
    groups=defaultdict(list)
    for r in rows:
        groups[tuple(r[f] for f in fields)].append(r)
    residuals=[]
    for group in groups.values():
        if len(group)<2:
            continue
        for r in group:
            residuals.append([r[k]-sum(t[k] for t in group)/len(group)
                              for k in ("AAV","POVR","PIMP","PMOR","PAGE","PYRP")])
    y,*xs=zip(*residuals)
    return [len(y)]+[round(correlation(y,x),3) if len(set(x))>1 else "" for x in xs]

def main():
    opening,second,first,late=map(save,["SalaryTest","SalaryTest2","SalaryEndY1","SalaryEndY2"])
    summaries=[]
    for scenario,z in (("Y1",first),("Y2",late)):
        expect=keyed(z,"OSCE")
        market={r["CCID"]:r for r in records(z,"OWSC")}
        offers=keyed(z,"OCSS")
        assert set(expect)=={(i,j) for i in market for j in range(4)}
        for key,r in offers.items():
            e=expect[key]
            m=market[key[0]]
            assert (r["CSAL"],r["CCLN"])==(e["CESL"],e["CECL"])==(m["CSAL"],m["CCLN"])
            assert r["TGID"]==m["SCOT"]
        print(scenario,"matched team records",len(offers))
        for j,role in enumerate(roles):
            band=bands(z)[j]
            entries=[e for (i,k),e in expect.items() if k==j]
            free=[e["CESL"] for e in entries if market[e["CCID"]]["SCOT"]==1023]
            allpay=[r["CESL"] for r in entries]
            assert {r["CECL"] for r in entries}=={3 if j==0 else 2}
            summaries.append([scenario,role,band["SMID"],band["SIDO"],band["SMAD"],
                entries[0]["CECL"],len(allpay),min(allpay),median(allpay),max(allpay),
                len(free),len(set(free)),min(free),median(free),max(free)])
        print(scenario,"HC correlations",[(f,round(correlation([r[f] for r in market.values()],
            [expect[i,0]["CESL"] for i in market]),3)) for f in ("CMOT","CCHM","CKNW","CETH","CAGE")])
    report("CoachMarkets","snapshot role min_usd initial_usd max_usd years candidates low_raw median_raw high_raw unassigned distinct_unassigned unassigned_min_raw unassigned_median_raw unassigned_max_raw",summaries)
    def grid(z):
        return {(r["PDRP"],r["SRRI"]):r for r in records(z,"SADP")}
    initial,one,two=map(grid,[opening,first,late])
    for f in ("SMID","SMAD","SIDO","SBID"):
        assert all(abs(two[k][f]-r[f]*1.01)<2 for k,r in one.items())
    print("initial below min",sum(r["SIDO"]<r["SMID"] for r in initial.values()))
    report("PlayerBands","group positions tier minimum_usd initial_usd maximum_usd bonus_usd",
        [[i,"/".join(POSITIONS[p] for p in GROUPS[i]),tier]+
        [r[f] for f in ("SMID","SIDO","SMAD","SBID")] for (i,tier),r in initial.items()])
    vets=[r for r in records(second,"PLAY") if r["TGID"]<32 and r["PYRP"]>0
          and r["PCON"]==r["PCYL"] and r["PCON"]>0]
    for r in vets:
        r.update(AAV=r["PTSA"]/r["PCON"],group=pos(r),band=r["POVR"]//5)
    market=grid(second)
    print("Above top band",sum(r["AAV"]*10000>market[r["group"],9]["SMAD"] for r in vets))
    report("SalarySignals","grouping players OVR importance morale age experience",
        [["+".join(keys) or "all",*within(vets,keys)] for keys in
         [[],["group"],["group","band"],["group","POVR"]]])
    print("player negotiations",[(name,sum(len(records(save(name),k)) for k in
         ("FAPL","RFPL","PLRS","DROS","SIOF"))) for name in
         ("SalaryTest","SalaryTest2","SalaryTestOS1","SalaryEndY1","SalaryEndY2")])

if __name__=="__main__":
    main()
