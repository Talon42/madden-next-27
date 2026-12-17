"""Prepare matched wide Year 1 saves for the CPU contract market test."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

root = Path.cwd()
sys.path.insert(0,str(root/"Franchise/Budgets/Binary Research"))
sys.path.insert(0,str(root/"Database/Research/Budgets"))
from stage_late_fa_trial import widen_db, SPEC
from stage_contract_layout_trial import change_stride
from stage_opening_demand_calibration import NORMAL, SALARY1, CEILING, patch, edit_table
from build_roster import archive, member, records, unpack
from db_reader import need

def sha(data):
    return sha256(data).hexdigest()

def main(normal_path, salary_path, out):
    normal, salary = normal_path.read_bytes(), salary_path.read_bytes()
    need((sha(normal),sha(salary))==(NORMAL,SALARY1),"Unexpected source hashes")
    need(records(salary,"SEAI")[0]["SEYR"]==0 and records(salary,"GOPT")[0]["OSCP"]==1,
         "Opening state changed")
    template_source=member(normal,3)
    calibrated3,changes=patch(template_source)
    calibrated6,other=patch(member(normal,6))
    need(changes==other and len(changes)==63,"Market copies differ")
    template=widen_db(change_stride(calibrated3,True))
    built=archive(normal,{3:template,6:calibrated6})
    # Widen once, then split the identical opening save. Keep the same
    # $55M ceiling in both to avoid mixing two experimental variables.
    wide=widen_db(change_stride(salary,True))
    control=edit_table(wide,"SLRI",lambda _:{"SMAD":CEILING})
    trial,save_changes=patch(wide)
    need(save_changes==changes,"Opening save bands differ from template")
    need(records(control,"SLRI")==records(trial,"SLRI"),"Ceilings or caps differ")
    need(records(trial,"SLRI")[0]["SCAD"]==301_200_000,"Unexpected cap")
    for db in (trial,control):
        for k in SPEC:
            a,b=unpack(db)[k],unpack(template)[k]
            need((a.size,a.fields)==(b.size,b.fields),"Template schema differs: "+k)
        for key in ("PLAY","TEAM","SEAI","OWNR","GOPT"):
            need(records(db,key)==records(salary,key),"Opening state changed: "+key)
    u,v=unpack(control),unpack(trial)
    for key,t in u.items():
        w=v[key]
        if key!="SADP":
            need(control[t.start+4:t.end+4]==trial[w.start+4:w.end+4],"Unmatched save table: "+key)
    need({(r["PDRP"],r["SRRI"]) for a,r in zip(records(control,"SADP"),
         records(trial,"SADP"),strict=True) if a!=r}==
         {(r["PDRP"],r["SRRI"]) for a,r in zip(records(salary,"SADP"),
         records(trial,"SADP"),strict=True) if a!=r},"Band delta mismatch")
    files={"Trial-DB_TEMPLATES.dat":built,"MarketControlY1.fra":control,"MarketTunedY1.fra":trial}
    out.mkdir(parents=True,exist_ok=False)
    pins={}
    for name,data in files.items():
        p=out/name
        p.write_bytes(data)
        need(p.read_bytes()==data,"Readback mismatch")
        pins[name]=sha(data)
    (out/"receipt.json").write_text(json.dumps(pins,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(pins,indent=2))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("normal","salary","out"): p.add_argument(n,type=Path)
    a=p.parse_args()
    main(a.normal,a.salary,a.out)
