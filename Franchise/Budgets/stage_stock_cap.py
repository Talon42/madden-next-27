"""Stage a minimum-change opening cap pass from matched native contract captures."""
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROSTERS = HERE.parents[1] / 'Rosters'
sys.path.insert(0, str(ROSTERS))
from build_roster import member, records
from current_roster import CURRENT, CLUBS, FA, NAMES, check, digest, verify_pair
from db_reader import need
from stage_salaries import patch_archive, patch_db
from stage_team_ratings import update_team

CAP = 30120
RESERVE = 400
KEYS = ('PFNA', 'PLNA', 'PCON', 'PCYL', 'PTSA', 'PSBO')
CONTROL = '70487eb27d3a3533bd9035c11151af7d2dc8a470f100c9f77c03be713e5cfd17'


def read(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def write(path, rows):
    with path.open('x', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def stage(game, out):
    pair, roster, clean = check(game, CURRENT)
    need(clean and not out.exists(), 'Expected a synchronized roster and fresh output path')
    for i in (3, 6):
        need(records(member(pair[0], i), 'SLRI')[0]['SCAD']==CAP*10000, 'Cap drift')
    _, groups, charts = verify_pair(pair)
    control = (HERE/'Local/OpeningCapAudit-2026/WaddleProbe/WaddleCtrl.fra').read_bytes()
    need(digest(control)==CONTROL, 'Unexpected native opening fixture')
    teams = {r['TGID']:r for r in records(roster,'TEAM') if r['TGID'] in CLUBS}
    franchises = {r['TGID']:r for r in records(control,'TEAM') if r['TGID']<32}
    opening = {}
    for p in records(control,'PLAY'):
        if p['TGID'] not in franchises:
            continue
        key = (franchises[p['TGID']]['TSNA'], *(p[k] for k in KEYS))
        need(key not in opening, 'Ambiguous contract identity')
        opening[key] = p
    minima = {int(r['PGID']):(int(r['minimum_usd'])+9999)//10000
              for r in read(ROSTERS/'Local/SalaryResearch/scenario.csv')}
    targets = {int(r['pgid']):int(r['rounded_usd'])//10000
               for r in read(HERE/'Local/OpeningCapAudit-2026/VerifiedChargeExceptions.csv')}
    research = defaultdict(list)
    future = defaultdict(dict)
    for row in read(ROSTERS/'Local/SalaryResearch/seasons.csv'):
        pid = int(row['PGID'])
        if row['year'].isdigit() and int(row['year']) > 2026 and row['team']==row['season_team'] and int(row['cash_paid'] or 0)>0 and int(row['cap_number'] or 0)>0:
            year = int(row['year'])
            value = (int(row['cap_number'])+5000)//10000
            future[pid][year] = max(value, future[pid].get(year, 0))
        if row['year']=='2026' and row['team']==row['season_team'] and int(row['cash_paid'] or 0)>0 and int(row['cap_number'] or 0)>0:
            research[int(row['PGID'])].append((int(row['cap_number'])+5000)//10000)

    edited, team_edits, report, audit = {}, {}, [], []
    for tid, team in teams.items():
        tsna = team['TSNA']
        rows = []
        for p in groups[tid]:
            pid = p['PGID']
            n, left, total, bonus = (p[k] for k in KEYS[2:])
            native = opening.pop((tsna, *(p[k] for k in KEYS)))
            j = n-left
            bases = [native[f'PSA{i}'] for i in range(n)]
            annual_bonus = native[f'PSB{j}']
            charge = native['PCSA']
            need(charge == bases[j]+annual_bonus and 0<=j<n<=7, 'Unexpected native slots')
            floor = minima[pid]
            base_total = total - bonus
            can_cut = (base_total > 0 and
                       sum(bases)>0 and min(bases)>=floor)
            # Scale the native base curve, never the signing bonus. Minimum applies
            # to every season, including the smallest original annual base.
            maxcut = base_total - (base_total * floor + min(bases)-1)//min(bases) if can_cut else 0
            target = targets.get(pid)
            if target is None and len(research[pid])==1:
                target = research[pid][0]
            rows.append(dict(p=p, pid=pid, n=n, slot=j, total=total, b=base_total, annual_bonus=annual_bonus,
                             annual_base=bases[j], old=charge, maxcut=maxcut, target=target, cut=0, proof=[]))

        def hit(r,cut):
            return r['old'] if not cut else r['annual_bonus'] + (r['annual_base']*(r['b']-cut)+r['b']//2)//r['b']

        old = sum(r['old'] for r in rows)
        need(old==team['TMSA'], f'{tsna} cached payroll differs from matched capture')
        reserve = max(0, old-(CAP-RESERVE))
        outstanding = reserve

        def allocate(r, goal, ceiling, why):
            nonlocal outstanding
            budget = min(outstanding, hit(r,r['cut'])-goal)
            if budget<=0 or ceiling<=r['cut']:
                return
            before = hit(r,r['cut'])
            L, R = r['cut'], ceiling
            while L<R:
                mid=(L+R+1)//2
                if before-hit(r,mid)<=budget: L=mid
                else: R=mid-1
            relief=before-hit(r,L)
            if not relief:
                return
            # Choose the smallest contract haircut yielding the same relief.
            lo,hi=r['cut'],L
            while lo<hi:
                mid=(lo+hi)//2
                if before-hit(r,mid)>=relief: hi=mid
                else: lo=mid+1
            r['cut']=lo; r['proof'].append(why)
            outstanding-=relief

        def source_limit(r):
            years_left = r['n']-r['slot']
            confirmed_future = sum(val for yr,val in future[r['pid']].items() if yr < 2026+years_left)
            # Don't flatten a backloaded multi-year deal to its cheap
            # first season, or charge the whole old-club obligation.
            if years_left == 1 and r['n'] == 1:
                return r['maxcut']
            return max(0,min(r['maxcut'], r['b']//4, r['total']-confirmed_future-r['target']))

        # Verified wrong-club/restructure charges first; next prefer other
        # individually sourced excess. Never change players already at their floor.
        for r in sorted(rows,key=lambda r:(r['pid'] not in targets,-max(0,r['old']-(r['target'] or r['old'])),r['pid'])):
            if not outstanding: break
            if r['target'] is not None:
                allocate(r,r['target'],source_limit(r),'2026 club charge reconciliation')
        # If native slots cannot express enough verified relief, spread a
        # bounded, relative reduction across higher-paid non-guaranteed base.
        for pct in (5,10,15,20,25,30,35):
            if not outstanding: break
            for r in sorted(rows,key=lambda r:(-r['annual_base'],r['pid'])):
                if not outstanding:break
                if r['annual_base']<250:continue
                if r['pid'] in targets and r['n']-r['slot']>1: continue
                allocate(r,0,min(r['maxcut'],r['b']*pct//100),'bounded base relief')
        need(not outstanding,f'{tsna} cannot safely clear cap reserve: {outstanding*10000}')
        new = sum(hit(r,r['cut']) for r in rows)
        for r in rows:
            if not r['cut']:continue
            pt=r['total']-r['cut']
            fields={'PTSA':pt,'PVTS':pt if r['p']['PVTS']==r['total'] else r['p']['PVTS']}
            edited.setdefault(tid,{})[r['pid']]=fields
            audit.append(dict(team=tsna, pgid=r['pid'], player=r['p']['PFNA']+' '+r['p']['PLNA'],
                              old_total_usd=r['total']*10000,new_total_usd=pt*10000,
                              old_opening_usd=r['old']*10000,projected_opening_usd=hit(r,r['cut'])*10000,
                              reason='; '.join(dict.fromkeys(r['proof']))))
        if new!=old:
            team_edits[tid]={'TMSA':new}
        need(new<=CAP-RESERVE, 'Not under cap')
        report.append(dict(team=tsna, old_payroll_usd=old*10000, projected_payroll_usd=new*10000,
                           projected_room_usd=(CAP-new)*10000,
                           adjusted_players=len(edited.get(tid,{}))))
    need(not opening and len(report)==32,'Incomplete NFL coverage')
    all_edits={pid:e for g in edited.values() for pid,e in g.items()}
    new_roster=update_team(patch_db(roster,all_edits,{'PTSA','PVTS'}),team_edits)
    members={tid-1:update_team(patch_db(member(pair[1],tid-1),g,{'PTSA','PVTS'}),
                               {tid:team_edits[tid]}) for tid,g in edited.items()}
    result=patch_archive(pair[0],{5:new_roster}),patch_archive(pair[1],members)
    ref, after, depth=verify_pair(result)
    need(ref==new_roster and depth==charts and after[FA]==groups[FA], 'Unrelated roster drift')
    for tid in CLUBS:
        need(after[tid]==[p|all_edits.get(p['PGID'],{}) for p in groups[tid]], 'PLAY readback drift')
        expected=team_edits.get(tid,teams[tid])['TMSA']
        need(next(t for t in records(ref,'TEAM') if t['TGID']==tid)['TMSA']==expected and
             next(t for t in records(member(result[1],tid-1),'TEAM') if t['TGID']==tid)['TMSA']==expected,
             'Club payroll readback drift')
    out.mkdir()
    for n,b in zip(NAMES,result):
        (out/n).write_bytes(b)
    (out/'MaddenNext27.ros').write_bytes(ref)
    original=json.loads((CURRENT/'receipt.json').read_text(encoding='utf-8'))
    receipt=original|dict(archives=dict(zip(NAMES,map(digest,result))),roster_sha256=digest(ref))
    (out/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
    write(out/'teams.csv',report)
    write(out/'contracts.csv',audit)
    print(json.dumps([r for r in report if r['adjusted_players']],indent=2))


if __name__=='__main__':
    stage(Path(sys.argv[1]),Path(sys.argv[2]))
