"""Durable artwork stage helpers: hash-pinned stock deltas and atomic generation switch."""
import json
from contextlib import contextmanager
import os
import re
import shutil
import struct
import tempfile
import uuid
from pathlib import Path

COMMITTED="Committed"
MARKER="Committed.required.json"


def decode(stock,payload,api):
    api.need(len(payload)>=20,"Truncated artwork delta")
    magic,size,count=struct.unpack_from("<8sQI",payload)
    api.need(magic==b"M05DLTA1" and size<=8*1024**3 and count<=1000000,"Invalid artwork delta")
    data=bytearray();cursor=20
    for _ in range(count):
        api.need(cursor+9<=len(payload),"Truncated artwork delta run")
        tag,n=struct.unpack_from("<BQ",payload,cursor);cursor+=9
        api.need(n>0 and len(data)+n<=size,"Invalid artwork delta length")
        if tag==0:
            api.need(cursor+8<=len(payload),"Truncated artwork delta offset")
            off,=struct.unpack_from("<Q",payload,cursor);cursor+=8
            api.need(off+n<=len(stock),"Artwork delta copy out of bounds")
            data.extend(stock[off:off+n])
        elif tag==1:
            api.need(cursor+n<=len(payload),"Truncated artwork delta literal")
            data.extend(payload[cursor:cursor+n]);cursor+=n
        else:raise ValueError("Invalid artwork delta opcode")
    api.need(cursor==len(payload) and len(data)==size,"Artwork delta length mismatch")
    return bytes(data)


def locate(root,api,legacy=True):
    base=api.safe(root,api.BUILD_DATA)
    marker=api.safe(base,MARKER);directory=api.safe(base,COMMITTED)
    if marker.exists():
        m=api.read_json(marker)
        api.need(m.get("schema")==2 and re.fullmatch(r"g-[0-9a-f]{64}",m.get("generation","")) and
                 m.get("receiptSha256")==m["generation"][2:],"Invalid committed artwork marker")
        folder=api.safe(directory,m["generation"])
        raw=api.read(api.safe(folder,"receipt.json"))
        api.need(api.digest(raw)==m["receiptSha256"],"Committed artwork receipt missing or changed")
        receipt=json.loads(raw)
        api.need(receipt.get("schema")==2,"Invalid committed artwork schema")
        return folder,receipt
    api.need(not directory.exists(),"Committed artwork marker missing; restore it instead of resetting artwork")
    stage=api.safe(base,"Staged")
    if legacy and stage.exists():
        receipt=api.read_json(api.safe(stage,"receipt.json"))
        api.need(receipt.get("schema")==1,"Unknown legacy artwork stage")
        return stage,receipt
    return None,{"schema":2,"packs":{}}


def previous_pack(mid,stock,index,lookup,folder,receipt,api):
    old=receipt.get("packs",{}).get(mid)
    if old is None:return {},{},None
    index_hash=api.digest(api.dump(index))
    prior_hash=old.get("inputs",{}).get(api.INDEX)
    # Explicit transfer of previously unused FRONT_END registrations. Never
    # migrate a nonempty ledger or archive silently.
    empty_migration=(index.get("emptyIndexMigrationFrom")==prior_hash and
                     isinstance(prior_hash,str) and not old.get("textures") and
                     not old.get("archives") and old.get("revision")==0 and
                     set(old.get("inputs",{}))=={api.INDEX})
    # Explicit, single-predecessor expansion: pinned previous index, ledger and
    # every committed archive output. The normal decode and key checks below
    # still verify all prior artwork, including files no longer supplied loose.
    migration=index.get("indexMigration")
    expanded_migration=(isinstance(migration,dict) and receipt.get("schema")==2 and
        migration.get("fromIndexSha256")==prior_hash and
        migration.get("priorTextureLedgerSha256")==api.digest(api.dump(old.get("textures",{}))) and
        migration.get("priorArchiveResults")=={a:v["resultSha256"] for a,v in old.get("archives",{}).items()})
    api.need(prior_hash==index_hash or empty_migration or expanded_migration,
             f"Artwork index changed for {mid}; explicit index migration required")
    ledger={}
    if receipt["schema"]==2:
        for key,entry in old.get("textures",{}).items():
            api.need(key in lookup and isinstance(entry,dict) and
                     re.fullmatch(r"[0-9a-f]{64}",entry.get("sha256","")),
                     f"Invalid committed texture key: {mid}/{key}")
            ledger[key]=entry
    else:
        for p,h in old.get("inputs",{}).items():
            if p==api.INDEX:continue
            key=Path(p).name.casefold()
            api.need(key in lookup and key not in ledger and re.fullmatch(r"[0-9a-f]{64}",h),
                     f"Cannot migrate legacy texture: {mid}/{p}")
            ledger[key]={"sha256":h,"source":p}
    archives={}
    for a,rec in old.get("archives",{}).items():
        api.need(a in stock,f"Committed archive no longer registered: {mid}/{a}")
        base=stock[a]
        expected="absent" if base is None else api.digest(base)
        api.need(rec["expectedSha256"]==expected,f"Committed stock pin changed: {mid}/{a}")
        payload=api.read(api.safe(folder,rec["asset"]))
        api.need(api.digest(payload)==rec["assetSha256"],f"Committed artwork payload changed: {mid}/{a}")
        data=payload if base is None else decode(base,payload,api)
        api.need(api.digest(data)==rec["resultSha256"],f"Committed archive decode failed: {mid}/{a}")
        archives[a]=data
    return archives,ledger,old


def publish(root,output,receipt,api):
    """Atomic pointer update; never delete the active generation before committing."""
    base=api.safe(root,api.BUILD_DATA)
    folder=api.safe(base,COMMITTED);marker=api.safe(base,MARKER)
    old=None;old_previous=None;old_marker_raw=None
    if marker.exists():
        old_marker_raw=api.read(marker)
        prior_marker=json.loads(old_marker_raw)
        old=prior_marker["generation"]
        old_previous=prior_marker.get("previousGeneration")
    raw=api.dump(receipt);h=api.digest(raw);generation="g-"+h
    (output/"receipt.json").write_bytes(raw)
    if old==generation:
        return api.safe(folder,generation)
    for f in output.iterdir():
        with f.open("r+b") as stream:stream.flush();os.fsync(stream.fileno())
    folder.mkdir(exist_ok=True)
    dest=api.safe(folder,generation)
    if dest.exists():
        # Repeat/no-op must not overwrite even a valid committed generation.
        api.need(api.read(dest/"receipt.json")==raw,"Committed generation collision")
        for f in output.iterdir():
            api.need(api.read(dest/f.name)==api.read(f),"Committed generation content changed")
    else:
        output.rename(dest)
    verify_generation(dest,api)
    m=api.dump({"schema":2,"generation":generation,"receiptSha256":h,"previousGeneration":old})
    with tempfile.NamedTemporaryFile(dir=base,prefix=".commit-",delete=False) as f:
        tmp=Path(f.name);f.write(m);f.flush();os.fsync(f.fileno())
    try:os.replace(tmp,marker)
    finally:tmp.unlink(missing_ok=True)
    # Verify the active pointer and payload again before pruning only the prior
    # known generation. A crash before pointer swap leaves old state intact.
    try:
        resolved,r=locate(root,api)
        api.need(resolved==dest and r==receipt,"Committed artwork publication failed")
        verify_generation(resolved,api)
    except BaseException:
        if old_marker_raw is not None:
            with tempfile.NamedTemporaryFile(dir=base,prefix=".revert-pointer-",delete=False) as f:
                restore=Path(f.name);f.write(old_marker_raw);f.flush();os.fsync(f.fileno())
            try:os.replace(restore,marker)
            finally:restore.unlink(missing_ok=True)
        raise
    if old_previous and old_previous not in {old,generation}:
        prior=api.safe(folder,old_previous)
        api.need(prior.parent==folder and re.fullmatch(r"g-[0-9a-f]{64}",prior.name),"Unsafe previous generation")
        if prior.exists():
            for f in prior.iterdir():
                api.plain(f);api.need(f.is_file(),"Unexpected prior generation directory")
                f.unlink()
            prior.rmdir()
    return dest


def verify_generation(path,api):
    raw=api.read(api.safe(path,"receipt.json"))
    api.need(path.name=="g-"+api.digest(raw),"Committed generation receipt mismatch")
    receipt=json.loads(raw)
    api.need(receipt.get("schema")==2,"Invalid committed generation")
    expected={"receipt.json"}
    for pack in receipt["packs"].values():
        for rec in pack["archives"].values():
            asset=rec["asset"];expected.add(asset)
            api.need(api.digest(api.read(api.safe(path,asset)))==rec["assetSha256"],
                     "Committed generation payload changed")
    api.need({p.name for p in path.iterdir()}==expected,"Unexpected committed generation files")
    return receipt


def _rollback(root,api):
    base=api.safe(root,api.BUILD_DATA);marker=api.safe(base,MARKER)
    current=api.read_json(marker)
    prior=current.get("previousGeneration")
    api.need(isinstance(prior,str) and re.fullmatch(r"g-[0-9a-f]{64}",prior),"No committed artwork rollback exists")
    folder=api.safe(base,COMMITTED)
    verify_generation(api.safe(folder,prior),api)
    verify_generation(api.safe(folder,current["generation"]),api)
    raw=api.dump({"schema":2,"generation":prior,"receiptSha256":prior[2:],"previousGeneration":current["generation"]})
    with tempfile.NamedTemporaryFile(dir=base,prefix=".rollback-",delete=False) as f:
        tmp=Path(f.name);f.write(raw);f.flush();os.fsync(f.fileno())
    try:os.replace(tmp,marker)
    finally:tmp.unlink(missing_ok=True)
    return locate(root,api)[0]


@contextmanager
def transaction(root,api):
    base=api.safe(root,api.BUILD_DATA);base.mkdir(parents=True,exist_ok=True)
    lock=api.safe(base,"Commit In Progress.lock")
    token=f"{os.getpid()} {uuid.uuid4().hex}\n"
    try:
        with lock.open("x",encoding="ascii") as f:
            f.write(token)
    except FileExistsError as exc:
        raise ValueError("Artwork commit already active or interrupted; inspect the lock before recovery") from exc
    try:yield
    finally:
        if lock.is_file() and lock.read_text(encoding="ascii")==token:lock.unlink()


def rollback(root,api):
    with transaction(root,api):
        return _rollback(root,api)
