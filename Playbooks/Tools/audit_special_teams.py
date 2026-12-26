
from collections import Counter, defaultdict
from pathlib import Path
from build_no_fullback import decode_playbook, play_roles, roles, table
from native import rows
from special_teams import Player, rank_returners, pick_blockers, protected_starters, resolve_lineup

RUN = Path("F:/Madden 05/FranchiseSim/Run-20261220-142010-26918")

def load_teams(year):
    raw = (RUN / f"Reg{year}.fra").read_bytes()
    injured = {(r["TGID"], r["PGID"]) for r in rows("INJY", raw)
               if r["INIR"] or r["INJL"] > 0}
    teams, depth = defaultdict(list), defaultdict(dict)
    for r in rows("PLAY", raw):
        t, p = r["TGID"], r["PGID"]
        if t < 32:
            teams[t].append(Player(p, r["PPOS"], r["PKRT"], r["PRBK"], (t, p) not in injured))
    for r in rows("DCHT", raw):
        t=r["TGID"]
        if t < 32:
            depth[t][r["PPOS"], r["ddep"]] = r["PGID"]
    return {
        t: (team, depth[t], rank_returners(team))
        for t, team in teams.items()
    }

def main():
    snapshots = {y: load_teams(y) for y in (2026, 2040)}
    totals = defaultdict(Counter)
    all_contexts = Counter()
    for i in range(67):
        book = decode_playbook(i)
        data, setups = roles(book)
        carries,routes=play_roles(book)
        f = {r["FORM"]:r for r in table(book,"FORM")}
        s = {r["SETL"]:r for r in table(book,"SETL")}
        for (set_id, _), keys in setups.items():
            pos = [data[k] for k in keys]
            form = f[s[set_id]["FORM"]]
            label = (form["name"]+" "+s[set_id]["name"]).lower()
            has_return = any(k in (21,22) for k, _ in pos)
            special = (has_return or form["FTYP"] in (2,3,4,5) or "punt" in label
                       or "field goal" in label or "kickoff" in label)
            needed = sum(p==2 for p,_ in pos)
            if not special or not needed:
                continue
            if any(data[k][0]==2 and ((set_id,k[2]) in carries or (set_id,k[2]) in routes) for k in keys):continue
            kind = "KR" if any(p==21 for p,_ in pos) else "PR" if any(p==22 for p,_ in pos) else "coverage/other"
            all_contexts[kind]+=1
            for y, teams in snapshots.items():
                counts = totals[y,kind]
                for t, (roster, depth, top) in teams.items():
                    counts["lineups"]+=1
                    kr_slots = sorted({k for p,k in pos if p==21})
                    kor = dict(zip(kr_slots,top[:len(kr_slots)]))
                    occupied = {depth.get((p,k-1)) for p,k in pos if p not in (2,21)}
                    active = occupied | set(kor.values())
                    counts["top_KR_conflicts_with_other_native_slot"] += bool(occupied.intersection(kor.values()))
                    if kind != 'KR':continue
                    assert (form['name'],s[set_id]['name']) in {('Kick Return','Normal'), ('Kick Return','Onside Return'), ('Safety Kick Return','Normal')}
                    assert len(pos)==11
                    for label2,x,j in [('old',False,False),('expanded',True,False),('joint',True,True)]:
                        whole=resolve_lineup(roster,depth,pos,x,j,True)
                        counts[label2]+=whole is not None
                        if whole and j:
                            counts['cross_group_slots']+=sum(p not in (2,21) and next(v.position for v in roster if v.player_id==whole[i])!=p and whole[i]!=depth.get((p,rank-1)) for i,(p,rank) in enumerate(pos))
                            assert [whole[i] for i,(p,r) in sorted(enumerate(pos),key=lambda q:q[1][1]) if p==21]==top[:len(kr_slots)]
                            assert len(set(whole))==len(pos)
                            selected={whole[i] for i,(p,_) in enumerate(pos) if p==2}
                            assert not selected.intersection(protected_starters({k:v for k,v in depth.items() if k[0]!=2}))
                            counts.update('selected_'+str(next(p.position for p in roster if p.player_id==j)) for j in selected)
                    got = pick_blockers(roster,depth,active,needed)
                    if got is None:
                        counts["no_safe_reserve"]+=1
                        continue
                    assert not active.intersection(got)
                    assert not set(got).intersection({depth.get((1,0)),depth.get((4,0))})
                    assert len(got)==len(set(got))==needed
                    counts["safe_reserve_found"]+=1
    print("Formation/package contexts",all_contexts)
    for y, teams in snapshots.items():
        print("KR chart",y,sum(depth.get((21,0)) in {p.player_id for p in roster if p.available and p.kick_return==max(x.kick_return for x in roster if x.available)}
                               for roster,depth,top in teams.values()),"of",len(teams),"already top rating")
    for k,v in sorted(totals.items()):
        print(*k,dict(v))

if __name__=="__main__":
    main()
