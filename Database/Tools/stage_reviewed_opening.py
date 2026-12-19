"""Promote the explicitly reviewed Dec 19 opening roster and unified runtime.

One-shot local stage; never starts Madden or builds/publishes an installer.
Preserves the prior canonical CSVs, seed, stage and finance pin for rollback.
All source and destination artifacts stay in the Madden project root.
"""
from pathlib import Path
import importlib.util, json, os, shutil, subprocess, sys, tempfile
from collections import Counter

import database_tables as db
from finance_template import protected_tables_digest, PROTECTED_SHA256
from template_capacity import award_slots, CAPACITY
sys.path.insert(0,str(db.REPO/"Rosters"))
from build_roster import member, unpack, records
from db_reader import archive_layout
from current_roster import verify_pair, CLUBS, FA

ROOT=db.ROOT
GAME=db.REPO.parent/"MaddenNext27"
PINS={
 "data0/DB_TEMPLATES.dat":"b9e5204de207ba3c7f19a1297cb47dfb89ff80b0367ca7523401c9bf1d7317d1",
 "data0/DB_TEAMS.dat":"2c972606a7cbac07deb01497ea2a7a63540f826bb0a64b6abc4340638ae6efca",
 "data0/StreamedData.db":"7f4d8f547df2ff494a1cf0d5cf6c9b422d0acbe5acfdf956759d794dae177c2b",
}
RUNTIME="e837537c42f839dd41b75872127dbdbf3d9c58140fa72734e3d661055ec0a8ff"
ALLOWED={
 "data0/DB_TEMPLATES.dat":{3:{"SADP","SLRI"},5:{"PLAY","DCHT","TEAM"},6:{"SADP","SLRI"}},
 "data0/DB_TEAMS.dat":{**{i:{"PLAY"} for i in range(32)},29:{"PLAY","TEAM"},228:{"PLAY"}},
 "data0/StreamedData.db":{}
}
def compare(old,new):
    for path, prior in old.items():
        current=new[path]
        if prior==current:
            continue
        a,b=archive_layout(prior),archive_layout(current)
        db.need(a==b,"Archive member extents changed: "+path)
        found={}
        for i in range(len(a[1])):
            x,y=member(prior,i),member(current,i)
            if x==y:continue
            xs,ys=unpack(x),unpack(y)
            db.need(set(xs)==set(ys),"Table set changed")
            changed={k for k in xs if
                     x[xs[k].start+4:xs[k].end+4]!=y[ys[k].start+4:ys[k].end+4]}
            found[i]=changed
        db.need(found==ALLOWED[path],f"Unapproved archive changes: {path}: {found!r}")
        print(path,":",sum(map(len,found.values())),"reviewed table instances")

def validate(live):
    t=live[db.PATHS["TEMPLATES"]]
    db.need(award_slots(t)==CAPACITY and protected_tables_digest(t)==PROTECTED_SHA256,
            "Finance or Week 18 template mismatch")
    main,players,charts=verify_pair((t,live[db.PATHS["TEAMS"]]))
    roster=[p for team in CLUBS for p in players[team]]
    db.need(len(roster)==1760 and len(players[FA])==621 and
            sum(p["POVR"]>=90 for p in roster)==110 and
            sum(p["POVR"]>=85 for p in roster)==324,"Opening roster distribution mismatch")
    print("Paired archives: 1,760 rostered; 621 FA; 110 at 90+; 324 at 85+")
    for i in (3,6):
        data=member(t,i)
        rules=records(data,"SLRI")[0]
        db.need(rules["SCAD"]==301200000 and rules["SMAD"]==90000000,"Cap/offer ceiling mismatch")
        floors=records(data,"SAYP")
        db.need(len(floors)==19 and floors[0]["SMID"]==885000,"Experience minimum mismatch")
        rows=records(data,"SADP")
        db.need(len(rows)==170 and len({(r["PDRP"],r["SRRI"]) for r in rows})==170,
                "Salary table does not contain 17 x 10 bands")
        if i==3: peer=[{k:v for k,v in r.items() if k!="SFAT"} for r in rows]
        else:db.need(peer==rows,"Salary mirrors diverge")
    years=records(member(t,9),"SAYR")
    db.need(len(years)==30 and all(r["SCIP"]==6 and r["SLIP"]==6 for r in years),"Growth mismatch")
    db.validate_rosters(live)
    print("Cap $301.2M, offer ceiling $90M, 30 years at 6% cap/demand, rookie minimum $885K; 170 paired bands")

def make_docs(work):
    p=ROOT/"_TableIndex.md";text=p.read_text(encoding="utf-8-sig")
    before="| SAYP | [TEMPLATES.SAYP.3.csv]"
    db.need(text.count(before)==1,"Index drift")
    text=text.replace(before,
        "| SADP | [TEMPLATES.SADP.3.csv](TEMPLATES.SADP.3.csv) | data0/DB_TEMPLATES.dat | 3 |\n"
        "| SADP | [TEMPLATES.SADP.6.csv](TEMPLATES.SADP.6.csv) | data0/DB_TEMPLATES.dat | 6 |\n"+before)
    (work/p.name).write_text(text,encoding="utf-8")
    p=ROOT/"_TableDictionary.md";text=p.read_text(encoding="utf-8-sig")
    db.need(text.count("## SAYP\n")==1 and text.count("[SAYP](#sayp)")==1,"Dictionary drift")
    text=text.replace("[SAYP](#sayp)","[SADP](#sadp) · [SAYP](#sayp)")
    text=text.replace("## SAYP\n", """## SADP

| Field | Meaning |
|---|---|
| `PDRP` | Salary position group |
| `SBID` | Signing-bonus demand anchor |
| `SBLA` | Unknown |
| `SBMA` | Unknown |
| `SFAT` | Top-five salary benchmark (member 3 only; effect on ordinary asks unverified) |
| `SIDO` | Base annual demand anchor |
| `SMAD` | Band maximum (not the separate global offer ceiling) |
| `SMID` | Band minimum |
| `SRRI` | Salary rating tier |

## SAYP
""")
    (work/p.name).write_text(text,encoding="utf-8")
    import field_dictionary as fd
    body,files,fields=fd.render(work)
    fd.validate_labels(text,fields)

def push_file(src,dst):
    # Atomic replacement, with every original already in the rollback snapshot.
    with tempfile.NamedTemporaryFile(dir=dst.parent,prefix=".stage-publish-",delete=False) as f:
        tmp=Path(f.name)
        f.write(db.read(src))
    try:
        db.need(db.digest(tmp.read_bytes())==db.digest(src.read_bytes()),"Prepared file mismatch")
        os.replace(tmp,dst)
    finally:tmp.unlink(missing_ok=True)

def main():
    db.need(len(sys.argv)==2 and sys.argv[1]=="--apply","Use --apply only for the reviewed test build")
    db.validate_game(GAME)
    live={p:db.read(GAME/p) for p in db.PATHS.values()}
    db.need({p:db.digest(b) for p,b in live.items()}==PINS,"Test archive pins changed")
    runtime=db.read(GAME/"Gameplay.dll")
    db.need(db.digest(runtime)==RUNTIME,"Combined test runtime changed")
    receipt=db.json_read(ROOT/"Local/Staged/receipt.json")
    old={p:db.read(ROOT/"Local/Staged"/p) for p in live}
    db.need(all(db.digest(old[k])==receipt["archives"][k]["resultSha256"] for k in old),"Prior stage drift")
    prior_csvs={p.name:db.digest(db.read(p)) for p in ROOT.glob("*.csv")}
    db.need(prior_csvs==receipt["tables"],"Unstaged CSV edits exist; reconcile before rebase")
    compare(old,live)
    validate(live)
    work=Path(tempfile.mkdtemp(prefix="ReviewedOpeningStage-",dir=ROOT/"Local"))
    candidate=work/"Database";candidate.mkdir(); (candidate/"Local").mkdir()
    meta,_=db.registry(ROOT)
    meta["seed"]=PINS
    for n in ("TEMPLATES.SADP.3.csv","TEMPLATES.SADP.6.csv"):
        db.need(n not in meta["tables"],"SADP already registered")
        meta["tables"][n]=n
    db.dump(candidate/"_tables.json",meta)
    db.write_payload(candidate/"Local"/"Seed",live)
    _,names=db.registry(candidate)
    for n,(p,i,t) in names.items():
        with (candidate/n).open("x",encoding="utf-8-sig",newline="") as f:
            f.write(db.export_csv(live[p],i,t))
    make_docs(candidate)
    db.write_payload(candidate/"Local"/"ReleaseRuntime",{"Gameplay.dll":runtime})
    db.dump(candidate/"Local"/"FinanceRelease.json",{
        "schemaVersion":2,"gameplaySha256":RUNTIME,"protectedFinanceTablesSha256":PROTECTED_SHA256})
    # Build and independently decode three deltas from official stock, without touching canonical stage.
    db.stage(candidate,True,"no-sync")
    newstage=candidate/"Local"/"Staged"
    for p,b in live.items():db.need(db.read(newstage/p)==b,"Staged archive differs from reviewed test input")
    db.need(db.read(newstage/"Gameplay.Finance.dll")==runtime,"Staged runtime mismatch")
    spec=importlib.util.spec_from_file_location("stage_resolver",db.REPO/"Installer_Source"/"Stage-DatabasePayload.py")
    resolver=importlib.util.module_from_spec(spec);spec.loader.exec_module(resolver)
    catalog=work/"ResolvedCatalog"
    base=db.REPO/"Franchise"/"Budgets"/"Local"/"Finance2026"/"Catalog"
    resolver.resolve(base,newstage,candidate,catalog)
    cli=db.REPO/"Installer_Source"/"Local"/"Build"/"Madden05ModTool.exe"
    for profile, extra in [("Full",[]),("VanillaPortable",[]),("CoreOnly",[]),("Custom",["--select","franchise-2026"])]:
        subprocess.run([str(cli),"plan","--mods",str(catalog),"--profile",profile,
                        "--manifest",str(work/(profile+".json")),*extra],check=True)
    plan=db.json_read(work/"Full.json")
    outputs={x["path"].casefold():x["sha256"].lower() for x in plan["files"]}
    for p,h in {**PINS,"Gameplay.dll":RUNTIME}.items():
        db.need(outputs.get(p.casefold())==h,"Full installer plan lost "+p)
    db.need("maddenmods.next" in outputs and not any(x.endswith(".enabled") for x in outputs),
            "Runtime bundle lost or loose markers reintroduced")
    installed=db.json_read(GAME/"madden05-build.json")
    differences=[]
    for item in installed["files"]:
        rel=item["path"]; disk=db.read(GAME/rel); desired=outputs.get(rel.casefold())
        if db.digest(disk)!=desired:
            differences.append((rel,db.digest(disk),desired))
    db.need({d[0] for d in differences} <= {"MaddenDisplay.ini"},"Unreconciled mod-owned files: "+str(differences))
    db.need({p:db.digest(db.read(GAME/p)) for p in PINS}==PINS and db.digest(db.read(GAME/"Gameplay.dll"))==RUNTIME,"Live sources changed during stage")
    db.need({p.name:db.digest(db.read(p)) for p in ROOT.glob("*.csv")}==prior_csvs,"CSV edits during stage")
    # Publish after complete offline verification; leave a rollback copy of the previous seeds and stage.
    backup=db.make_backup(ROOT)
    files=[*prior_csvs,"_tables.json","_TableIndex.md","_TableDictionary.md","Local/FinanceRelease.json"]
    if (ROOT/"Local/Sync Checkpoint.json").exists():files.append("Local/Sync Checkpoint.json")
    for name in files:
        dest=backup/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(ROOT/name,dest)
    db.need(not (ROOT/"Local/ReleaseRuntime").exists(),"Unexpected existing unified release runtime")
    moved=[];published=[];new_files=[*names,"_tables.json","_TableIndex.md","_TableDictionary.md","Local/FinanceRelease.json"]
    try:
        for name in ("Seed","Staged"):
            src=ROOT/"Local"/name;dest=backup/"Local"/name
            src.rename(dest);moved.append(name)
        for name in ("Seed","Staged","ReleaseRuntime"):
            (candidate/"Local"/name).rename(ROOT/"Local"/name);published.append(name)
        for name in new_files:push_file(candidate/name,ROOT/name)
        # A previous sync checkpoint belongs to the prior registry, not the new row identities.
        (ROOT/"Local/Sync Checkpoint.json").unlink(missing_ok=True)
        current=db.json_read(ROOT/"Local/Staged/receipt.json")
        db.need({p.name:db.digest(db.read(p)) for p in ROOT.glob("*.csv")}==current["tables"],"Final receipt CSV mismatch")
        db.need(all(db.digest(db.read(ROOT/"Local/Staged"/p))==h for p,h in PINS.items()),"Final stage mismatch")
        db.need(db.digest(db.read(ROOT/"Local/Staged/Gameplay.Finance.dll"))==RUNTIME,"Final runtime mismatch")
    except Exception:
        for name in new_files:
            if (backup/name).exists():push_file(backup/name,ROOT/name)
            elif (ROOT/name).exists():(ROOT/name).unlink()
        if (backup/"Local/Sync Checkpoint.json").exists():push_file(backup/"Local/Sync Checkpoint.json",ROOT/"Local/Sync Checkpoint.json")
        for name in reversed(published):
            (ROOT/"Local"/name).rename(candidate/"Local"/name)
        for name in reversed(moved):
            (backup/"Local"/name).rename(ROOT/"Local"/name)
        raise
    db.dump(backup/"receipt.json",{"scope":"previous canonical seed and installer stage","new":PINS,"gameplay":RUNTIME})
    db.finish_backup(backup)
    db.dump(ROOT/"Local/Staged/verification.json",{"profiles":["Full","VanillaPortable","CoreOnly","Custom franchise-2026"],
        "fullOutputs":outputs,"desktopOnlyDifferences":differences,"sourcePins":PINS,"gameplaySha256":RUNTIME})
    print("PUBLISHED canonical CSVs and Staged installer assets; no installer built")
    print("Remaining desktop differences: ",differences)
    print("Rollback: ",backup)
    # Work directory was allocated locally by this script. Clean only its verified path.
    db.need(work.resolve().parent==(ROOT/"Local").resolve() and work.name.startswith("ReviewedOpeningStage-"),"Unexpected scratch path")
    shutil.rmtree(work)
if __name__=="__main__":main()
