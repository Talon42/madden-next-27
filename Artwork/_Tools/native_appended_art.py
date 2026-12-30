"""Append-only native archive artwork with exact stock/reference and immutable slot layout."""
import struct
import sys
from pathlib import Path
from io import BytesIO
from functools import lru_cache
from PIL import Image

import artwork_pipeline as api
import committed_art as committed
sys.path.insert(0,str(api.REPO/"Rosters/Portraits"))
import portrait_archive as native
import native_codec5


def layout(blob):
    count=struct.unpack_from("<H",blob,14)[0]
    d=16; c=d+8+count*8; a=c+8+count*8
    api.need(blob[:4]==b"TERF" and struct.unpack_from("<I",blob,4)[0]==16 and
             struct.unpack_from("<4sI",blob,d)==(b"DIR1",c-d) and
             struct.unpack_from("<4sI",blob,c)==(b"COMP",a-c) and
             struct.unpack_from("<4sI",blob,a)==(b"DATA",len(blob)-a),"Invalid native archive layout")
    result=[]
    for i in range(count):
        o,n=struct.unpack_from("<II",blob,d+8+i*8)
        k,z=struct.unpack_from("<II",blob,c+8+i*8)
        end=struct.unpack_from("<I",blob,d+8+(i+1)*8)[0] if i+1<count else len(blob)-a
        api.need(8<=o<=o+n<=end<=len(blob)-a and o%4==0 and k in (0,5)
                 and (k!=0 or n==z),"Invalid member bounds or codec")
        result.append((a+o,n,k,z,a+end))
    return a,result


def inputs(props):
    stock={};reference={}
    for target,row in props["archives"].items():
        for where,key in [(stock,"stock"),(reference,"reference")]:
            data=api.read(api.safe(api.REPO,row[key]))
            api.need(api.digest(data)==row[key+"Sha256"],f"Unexpected {key}: {target}")
            where[target]=data
        a,old=layout(stock[target]);b,new=layout(reference[target])
        api.need(len(old)==row["stockCount"] and len(new)==row["count"],"Incorrect archive count")
        changed=set(row.get("approvedOriginalChanges",[]))
        api.need(all(type(i)==int and 0<=i<len(old) for i in changed),"Invalid approved original slot")
        actual=set()
        for i,(x,y) in enumerate(zip(old,new)):
            if x[2:4]!=y[2:4] or stock[target][x[0]:x[4]]!=reference[target][y[0]:y[4]]:actual.add(i)
        api.need(actual==changed,"Approved native reference changed unexpected original stock member")
        api.need(all(old[i][2]==new[i][2] for i in changed),"Approved reference changed original storage codec")
        api.need(len(new)>len(old) or bool(changed),"No native archive edits")
    return stock,reference


def stored_members(data):
    """Physical directory order and exact payload/padding, independent of offsets."""
    _,positions=layout(data)
    return data[:16],[native.Member(data[off:off+n],k,z,data[off+n:end])
                     for off,n,k,z,end in positions]


@lru_cache(maxsize=192)
def decode_member(payload,codec,decoded_size):
    # Cache only this offline staging process's decoded members, never runtime data.
    if codec==0:
        api.need(len(payload)==decoded_size,"Raw native member size mismatch")
        return payload
    api.need(codec==5,"Unsupported native codec")
    return native_codec5.decode(payload,decoded_size,
        block_limit=native_codec5.MAX_BLOCK_TOKENS).data


def member(data,row):
    _,positions=layout(data)
    off,n,k,z,end=positions[row["member"]]
    blob=decode_member(bytes(data[off:off+n]),k,z)
    api.need(api.info(blob)[:2]==(row["width"],row["height"]),"Wrong native image geometry")
    return off,blob


def validate(current,reference,rows):
    rh,orig=stored_members(reference);ch,now=stored_members(current)
    api.need(rh==ch and len(orig)==len(now),"Native archive member layout changed")
    api.need(native.assemble(rh,orig)==reference and native.assemble(ch,now)==current,
             "Native archive directory or padding changed unexpectedly")
    indexed={row["member"]:row for row in rows}
    api.need(len(indexed)==len(rows),"Duplicate editable native member")
    for i,(a,b) in enumerate(zip(orig,now,strict=True)):
        if i not in indexed:
            api.need(a==b,"Immutable native archive member changed")
            continue
        row=indexed[i];k=row.get("storageCodec",0)
        api.need(k in (0,5) and a.codec==b.codec==k and a.decoded_size==b.decoded_size,
                 "Editable native member codec or decoded size changed")
        blob=decode_member(a.payload,a.codec,a.decoded_size)
        edited=decode_member(b.payload,b.codec,b.decoded_size)
        api.need(api.digest(blob)==row["nativeMemberSha256"],"Wrong native initial slot")
        api.need(api.info(blob)==api.info(edited) and api.info(blob)[:2]==(row["width"],row["height"]),
                 "Immutable native MMAP geometry changed")
        _,_,ix,sz,po=api.info(blob)
        api.need(blob[:ix]==edited[:ix] and blob[ix+sz:po]==edited[ix+sz:po]
                 and blob[po+1024:]==edited[po+1024:],"Immutable native MMAP bytes changed")
        if k==0:api.need(a.pad==b.pad,"Raw native member padding changed")
        elif a!=b:api.need(b.pad==bytes((-len(b.payload))%4),"Invalid compressed native member padding")


def prepare(mid,props,fingerprint,lookup,observed,prior_folder,prior_receipt,reset):
    old=prior_receipt.get("packs",{}).get(mid)
    if not observed and old is None and not reset:return None
    stock,reference=inputs(props)
    by_target={a:[v for v in lookup.values() if v["archive"]==a] for a in stock}
    for a,rows in by_target.items():
        spec=props["archives"][a]
        immutable=set(spec.get("immutableAppendedSlots",[]))
        approved=set(spec.get("approvedOriginalChanges",[]))
        required=(set(range(spec["stockCount"],spec["count"]))-immutable)|approved
        api.need(immutable.issubset(set(range(spec["stockCount"],spec["count"]))) and
                 sorted(r["member"] for r in rows)==sorted(required),
                 "Index must map every approved editable native slot exactly once")
        validate(reference[a],reference[a],rows)
    ledger={name:{"sha256":row["sourceSha256"],"source":"approved "+name} for name,row in lookup.items()}
    current=reference
    requirements={"kind":"native-appended","reference":{a:api.digest(b) for a,b in reference.items()}}
    if old:
        prior_requirements=old.get("requirements")
        current_old,ledger_old,old=committed.previous_pack(mid,stock,props,lookup,prior_folder,prior_receipt,api)
        if prior_requirements==requirements:
            current,ledger=current_old,ledger_old
            api.need(set(current)==set(reference) and set(ledger)==set(lookup),"Incomplete native appended state")
        else:
            # Composed reference migration is intentionally single-predecessor.
            # Check every earlier committed indexed member against new reference
            # byte-for-byte, retaining its exact ledger even when source PNGs
            # have been removed. Newly registered current-logo slots start from
            # the approved reference and cannot overwrite historical additions.
            migration=props.get("referenceMigration")
            api.need(isinstance(migration,dict) and migration.get("fromRequirements")==prior_requirements and
                     migration.get("priorArchiveResults")=={a:api.digest(b) for a,b in current_old.items()} and
                     set(ledger_old).issubset(ledger),"Native appended dependency changed")
            for name in ledger_old:
                row=lookup[name];a=row["archive"]
                api.need(a in current_old and member(current_old[a],row)[1]==member(reference[a],row)[1],
                         "Composed reference changed committed artwork "+name)
            ledger.update(ledger_old);current=reference
        for a,rows in by_target.items():validate(current[a],reference[a],rows)
    if reset:
        current=reference;ledger={name:{"sha256":row["sourceSha256"],"source":"approved "+name} for name,row in lookup.items()}
    pending={a:stored_members(b) for a,b in current.items()}
    notes=[]
    for name,path in ({} if reset else observed).items():
        row=lookup[name];raw=api.read(path);h=api.digest(raw)
        if ledger[name]["sha256"]==h:continue
        with Image.open(BytesIO(raw)) as im:
            api.need(im.format=="PNG" and im.mode=="RGBA" and im.size==(row["width"],row["height"])
                     and getattr(im,"n_frames",1)==1,"Expected exact still RGBA PNG")
            a=row["archive"];slot=row["member"];m=pending[a][1][slot]
            blob=decode_member(m.payload,m.codec,m.decoded_size)
            api.need(api.info(blob)[:2]==(row["width"],row["height"]),"Wrong native image geometry")
            if row.get("encoding")=="hd":
                updated,_=api.replace(blob,im)
                api.need(len(updated)==len(blob),"HD native member length changed")
            else:
                _,_,ix,sz,ph,po,fh=native.layout(blob)
                idx,pal,decoded=native.indexed(im)
                updated=blob[:ix]+idx+blob[ph:po]+pal+blob[fh:]
                api.need(list(native.pixels(updated).getdata())==decoded and len(updated)==len(blob),"MMAP pixel roundtrip failed")
            if updated!=blob:
                if m.codec==5:
                    # The approved compressed reference carries the exact validated full stock codebook.
                    ref=stored_members(reference[a])[1][slot]
                    api.need(ref.codec==5,"Missing verified compressed reference")
                    codebook=native_codec5.full_codebook(ref.payload)
                    packed=native_codec5.encode(updated,codebook)
                    pending[a][1][slot]=native.Member(packed,5,len(updated),bytes((-len(packed))%4))
                else:
                    api.need(m.codec==0,"Unexpected native storage codec")
                    pending[a][1][slot]=native.Member(updated,0,len(updated),m.pad)
                notes.append((a,row["member"],name,True))
        ledger[name]={"sha256":h,"source":name}
    output={a:native.assemble(h,rows) for a,(h,rows) in pending.items()}
    for a,rows in by_target.items():validate(output[a],reference[a],rows)
    return {"name":props["name"],"inputs":fingerprint,"stock":stock,"archives":output,"notes":notes,
            "textures":ledger,"old":old,"prior_folder":prior_folder,"requirements":requirements}


def require_release(root,mid,pack,dependencies):
    path=api.safe(root,api.BUILD_DATA+"/Native Appended Compatibility.json")
    api.need(path.is_file() and isinstance(dependencies,dict),"Native appended artwork requires verified native dependency policy")
    policy=api.read_json(path)
    db=dependencies.get("fullDatabase")
    api.need(isinstance(db,dict) and set(db)=={"data0/DB_TEMPLATES.dat","data0/DB_TEAMS.dat","data0/StreamedData.db"} and
             all(isinstance(x,str) and len(x)==64 for x in db.values()),"Incomplete native appended database prerequisites")
    wanted={"database":db,"runtimeSha256":dependencies.get("runtimeSha256"),
            "archives":{a:api.digest(b) for a,b in pack["archives"].items()}}
    api.need(policy.get("status") in ("verified-native","approved-composed-native-predecessor") and (policy.get("status")!="approved-composed-native-predecessor" or policy.get("current_visual_test") is False) and policy.get("packs",{}).get(mid)==wanted
             and bool(dependencies.get("owners")),"Native appended artwork requires matching verified DB/runtime/archive dependency policy")
    evidence=policy.get("evidence",{})
    api.need(isinstance(evidence,dict) and bool(evidence),"Native approval evidence required")
    for rel,pin in evidence.items():
        api.need(api.digest(api.read(api.safe(api.REPO,rel)))==pin,"Native appended approval evidence changed")

