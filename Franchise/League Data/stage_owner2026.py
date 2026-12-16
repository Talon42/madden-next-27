"""Stage Owner Mode data against the already composed, pinned 2026 build."""
import argparse
import csv
import json
from pathlib import Path
from collections import Counter
import sys

INPUTS={
 "DB_TEMPLATES.dat":"889a4d4c386ad292a24c0a076859a1f776c920c4fdabc48400e6b5cad096b53e",
 "DB_TEAMS.dat":"c7bf167615b5d3fcce0983b97747eb91554539bdfd32d7e0c36acc65fe76a38d",
 "StreamedData.db":"b7896bfb934a2322caddf96a4edb4b73316cb05e4f84b0b8eea43a701bde4654",
}
def table_rows(b):
    return {n:list(t.records(b,t.fields)) for n,t in core.data(b).items()}
def main():
    p=argparse.ArgumentParser()
    for k in ('repo','game','inputs','out'):p.add_argument(k,type=Path)
    a=p.parse_args()
    sys.path.insert(0,str(a.repo/"Rosters"))
    global core
    import compose_2026 as core
    franchise=Path(__file__).resolve().parent.parent
    sys.path[:0]=[str(franchise/"Coaches"),str(franchise/"Stadiums")]
    import owner_market_plan, coach_record_plan, plan_venues
    from current_roster import verify_pair
    from db_reader import read_table,directory,archive_layout,crc
    core.read_table,core.directory,core.archive_layout,core.crc=read_table,directory,archive_layout,crc
    existing={n:(a.game/"data0"/n).read_bytes() for n in INPUTS}
    if {n:core.digest(b) for n,b in existing.items()}!=INPUTS: raise ValueError("Unexpected input hashes")
    temp=existing["DB_TEMPLATES.dat"]
    _,s,l=archive_layout(temp)[1][5]
    original_roster=temp[s:s+l]
    roster_tab=table_rows(original_roster)
    stream=existing["StreamedData.db"]
    stream_tab=table_rows(stream)
    def source_path(name, subdir):
        flat=a.inputs/name
        return flat if flat.is_file() else a.inputs/"Franchise"/subdir/name
    market=owner_market_plan.plan({**roster_tab,"OWCI":stream_tab["OWCI"]},source_path("owner_markets_2026.csv","Markets"))
    assert len(market["CITY"])==31 and len(market["OWCI"])==31
    source=franchise/"Coaches"/"2026-head-coach-records.csv"
    original=franchise/"Stadiums"/"stadiums-2026.csv"
    st=plan_venues.plan_age(roster_tab,original)
    records=lambda t:coach_record_plan.plan_records(t,source)
    history=[]
    r={}
    r["StreamedData.db"]=core.apply(stream,"StreamedData.db",history,core.overlay(records(stream_tab),{"OWCI":market["OWCI"]}))
    for n in ("DB_TEMPLATES.dat","DB_TEAMS.dat"):
        data=existing[n]
        out=bytearray(data)
        for i,(_,s,l) in enumerate(archive_layout(data)[1]):
            if n=="DB_TEMPLATES.dat" and i==5:
                changes=core.overlay(records(roster_tab),st,{"CITY":market["CITY"]})
            elif n=="DB_TEAMS.dat" and i<32:
                changes=records(table_rows(data[s:s+l]))
            else: continue
            val=core.apply(data[s:s+l],f"{n}:{i}",history,changes)
            if len(val)!=l:raise ValueError("Unexpected archive extent change")
            out[s:s+l]=val
        r[n]=bytes(out)
        for i,(_,s,l) in enumerate(archive_layout(data)[1]):
            if not ((n=="DB_TEMPLATES.dat" and i==5) or (n=="DB_TEAMS.dat" and i<32)):
                assert data[s:s+l]==r[n][s:s+l]
    new,*_=verify_pair((r["DB_TEMPLATES.dat"],r["DB_TEAMS.dat"]))
    nd={n:(s,e) for n,s,e in directory(new)[1]}
    for n,s,e in directory(original_roster)[1]:
        if n not in ("STAD","COCH","CITY"):
            a1,b1=nd[n]
            assert original_roster[s+4:e+4]==new[a1+4:b1+4]
    out=a.out
    out.mkdir(exist_ok=False,parents=True)
    for n,b in r.items():(out/n).write_bytes(b)
    (out/"MaddenNext27.ros").write_bytes(new)
    (out/"receipt.json").write_text(json.dumps({"before":INPUTS,"after":{n:core.digest(b) for n,b in r.items()},"roster_sha256":core.digest(new),"changes":history},indent=2),encoding="utf-8")
    print(Counter(x["table"]+"."+x["field"] for x in history))
    for t in ("STAD","CITY","COCH"):
        items=table_rows(new)[t]
        if t=="STAD":
            print(t,[(x["SNAM"],x["SCAP"],x["SYRO"]) for x in items if x["SGID"] in (2,23,29,68)])
        if t=="COCH":
            print(t,[(x["CLNA"],x["CCWI"],x["CCLO"],x["CCTI"],x["CCPW"],x["CCPL"]) for x in items if x["TGID"] in (3,7,19,20) and x["COPS"]==0])
    print("Staged only: checksum, foreign keys, player and schedule integrity verified")
if __name__=="__main__":main()
