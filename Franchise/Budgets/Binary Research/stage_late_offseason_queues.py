"""Prepare one late-offseason branch for isolated RFA and rookie offer tests."""
import argparse
import json
from pathlib import Path
from struct import pack_into
from stage_late_fa_trial import SPEC, plan, sha,widen_db
from stage_contract_layout_trial import change_stride
from stage_late_manual_renewal import convert
from stage_miami_cap_probe import edit_table
from build_roster import archive,archive_layout,member,records,unpack
from db_reader import crc,need

PINS=("9998f7a17d145e1811ac3a2ab4e72af142fcb1ea2517bdd221ebd7ada8974052",
      "2a77abe00c29fc3257a3170f25ce692848863314bdf364d6df8e598f1f6b4c09")
WIDTHS={
    "RFPL":{"PESA":18,"PTSA":18,"PEBO":17,"PSBO":17,"PCSA":17},
    "RFST":{"PTSA":18,"PSBO":17},
    "DROS":{"PTSA":18,"PSBO":17},
}
CAP,CEILING=2806363199,512450000

def queues(db):
    tables=unpack(db)
    out=bytearray(db)
    for k,widths in WIDTHS.items():
        t=tables[k]
        need(t.used==0,"Expected empty trial table: "+k)
        a=t.start+40
        z=a+len(t.fields)*16
        need(z<=t.end and not any(db[z:t.end]),"Expected empty backing data: "+k)
        need({f:t.fields[f][2] for f in widths}==
             {f:13 if f in ("PSBO","PEBO") else 14 if f=="PCSA" else 16 for f in widths},
             "Unexpected original widths: "+k)
        fields,_,_=plan(t,t.size,t.size,widths)
        for pos in range(a,z,16):
            f=db[pos+8:pos+12].decode("ascii")
            kind,off,w=fields[f]
            need(kind==t.fields[f][0],"Field type changed")
            pack_into("<I",out,pos+4,off)
            pack_into("<I",out,pos+12,w)
        pack_into("<I",out,t.end,crc(out[a:t.end]))
        need(unpack(out)[k].fields==fields,"Descriptor readback differs")
    final=unpack(out)
    need({k for k,t in tables.items() if db[t.start+4:t.end+4]!=out[final[k].start+4:final[k].end+4]}
         ==set(WIDTHS),"Unexpected changes outside the three queues")
    return bytes(out)

def run(archive_in,fixture_in,out):
    a,b=archive_in.read_bytes(),fixture_in.read_bytes()
    need((sha(a),sha(b))==PINS,"Input hashes differ")
    need(records(b,"MOIN")[0]["MCSA"]==9 and records(b,"SEAI")[0]["SEWT"]==150 and
         records(b,"RFIN")[0]["SOST"]==0,"Unexpected offseason checkpoint")
    new_db=queues(member(a,3))
    trial=archive(a,{3:new_db})
    need(all(member(trial,i)==(new_db if i==3 else member(a,i)) for i in
         range(len(archive_layout(a)[1]))),"Unexpected archive delta")
    old_rules=records(b,"SLRI")
    save=edit_table(queues(convert(widen_db(change_stride(b,True)))),"SLRI",
                    lambda _ : {"SCAD":CAP,"SMAD":CEILING})
    x,y=map(unpack,(save,new_db))
    for k in (*WIDTHS,*SPEC,"PLRS","OTIS","OWMI"):
        need((x[k].size,x[k].fields)==(y[k].size,y[k].fields),"Fixture schema differs: "+k)
    for k in ("PLAY","TEAM","OWMI","OTIS","SADP","OWNR","SEAI","MOIN"):
        need(records(b,k)==records(save,k),"Existing values changed: "+k)
    need(records(save,"SLRI")==[old_rules[0]|{"SCAD":CAP,"SMAD":CEILING}],"Unexpected rules edit")
    out.mkdir(parents=True,exist_ok=False)
    files={"Trial-DB_TEMPLATES.dat":trial,"FinanceOffseason.fra":save}
    for n,blob in files.items():
        p=out/n
        p.write_bytes(blob)
        need(p.read_bytes()==blob,"Output mismatch")
    pins={n:sha(v) for n,v in files.items()}
    (out/"receipt.json").write_text(json.dumps(pins,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(pins,indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("archive","fixture","out"):p.add_argument(n,type=Path)
    a=p.parse_args()
    run(a.archive,a.fixture,a.out)
