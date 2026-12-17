"""Prepare the approved Owner Mode payload and dry-run the default installer catalog."""
import io
import json
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[1]
TOOL=REPO/"Installer_Source"
BASE=REPO/"Borderless Window"/"Game"
CATALOG=REPO/"Franchise"/"Budgets"/"Local"/"Finance2026"/"Catalog"
WORK=HERE/"Local"/"MetroArea-20261216-232852"
DB=REPO/"Database"
ARCHIVE="data0/UIS_GRP_ALL.dat"
BASE_HASH="487781270144fb7792f199bf0b5f766cfb1edbd75c9de60597bf12e1a0834877"
UI_HASH="e78bb7342b5594c48004d7b2717dc846ffb9aa845bf224843959c138c9a5d69f"
OLD_DLL="446e0d957cce4072ccf829c4b821c8fbbf8ae77683df3a0156dc418af21d33e6"
NEW_DLL="1d2408a358d4c747511d75c04f1538880e719086e6cef101e82ee21104561bb0"
LOGOS_HASH="a195f9552dd49ecb9440d1a631fab0175d7c1d26b3518f485d43c52e14f394b6"

helpers=runpy.run_path(str(TOOL/"Stage-DatabasePayload.py"))
need,digest,pinned,read,write=(helpers[n] for n in ("need","digest","pinned","read","write"))

def owner_payload(dest):
    assets=dest/"Local"/"Assets"
    assets.mkdir(parents=True)
    old=pinned(BASE/ARCHIVE,BASE_HASH)
    new=pinned(WORK/"UIS_GRP_ALL.dat",UI_HASH)
    enc=runpy.run_path(str(TOOL/"Tools"/"Make-BinaryDelta.py"))["encode"]
    delta=io.BytesIO()
    enc(old,new,delta)
    payload=delta.getvalue()
    helpers["verify_delta"](old,payload,new)
    rows=[("city-ui","CityInformation.bdelta",ARCHIVE,"binaryDelta",BASE_HASH,UI_HASH,payload)]
    logos=pinned(HERE/"Local"/"AlphaPrototype-20261216-222206-2879"/"OwnerStateLogos.poc",LOGOS_HASH)
    for aid,filename,body in (
        ("state-team-logos","OwnerStateLogos.poc",logos),
        ("city-fields","OwnerCityFields.poc",b"Owner Mode market fields"),
        ("metro-area","OwnerMetroArea.poc",b"Metro Area in City Information"),
        ("stadium-info-repair","OwnerStadiumTrace.poc",b"Stadium Information selector recovery"),
    ):
        rows.append((aid,filename,filename,"addFile","absent",digest(body),body))
    mf=dict(schemaVersion=1,id="owner-mode-city-ui",name="Owner Mode City and Stadium Information",
            version="1.0.0",category="Standard",dependencies=[{"id":"borderless-window","version":">=1.3.0 <2.0.0"}],
            conflicts=[],assets=[],operations=[])
    for aid,filename,target,kind,before,after,body in rows:
        (assets/filename).write_bytes(body)
        mf["assets"].append(dict(id=aid,path=f"Local/Assets/{filename}",sha256=digest(body)))
        mf["operations"].append(dict(type=kind,target=target,asset=aid,expectedSha256=before,resultSha256=after))
    write(dest/"mod.json",mf)

def update_display(folder,dll):
    mf=read(folder/"mod.json")
    asset,=[x for x in mf["assets"] if x["id"]=="display-dll"]
    op,=[x for x in mf["operations"] if x["target"]=="d3d9.dll"]
    need(mf["version"]=="1.2.8" and asset["sha256"]==op["resultSha256"]==OLD_DLL,
         "Borderless package changed; reconcile instead of replacing it")
    p=folder/asset["path"]
    pinned(p,OLD_DLL)
    p.write_bytes(dll)
    asset["sha256"]=op["resultSha256"]=NEW_DLL
    mf["version"]="1.3.0"
    write(folder/"mod.json",mf)

def plan(path,profile,select=None,fail=None):
    exe=TOOL/"Local"/"Build"/"Madden05ModTool.exe"
    cmd=[str(exe),"plan","--mods",str(path),"--profile",profile]
    if select:
        cmd+=["--select",select]
    r=subprocess.run(cmd,capture_output=True,text=True,encoding="utf-8",errors="replace")
    if fail:
        need(r.returncode and fail in (r.stdout+r.stderr).lower(),r.stdout+r.stderr)
        print("Rejected negative test: "+fail)
    else:
        need(not r.returncode,r.stdout+r.stderr)
        print(r.stdout.strip())

def sync_file(src,dest):
    dest.parent.mkdir(parents=True,exist_ok=True)
    tmp=dest.with_name(dest.name+".owner-ui-new")
    with tmp.open("xb") as f:
        f.write(src.read_bytes())
    try:
        tmp.replace(dest)
    finally:
        tmp.unlink(missing_ok=True)

def main():
    need(not (CATALOG/"Owner Mode").exists(),"Owner Mode is already in the catalog")
    dll=pinned(WORK/"StadiumRepair-d3d9.dll",NEW_DLL)
    with tempfile.TemporaryDirectory(prefix="madden-owner-ui-plan-") as tmp:
        tmp=Path(tmp)
        candidate=tmp/"Candidate"
        shutil.copytree(CATALOG,candidate)
        owner_payload(candidate/"Owner Mode")
        update_display(candidate/"Borderless Window",dll)
        resolved=tmp/"Resolved"
        helpers["resolve"](candidate,DB/"Local"/"Staged",DB,resolved)
        for profile in ("VanillaPortable","CoreOnly","Full","Custom"):
            plan(resolved,profile,"owner-mode-city-ui" if profile=="Custom" else None)
        outputs={}
        for p in resolved.glob("*/mod.json"):
            mod=read(p)
            for op in mod["operations"]:
                k=op.get("target","").casefold()
                if k:
                    need(k not in outputs,f"Duplicate exact-file writer for {k}")
                    outputs[k]=mod["id"]
        need(outputs["d3d9.dll"]=="borderless-window" and outputs[ARCHIVE.lower()]=="owner-mode-city-ui"
             and outputs["data0/streameddata.db"]=="franchise-2026","Incorrect write ownership")
        clone=resolved/"DuplicateOwner"
        shutil.copytree(resolved/"Owner Mode",clone)
        f=clone/"mod.json"
        mf=read(f);mf["id"]="duplicate-owner-test"
        write(f,mf)
        plan(resolved,"Full",fail="overlapping modifications")
        # The duplicate package stays only in the temporary test catalog.
        f.rename(clone/"mod.disabled")
        damaged=resolved/"Owner Mode"/"Local"/"Assets"/"OwnerStateLogos.poc"
        damaged.write_bytes(b"synthetic wrong asset")
        plan(resolved,"Full",fail="asset owner-mode-city-ui:state-team-logos: expected")
        # Copy into the actual catalog only after all of the isolated checks pass.
        owner_src=candidate/"Owner Mode"
        for target in (HERE,CATALOG/"Owner Mode"):
            for f in owner_src.rglob("*"):
                if f.is_file():
                    sync_file(f,target/f.relative_to(owner_src))
        display=candidate/"Borderless Window"
        for target in (REPO/"Borderless Window",CATALOG/"Borderless Window"):
            for rel in ("Local/Assets/d3d9.dll","mod.json"):
                sync_file(display/rel,target/rel)
        helpers["resolve"](CATALOG,DB/"Local"/"Staged",DB,tmp/"Final")
        plan(tmp/"Final","Full")
    print("Owner Mode and database staged. No installer built and no release created.")

if __name__=="__main__":
    main()
