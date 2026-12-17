"""Stage matched Owner Mode expense test archive and save, never install them."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack_into
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[2]/"Rosters"))
from build_roster import member,records,unpack
from db_reader import crc,need
from stage_salaries import patch_archive

PINS=("9d99d3af8a4595c94336bb97d103590cd0ba3315014a995ed965fc8cf784c325",
      "27a4d142fcc89b04887119eb52298558cc517513d55b5b1a7455b5aba70536fd")
OLD={"OWES":(3,30,15),"OWFS":(3,45,7),"OWIS":(3,52,17)}
NEW={"OWES":(3,30,17),"OWFS":(3,69,7),"OWIS":(3,52,17)}

def sha(b):
    return sha256(b).hexdigest()

def convert(db):
    t=unpack(db)["OTIS"]
    need(t.size==12 and {k:t.fields[k] for k in OLD}==OLD,"Unexpected OTIS layout")
    used=0
    for _,bit,width in (t.fields|NEW).values():
        mask=((1<<width)-1)<<bit
        need(not mask&used and bit+width<=96,"Overlapping fields")
        used|=mask
    b=bytearray(db)
    start=t.start+40
    first=start+16*len(t.fields)
    count,rem=divmod(t.end-first,t.size)
    need(not rem and t.used<=count<=t.cap,"Unexpected encoded rows")
    for field in ("OWES","OWFS"):
        p,=(i for i in range(start,first,16) if db[i+8:i+12]==field.encode("ascii"))
        _,bit,width=NEW[field]
        pack_into("<I",b,p+4,bit)
        pack_into("<I",b,p+12,width)
    old_mask=127<<45
    new_mask=127<<69
    for i in range(count):
        p=first+t.size*i
        raw=int.from_bytes(db[p:p+t.size],"little")
        need(not raw&new_mask,"OTIS relocation padding is nonzero")
        rebuilt=(raw&~old_mask)|(((raw&old_mask)>>45)<<69)
        b[p:p+t.size]=rebuilt.to_bytes(t.size,"little")
    pack_into("<I",b,t.end,crc(b[start:t.end]))
    need(b[:start]==db[:start] and b[t.end+4:]==db[t.end+4:],"Bytes changed outside OTIS")
    need(unpack(b)["OTIS"].fields==t.fields|NEW and records(b,"OTIS")==records(db,"OTIS"),
         "Field-width or existing value changed unexpectedly")
    return bytes(b)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("archive","fixture","out"): p.add_argument(n,type=Path)
    a=p.parse_args()
    archive,fixture=a.archive.read_bytes(),a.fixture.read_bytes()
    need((sha(archive),sha(fixture))==PINS,"Unexpected archive or save")
    old=member(archive,3)
    new=convert(old)
    patched=patch_archive(archive,{3:new})
    need(member(patched,3)==new,"Archive member readback mismatch")
    outputs={"Trial-DB_TEMPLATES.dat":patched,"OwnerExpWideY2.fra":convert(fixture)}
    a.out.mkdir(parents=True,exist_ok=False)
    receipt={"template_before":PINS[0],"save_before":PINS[1],"expense_expected_units":32812}
    for n,blob in outputs.items():
        dest=a.out/n
        dest.write_bytes(blob)
        need(dest.read_bytes()==blob,"Readback mismatch")
        receipt[n]=sha(blob)
    (a.out/"receipt.json").write_text(json.dumps(receipt,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(receipt,indent=2))
if __name__=="__main__":
    main()
