"""Build and verify a combined Madden finance trial, without touching the game."""
import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
from struct import pack_into
import sys

sys.path.insert(0,str(Path.cwd()/"Franchise/Budgets/Binary Research"))
from stage_owner_history_trial import widen as owner_history
from stage_owner_expense_trial import convert as owner_expense
from stage_late_fa_trial import SPEC
from build_roster import archive, archive_layout, member, records, unpack
from db_reader import crc, need, free_chain

PINS={
 "OwnerExpenseWide-20261217/Trial-DB_TEMPLATES.dat":"1907855fedd2f6b1ff692ac5aa8fd38cd4e9cb6724a3f2a355c587405c0e6665",
 "OwnerCashMath-20261217/Gameplay.dll":"d03086ecb83f5d2486633a2e25a185def97d240c42a5a4437391ac2675c8463b",
 "MarketPair-20261217/Trial-DB_TEMPLATES.dat":"89ca3e8d90412fb2bbbcf69d2c8f0252e4fd2e0cd29354c9c4b230916028b493",
 "MarketPair-20261217/MarketTunedY1.fra":"f8f011ce4fa1d8416be823bdc999927eecbcd25701122c8613e1fdb19a587865",
 "ContractLateFANative-Validated/LateFANative.fra":"6f3a6325395373ff9be89f1c6fe6404e2aebdf4092be11b868888993ad121e3c",
}
OWN=("OWMI","OTIS")
def sha(b): return sha256(b).hexdigest()

def raw(db,t): return db[t.start+4:t.end+4]

def widen_owner_revenue(db):
    t=unpack(db)["OWMI"]
    need(t.size==12 and t.fields["OWRI"]==(3,64,15),"Unexpected revenue schema")
    other=((1<<2)-1)<<79
    for k,(_,off,w) in t.fields.items():
        need(not ((other>>off)&((1<<w)-1)), "Revenue width overlaps "+k)
    start=t.start+40
    first=start+16*len(t.fields)
    count,rem=divmod(t.end-first,t.size)
    need(not rem and t.used<=count<=t.cap,"Unexpected OWMI row structure")
    for p in range(first,t.end,t.size):
        need(not int.from_bytes(db[p:p+t.size],"little")&other,"Revenue padding in use")
    x,=(p for p in range(start,first,16) if db[p+8:p+12]==b"OWRI")
    out=bytearray(db)
    pack_into("<I",out,x+12,17)
    pack_into("<I",out,t.end,crc(out[start:t.end]))
    need(records(out,"OWMI")==records(db,"OWMI"),"A revenue value changed")
    return bytes(out)

def merge_owner_market(w,owner):
    a,b=unpack(w),unpack(owner)
    out=bytearray(w)
    for k in OWN:
        need(len(raw(w,a[k]))==len(raw(owner,b[k])) and records(w,k)==records(owner,k),
             "Owner table is not a schema-only overlay: "+k)
        out[a[k].start+4:a[k].end+4]=raw(owner,b[k])
    q=unpack(out)
    need({k for k in a if raw(w,a[k])!=raw(out,q[k])}==set(OWN),"Unexpected merged table")
    need(all(q[k].fields==b[k].fields for k in OWN),"Owner schema readback failed")
    return bytes(out)

def migrate(save, merged):
    src,template=map(unpack,(save,merged))
    tracked=(*OWN,*SPEC,"RFPL","RFST","DROS","PLRS")
    chains={k:free_chain(save,src[k],k) for k in tracked}
    for k in tracked:
        free_chain(merged,template[k],k)
    result=owner_expense(owner_history(widen_owner_revenue(save)))
    dest=unpack(result)
    for k in tracked:
        need(free_chain(result,dest[k],k)==chains[k],"Free chain changed during finance migration: "+k)
    need({k for k in src if raw(save,src[k])!=raw(result,dest[k])}==set(OWN),"Unexpected save changes")
    for k in (*OWN,*SPEC):
        need((dest[k].size,dest[k].fields)==(template[k].size,template[k].fields),"Template mismatch: "+k)
    for k in OWN:
        need(records(save,k)==records(result,k),"Save numeric drift")
    return result

def envelope(db):
    t=unpack(db)
    salary_limit=lambda k,f:((1<<t[k].fields[f][2])-1)*10000
    for year in range(1,31):
        for term in range(1,8):
            offer=55_000_000*(1.08**(year-1))*term
            total=round(offer)
            bonus=round(offer*.4)
            # Conditional example: no new bonus, 30% geometric backloading.
            peak=round(offer*(1.3**(term-1))/sum(1.3**i for i in range(term)))
            yield dict(year=year,term=term,nominal_total=total,bonus_at_40pct=bonus,
                       peak_base_no_bonus=peak,
                       total_fits_PLAY=total<=salary_limit("PLAY","PTSA"),
                       bonus_fits_PLAY=bonus<=salary_limit("PLAY","PSBO"),
                       peak_base_fits_PLAY=peak<=salary_limit("PLAY","PSA0"),
                       total_fits_PLRS=total<=salary_limit("PLRS","PTSA"),
                       total_fits_RFPL=total<=salary_limit("RFPL","PTSA"),
                       total_fits_DROS=total<=salary_limit("DROS","PTSA"))

def main(local,out):
    loaded={}
    for k,expected in PINS.items():
        b=(local/k).read_bytes()
        need(sha(b)==expected,"Pinned input drift: "+k)
        loaded[k]=b
    market=loaded["MarketPair-20261217/Trial-DB_TEMPLATES.dat"]
    owner=loaded["OwnerExpenseWide-20261217/Trial-DB_TEMPLATES.dat"]
    merged=merge_owner_market(member(market,3),member(owner,3))
    built=archive(market,{3:merged})
    need(all(member(built,i)==(merged if i==3 else member(market,i))
             for i in range(len(archive_layout(market)[1]))),"Unrelated archive member drift")
    growth=records(member(built,9),"SAYR")
    need(len(growth)==30 and {(r["SCIP"],r["SLIP"]) for r in growth}=={(8,8)},"Growth drift")
    early=migrate(loaded["MarketPair-20261217/MarketTunedY1.fra"],merged)
    late=migrate(loaded["ContractLateFANative-Validated/LateFANative.fra"],merged)
    need(records(early,"SLRI")[0]["SCAD"]==301200000 and records(early,"SLRI")[0]["SMAD"]==55000000,
         "Opening finance changed")
    need(records(late,"SLRI")[0]["SCAD"]==2806363199 and records(late,"SLRI")[0]["SMAD"]==760000000,
         "Late test stress inputs changed")
    files={"Trial-DB_TEMPLATES.dat":built,"FinanceCombinedY1.fra":early,"FinanceLateUFA.fra":late,
           "Gameplay.dll":loaded["OwnerCashMath-20261217/Gameplay.dll"],
           "OwnerCashTrial.enabled":b"","OwnerRevenueTrial.enabled":b""}
    out.mkdir(parents=True,exist_ok=False)
    for n,b in files.items():
        p=out/n
        p.write_bytes(b)
        need(p.read_bytes()==b,"Readback failed: "+n)
    rows=list(envelope(merged))
    with (out/"offer-envelope.csv").open("x",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader();w.writerows(rows)
    receipt={"inputs":PINS,"outputs":{n:sha(b) for n,b in files.items()},
             "scope":"offline combined trial; early smoke/late UFA only; existing PLRS RFPL DROS widths not qualified"}
    (out/"receipt.json").write_text(json.dumps(receipt,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(receipt,indent=2))
    for k in rows[0]:
        if "_fits_" in k:
            print(k,next(((r["year"],r["term"]) for r in rows if not r[k]),None))

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("local",type=Path)
    parser.add_argument("out",type=Path)
    args=parser.parse_args()
    main(args.local,args.out)
