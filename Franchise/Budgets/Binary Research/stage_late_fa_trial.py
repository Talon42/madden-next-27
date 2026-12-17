"""Stage a late-money unrestricted acceptance test, never install or submit in-game."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack_into

from stage_contract_layout_trial import change_stride  # initializes repo codec imports
from build_roster import archive,member,records,unpack
from db_reader import crc,directory,need,u32
from free_slots import carry_status,free_chain

TEMPLATE="3a9ee1ca7fe989f7e453b92de59f8578d1b0d0476c61ca039d51e7c9efdaf5cb"
FIXTURE="3b489331b88a8019120cdd58d001cbf89255f916f9bc161317f1e35942a5a66c"
PLAYER=1774
TOTAL,BONUS,CHARGE,CAP=227367,77644,63406,2806363199
EXPECTED=([37525,48782,63416],[25881]*3)
SPEC={
    "PLAY": (140,140,144,32,{"PTSA":18,"PVTS":18,"PCSA":17,"PSBO":17,"PVSB":17}
                        |{f"PSA{i}":16 for i in range(7)}|{f"PSB{i}":15 for i in range(7)}),
    "FAPL": (32,32,32,56,{"PTSA":18,"PSBO":17,"PCSA":17,"PESA":18,"PEBO":17}),
    "PSTA": (12,12,12,0,{"PTSA":18,"PSBO":17}),
    "SIOF": (12,12,12,0,{"PTSA":18,"PSBO":17}),
}


def sha(data):
    return sha256(data).hexdigest()


def mask(bit,width):
    return ((1<<width)-1)<<bit


def get(word,descriptor):
    _,bit,width=descriptor
    return (word>>bit)&((1<<width)-1)


def plan(table,old,new,widths):
    # Keep string byte alignment and independent padding bits, not just decoded text.
    off=0
    fields={}
    oldlive=newlive=0
    for k,(kind,bit,width) in sorted(table.fields.items(),key=lambda x:x[1][1]):
        need(not (oldlive&mask(bit,width)) and bit+width<=old*8,"Unexpected overlap or extension fields")
        oldlive|=mask(bit,width)
        newwidth=widths.get(k,width)
        if kind==0:
            off=(off+7)&~7
        fields[k]=kind,off,newwidth
        newlive|=mask(off,newwidth)
        off+=newwidth
    need(widths.keys()<=fields.keys() and off<=new*8,"Wider layout does not fit")
    need(not oldlive & (1 << (old*8-1)) and not newlive & (1 << (new*8-1)),
         "Field overlaps native deletion flag")
    oldpad=[i for i in range(old*8-1) if not (oldlive>>i)&1]
    newpad=[i for i in range(new*8-1) if not (newlive>>i)&1]
    displaced=sum(1<<i for i in oldpad[len(newpad):])
    return fields,list(zip(oldpad,newpad)),displaced


def widen_db(db,seed=False):
    idx,spans=directory(db)
    out=bytearray(db[:idx+4])
    snap=unpack(db)
    need(SPEC.keys()<=snap.keys(),"Missing contract tables")
    for i,(name,s,e) in enumerate(spans):
        at=len(out)-4
        pack_into("<I",out,28+i*8,at-idx)
        if name not in SPEC and (name!="SLRI" or not seed):
            out.extend(db[s+4:e+4])
            continue
        t=snap[name]
        first=s+40+len(t.fields)*16
        if name=="SLRI":
            need(t.used==t.cap==1 and t.fields["SCAD"][2]==32 and e==first+t.size,"Unexpected cap record")
            raw=int.from_bytes(db[first:e],"little")
            need(get(raw,t.fields["SCAD"])==420000000,"Unexpected original test cap")
            _,bit,width=t.fields["SCAD"]
            out.extend(db[s+4:first])
            out.extend(((raw&~mask(bit,width))|(CAP<<bit)).to_bytes(t.size,"little"))
            out.extend(crc(out[at+40:]).to_bytes(4,"little"))
            continue
        current, legacy,new,tail,widths=SPEC[name]
        need(t.size==current and u32(db,s+12)==current*8-1,"Unexpected native stride: "+name)
        deleted=frozenset(free_chain(db,t,name))
        fields,padding,displaced=plan(t,legacy,new,widths)
        sparse=first==e
        tails=(0,tail) if name=="FAPL" else (tail,)
        need((sparse and t.used==0) or e-first-t.cap*current in tails,"Unexpected table extent: "+name)
        out.extend(db[s+4:first])
        pack_into("<II",out,at+8,new,new*8-1)
        pack_into("<I",out,at+36,crc(out[at+4:at+36]))
        for d in range(s+40,first,16):
            k=db[d+8:d+12].decode("ascii")
            _,off,width=fields[k]
            pack_into("<I",out,at+d-s+4,off)
            pack_into("<I",out,at+d-s+12,width)
        need(not seed or not sparse or name=="PLAY","Missing pending offer rows")
        changed=0
        for irow in range(0 if sparse else t.cap):
            p=first+current*irow
            raw,native_flag=carry_status(int.from_bytes(db[p:p+current],"little"),current,new)
            need(not(raw>>(legacy*8)),"Layout-only added bytes not zero: "+name)
            need(not(raw&displaced),"Cannot reuse nonzero physical-row padding: "+name)
            val=native_flag
            targeted=seed and name!="PLAY" and irow<t.used and irow not in deleted and get(raw,t.fields["PGID"])==PLAYER
            if targeted:
                need(get(raw,t.fields["PTSA"])==8697 and get(raw,t.fields["PSBO"])==3000
                     and get(raw,t.fields["PCON"])==3,"Pending offer identity drift")
                changed+=1
            for k,desc in fields.items():
                data=get(raw,t.fields[k])
                if targeted:
                    data={"PTSA":TOTAL,"PSBO":BONUS,"PCSA":CHARGE}.get(k,data)
                need(data<(1<<desc[2]),"Field overflow: "+k)
                val|=data<<desc[1]
            for oldbit,newbit in padding:
                val|=((raw>>oldbit)&1)<<newbit
            if irow in deleted:
                val=(val & ~65535) | (raw & 65535)  # allocator link, not a salary/offer value
            out.extend(val.to_bytes(new,"little"))
        need(changed==int(seed and name!="PLAY"),"Expected exactly one pending row: "+name)
        if not sparse:
            out.extend(db[first+t.cap*current:e])
        out.extend(crc(out[at+40:]).to_bytes(4,"little"))
    pack_into("<I",out,8,len(out))
    pack_into("<I",out,20,crc(out[:20]))
    pack_into("<I",out,idx,crc(out[24:idx]))
    result=bytes(out)
    final=unpack(result)
    need(final.keys()==snap.keys(),"Table catalog changed")
    for k,t in snap.items():
        u=final[k]
        need((t.used,t.cap)==(u.used,u.cap),"Row count changed")
        if k in SPEC or (k=="SLRI" and seed):
            free=frozenset(free_chain(db,t,k))
            need(free_chain(db,t,k)==free_chain(result,u,k),"Free slots changed: "+k)
            before=[r for i,r in enumerate(records(db,k)) if i not in free]
            if seed and k in ("FAPL","SIOF","PSTA"):
                for row in before:
                    if row["PGID"]==PLAYER:
                        row.update(PTSA=TOTAL,PSBO=BONUS)
                        if "PCSA" in row: row["PCSA"]=CHARGE
            if seed and k=="SLRI": before[0]["SCAD"]=CAP
            need(before==[r for i,r in enumerate(records(result,k)) if i not in free],"Active value drift: "+k)
        else:
            need(db[t.start+4:t.end+4]==result[u.start+4:u.end+4],"Unrelated table changed: "+k)
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("archive","fixture","out"): p.add_argument(n,type=Path)
    a=p.parse_args()
    base,fixture=a.archive.read_bytes(),a.fixture.read_bytes()
    need((sha(base),sha(fixture))==(TEMPLATE,FIXTURE),"Unverified source")
    wide=widen_db(member(base,3))
    trial=archive(base,{3:wide})
    need(member(trial,3)==wide,"Archive readback mismatch")
    seeded=widen_db(fixture,seed=True)
    templates=unpack(wide)
    trial_tables=unpack(seeded)
    for name in SPEC:
        need((templates[name].size,templates[name].fields)==(trial_tables[name].size,trial_tables[name].fields),
             "Fixture and template layouts differ")
    a.out.mkdir(parents=True,exist_ok=False)
    receipt={"archive_before":TEMPLATE,"fixture_before":FIXTURE,"amounts_raw":{
        "PTSA":TOTAL,"PSBO":BONUS,"PCSA_expected":CHARGE,"base_bonus_schedule_expected":EXPECTED,"SCAD":CAP}}
    for name,data in {"Trial-DB_TEMPLATES.dat":trial,"LateFAQueued.fra":seeded}.items():
        path=a.out/name
        path.write_bytes(data)
        need(path.read_bytes()==data,"Disk readback mismatch")
        receipt[name]=sha(data)
    (a.out/"receipt.json").write_text(json.dumps(receipt,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(receipt,indent=2))


if __name__=="__main__":
    main()
