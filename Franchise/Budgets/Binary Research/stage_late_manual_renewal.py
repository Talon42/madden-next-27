"""Stage a late manual-extension test of the PLRS offer table only."""
import argparse
import json
from pathlib import Path
from struct import pack_into
from stage_late_fa_trial import sha,plan
from build_roster import archive,archive_layout,member,records,unpack
from db_reader import crc,need
from stage_miami_cap_probe import edit_table

TEMPLATE="b543ff57f048d19c58aa9f2c2a9cb0f8c7b7d22baf9bc1df0356a26bd9adc71b"
SMOKE="483de9c29e919b2cc478a22f8d354413533d783ac532ac8929af9392223f6eae"
CAP=2806363199
CEILING=512450000
WIDTHS={"PTSA":18,"PSBO":17}
def convert(db):
    t=unpack(db)["PLRS"]
    need((t.size,t.used,t.cap)==(12,0,1) and
         {k:t.fields[k][2] for k in WIDTHS}=={"PTSA":16,"PSBO":13},"Not the empty stock-format queue")
    fields,_,_=plan(t,12,12,WIDTHS)
    out=bytearray(db)
    first=t.start+40
    payload=first+len(t.fields)*16
    need(payload<=t.end and not any(db[payload:t.end]),"Nonempty PLRS payload")
    for p in range(first,payload,16):
        name=db[p+8:p+12].decode("ascii")
        kind,bit,width=fields[name]
        need(kind==t.fields[name][0],"Descriptor kind changed")
        pack_into("<I",out,p+4,bit)
        pack_into("<I",out,p+12,width)
    pack_into("<I",out,t.end,crc(out[first:t.end]))
    need(unpack(out)["PLRS"].fields==fields and db[:first]==out[:first] and
        db[payload:t.end]==out[payload:t.end] and db[t.end+4:]==out[t.end+4:],
        "Unexpected write outside PLRS descriptors and checksum")
    return bytes(out)

def main(arc_path,smoke_path,out):
    arc,smoke=arc_path.read_bytes(),smoke_path.read_bytes()
    need((sha(arc),sha(smoke))==(TEMPLATE,SMOKE),"Input hash differs")
    old=member(arc,3)
    new=convert(old)
    built=archive(arc,{3:new})
    need(all(member(built,i)==(new if i==3 else member(arc,i)) for i in
         range(len(archive_layout(arc)[1]))),"Unrelated member changed")
    fixture=edit_table(convert(smoke),"SLRI",lambda _:{"SCAD":CAP,"SMAD":CEILING})
    left,right=map(unpack,(smoke,fixture))
    changed={k for k,x in left.items() if smoke[x.start+4:x.end+4]!=fixture[right[k].start+4:right[k].end+4]}
    need(changed=={"PLRS","SLRI"} and right["PLRS"].fields==unpack(new)["PLRS"].fields,
         "Fixture changes exceeded scope")
    l,=[r for r in records(fixture,"PLAY") if r["PGID"]==1339]
    need((l["PFNA"],l["TGID"],l["PCON"],l["PCYL"],l["PSBO"])==("Lamar",24,5,2,7250),
         "Target contract drift")
    need(records(fixture,"SLRI")==[records(smoke,"SLRI")[0]|{"SCAD":CAP,"SMAD":CEILING}],"League rules drift")
    out.mkdir(parents=True,exist_ok=False)
    hashes={}
    for n,data in {"Trial-DB_TEMPLATES.dat":built,"FinanceLateRenew.fra":fixture}.items():
        path=out/n
        path.write_bytes(data)
        need(path.read_bytes()==data,"Output readback mismatch")
        hashes[n]=sha(data)
    info={"inputs":{"template":TEMPLATE,"save":SMOKE},"outputs":hashes,"cap":CAP,
          "annual_ceiling":CEILING,"queue":"PLRS.PTSA 18 bits, PSBO 17 bits; 12-byte stride unchanged"}
    (out/"receipt.json").write_text(json.dumps(info,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(info,indent=2))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("template","smoke","out"):p.add_argument(k,type=Path)
    a=p.parse_args()
    main(a.template,a.smoke,a.out)
