"""Capture installed roster, check drift, or stage one edited roster into both archives."""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path

from build_roster import archive, member, rebuild, records, unpack
from cap_builtin_rosters import changed_members
from derived import overall
from importance import native_room
from ratings import BASE

HERE = Path(__file__).resolve().parent
CURRENT = HERE / "Local" / "Current"
NAMES = ("DB_TEMPLATES.dat", "DB_TEAMS.dat")
CLUBS = set(range(1, 33))
FA = 1009
EDITABLE = set(BASE)
DERIVED = {'POVR', 'PIMP'}

def digest(data):
    return sha256(data).hexdigest()

def need(ok, message):
    if not ok:
        raise ValueError(message)

def grouped(db, table):
    result = defaultdict(list)
    for row in records(db, table):
        result[row["TGID"]].append(row)
    return result

def read_pair(path):
    return tuple((path / name).read_bytes() for name in NAMES)

def hashes(pair):
    return dict(zip(NAMES, map(digest, pair)))

def verify_pair(pair):
    main = member(pair[0], 5)
    players, charts = grouped(main, "PLAY"), grouped(main, "DCHT")
    for team in CLUBS:
        club = member(pair[1], team - 1)
        ids = {p["PGID"] for p in players[team]}
        need(len(ids) == len(players[team]) <= 55 and all(r["PGID"] in ids for r in charts[team]), f"Invalid roster/chart: team {team}")
        need(sorted(players[team], key=lambda p:p['PGID']) == sorted(records(club, "PLAY"), key=lambda p:p['PGID']) and charts[team] == records(club, "DCHT"), f"Archive copies disagree: team {team}")
    need(sorted(players[FA], key=lambda p:p['PGID']) == sorted(records(member(pair[1], 228), "PLAY"), key=lambda p:p['PGID']), "Free-agent copies disagree")
    return main, players, charts

def capture(install, out):
    data = install / "data0"
    pair = read_pair(data)
    main, players, charts = verify_pair(pair)
    need(hashes(read_pair(data)) == hashes(pair), "Installed files changed during capture")
    out.mkdir(parents=True, exist_ok=False)
    for filename, content in zip(NAMES, pair):
        (out / filename).write_bytes(content)
    (out / "MaddenNext27.ros").write_bytes(main)
    report = dict(install=str(install), archives=hashes(pair), roster_sha256=digest(main),
                  clubs=len(CLUBS), team_players=sum(len(players[t]) for t in CLUBS),
                  free_agents=len(players[FA]), depth_slots=sum(len(charts[t]) for t in CLUBS))
    (out / "receipt.json").write_text(json.dumps(report, indent=2)+"\n", encoding="utf-8")
    print(json.dumps(report, indent=2))

def check(install, current):
    pair = read_pair(current)
    rep = json.loads((current / "receipt.json").read_text(encoding="utf-8"))
    main, _, _ = verify_pair(pair)
    need(hashes(pair) == rep["archives"] == hashes(read_pair(install / "data0")), "Installed archives differ from Current; do not merge against stale data")
    need(rep["roster_sha256"] == digest(main), "Reference receipt does not match the baseline archive")
    return pair, main, digest((current / "MaddenNext27.ros").read_bytes()) == rep["roster_sha256"]


def depth_sweep(old_players, new_players, charts, attributes):
    """Update relevant roles without changing the native depth-chart layout."""
    old = {p["PGID"]:p for p in old_players}
    new = {p["PGID"]:p for p in new_players}
    slots = defaultdict(list)
    for row in charts:
        slots[row["PPOS"]].append(row)
    assignments, report, review = {}, [], []
    for role, rows in sorted(slots.items()):
        rows = sorted(rows,key=lambda r:r["ddep"])
        candidates = None
        if 0 <= role <= 20 and any(old[pid]["PPOS"] == role and old[pid]["POVR"] != new[pid]["POVR"] for pid in attributes):
            # Reserve existing cross-position slots. Re-rank same-position
            # players only, including eligible players off the chart.
            active = [r for r in rows if old[r["PGID"]]["PPOS"] == role]
            candidates = [p for p in new_players if p["PPOS"] == role]
            score = lambda p:p["POVR"]
            if len(active) != len(rows):
                review.append({"role":role,"reason":"existing cross-position slots preserved"})
        elif role in (21,22) and any("PKRT" in changed for changed in attributes.values()):
            # Keep native returner eligibility; include edited HB/WR/DB
            # returners even if absent from the old chart.
            active = rows
            ids = {r["PGID"] for r in rows}
            candidates = [p for p in new_players if p["PGID"] in ids or
                          (p["PPOS"] in (1,3,16,17,18) and "PKRT" in attributes.get(p["PGID"],()))]
            score = lambda p:p["PKRT"]
        elif role == 23 and any(old[pid]["PPOS"] in (19,20) and changed & {"PKAC","PKPR"} for pid,changed in attributes.items()):
            active = [r for r in rows if old[r["PGID"]]["PPOS"] in (19,20)]
            candidates = [p for p in new_players if p["PPOS"] in (19,20)]
            score = lambda p:2556*p["PKPR"]+222*p["PKAC"]
            if len(active) != len(rows):
                review.append({"role":role,"reason":"existing non-K/P backup slots preserved"})
        elif (role == 24 and any(4 <= old[pid]["PPOS"] <= 9 for pid in attributes)
              or role == 25 and any(old[pid]["PPOS"] == 1 for pid in attributes)):
            review.append({"role":role,"reason":"native specialist formula not verified; no automatic change"})
        if candidates is None or not active:
            continue
        parked = {r["PGID"] for r in rows if r not in active}
        rank = {r["PGID"]:r["ddep"] for r in active}
        ranked = sorted((p for p in candidates if p["PGID"] not in parked),
                        key=lambda p:(-score(p),rank.get(p["PGID"],99),p["PGID"]))
        need(len(ranked) >= len(active),f"Too few candidates for depth role {role}")
        for r,p in zip(active,ranked):
            if p["PGID"] != r["PGID"]:
                assignments[role,r["ddep"]] = p["PGID"]
                report.append({"role":role,"slot":r["ddep"],"before":r["PGID"],"after":p["PGID"]})
    result = [dict(r,PGID=assignments.get((r["PPOS"],r["ddep"]),r["PGID"])) for r in charts]
    need(all(r["PGID"] in new for r in result) and
         len({(r["PPOS"],r["PGID"]) for r in result}) == len(result),
         "Sweep produced invalid or duplicate depth assignments")
    return result, report, review

def stage(install, current, out):
    pair, orig, clean = check(install, current)
    need(not clean, "No edits in MaddenNext27.ros")
    edited = (current / "MaddenNext27.ros").read_bytes()
    t0, t1 = unpack(orig), unpack(edited)
    need(t0.keys() == t1.keys() and all(t0[k].fields == t1[k].fields for k in t0), "Edited roster schema differs")
    for k in t0:
        if k != "PLAY":
            need(records(orig,k) == records(edited,k), f"Only ratings edits are supported; {k} changed")
    old = records(orig,"PLAY")
    new = {p["PGID"]:p for p in records(edited,"PLAY")}
    need(len(old) == len(new) == len({p["PGID"] for p in old}) and {p["PGID"] for p in old} == new.keys(), "Player records were added, removed, or duplicated")
    edits, attributes, rating_report = {}, defaultdict(dict), []
    for p in old:
        q = new[p["PGID"]]
        keys = {k for k in p if p[k] != q[k]}
        if not keys:
            continue
        changed = keys - DERIVED
        need(p["TGID"] in CLUBS|{FA} and changed and changed <= EDITABLE and
             all(isinstance(q[k],int) and 0 <= q[k] <= 99 for k in keys),
             f"Unexpected edit on PGID {p['PGID']}: {sorted(keys)}")
        # Some editors write derived fields automatically. Recompute POVR with
        # the same conversion model; club PIMP is derived below for all peers.
        result = dict(p,**{k:q[k] for k in changed})
        result["POVR"] = overall(result["PPOS"],result)
        edits[p["PGID"]] = result
        attributes[p["TGID"]][p["PGID"]] = changed
        rating_report.append({"pgid":p["PGID"],"team":p["TGID"],"fields":sorted(changed),
                              "overall_before":p["POVR"],"overall_after":result["POVR"]})
    need(bool(edits), "No supported ratings changes")
    importance_edits = []
    for team in sorted(attributes.keys() & CLUBS):
        peers = [edits.get(p["PGID"], p) for p in old if p["TGID"] == team]
        scores = native_room((p["PPOS"], p["POVR"]) for p in peers)
        for p, score in zip(peers, scores, strict=True):
            if p["PIMP"] != score:
                pid = p["PGID"]
                edits[pid] = dict(p, PIMP=score)
                importance_edits.append({"pgid": pid, "team": team, "before": p["PIMP"], "after": score})
    updated = [edits.get(p["PGID"],p) for p in old]
    orig_charts = records(orig,"DCHT")
    chart_groups = grouped(orig,"DCHT")
    replacements, slot_updates, chart_report, review = {}, {}, [], []
    for team, change in sorted(attributes.items()):
        idx = 228 if team == FA else team-1
        db = member(pair[1],idx)
        club_old = records(db,"PLAY")
        club_new = [edits.get(p["PGID"],p) for p in club_old]
        changes = {"PLAY":club_new}
        if team in CLUBS:
            before = chart_groups[team]
            after, report, warnings = depth_sweep(club_old, club_new, before, change)
            if report:
                changes["DCHT"] = after
                slot_updates.update({(r["TGID"],r["PPOS"],r["ddep"]):r for r in after})
                chart_report.extend(dict(x,team=team) for x in report)
            review.extend(dict(x,team=team) for x in warnings)
        new_db = rebuild(db,changes)
        need(all(records(new_db,k) == (changes[k] if k in changes else records(db,k))
                 for k,t in unpack(db).items() if t.used),f"Club archive round-trip failed: {team}")
        replacements[idx] = new_db
    charts = [slot_updates.get((r["TGID"],r["PPOS"],r["ddep"]),r) for r in orig_charts]
    changes = {"PLAY":updated}
    if slot_updates:
        changes["DCHT"] = charts
    result = (archive(pair[0],{5:rebuild(orig,changes)}),archive(pair[1],replacements))
    need(changed_members(pair[0],result[0]) == {5} and changed_members(pair[1],result[1]) == set(replacements),"Unexpected archive changes")
    main, _, _ = verify_pair(result)
    need(all(records(main,k) == (changes[k] if k in changes else records(orig,k)) for k in t0),
         "Round-trip archive verification failed")
    out.mkdir(parents=True,exist_ok=False)
    for name, blob in zip(NAMES,result):
        (out / name).write_bytes(blob)
    report = dict(before=hashes(pair),after=hashes(result),edits=len(edits), source=digest(edited),
                  ratings=rating_report, importance=importance_edits, chart_moves=chart_report, specialist_review=review)
    (out / "receipt.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(report,indent=2))

if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("capture","check","stage-ratings"))
    p.add_argument("install",type=Path)
    p.add_argument("--current",type=Path,default=CURRENT)
    p.add_argument("--out",type=Path)
    args=p.parse_args()
    if args.operation=="capture":
        capture(args.install.resolve(), args.out or args.current)
    elif args.operation=="check":
        _,_,clean=check(args.install.resolve(),args.current)
        print("Archives match the install. Editable roster: "+("matches" if clean else "has pending changes"))
        if not clean:
            raise SystemExit(2)
    else:
        need(args.out is not None,"Supply a new staging directory with --out")
        stage(args.install.resolve(),args.current,args.out)
