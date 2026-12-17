"""Stage the approved installer-profile Gameplay payload without building setup."""
import hashlib
from pathlib import Path
import runpy
import shutil
import subprocess
import tempfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
TOOL=ROOT/"Installer_Source"
CATALOG=ROOT/"Franchise"/"Budgets"/"Local"/"Finance2026"/"Catalog"
DB=ROOT/"Database"
OLD="d51ef015191687f6760c20d321a36a56524df9a601aa99d328828d2c1215a464"
NEW="f28df023bb73309a7e97d0e7e08371f10e3e58051df1c23319a29aed4bb94b88"
helpers=runpy.run_path(str(TOOL/"Stage-DatabasePayload.py"))
need,pinned,read,write,resolve=(helpers[n] for n in ("need","pinned","read","write","resolve"))
MARKER=b"Enable real franchise history in Owner Mode.\n"

def plan(catalog,profile,selection=None,reject=None):
    args=[str(TOOL/"Local"/"Build"/"Madden05ModTool.exe"),"plan","--mods",str(catalog),"--profile",profile]
    if selection: args.extend(["--select",selection])
    run=subprocess.run(args,capture_output=True,text=True,encoding="utf-8",errors="replace")
    body=run.stdout+run.stderr
    if reject:
        need(run.returncode!=0 and reject in body.lower(),body)
    else:
        need(run.returncode==0,body)
        if profile=="Full": print(body.strip())
    print(f"{profile}: "+("rejected "+reject if reject else "passed"))

def dep(mf):
    d,=[x for x in mf["dependencies"] if x["id"]=="gameplay-kickoff"]
    need(d["version"]=="=1.6.0","Unexpected Gameplay dependency; reconcile first")
    d["version"]="=1.7.0"
    mf["version"]={"franchise-2026":"1.2.1","startup-videos":"1.0.1"}[mf["id"]]
    return mf

def main():
    payload=pinned(HERE/"Local"/"InstallerCandidate"/"Gameplay.dll",NEW)
    with tempfile.TemporaryDirectory(prefix="franchise-history-stage-",dir=HERE/"Local") as name:
        tmp=Path(name)
        candidate=tmp/"Candidate"
        shutil.copytree(CATALOG,candidate)
        g=candidate/"Gameplay"
        mf=read(g/"mod.json")
        asset,=[a for a in mf["assets"] if a["id"]=="gameplay-dll"]
        op,=[o for o in mf["operations"] if o["target"]=="Gameplay.dll"]
        need(mf["version"]=="1.6.0" and op["resultSha256"]==asset["sha256"]==OLD,"Unexpected Gameplay stage")
        pinned(g/asset["path"],OLD)
        (g/asset["path"]).write_bytes(payload)
        asset["sha256"]=op["resultSha256"]=NEW
        mf["name"]="Gameplay rules and franchise history"
        mf["version"]="1.7.0"
        marker="Local/Assets/FranchiseHistory.enabled"
        (g/marker).write_bytes(MARKER)
        checksum=hashlib.sha256(MARKER).hexdigest()
        mf["assets"].append(dict(id="franchise-history-marker",path=marker,sha256=checksum))
        mf["operations"].append(dict(type="addFile",target="FranchiseHistory.enabled",
            expectedSha256="absent",resultSha256=checksum,asset="franchise-history-marker"))
        write(g/"mod.json",mf)
        for folder in ("Franchise","Startup Videos"):
            p=candidate/folder/"mod.json"
            write(p,dep(read(p)))
        controller=candidate/"Controller Config"/"mod.json"
        controller_manifest=read(controller)
        controller_deps=[d for d in controller_manifest["dependencies"] if d["id"]=="franchise-2026"]
        need(controller_manifest["version"]=="1.3.3" and len(controller_deps)==1
             and controller_deps[0]["version"]=="=1.2.0","Unexpected Controller Config dependency")
        controller_deps[0]["version"]="=1.2.1"
        controller_manifest["version"]="1.3.4"
        write(controller,controller_manifest)
        resolved=tmp/"Resolved"
        resolve(candidate,DB/"Local"/"Staged",DB,resolved)
        for profile in ("VanillaPortable","CoreOnly","Full","Custom"):
            plan(resolved,profile,"franchise-2026,startup-videos" if profile=="Custom" else None)
        writers={}
        for p in resolved.glob("*/mod.json"):
            m=read(p)
            for o in m["operations"]:
                writers.setdefault(o["target"].lower(),[]).append(m["id"])
        for target in ("gameplay.dll","franchisehistory.enabled"):
            need(writers[target]==["gameplay-kickoff"],f"Wrong writer for {target}")
        bad=resolved/"Gameplay"/marker
        bad.write_bytes(b"wrong marker bytes")
        plan(resolved,"Full",reject="asset gameplay-kickoff:franchise-history-marker")
        bad.write_bytes(MARKER)
        clash=resolved/"DuplicateHistory"
        clash.mkdir()
        (clash/"Marker").write_bytes(MARKER)
        copy=dict(mf,id="duplicate-history-test",name="Test-only conflict",dependencies=[],
                  assets=[dict(mf["assets"][-1],path="Marker")],operations=mf["operations"][-1:])
        write(clash/"mod.json",copy)
        plan(resolved,"Full",reject="overlapping modifications")
        replacement={
            CATALOG/"Gameplay"/"mod.json":(g/"mod.json").read_bytes(),
            CATALOG/"Gameplay"/asset["path"]:payload,
            CATALOG/"Gameplay"/marker:MARKER,
            CATALOG/"Franchise"/"mod.json":(candidate/"Franchise"/"mod.json").read_bytes(),
            CATALOG/"Controller Config"/"mod.json":controller.read_bytes(),
            CATALOG/"Startup Videos"/"mod.json":(candidate/"Startup Videos"/"mod.json").read_bytes(),
            ROOT/"Gameplay"/"mod.json":(g/"mod.json").read_bytes(),
            ROOT/"Gameplay"/asset["path"]:payload,
            ROOT/"Gameplay"/marker:MARKER,
            ROOT/"Startup Videos"/"Installer"/"mod.json":
                (candidate/"Startup Videos"/"mod.json").read_bytes(),
        }
        old={p:(p.read_bytes() if p.exists() else None) for p in replacement}
        try:
            for p,body in replacement.items():
                p.parent.mkdir(parents=True,exist_ok=True)
                p.write_bytes(body)
            final=tmp/"Final"
            resolve(CATALOG,DB/"Local"/"Staged",DB,final)
            plan(final,"Full")
            for p,body in replacement.items():
                pinned(p,hashlib.sha256(body).hexdigest())
        except BaseException:
            for p,body in old.items():
                if body is None: p.unlink(missing_ok=True)
                else: p.write_bytes(body)
            raise

if __name__=="__main__":
    main()
