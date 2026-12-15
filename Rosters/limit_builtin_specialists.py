"""Stage one kicker and one punter per club in the installed base roster."""
import argparse
import json
from collections import Counter
from pathlib import Path

import current_roster as c
from build_roster import archive, member, rebuild, records, unpack

K, P, KOS = 19, 20, 23


def prune(players, chart):
    released = set()
    for pos in (K, P):
        eligible = [p for p in players if p["PPOS"] == pos]
        c.need(eligible, f"No player at position {pos}")
        order = {r["PGID"]:r["ddep"] for r in chart if r["PPOS"] == pos}
        keep, *cuts = sorted(eligible, key=lambda p:(-p["POVR"], order.get(p["PGID"],255), p["PGID"]))
        released.update(p["PGID"] for p in cuts)
    c.need(not any(r["PGID"] in released and r["PPOS"] not in (K,P,KOS) for r in chart),
           "Released specialist serves in an unexpected role")
    updates = {}
    for role in (K,P,KOS):
        surviving = sorted((r for r in chart if r["PPOS"] == role and r["PGID"] not in released),key=lambda r:r["ddep"])
        for depth,row in enumerate(surviving):
            updates[role,row["ddep"]] = dict(row,ddep=depth)
    after = [updates.get((r["PPOS"],r["ddep"]),r) for r in chart if r["PGID"] not in released]
    kept = [p for p in players if p["PGID"] not in released]
    byid = {p["PGID"]:p for p in kept}
    if released:
        for role in (K,P,KOS):
            slots = sorted((r for r in after if r["PPOS"] == role),key=lambda r:r["ddep"])
            c.need(slots and slots[0]["ddep"] == 0 and byid[slots[0]["PGID"]]["PPOS"] in
                   ((K,P) if role == KOS else (role,)),f"Missing valid starter for role {role}")
    return kept,after,[p for p in players if p["PGID"] in released]


def checked_rebuild(db, changes):
    result = rebuild(db, changes)
    for key in unpack(db):
        c.need(records(result,key) == (changes[key] if key in changes else records(db,key)),
               f"Round-trip mismatch in {key}")
    return result


def stage(install, current, out):
    pair, db, clean = c.check(install,current)
    c.need(clean, "Current has pending edits")
    _, players, chart = c.verify_pair(pair)
    updates, updated_charts, cuts, details = {}, {}, {}, []
    team_names = {r["TGID"]:r["TDNA"] for r in records(db,"TEAM")}
    for t in sorted(c.CLUBS):
        club = member(pair[1],t-1)
        kept, revised, removed = prune(records(club,"PLAY"), chart[t])
        if not removed:
            continue
        ids = {p["PGID"] for p in removed}
        for key,table in unpack(club).items():
            if key not in ("PLAY","DCHT") and table.used and "PGID" in table.fields:
                c.need(not any(r["PGID"] in ids for r in records(club,key)), f"Cut player referenced in {key}")
        updates[t-1] = checked_rebuild(club,{"PLAY":kept,"DCHT":revised})
        updated_charts[t] = {r["PGID"]:[] for r in revised}
        for r in revised:
            updated_charts[t][r["PGID"]].append(r)
        for p in removed:
            cuts[p["PGID"]] = dict(p,TGID=c.FA)
            details.append(dict(team=team_names[t], name=f"{p['PFNA']} {p['PLNA']}",
                                position="K" if p["PPOS"] == K else "P", overall=p["POVR"],pgid=p["PGID"]))
    c.need(cuts,"No changes needed")
    fa = member(pair[1],228)
    updates[228] = checked_rebuild(fa,{"PLAY":records(fa,"PLAY")+list(cuts.values())})
    new_chart = []
    for r in records(db,"DCHT"):
        if r["TGID"] not in updated_charts:
            new_chart.append(r)
        elif r["PGID"] not in cuts:
            choices = [q for q in updated_charts[r["TGID"]][r["PGID"]] if q["PPOS"] == r["PPOS"]]
            c.need(len(choices)==1,"Chart must have unique player by role")
            new_chart.append(choices[0])
    new_chart.extend(dict(TGID=c.FA,PGID=p["PGID"],PPOS=p["PPOS"],ddep=0) for p in cuts.values())
    new_db = checked_rebuild(db,{"PLAY":[cuts.get(p["PGID"],p) for p in records(db,"PLAY")],"DCHT":new_chart})
    result = (archive(pair[0],{5:new_db}),archive(pair[1],updates))
    c.need(c.changed_members(pair[0],result[0])=={5} and c.changed_members(pair[1],result[1])==set(updates),"Unexpected archive change")
    _, new_players, new_charts = c.verify_pair(result)
    for t in sorted(c.CLUBS):
        for pos in (K,P):
            before = [p for p in players[t] if p["PPOS"]==pos]
            after = [p for p in new_players[t] if p["PPOS"]==pos]
            c.need(len(after)==1 and after[0]["POVR"]==max(p["POVR"] for p in before),"Wrong specialist retained")
        c.need([r for r in chart[t] if r["PPOS"] not in (K,P,KOS)] ==
               [r for r in new_charts[t] if r["PPOS"] not in (K,P,KOS)],"Unrelated depth chart changed")
    def fa_count(pool):
        n = Counter(p["PPOS"] for p in pool)
        return {"K":n[K],"P":n[P],"total":len(pool)}
    out.mkdir(parents=True,exist_ok=False)
    for name, blob in zip(c.NAMES,result):
        (out/name).write_bytes(blob)
    report = dict(before=c.hashes(pair),after=c.hashes(result),roster_sha256=c.digest(new_db),
                  released=details,free_agents_before=fa_count(players[c.FA]),free_agents_after=fa_count(new_players[c.FA]))
    (out/"receipt.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(report,indent=2))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("install",type=Path)
    cli.add_argument("out",type=Path)
    cli.add_argument("--current",type=Path,default=c.CURRENT)
    a = cli.parse_args()
    stage(a.install,a.current,a.out)
