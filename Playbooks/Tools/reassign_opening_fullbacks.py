"""Test-only migration of current natural fullbacks; does not stage or edit saves."""
import argparse
from collections import Counter, defaultdict
import csv
import io
import os
from pathlib import Path
import sys
import tempfile

REPO = Path(__file__).resolve().parents[2]
DB = REPO / "Database"
GAME = REPO.parent / "MaddenNext27"
RESEARCH = DB / "Research/Progression"
sys.path[:0] = [str(DB/"Tools"), str(REPO/"Rosters"), str(RESEARCH)]
from database_tables import PATHS, read, digest, game_closed, make_backup, need, registry, validate_game, validate_rosters, write_payload, dump, finish_backup
from table_codec import export_csv, import_csv, read as read_table
from importance import CLUBS, FREE_AGENT, native_room
from tendency_calibration import tendency

FB, HB, TE, RG = 2, 1, 4, 8
ACTIVE = CLUBS | {FREE_AGENT}
NAMES = {HB:"RB", TE:"TE", RG:"RG"}

def destination(r):
    height, weight = r["PHGT"], 160+r["PWGT"]
    if weight>275 and (r["PSPD"]<=65 or r["PCTH"]<=50):
        return RG
    return TE if height>=72 else HB

def import_rows(data, idx, tag, changes):
    if not changes:
        return data
    original = export_csv(data,idx,tag)
    reader=csv.DictReader(io.StringIO(original))
    rows=list(reader)
    expected=set()
    for key, updates in changes.items():
        entries=[(i,r) for i,r in enumerate(rows) if key==(int(r["TGID"]),int(r["PGID"]))] if tag=="PLAY" else [
            (i,r) for i,r in enumerate(rows)
            if key==(int(r["TGID"]),int(r["PPOS"]),int(r["ddep"]))]
        need(len(entries)==1, f"Expected exactly one {tag} matching {key}")
        i,row=entries[0]
        for field,value in updates.items():
            if row[field]!=str(value):
                expected.add((i,field,value))
                row[field]=str(value)
    text=io.StringIO(newline="")
    writer=csv.DictWriter(text,reader.fieldnames,lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    result,diff=import_csv(data,idx,tag,text.getvalue())
    need({(c.row,c.column,c.after) for c in diff}==expected,"Unplanned import diff")
    final=read_table(result,idx,tag).rows
    need(all(final[i][f]==value for i,f,value in expected),"Archive readback mismatch")
    return result

def candidate(live):
    cwd=Path.cwd()
    os.chdir(RESEARCH)
    try:
        from replay import overall, OVR
    finally:
        os.chdir(cwd)
    path=PATHS["TEMPLATES"]
    team_path=PATHS["TEAMS"]
    opening=read_table(live[path],5,"PLAY").rows
    clubs=defaultdict(list)
    for row in opening:
        if row["TGID"] in ACTIVE:
            clubs[row["TGID"]].append(row)
    need(set(clubs)==ACTIVE and sum(len(r) for r in clubs.values())==2381,"Unexpected opening roster shape")
    _, meta=registry(DB)
    indexes,chart_idx={},{}
    for name,(file,idx,tag) in meta.items():
        if file!=team_path or not name.startswith("TEAMS.") or tag not in {"PLAY","DCHT"}:
            continue
        rows=read_table(live[team_path],idx,tag).rows
        if tag=="PLAY":
            tids={r["TGID"] for r in rows}
            need(len(tids)==1 and tids<=ACTIVE,"Bad team roster members")
            indexes[tids.pop()]=idx
        else:
            for tid in {r["TGID"] for r in rows} & CLUBS:
                chart_idx[tid]=idx
    need(set(indexes)==ACTIVE and set(chart_idx)==CLUBS,"Incomplete opening mirrors")
    moves, roster_changes, depth_changes={}, defaultdict(dict), defaultdict(dict)
    original_chart=read_table(live[path],5,"DCHT").rows
    for tid,team in sorted(clubs.items()):
        mirror={r["PGID"]:r for r in read_table(live[team_path],indexes[tid],"PLAY").rows}
        need(set(mirror)=={r["PGID"] for r in team},f"Roster mirror mismatch, team {tid}")
        new_roster={}
        affected=set()
        for r in team:
            id=r["PGID"]
            fields=set(OVR.values())|{"PGID","POID","TGID","PPOS","PHGT","PWGT","POVR","PTEN","PIMP","PYRP","PFNA","PLNA"}
            need(all(r[f]==mirror[id][f] for f in fields),f"Unexpected player mirror values {id}")
            n=r.copy()
            if r["PPOS"]==FB:
                pos=destination(r)
                n.update(PPOS=pos,POVR=overall(pos,r),PTEN=tendency(pos,r,r["PYRP"]))
                moves[tid,id]=(r,n)
                affected.add(pos)
            new_roster[id]=n
        if not affected:
            continue
        if tid in CLUBS:
            # Native IMP depends on both team mean and positional peers.
            for n,imp in zip(new_roster.values(),native_room((r["PPOS"],r["POVR"]) for r in new_roster.values()),strict=True):
                n["PIMP"]=imp
            charts=[r for r in original_chart if r["TGID"]==tid]
            peer_chart={ (r["PPOS"],r["ddep"]):r["PGID"] for r in read_table(live[team_path],chart_idx[tid],"DCHT").rows if r["TGID"]==tid }
            need({(r["PPOS"],r["ddep"]):r["PGID"] for r in charts}==peer_chart,f"DCHT mirror mismatch {tid}")
            for pos in affected:
                slots=sorted((r for r in charts if r["PPOS"]==pos),key=lambda r:r["ddep"])
                qualified=sorted((r for r in new_roster.values() if r["PPOS"]==pos),
                                 key=lambda r:(-r["POVR"], r["PGID"]))
                eligible=[r["PGID"] for r in qualified]
                eligible.extend(r["PGID"] for r in slots if r["PGID"] not in eligible)
                need(len(eligible)>=len(slots),f"Depth room cannot be filled {tid}/{pos}")
                for r,target in zip(slots,eligible):
                    if r["PGID"]!=target:
                        depth_changes[tid][tid,pos,r["ddep"]]={"PGID":target}
        for old in team:
            id=old["PGID"]
            n=new_roster[id]
            delta={k:n[k] for k in ("PPOS","POVR","PTEN","PIMP") if n[k]!=old[k]}
            if delta:
                roster_changes[tid][tid,id]=delta
    need(len(moves)==19 and Counter(n["PPOS"] for _,n in moves.values())=={TE:17,HB:1,RG:1},
         f"Expected 19 opening FBs (17 TE, 1 RB, 1 RG), saw {len(moves)}")
    result=dict(live)
    for by_team,tag in ((roster_changes,"PLAY"),(depth_changes,"DCHT")):
        compiled={k:v for team in by_team.values() for k,v in team.items()}
        result[path]=import_rows(result[path],5,tag,compiled)
        for tid, data in by_team.items():
            idx=(indexes if tag=="PLAY" else chart_idx)[tid]
            result[team_path]=import_rows(result[team_path],idx,tag,data)
    validate_rosters(result)
    for payload,entries in ((result[path],[5]),(result[team_path],list(indexes.values()))):
        need(all(not any(r["PPOS"]==FB and r["TGID"] in ACTIVE for r in read_table(payload,idx,"PLAY").rows)
                 for idx in entries),"Opening FB remains after import")
    for (tid,id),(r,n) in moves.items():
        print(f'{n["PFNA"]} {n["PLNA"]}: team={tid} height={r["PHGT"]} weight={160+r["PWGT"]} '
              f'SPD={r["PSPD"]} CTH={r["PCTH"]} FB->{NAMES[n["PPOS"]]} OVR {r["POVR"]}->{n["POVR"]}')
    print(f'{len(moves)} positions and {sum(len(x) for x in depth_changes.values())} destination depth slots. '
          'Legacy FB depth slots intentionally preserved.')
    return {k:v for k,v in result.items() if v!=live[k]}

def run(apply=False):
    validate_game(GAME)
    live={p:read(GAME/p) for p in PATHS.values()}
    updated=candidate(live)
    need(set(updated)=={PATHS["TEMPLATES"],PATHS["TEAMS"]},"Unexpected changed archives")
    if not apply:
        return
    game_closed()
    before={key:digest(b) for key,b in live.items()}
    after=before|{key:digest(b) for key,b in updated.items()}
    backup=make_backup(DB)
    write_payload(backup,{p:live[p] for p in updated})
    dump(backup/"receipt.json",{"game":str(GAME),"before":before,"after":after,"scope":"opening-fullback-trial"})
    def assert_snapshot():
        need(all((GAME/p).read_bytes()==v for p,v in live.items()),"Test data changed during preview")
    def prepare(path,data):
        with tempfile.NamedTemporaryFile(dir=(GAME/path).parent,prefix=".opening-roster-",delete=False) as f:
            f.write(data);f.flush();os.fsync(f.fileno())
            return Path(f.name)
    pending={}
    applied=[]
    try:
        assert_snapshot()
        for path,data in updated.items():
            pending[path]=prepare(path,data)
        game_closed()
        assert_snapshot()
        for path,tmp in pending.items():
            os.replace(tmp,GAME/path)
            applied.append(path)
        need(all(digest((GAME/p).read_bytes())==h for p,h in after.items()),"Test archive readback failed")
    except BaseException:
        for path in reversed(applied):
            os.replace(prepare(path,live[path]),GAME/path)
        raise
    finally:
        for p in pending.values():
            p.unlink(missing_ok=True)
    finish_backup(backup)
    print("Both test archives verified. No existing save, draft, or installer stage changed.")
    print("Rollback:",backup)

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply",action="store_true")
    run(parser.parse_args().apply)

