"""Healthy Week-1 starter availability comparison, read-only inputs.

Madden: opening rank 0 (each natural position), no opening injury, same
team and position at Post, known PSNG games (observed 0--17).
NFL: Week-1 highest snap counts, players still on same team (active/inactive
or IR) at final played week. Positions pooled where source has no sides.
Week-1 snap leaders are a proxy, not depth-chart certification.
"""
from pathlib import Path
import csv, collections as C
from nfl_availability import physical
HERE=Path(__file__).resolve().parent
LOCAL=HERE/'Research Data'
ROOT=HERE.parents[3]
def rows(p):
    with p.open(encoding='utf-8-sig',newline='') as f:
        yield from csv.DictReader(f)
P='QB RB FB WR TE OT OG C OG OT DE DE DT LB LB LB CB FS SS K P'.split()
N=C.Counter(P)
N.pop('FS');N.pop('SS');N['S']=2
def group(p):
    return {'T':'OT','LT':'OT','RT':'OT','G':'OG','LG':'OG','RG':'OG','NT':'DT','OLB':'LB','ILB':'LB','MLB':'LB','FS':'S','SS':'S','HB':'RB'}.get(p,p)
def team(t):
    return {'JAX':'JAC','LAR':'LA','WSH':'WAS'}.get(t,t)
def num(x):
    return int(float(x or 0))
def avg(a): return sum(a)/len(a) if a else None
def rec(src,position,vals,loss):
    return dict(source=src,position=position,players=len(vals),mean_games_17=round(avg(vals),4),mean_missed_17=round(17-avg(vals),4),all_17_pct=round(100*avg([v>=17-1e-9 for v in vals]),3),mean_injury_supported_absences_17=round(avg(loss),4) if loss else "")
def main():
    cohort=C.defaultdict(list); injuries=C.defaultdict(list)
    for r in rows(LOCAL/'player_seasons.csv'):
        if r['depth']!='0' or r['injury_rows']!='0' or r['TGID']!=r['post_TGID'] or r['PPOS']!=r['post_PPOS'] or not r['post_sgmp']:continue
        v=int(r['post_sgmp'])
        assert 0<=v<=17
        g=group(P[int(r['PPOS'])])
        for k in (g,'ALL'):cohort[r['run'],k].append(v)
    sched=C.defaultdict(set)
    for r in rows(LOCAL/'games.csv'):
        if r['game_type']=='REG' and r['season'] in ('2022','2023','2024') and r['home_score'] and r['away_score']:
            for t in (r['home_team'],r['away_team']):sched[int(r['season']),team(t)].add(int(r['week']))
    for y in range(2022,2025):
        last={t:max(w) for (yy,t),w in sched.items() if yy==y}
        end=set();opening=set(); ir_weeks=C.defaultdict(set); ids={}; report={}
        for r in rows(LOCAL/f"injuries_{y}.csv"):
            t=team(r["team"]); w=num(r["week"]); k=(t,w,r["gsis_id"])
            if r["game_type"]=="REG" and r["gsis_id"] and w in sched.get((y,t),()) and (k not in report or r["date_modified"]>report[k]["date_modified"]):report[k]=r
        for r in rows(LOCAL/f'roster_weekly_{y}.csv'):
            t=team(r['team']); w=num(r['week'])
            if r['game_type']!='REG' or t not in last or not r['pfr_id']:continue
            active=r['status'] in ('ACT','INA') and r['status_description_abbr'] in ('A01','I01','I02')
            ir=r['status']=='RES' and r['status_description_abbr'] in ('R01','R48')
            if r["gsis_id"]:ids[t,r["pfr_id"]]=r["gsis_id"]
            if ir and w in sched[y,t]:ir_weeks[t,r["pfr_id"]].add(w)
            if w==1 and active:opening.add((t,r['pfr_id']))
            if w==last[t] and (active or ir):end.add((t,r['pfr_id']))
        played=C.defaultdict(set); starters=C.defaultdict(list)
        path=LOCAL/f'snap_counts_{y}.csv'
        if not path.exists():path=ROOT/'Rosters'/'Working Data'/'CareerStats'/path.name
        for r in rows(path):
            if r['game_type']!='REG' or not r['pfr_player_id']:continue
            t=team(r['team']);w=num(r['week']);pid=r['pfr_player_id'];p=group(r['position'])
            if (y,t) not in sched or w not in sched[y,t]:continue
            a,b,c=map(num,(r['offense_snaps'],r['defense_snaps'],r['st_snaps']))
            if a+b+c>0:played[t,pid].add(w)
            # Position-specific primary snaps; exclude ordinary non-primary special teams appearances.
            workload=c if p in ('K','P') else a+b
            if w==1 and p in N and workload and (t,pid) in opening:starters[t,p].append((workload,pid))
        for (t,p),v in starters.items():
            for workload,pid in sorted(v,reverse=True)[:N[p]]:
                if (t,pid) not in end:continue
                value=17*len(played[t,pid])/len(sched[y,t])
                absent=ir_weeks[t,pid]-played[t,pid]
                for w in sched[y,t]-played[t,pid]:
                    rr=report.get((t,w,ids.get((t,pid))))
                    if rr and rr["report_status"].casefold().strip() in ("out","doubtful") and physical(rr,"report"):absent.add(w)
                for k in ("ALL",p):
                    injuries["NFL_2022-24",k].append(17*len(absent)/len(sched[y,t]));injuries[f"NFL_{y}",k].append(17*len(absent)/len(sched[y,t]))
                for k in ('ALL',p):cohort['NFL_2022-24',k].append(value);cohort[f'NFL_{y}',k].append(value)
    data=[rec(src,pos,v,injuries[src,pos]) for (src,pos),v in sorted(cohort.items())]
    dest=HERE/'starter_games_comparison.csv'
    with dest.open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,list(data[0]));w.writeheader();w.writerows(data)
    for r in data:
        if r['source']=='NFL_2022-24' or r['source'].startswith('Run-'):print(r)
if __name__=='__main__':main()
