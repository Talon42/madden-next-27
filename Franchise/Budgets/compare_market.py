"""Read-only opening free agency comparison."""
import sys
from pathlib import Path
from statistics import median
from audit_budget import records

def sole(db,key):
    row, = records(db,key)
    return row

def compare(paths):
    a,b=[Path(p).read_bytes() for p in paths]
    print("Caps",*[sole(d,"SLRI")["SCAD"] for d in (a,b)])
    compare_growth(a,b)
    for k in ("FAIN","MOIN","SADP","SAYP"):
        if records(a,k)!=records(b,k):
            print("Check differing state or parameters:",k)
    def pool(d):
        players=records(d,"FAPL")
        if not players:
            sys.exit("No unrestricted market rows. Save during active free agency.")
        return {r["PGID"]:r for r in players}
    x,y=pool(a),pool(b)
    delta=sole(b,"SEAI")["SEYR"]-sole(a,"SEAI")["SEYR"]
    pairs=[(x[i],y[i]) for i in x.keys()&y.keys() if all(x[i][k]==y[i][k] for k in
           ("PPOS","POVR")) and all(y[i][k]-x[i][k]==delta for k in ("PAGE","PYRP")) and all(t["PESA"] and t["PECL"] for t in (x[i],y[i]))]
    print("Pool sizes and matched",len(x),len(y),len(pairs))
    for label,group in [("all",pairs),("no bidder",[(r,s) for r,s in pairs if r["FABD"]==s["FABD"]==1023])]:
        if not group:
            print(label,"no qualifying pairs")
            continue
        ratios=[s["PESA"]*r["PECL"]/(r["PESA"]*s["PECL"]) for r,s in group]
        print(label,len(group),"median annual ask ratio",median(ratios),
              "identical packages",sum(all(r[k]==s[k] for k in ("PESA","PEBO","PECL","PECS")) for r,s in group))


def compare_growth(a,b):
    for table,keys,fields in [
        ("SADP","PDRP SRRI","SMID SIDO SMAD SBID"),
        ("SACP","COPS","SMID SIDO SMAD"),
        ("SAYP","PYRP","SMID"),("SLRI","","SCAD SMAD RFA1 RFA2 RFA3 RFA4")]:
        def index(z):
            return {tuple(r[k] for k in keys.split()):r for r in records(z,table)}
        old,new=map(index,(a,b))
        if old.keys()!=new.keys():
            sys.exit("Mismatched keys in "+table)
        for field in fields.split():
            ratios=[new[k][field]/r[field] for k,r in old.items() if r[field]]
            if ratios:
                print(table,field,"median ratio",round(median(ratios),5),
                      "max deviation from 8% USD",round(max(abs(new[k][field]-r[field]*1.08)
                      for k,r in old.items()),2))


if __name__=="__main__":
    if len(sys.argv)!=3:
        sys.exit("Supply two active UFA saves in chronological order.")
    compare(sys.argv[1:])
