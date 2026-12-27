"""Opt-in, test-only incremental native portrait stage; never part of official catalog."""
from pathlib import Path
import argparse
import json
import struct
import sys
import tempfile

import artwork_pipeline as api
import committed_art as committed

sys.path.insert(0,str(api.REPO/"Rosters/Portraits"))
import replace_portraits as rp

TARGET="data0/UIS_LIB_PLAYER_PORT.dat"
PACK="portrait-artwork-test"
STOCK=rp.WORK/"Build Output/Full Portrait Test Install/Exact Previous Portrait Rollback/data0/UIS_LIB_PLAYER_PORT.dat"
STOCK_SHA="ae77063616a92c9020e8314e86a1d98f388197609fe26cee12a0a218e2e7bd41"
PARENT=rp.WORK/"Build Output/Face Framing Final Candidate"
PLAN=PARENT/"Plan.json"
PLAN_SHA="9eb22145ce1f1e978d7e2804d817fbdfa1ead58e94eee84a6d2e1a17bc73121b"
DB_RECEIPT=PARENT/"Database Rebind Receipt.json"
PENDING=PARENT/"Replacement Runtime Compatibility Pending.json"
RUNTIME_SHA="e7ed3da8accec092637478df094c6f029f5fafd9ab7d4955b074aca011f51076"
RECEIPT_SHA="03af9bd16007938b35ace0c495d8a3543473de46f39bfaeea2eb438467f1391f"


def prerequisites(test_only=True):
    stock=api.read(STOCK);api.need(api.digest(stock)==STOCK_SHA,"Stock portrait archive changed")
    reference=api.read(rp.REFERENCE);api.need(api.digest(reference)==rp.REFERENCE_SHA,"Framed reference changed")
    names=rp.ids()
    plan_raw=api.read(PLAN);api.need(api.digest(plan_raw)==PLAN_SHA,"Final portrait plan changed")
    plan=json.loads(plan_raw)
    api.need(set(map(int,plan["validated"]))==set(names),"Portrait plan/registry mismatch")
    db=api.read_json(DB_RECEIPT)
    api.need(db["archive_sha256"]==rp.REFERENCE_SHA and db["plan_sha256"]==PLAN_SHA and
             db["database_sha256"]=={Path(k).name:v for k,v in rp.DATABASES.items()},
             "Paired portrait database receipt changed")
    for k,h in db["database_sha256"].items():
        api.need(api.digest(api.read(Path(db["database_paths"][k])))==h,f"Paired portrait DB changed: {k}")
    requirements={"database":rp.DATABASES,"registrySha256":rp.REGISTRY_SHA,"planSha256":PLAN_SHA,
                  "referenceSha256":rp.REFERENCE_SHA,"maskedSha256":rp.MASKED_SHA,"rawCount":rp.COUNT}
    if test_only:
        pending=api.read_json(PENDING)
        api.need(pending.get("status")=="pending-native-validation" and pending["masked_sha256"]==rp.MASKED_SHA and
                 pending["raw_count"]==rp.COUNT and RUNTIME_SHA in pending["structural_runtime_sha256"] and
                 pending["runtime_receipts"][RUNTIME_SHA]==RECEIPT_SHA,"Unrecognized test portrait runtime dependency")
        requirements.update(testOnly=True,nativeValidation="pending",runtimeSha256=RUNTIME_SHA,runtimeReceiptSha256=RECEIPT_SHA)
    ledger={str(i):{"sha256":plan["validated"][str(i)]["sha256"],"source":f"approved logical {i}.png"} for i in names}
    rp.validate_archive(reference,names)
    return stock,reference,names,ledger,requirements


def member_ranges(data,members):
    base=16+2*(8+8*len(members))
    result=[]
    for i,m in enumerate(members):
        off,n=struct.unpack_from("<II",data,24+8*i)
        api.need(n==len(m.payload),"Archive member range mismatch")
        result.append((base+off,n+len(m.pad)))
    return result


def make_delta(stock,output,path):
    """Exact copy runs for unchanged physical members, literals for edited members/header."""
    _,old=rp.parse(stock);_,new=rp.parse(output)
    old_ranges=member_ranges(stock,old);new_ranges=member_ranges(output,new)
    # Raw bytes between payloads include per-member padding already represented.
    runs=[(1,0,new_ranges[0][0],None)]
    for i,(off,n) in enumerate(new_ranges):
        if i<len(old) and new[i]==old[i] and n==old_ranges[i][1]:
            runs.append((0,off,n,old_ranges[i][0]))
        else:runs.append((1,off,n,None))
    merged=[];cursor=0
    for tag,off,n,src in runs:
        api.need(off==cursor and n>0,"Noncontiguous portrait delta")
        cursor+=n
        if merged and merged[-1][0]==tag and (tag==1 or merged[-1][3]+merged[-1][2]==src):
            prev=merged[-1];merged[-1]=(tag,prev[1],prev[2]+n,prev[3])
        else:merged.append((tag,off,n,src))
    api.need(cursor==len(output),"Unrepresented archive bytes")
    with path.open("xb") as f:
        f.write(struct.pack("<8sQI",b"M05DLTA1",len(output),len(merged)))
        for tag,off,n,src in merged:
            f.write(struct.pack("<BQ",tag,n))
            if tag==0:f.write(struct.pack("<Q",src))
            else:f.write(memoryview(output)[off:off+n])


def state(root,stock,reference,names,initial,requirements):
    folder,receipt=committed.locate(root,api,legacy=False)
    if folder is None:return reference,dict(initial),None,None
    api.need(set(receipt["packs"])=={PACK},"Unexpected portrait stage pack")
    old=receipt["packs"][PACK]
    api.need(old["requirements"]==requirements and set(old["textures"])==set(initial),
             "Portrait test dependency or ID mapping changed")
    rec=old["archives"][TARGET]
    payload=api.read(api.safe(folder,rec["asset"]))
    api.need(rec["expectedSha256"]==STOCK_SHA and api.digest(payload)==rec["assetSha256"],
             "Committed portrait delta missing or changed")
    data=committed.decode(stock,payload,api)
    api.need(api.digest(data)==rec["resultSha256"],"Committed portrait result hash mismatch")
    rp.validate_archive(data,names)
    return data,dict(old["textures"]),folder,receipt


def stage(root,incoming,yes=False,reset=False):
    with committed.transaction(root,api):
        return _stage(root,incoming,yes,reset)


def _stage(root,incoming,yes=False,reset=False):
    incoming=incoming.absolute()
    api.need(incoming.resolve().is_relative_to(api.REPO.parent.resolve()),"Portrait incoming folder outside Madden project")
    if incoming.exists():
        api.plain(incoming);api.need(incoming.is_dir(),"Expected portrait input directory")
        for f in incoming.iterdir():api.plain(f)
    stock,reference,names,initial,requirements=prerequisites()
    old,ledger,prior,receipt=state(root,stock,reference,names,initial,requirements)
    if reset:
        data=reference;ledger=dict(initial);changed=[]
    else:
        # Empty folder or absent import folder is an intentional no-op.
        selected,skipped=rp.collect(incoming,names) if incoming.exists() else ({},[])
        api.need(not skipped,"Invalid portrait imports: "+str(skipped[:10]))
        pending={i:v for i,v in selected.items() if ledger[str(i)]["sha256"]!=v[1]}
        data,changed,_=rp.rebuild(old,pending,names) if pending else (old,[],[])
        for i,(p,h) in pending.items():ledger[str(i)]={"sha256":h,"source":p.name}
    print(f"Portrait test stage: changed {len(changed)} of {len(names)}, test-only (not the official installer).")
    if not yes:
        prompt="Reset ALL portrait test artwork to approved framed baseline? Type YES: " if reset else "Commit portrait test art? Type YES: "
        api.need(input(prompt).strip()=="YES","Cancelled")
    old_pack=receipt["packs"][PACK] if receipt else None
    if old_pack and old_pack["textures"]==ledger and old_pack["archives"][TARGET]["resultSha256"]==api.digest(data):
        print("No new committed portrait generation.")
        return prior,api.digest(data),changed
    base=api.safe(root,api.BUILD_DATA);base.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="PortraitCommit-",dir=base) as tmp:
        output=Path(tmp)/"new";output.mkdir()
        asset="portrait-artwork-test.bdelta";path=output/asset
        make_delta(stock,data,path)
        raw=api.read(path)
        api.need(committed.decode(stock,raw,api)==data,"Portrait delta readback mismatch")
        rec={"asset":asset,"assetSha256":api.digest(raw),"expectedSha256":STOCK_SHA,"resultSha256":api.digest(data)}
        revision=(old_pack["revision"] if old_pack else 0)+int(old_pack is None or old_pack["archives"][TARGET]["resultSha256"]!=rec["resultSha256"])
        pack={"inputs":{"registry":rp.REGISTRY_SHA},"textures":ledger,"archives":{TARGET:rec},
              "revision":revision,"requirements":requirements}
        destination=committed.publish(root,output,{"schema":2,"packs":{PACK:pack}},api)
    print(f"Committed test portrait delta: {path.name} {len(raw)} bytes, revision {revision}. Official stage unchanged.")
    return destination,rec["resultSha256"],changed


def catalog_package(root, supplied_requirements):
    """Explicit test catalog only; caller must provide matching exact dependency pins."""
    stock,reference,names,initial,requirements=prerequisites()
    api.need(supplied_requirements==requirements,"Test-only portrait DB/runtime dependency mismatch")
    data,_,folder,receipt=state(root,stock,reference,names,initial,requirements)
    api.need(folder is not None,"No committed portrait test stage")
    pack=receipt["packs"][PACK];rec=pack["archives"][TARGET]
    payload=api.read(folder/rec["asset"]);name="Local/Assets/portrait.bdelta"
    # Deliberately not discoverable by the official catalog composer. No
    # release promotion while runtime validation is pending.
    manifest={"schemaVersion":1,"id":PACK,"name":"Portrait artwork test only","version":f"1.0.{pack['revision']}",
              "category":"Standard","assets":[{"id":"portrait-delta","path":name,"sha256":rec["assetSha256"]}],
              "operations":[{"type":"binaryDelta","target":TARGET,"asset":"portrait-delta",
                             "expectedSha256":STOCK_SHA,"resultSha256":rec["resultSha256"]}],
              "dependencies":[],"conflicts":[]}
    return "Artwork-Portraits-Test",manifest,{name:payload}


def export_one(root,logical,destination):
    from portrait_archive import pixels
    api.need(logical and logical.isdecimal() and destination is not None,"Supply numeric logical --texture and --export-folder")
    destination=destination.absolute()
    api.need(destination.resolve().is_relative_to(api.REPO.parent.resolve()) and not destination.exists(),
             "Choose a new export folder under Madden 05")
    stock,reference,names,ledger,requirements=prerequisites()
    i=int(logical);api.need(i in names,"Unknown logical portrait ID")
    data,_,folder,_=state(root,stock,reference,names,ledger,requirements)
    api.need(folder is not None,"No committed portrait test stage")
    _,members=rp.parse(data)
    destination.mkdir(parents=True)
    out=destination/f"{i}.png"
    with out.open("xb") as stream:pixels(members[rp.raw_slot(i)].decoded()).save(stream,format="PNG")
    return out


def prepare_standard(mid,props,fingerprint,lookup,observed,prior_folder,prior_receipt,reset):
    """Unified stage adapter; source absence retains prior committed state."""
    old=prior_receipt.get("packs",{}).get(mid)
    if not observed and old is None and not reset:return None
    stock,reference,names,initial,test_requirements=prerequisites(test_only=False)
    requirements={k:v for k,v in test_requirements.items() if k not in
                  {"testOnly","nativeValidation","runtimeSha256","runtimeReceiptSha256"}}
    requirements["nativeValidationRequired"]=True
    api.need(set(lookup)=={f"{i}.png" for i in names},"Portrait texture index/registry mismatch")
    for name,row in lookup.items():
        i=int(name[:-4])
        api.need(row=={"file":name,"archive":TARGET,"logicalId":i,"member":rp.raw_slot(i),
                       "width":256,"height":256},"Incorrect native portrait index entry")
    ledger={f"{i}.png":v for i,v in initial.items()}
    previous=reference
    if old:
        api.need(old.get("requirements")==requirements,"Committed portrait dependencies changed")
        archives,ledger,old=committed.previous_pack(mid,{TARGET:stock},props,lookup,prior_folder,prior_receipt,api)
        api.need(set(archives)=={TARGET} and set(ledger)==set(lookup),"Incomplete committed portrait state")
        previous=archives[TARGET];rp.validate_archive(previous,names)
    pending={}
    if reset:
        previous=reference;ledger={f"{i}.png":v for i,v in initial.items()}
    else:
        from PIL import Image
        from io import BytesIO
        for name,source in observed.items():
            png=api.read(source);i=int(name[:-4]);h=api.digest(png)
            with Image.open(BytesIO(png)) as im:
                api.need(im.format=="PNG" and im.mode=="RGBA" and im.size==(256,256)
                         and getattr(im,"n_frames",1)==1 and im.getchannel("A").getextrema()[1]>0,
                         f"Invalid portrait replacement: {source}")
            if ledger[name]["sha256"]!=h:
                pending[i]=(source,h)
                ledger[name]={"sha256":h,"source":source.name}
    data,changed,_=rp.rebuild(previous,pending,names) if pending else (previous,[],[])
    rp.validate_archive(data,names)
    return {"name":props["name"],"inputs":fingerprint,"stock":{TARGET:stock},
            "archives":{TARGET:data},"notes":[(TARGET,rp.raw_slot(i),f"{i}.png",True) for i in changed],
            "textures":ledger,"old":old,"prior_folder":prior_folder,"requirements":requirements}


def require_release(requirements,dependencies,root=None):
    """Fail closed until a maintainer-verified native policy and exact catalog pair exist."""
    api.need(rp.POLICY.is_file(),
             "Portrait art committed for staging; installer integration blocked pending native compatibility approval.")
    policy=api.read_json(rp.POLICY)
    api.need(dependencies is not None and requirements["database"]==rp.DATABASES,
             "Portrait installer requires exact approved original identity baseline")
    sha=dependencies.get("runtimeSha256")
    successor=api.safe(root,api.BUILD_DATA+"/Portrait Successor Compatibility.json") if root is not None else None
    if successor and successor.is_file():
        from portrait_successor import check
        check(api.read_json(successor),sha,dependencies.get("database"))
    else:
        api.need(dependencies.get("database")==requirements["database"],"Portrait installer requires exact approved DB_TEMPLATES/DB_TEAMS pair")
        rp.require_native_policy(policy,sha)
    api.need(bool(dependencies.get("owners")) and
             requirements["referenceSha256"]==rp.REFERENCE_SHA and
             requirements["registrySha256"]==rp.REGISTRY_SHA and requirements["planSha256"]==rp.PLAN_SHA and
             requirements["maskedSha256"]==rp.MASKED_SHA and requirements["rawCount"]==rp.COUNT,
             "Portrait installer requires exact verified native family and resolved dependency owners")


def catalog_dependencies(dependencies):
    return [{"id":mid,"version":"="+version} for mid,version in sorted(dependencies["owners"].items())]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=api.ART/"_BuildData/Portrait Test Stage")
    p.add_argument("--incoming",type=Path,default=rp.IMAGES)
    p.add_argument("--yes",action="store_true")
    p.add_argument("--reset",action="store_true")
    p.add_argument("--rollback",action="store_true")
    a=p.parse_args()
    api.need(a.root.resolve().is_relative_to((api.ART/"_BuildData").resolve()),"Portrait test output outside artwork build data")
    if a.rollback:
        api.need(a.yes or input("Restore previous portrait test generation? Type YES: ").strip()=="YES","Cancelled")
        print(committed.rollback(a.root,api))
    else:stage(a.root,a.incoming,a.yes,a.reset)


if __name__=="__main__":main()
