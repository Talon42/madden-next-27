"""Review and synchronize proven duplicate records using a three-way comparison."""
from collections import defaultdict
import csv
from dataclasses import dataclass
from io import StringIO
import json
import os
import tempfile
from pathlib import Path

from database_tables import PATHS, digest, finish_backup, json_read, make_backup, need, read, read_table, registry

CLUBS = frozenset(range(1, 33))
JOURNAL = "Sync Checkpoint.json"

# Source relationships are pinned to the installed seed, not guessed from
# column names or row order. Franchise-only rows and other datasets stay local.
KEYS = {
    "PLAY": ("TGID", "PGID"),
    "COCH": ("TGID", "COPS", "CCID"),
    "TEAM": ("TGID", "TOID", "TSNA"),
    "DCHT": ("TGID", "PPOS", "ddep"),
    "OTGO": ("TGID", "OWGT"),
    "SAYP": ("PYRP",),
    "SADP": ("PDRP", "SRRI"),
    "SLRI": (),
    "PLAB": ("BOFF", "BGID"),
    **{table: ("PGID",) for table in ("PCDE","PCKI","PCKP","PCNG","PCOF","PCOL")},
    **{table: ("PGID","SEYR") for table in ("PSDE","PSKI","PSKP","PSOF","PSOL")},
    "PSNG": ("PGID","SEYR","sgYY"),
}
PROTECTED = {
    "PLAY": {"TGID", "PGID", "PPOS", "POID"},
    "COCH": {"TGID", "COPS", "CCID", "CHID", "CDID", "CPID"},
    "TEAM": {"TGID", "TOID", "TSNA", "FRID", "CGID", "DGID", "LGID", "SGID", "TSID", "CYID"},
    "DCHT": {"TGID", "PPOS", "ddep"},
    "OTGO": {"TGID", "OWGT"},
    "SAYP": {"PYRP"},
    "SADP": {"PDRP", "SRRI"},
    "PLAB": {"BOFF", "BGID", "BORD", "PI34"},
    **{table: {"PGID"} for table in ("PCDE","PCKI","PCKP","PCNG","PCOF","PCOL")},
    **{table: {"PGID","SEYR"} for table in ("PSDE","PSKI","PSKP","PSOF","PSOL")},
    "PSNG": {"PGID","SEYR","sgYY"},
}

@dataclass(frozen=True)
class Cell:
    name: str
    row: int
    field: str
    seed: object
    value: object

@dataclass(frozen=True)
class Issue:
    label: str
    cells: tuple
    reason: str
    safe: bool = False
    winner: object = None


def index_rows(table, rows):
    out = {}
    for row_id, row in enumerate(rows):
        if table in {"PLAY", "DCHT", "COCH", "TEAM", "OTGO"}:
            if row["TGID"] not in CLUBS and not (table == "PLAY" and row["TGID"] == 1009):
                continue
        key = tuple(row[k] for k in KEYS[table])
        need(key not in out, f"Duplicate sync identity in {table}: {key}")
        out[key] = row_id
    return out


def locate_groups(names, seed, result, changes):
    touched = {names[name][2] for name in changes}
    domains = set(KEYS) & touched
    logo_sources = {"CTLC": "TDNA", "CTLG": "CTDN"}
    logos = bool(touched & {"TEAM", *logo_sources})
    if logos:
        domains.add("TEAM")
    groups = defaultdict(list)
    catalogs = {}
    for name, (path, member, table) in names.items():
        if table not in domains and not (logos and table in logo_sources):
            continue
        original = read_table(seed[path], member, table)
        edited = read_table(result[path], member, table) if name in changes else original
        catalogs[name] = original.rows, edited.rows
        if table in domains:
            for key, pos in index_rows(table, original.rows).items():
                groups[table, key].append((name, pos))
    if logos:
        for name, (_, _, table) in names.items():
            if table not in logo_sources:
                continue
            field = logo_sources[table]
            by_label = defaultdict(list)
            for pos,row in enumerate(catalogs[name][0]):
                by_label[row[field]].append(pos)
            for (domain,key), copies in list(groups.items()):
                if domain != "TEAM" or len(copies) < 2:
                    continue
                labels = {catalogs[n][0][i]["TDNA"] for n,i in copies}
                if len(labels) != 1:
                    continue
                positions = by_label[next(iter(labels))]
                if len(positions) == 1:
                    groups["TEAM logo",key].append((name,positions[0],field))
        for (domain,key), copies in list(groups.items()):
            if domain == "TEAM logo":
                groups["TEAM",key].extend(copies)
                del groups[domain,key]
    active = {name:{(c.row,c.column) for c in records} for name,records in changes.items()}
    for (table, key), locations in groups.items():
        # Active league records are expected in each verified copy. A missing
        # or different key is a review item, never a positional match.
        expected = 3 if table in {"TEAM","COCH"} else 2
        reason = None
        if len([loc for loc in locations if len(loc)==2]) < expected:
            reason = "no verified matching record in every expected copy; edit manually"
        if table in {"PLAY","COCH"}:
            identity = ("PFNA","PLNA") if table == "PLAY" else ("CLNA",)
            signatures = {tuple(catalogs[n][0][i][f] for f in identity) for n,i in locations}
            if len(signatures) != 1:
                reason = "seed IDs point to different people; edit manually"
        fields = defaultdict(list)
        for location in locations:
            name, pos, *logo = location
            original, edited = catalogs[name]
            for field in logo or original[pos].keys():
                logical = "TDNA" if logo else field
                fields[logical].append(Cell(name,pos,field,original[pos][field],edited[pos][field]))
        for field, cells in fields.items():
            if (len(cells) < 2 and reason is None) or not any((c.row,c.field) in active.get(c.name,()) for c in cells):
                continue
            label = f"{table} {','.join(map(str,key)) or 'defaults'} / {field}"
            yield label, tuple(cells), field in PROTECTED.get(table, ()), reason


def classify(label, cells, protected, previous, reason=None):
    if reason:
        return Issue(label,cells,reason)
    values = {c.value for c in cells}
    if len(values) == 1:
        return None
    if protected:
        return Issue(label,cells,"identity or link field; edit manually")
    seed_values = {c.seed for c in cells}
    if len(seed_values) != 1:
        return Issue(label,cells,"copies already differed in the original build; edit manually")
    old = previous.get(label, cells[0].seed)
    edited = values - {old}
    if len(edited) != 1:
        return Issue(label,cells,"different edits; choose the value in the CSVs")
    return Issue(label,cells,"one change can be copied",True,edited.pop())


def review(root, seed, result, hashes, changes, yes, policy):
    if not changes:
        return {},None
    meta,names = registry(root)
    pin = digest(json.dumps(meta,sort_keys=True).encode("utf-8"))
    checkpoint = root/"Build Data"/JOURNAL
    old = json_read(checkpoint) if checkpoint.exists() else {}
    previous = old.get("fields",{}) if old.get("registry")==pin else {}
    peers = list(locate_groups(names,seed,result,changes))
    issues = [i for label, cells, protected, reason in peers if (i:=classify(label,cells,protected,previous,reason)) is not None]
    if not issues:
        return {},None
    def listing():
        for issue in issues:
            print(f" {issue.label}: {issue.reason}")
            for c in issue.cells:
                print(f"    {c.name}, data row {c.row+1}, {c.field}: {c.value!r}")
            if issue.safe:
                print(f"    Proposed shared value: {issue.winner!r}")
    safe_count = sum(i.safe for i in issues)
    print(f"Table sync: {len(issues)} differences ({safe_count} can sync; {len(issues)-safe_count} need review).")
    if yes and not policy:
        raise ValueError("Table sync needs a decision. Run interactively or supply --sync-policy sync or no-sync.")
    while True:
        if policy:
            choice = "4" if policy == "sync" else "1"
        else:
            print("1 Continue without syncing | 2 List differences | 3 Cancel | 4 Sync and continue")
            choice = input("Choose 1-4: ").strip()
        if choice == "1":
            print("Continuing with separate CSV values; no sync changes made.")
            return {},None
        if choice == "2":
            listing()
        elif choice == "3":
            raise ValueError("Cancelled; nothing written")
        elif choice == "4":
            listing()
            if safe_count != len(issues):
                if policy:
                    raise ValueError("Unresolved sync differences; edit the listed CSVs or choose no-sync")
                print("Resolve the listed conflicts in the CSVs before syncing, or choose 1 to keep them separate.")
                continue
            if not yes and input("Apply these proposed edits to the CSVs? Type YES: ").strip() != "YES":
                print("No sync changes made.")
                continue
            break
    updates = defaultdict(dict)
    accepted = dict(previous)
    for label,cells,_,_ in peers:
        if len({c.value for c in cells})==1 and len({c.seed for c in cells})==1:
            accepted[label]=cells[0].value
    for issue in issues:
        accepted[issue.label]=issue.winner
        for c in issue.cells:
            if c.value!=issue.winner:
                updates[c.name][c.row,c.field]=issue.winner
    overlays = {}
    for name,cells in updates.items():
        raw=read(root/name)
        need(digest(raw)==hashes[name],f"{name} changed during preview; rerun")
        rows=list(csv.reader(StringIO(raw.decode("utf-8-sig"),newline="")))
        for (row,field),value in cells.items():
            rows[row+1][rows[0].index(field)]=str(value)
        out=StringIO(newline="")
        csv.writer(out).writerows(rows)
        overlays[name]=out.getvalue().encode("utf-8-sig")
    return overlays,{"registry":pin,"fields":accepted}


def verify_snapshot(root, hashes):
    for name,h in hashes.items():
        need(digest(read(root/name))==h,f"{name} changed during preview; rerun")


def commit_csvs(root, overlays, journal, hashes, backup=None):
    # The caller validated the exact candidate archives and confirmed the action.
    verify_snapshot(root,hashes)
    if not overlays:
        return
    build_data=root/"Build Data"
    own_backup=backup is None
    folder=(backup or make_backup(root))/"CSV"
    folder.mkdir()
    checkpoint=build_data/JOURNAL
    before={}
    pending={}
    try:
        for name in overlays:
            before[name]=read(root/name)
            need(digest(before[name])==hashes[name],f"{name} changed during preview; rerun")
            (folder/name).write_bytes(before[name])
        bundle={root/name:raw for name,raw in overlays.items()}
        bundle[checkpoint]=(json.dumps(journal,ensure_ascii=True,sort_keys=True)+"\n").encode("utf-8")
        for path,raw in bundle.items():
            with tempfile.NamedTemporaryFile(dir=path.parent,prefix=".sync-",delete=False) as temp:
                pending[path]=Path(temp.name)
                temp.write(raw)
        replaced=[]
        try:
            verify_snapshot(root,hashes)
            for path,tmp in pending.items():
                os.replace(tmp,path)
                replaced.append(path)
        except OSError:
            for path in reversed(replaced):
                if path.name in before:
                    os.replace(folder/path.name,path)
            raise
    finally:
        for tmp in pending.values():
            tmp.unlink(missing_ok=True)
    if own_backup:
        finish_backup(folder.parent)
    print(f"Synced {len(overlays)} CSV(s). Originals backed up at {folder}.")