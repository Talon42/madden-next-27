"""Build the canonical raw-table CSVs into three Patch 6 data archives."""
import argparse
from collections import Counter
from datetime import datetime
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile

from table_codec import CellChange, export_csv, import_csv, read as read_table

ROOT=Path(__file__).resolve().parents[1]
REPO=ROOT.parent
EXE_HASH="d809321038aefa0e0ceba439475820293f5dc17a5096a52d4f0e5dd4f133cfeb"
PATHS={"TEMPLATES":"data0/DB_TEMPLATES.dat","TEAMS":"data0/DB_TEAMS.dat","STREAM":"data0/StreamedData.db"}
TABLE_NAME=re.compile(r"(TEMPLATES|TEAMS|STREAM)\.([A-Za-z0-9]{4})(?:\.(0|[1-9][0-9]*))?\.csv\Z")

def need(ok, why):
    if not ok:
        raise ValueError(why)

def digest(data):
    return sha256(data).hexdigest()

def read(path):
    info=path.lstat()
    need(path.is_file() and not path.is_symlink() and not (getattr(info,"st_file_attributes",0)&0x400),
         f"Expected a regular file: {path}")
    return path.read_bytes()

def json_read(path):
    return json.loads(read(path))

def dump(path, value):
    path.write_text(json.dumps(value,indent=2,ensure_ascii=True)+"\n",encoding="utf-8")

def spec(name):
    m=TABLE_NAME.fullmatch(name)
    need(m is not None,f"Invalid table filename: {name}")
    alias, table, index=m.groups()
    need((alias=="STREAM")==(index is None),f"Bad archive member in {name}")
    return PATHS[alias], int(index) if index is not None else None, table

def registry(root):
    meta=json_read(root/"_tables.json")
    need(meta.get("schema")==2,"Unsupported table registry")
    files=meta["tables"]
    need(isinstance(files,dict) and files,"Empty or invalid table registry")
    names={}
    for name,coordinate in files.items():
        target=spec(coordinate)
        short=re.sub(r"\.[0-9]+\.csv$", ".csv", coordinate)
        if target[0]==PATHS["TEAMS"]:
            label=meta["team_labels"].get(str(target[1]),"")
            need(re.fullmatch(r"[A-Z]{2,3}",label) is not None,f"Missing club code for {coordinate}")
            need(name==f"TEAMS.{label}.{target[2]}.csv",f"Invalid club CSV name: {name}")
        else:
            need(name in {coordinate,short},f"Invalid CSV name for {coordinate}: {name}")
        names[name]=target
    need(len(set(names.values()))==len(names),"Duplicate game table in registry")
    need(set(meta["seed"])==set(PATHS.values()),"Registry must pin the three known seed archives")
    return meta, names

def init(root, game):
    """One-time capture; never overwrites editable CSVs."""
    meta,names=registry(root)
    need(not (root/"Build Data"/"Seed").exists(),"Seed already exists; do not re-export over canonical tables")
    need(not any(root.glob("*.csv")),"CSV already exists; refusing to overwrite it")
    validate_game(game)
    blobs={name:read(game/name) for name in PATHS.values()}
    need({k:digest(v) for k,v in blobs.items()}==meta["seed"],"Game differs from audited migration seed")
    tables={}
    for name in names:
        path,index,table=names[name]
        content=export_csv(blobs[path],index,table)
        result,changes=import_csv(blobs[path],index,table,content)
        need(result==blobs[path] and not changes,f"{name} failed the byte-exact round trip")
        tables[name]=content
    seed=root/"Build Data"/"Seed"
    seed.mkdir(parents=True)
    try:
        for path,blob in blobs.items():
            p=seed/path
            p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(blob)
        for name,content in tables.items():
            with (root/name).open("x",encoding="utf-8-sig",newline="") as out:out.write(content)
    except Exception:
        print(f"Initialization interrupted; retain {seed} and inspect which files were written.",file=sys.stderr)
        raise
    print(f"Exported {len(tables)} modded tables. Every unchanged table round-tripped byte for byte.")

def compile_tables(root, overlays=None):
    meta,names=registry(root)
    actual={p.name for p in root.glob("*.csv")}
    need(actual==set(names),f"Missing tables: {sorted(set(names)-actual)}; unexpected CSVs: {sorted(actual-set(names))}")
    seed={p:read(root/"Build Data"/"Seed"/p) for p in PATHS.values()}
    need({k:digest(v) for k,v in seed.items()}==meta["seed"],"Seed archives changed; restore the original seed")
    result=dict(seed)
    hashes,changes={},{}
    for name in names:
        path,index,table=names[name]
        raw=overlays[name] if overlays and name in overlays else read(root/name)
        hashes[name]=digest(raw)
        try: result[path], diff=import_csv(result[path],index,table,raw.decode("utf-8-sig"))
        except (ValueError,UnicodeError) as exc:raise ValueError(f"{name}: {exc}") from exc
        if diff:changes[name]=diff
    # Keeping separate values must not allow a broken roster in either mode.
    if any(names[name][2] in {"PLAY","DCHT"} for name in changes):
        validate_rosters(result)
    seats={"SCAP","SCUE","SCLL","SCML","SCUL","SCCS","SCLB"}
    for name,diff in changes.items():
        path,index,table=names[name]
        touched={c.row for c in diff if c.column in seats}
        if table=="STAD" and touched:
            rows=read_table(result[path],index,table).rows
            for i in touched:
                row=rows[i]
                need(row["SCAP"]==sum(row[field] for field in seats-{"SCAP"}),
                     f"{name} row {i}: SCAP must equal the sum of its seat categories")
    # Native Fantasy Draft capacity must also cover the current opening roster.
    from template_capacity import expand_fantasy_draft
    result[PATHS["TEMPLATES"]]=expand_fantasy_draft(result[PATHS["TEMPLATES"]])
    return seed,result,hashes,changes


def validate_rosters(result):
    for alias, entries in (("TEMPLATES",(5,)),("TEAMS",(*range(32),228))):
        data=result[PATHS[alias]]
        for entry in entries:
            groups={}
            for p in read_table(data,entry,"PLAY").rows:
                groups.setdefault(p["TGID"],[]).append(p["PGID"])
            charts=() if entry==228 else read_table(data,entry,"DCHT").rows
            slots=Counter()
            for r in charts:
                team=r["TGID"]
                if not 1<=team<=32:
                    continue
                key=(team,r["PPOS"],r["ddep"])
                slots[key]+=1
                need(r["PGID"] in groups.get(team,()),f"{alias} entry {entry}: depth chart points outside team {team}")
            need(not slots or max(slots.values())==1,f"{alias} entry {entry}: duplicate depth chart slot")
            for team, players in groups.items():
                if team in {*range(1,33),1009}:
                    need(len(players)==len(set(players)) and (team==1009 or len(players)<=55),
                         f"{alias} entry {entry}: invalid player count or duplicate IDs on team {team}")

def prepare_tables(root,yes,policy):
    import table_sync as sync
    seed,result,hashes,changes=compile_tables(root)
    overlays,journal=sync.review(root,seed,result,hashes,changes,yes,policy)
    if overlays:
        _,result,merged_hashes,changes=compile_tables(root,overlays)
        sync.verify_snapshot(root,hashes)
    else:
        merged_hashes=hashes
    return seed,result,merged_hashes,changes,overlays,journal,hashes

def observed_changes(root, before, after, allow_new_career_rows=False):
    _,names=registry(root)
    result={}
    for name in names:
        path,index,table=names[name]
        if before[path]==after[path]:continue
        first=read_table(before[path],index,table)
        last=read_table(after[path],index,table)
        player_stats={p+s for p in ("PC","PS") for s in ("DE","KI","KP","NG","OF","OL")}
        if allow_new_career_rows and table in player_stats and not first.rows and (last.rows or first.columns!=last.columns):
            # Structural opening-history publication can fill empty tables and use
            # the broader matching stock career schema in team copies. This is
            # a summary only; the editor still rejects unreviewed row/schema changes.
            extras={"PCDE":{"cdtl","cdpd","cslR","clbl","clsa"},"PCOF":{"cuyh","ccdr","cu2y"},"PCKI":{"ckfb","ckeb"}}
            need(set(first.columns)<=set(last.columns) and set(last.columns)-set(first.columns)<=extras.get(table,set()),f"Unexpected seed schema change: {name}")
            print(f"  {name}: {len(last.rows)} new player stat records from reviewed seed")
            continue
        need(first.columns==last.columns,f"Unexpected schema change: {name}")
        changes=[]
        for i,(prev,now) in enumerate(zip(first.rows,last.rows,strict=True)):
            changes.extend(CellChange(i,col,prev[col],now[col]) for col in first.columns if prev[col]!=now[col])
        if changes:result[name]=changes
    return result

def summary(changes, source="the migration seed"):
    print(f"{sum(len(rows) for rows in changes.values())} cells differ from {source}:")
    for name,rows in changes.items():
        cols=Counter(c.column for c in rows)
        print(" ",name,", ".join(f"{col}: {n}" for col,n in sorted(cols.items())))
        for c in rows[:4]:
            print(f"    row {c.row}, {c.column}: {c.before!r} -> {c.after!r}")

def confirm(prompt, yes):
    if not yes:need(input(prompt+" Type YES to continue: ").strip()=="YES","Cancelled; no files changed")

def plain_dir(path):
    info=path.lstat()
    need(path.is_dir() and not path.is_symlink() and not (getattr(info,"st_file_attributes",0)&0x400),
         f"Expected a regular folder: {path}")

def make_backup(root):
    """Allocate a dated, local-only backup folder for one run."""
    parent=root/"Backup"
    parent.mkdir(exist_ok=True)
    plain_dir(parent)
    while True:
        folder=parent/datetime.now().strftime("%Y-%m-%d_%H-%M-%S-%f")
        try:
            folder.mkdir()
        except FileExistsError:
            continue
        (folder/".writing").touch(exist_ok=False)
        return folder


BACKUP_FORMAT="%Y-%m-%d_%H-%M-%S-%f"
BACKUP_LIMIT=5


def _ordinary(path, mode):
    try:
        info=path.lstat()
    except FileNotFoundError:
        return False
    return mode(info.st_mode) and not (getattr(info,"st_file_attributes",0)&0x400)


def _backup_timestamp(name):
    try:
        date=datetime.strptime(name,BACKUP_FORMAT)
        return date if date.strftime(BACKUP_FORMAT)==name else None
    except ValueError:
        return None


def finish_backup(folder):
    """After successful publication keep only the five newest completed backups."""
    parent=folder.parent
    try:
        plain_dir(parent)
        plain_dir(folder)
        base=parent.resolve(strict=True)
        need(folder.resolve(strict=True)==base/folder.name and _backup_timestamp(folder.name) is not None,
             f"Unexpected backup folder: {folder}")
        (folder/".writing").unlink()
        backups=[]
        for path in base.iterdir():
            stamp=_backup_timestamp(path.name)
            if stamp and _ordinary(path,stat.S_ISDIR) and not os.path.lexists(path/".writing"):
                backups.append((stamp,path))
        # The run that just finished must retain its rollback even if the PC time went backwards.
        current=base/folder.name
        keep={current}
        for _,path in sorted(backups,reverse=True):
            if len(keep)==BACKUP_LIMIT:
                break
            keep.add(path)
        for _,path in backups:
            if path in keep or path.parent!=base or path.resolve(strict=True)!=base/path.name:
                continue
            stack=[path]
            safe=True
            while stack and safe:
                checked=stack.pop()
                if not _ordinary(checked,stat.S_ISDIR):
                    safe=False
                    break
                for entry in checked.iterdir():
                    if _ordinary(entry,stat.S_ISDIR):
                        stack.append(entry)
                    elif not _ordinary(entry,stat.S_ISREG):
                        safe=False
                        break
            if not safe:
                print(f"Skipped backup retention for {path.name}: unexpected file or link.",file=sys.stderr)
                continue
            shutil.rmtree(path)
    except (OSError,ValueError) as exc:
        # A cleanup problem must not masquerade as a failed database write.
        print(f"Could not finish database backup retention: {exc}",file=sys.stderr)


def validate_game(game):
    plain_dir(game);plain_dir(game/"data0")
    need(not game.is_relative_to(REPO),"Pick a test installation outside the mod repository")
    need(digest(read(game/"mainapp.exe"))==EXE_HASH,"Not the supported Madden 05 US Patch 6 installation")
    for path in PATHS.values():read(game/path)

def game_closed():
    if os.name!="nt":return
    cmd=["powershell.exe","-NoProfile","-NonInteractive","-Command",
         "if(Get-Process -Name mainapp,MaddenNext27 -ErrorAction SilentlyContinue){exit 3}else{exit 0}"]
    need(subprocess.run(cmd,check=False).returncode==0,"Close Madden before importing tables")

def write_payload(folder, result):
    for path,data in result.items():
        file=folder/path
        file.parent.mkdir(parents=True,exist_ok=True)
        file.write_bytes(data)
        need(read(file)==data,f"Staged file readback differs: {path}")

def stage(root, yes, policy=None):
    from table_sync import commit_csvs
    _,result,hashes,changes,overlays,journal,original=prepare_tables(root,yes,policy)
    from template_capacity import expand_awards, CAPACITY
    result[PATHS["TEMPLATES"]]=expand_awards(result[PATHS["TEMPLATES"]])
    print(f"Franchise template: AWPL reserves {CAPACITY} player-award slots.")
    finance = None
    active_finance = root/"Build Data"/"FinanceRelease.json"
    if active_finance.is_file():
        from finance_template import compose, protected_tables_digest, PROTECTED_SHA256
        pair = json_read(active_finance)
        key = PATHS["TEMPLATES"]
        if pair.get("schemaVersion") in (2, 3, 4):
            # The unified release runtime is deliberately separate from transient
            # build outputs. Restaging an unrelated CSV doesn't discard modules.
            need(set(pair)=={"schemaVersion","gameplaySha256","protectedFinanceTablesSha256"},
                 "Invalid unified finance release pin")
            runtime_name="MaddenMods.dll" if pair["schemaVersion"] in (3, 4) else "Gameplay.dll"
            runtime=read(root/"Build Data"/"ReleaseRuntime"/runtime_name)
            if pair["schemaVersion"] in (3, 4):
                need(b"MaddenModsLaunchV1\0" in runtime, "Combined runtime export missing")
            need(digest(runtime)==pair["gameplaySha256"],"Unified runtime changed; reverify and re-pin")
            need(pair["protectedFinanceTablesSha256"]==PROTECTED_SHA256==
                 protected_tables_digest(result[key]),"Verified wide finance table bodies changed")
            modules=("team-rating-trial","franchise-edit-player","franchise-tendency","owner-cash-trial","owner-revenue-trial",
                     "franchise-2026","franchise-history","franchise-depth-chart","startup-videos",
                     "kickoff-touchback","kickoff-tee","overtime","MaddenMods.NEXT")
            need(all(s.encode("utf-16le") in runtime for s in modules),
                 "Unified runtime is missing a required module")
            need(b"player career grid base year legacy=" in runtime and
                 "Owner Mode history and Player Information historical awards enabled".encode("utf-16le") in runtime,
                 "Unified runtime is missing verified career grid and player awards support")
            need("Owner annual cash arithmetic and shared finance display use wide dollars and billions".encode("utf-16le") in runtime,
                 "Unified runtime is missing the verified billions display")
            if pair["schemaVersion"] in (3, 4):
                sim_modules=("franchise-sim-pace-trial","franchise-sim-pass-trial",
                             "franchise-sim-efficiency-trial","franchise-sim-kicking-trial",
                             "franchise-sim-decision-trial","franchise-coach-personality-trial",
                             "franchise-sim-third-down-trial","franchise-sim-down-pass-trial",
                             "franchise-sim-player-allocation-trial","RB1 (55-100) philosophies")
                if pair["schemaVersion"] == 3:
                    sim_modules += ("Third completion -13, fourth -22",
                                    "HB2/HB3/TE2 receiving rotation",
                                    "positive QB gains scaled to 7/8")
                else:
                    # Schema 4 preserves the functional legacy checks and
                    # substitutes explicit verified SIM048 profile markers.
                    sim_modules += (
                        "Comprehensive: early-down HB normal draw gate 7/8 vs half; pocket223; QB gains unchanged",
                        "Comprehensive: 40+ FG slope3 offset-118, short/punt/range unchanged; XP threshold 96",
                        "SIM045 Opportunity: ordinary run threshold -4, WR1/2 -1 each, TE/HB +1 each; HB1 role remap and injury unchanged",
                        "Quick-sim injury severity Trial44 follow-up: cached HB role promotion +10pp",
                        "install_ok sites=2 ordinary run threshold -4; WR1/WR2 -1 each, TE/HB +1 each",
                        "replacement-progression","progression-week-recovery-test",
                        "fullback-ui-test","fullback-draft-test","fullback-pro-bowl-test",
                        "kickoff-personnel-test","market-deadline","CPU specialist maintenance and cut priority armed.")
                    # Accept the two exact reviewed diagnostics: legacy SIM048
                    # and the approved experimental defensive-coaching successor.
                    parent_markers = (
                        "Comprehensive: red zone -4; third -13, fourth -22; outside20 excess-15 compression 1/12",
                        "Defensive coaching candidate with comprehensive parent: red zone -4; third -13, fourth -22; outside20 excess-15 compression 1/12 (test only)")
                    need(any(marker.encode("utf-16le") in runtime for marker in parent_markers),
                         "Unified release runtime lacks the verified comprehensive passing parent")
                    need(b"policy=temporary_active_qb" in runtime,
                         "Unified release runtime lacks the verified temporary active QB policy")
                need(all(s.encode("utf-16le") in runtime for s in sim_modules),
                     "Unified release runtime is missing the approved quick-sim/coach profile")
                need("franchise-rookie-scale-test".encode("utf-16le") in runtime,
                     "Unified release runtime is missing fixed draft-slot rookie contracts")
                need("franchise-sim-trace".encode("utf-16le") not in runtime,
                     "Diagnostic simulation tracing cannot enter the release runtime")
            finance={"templateSha256":digest(result[key]),"gameplaySha256":digest(runtime)}
        else:
            donor = REPO/"Database"/"Build Inputs"/"Legacy Finance Template.dat"
            runtime = read(REPO/"Gameplay"/"Build Data"/"FinanceCandidate"/"Gameplay.dll")
            result[key] = compose(result[key],read(donor))
            finance = {"templateSha256":digest(result[key]),"gameplaySha256":digest(runtime)}
            need(pair==finance,"Finance candidate pair changed; verify and re-pin it before staging")
    staged=root/"Build Data"/"Staged"
    if (staged/"receipt.json").exists():
        prior=json_read(staged/"receipt.json").get("archives",{})
        if set(prior)==set(result):
            old={name:read(staged/name) for name in result}
            need(all(digest(data)==prior[name]["resultSha256"] for name,data in old.items()),
                 "Previous stage changed outside the builder")
            summary(observed_changes(root,old,result,allow_new_career_rows=True),"the last installer stage")
        else:summary(changes)
    else:summary(changes)
    confirm("Stage these tables for the next installer build?",yes)
    build_data=root/"Build Data"
    with tempfile.TemporaryDirectory(dir=build_data,prefix="installer-stage-") as tmp:
        payload=Path(tmp)/"payload";payload.mkdir()
        write_payload(payload,result)
        receipt=payload/"receipt.json"
        seed={"schema":1,"files":{p:{"sha256":digest(b)} for p,b in result.items()},"csvs":hashes}
        if finance:
            write_payload(payload,{"Gameplay.Finance.dll":runtime})
            seed["finance"]=finance
        dump(receipt,seed)
        subprocess.run([sys.executable,"-B",str(REPO/"Installer_Source"/"Stage-DatabasePayload.py"),
                        "--output",str(payload),"--receipt",str(receipt)],check=True)
        commit_csvs(root,overlays,journal,original)
        target=build_data/"Staged"
        previous=None
        if target.exists():
            plain_dir(target)
            previous=Path(tmp)/"previous"
            target.rename(previous)
        try:payload.rename(target)
        except OSError:
            if previous:previous.rename(target)
            raise
    print(f"Validated installer assets staged at {target}. Installer not rebuilt.")

def test_import(root, game, yes, policy=None):
    game_closed()
    validate_game(game)
    from table_sync import commit_csvs
    seed,result,hashes,changes,overlays,journal,original=prepare_tables(root,yes,policy)
    key=digest(str(game).casefold().encode())[:16]
    records=root/"Build Data"/"Test Imports"/key
    marker=records/"last.json"
    old=json_read(marker) if marker.exists() else {}
    expect=old.get("after",{})
    live={p:read(game/p) for p in PATHS.values()}
    desired={p:digest(b) for p,b in result.items()}
    for path,data in live.items():
        need(digest(data) in {digest(seed[path]),desired[path],expect.get(path)},
             f"Unexpected changes in {path}. Restore the known build or a prior backup rather than overwrite them.")
    updates={p:b for p,b in result.items() if b!=live[p]}
    print(f"Test build: {game}")
    summary(observed_changes(root,live,result),"this installation")
    if not updates:
        if overlays:
            confirm("Save the CSV sync without touching the test installation?",yes)
            commit_csvs(root,overlays,journal,original)
        print("Every archive already matches. Nothing written.");return
    print("Files to replace:",", ".join(updates))
    confirm("Back up and replace these test-build files?",yes)
    game_closed()
    for p in live:need(read(game/p)==live[p],f"{p} changed during preview")
    records.mkdir(parents=True,exist_ok=True)
    backup=make_backup(root)
    write_payload(backup,{p:live[p] for p in updates})
    dump(backup/"receipt.json",{"game":str(game),"before":{p:digest(b) for p,b in live.items()},"after":desired})
    prepared={}; applied=[]
    try:
        for p,b in updates.items():
            with tempfile.NamedTemporaryFile(dir=(game/p).parent,prefix=".madden-db-",delete=False) as f:
                prepared[p]=Path(f.name); f.write(b); f.flush(); os.fsync(f.fileno())
            need(read(prepared[p])==b,f"Prepared archive mismatch: {p}")
        game_closed()
        for p in live:need(read(game/p)==live[p],f"{p} changed before apply")
        commit_csvs(root,overlays,journal,original,backup)
        for p,f in prepared.items():
            os.replace(f,game/p)
            applied.append(p)
            need(digest(read(game/p))==desired[p],f"Installed verification failed: {p}")
        temporary=backup/"last.json"
        dump(temporary,{"game":str(game),"after":desired,"csvs":hashes,"backup":str(backup)})
        os.replace(temporary,marker)
    except Exception:
        for p in reversed(applied):
            with tempfile.NamedTemporaryFile(dir=(game/p).parent,prefix=".madden-restore-",delete=False) as f:
                f.write(read(backup/p)); restore=Path(f.name)
            os.replace(restore,game/p)
        raise
    finally:
        for f in prepared.values():f.unlink(missing_ok=True)
    finish_backup(backup)
    print(f"Imported {len(updates)} archive(s). Backup: {backup}. Existing saves were not changed.")

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root",type=Path,default=ROOT,help=argparse.SUPPRESS)
    sub=cli.add_subparsers(dest="mode",required=True)
    for mode in ("init","stage","test-import","check"):
        p=sub.add_parser(mode)
        if mode in ("init","test-import"):p.add_argument("--game",type=Path,required=True)
        if mode in ("stage","test-import"):
            p.add_argument("--yes",action="store_true")
            p.add_argument("--sync-policy",choices=("sync","no-sync"),help="explicit policy for noninteractive operation")
    a=cli.parse_args()
    if getattr(a,"sync_policy",None) and not a.yes:cli.error("--sync-policy requires --yes")
    try:
        if a.mode=="init":init(a.root,a.game.absolute())
        elif a.mode=="stage":stage(a.root,a.yes,a.sync_policy)
        elif a.mode=="test-import":test_import(a.root,a.game.absolute(),a.yes,a.sync_policy)
        else:
            _,_,_,changes=compile_tables(a.root); summary(changes)
    except (OSError,ValueError,subprocess.SubprocessError,EOFError) as e:
        cli.exit(1,f"Database build stopped: {e}\n")

if __name__=="__main__":
    main()
