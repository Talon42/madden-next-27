"""Cap the installed 2026 team's built-in roster data; never opens an existing save."""
from collections import Counter, defaultdict
from csv import DictWriter
from hashlib import sha256
from pathlib import Path
import argparse
import json

from build_roster import archive, archive_layout, member, need, rebuild, records, unpack

CAP, FA = 55, 1009
POSITIONS = 'QB HB FB WR TE LT LG C RG RT LE RE DT LOLB MLB ROLB CB FS SS K P'.split()
# Minimum depth for this data pass, not new engine-enforced requirements.
# If a team is already thin, do not cut that position lower than its current count.
FLOORS = (3,3,1,4,3,2,2,2,2,2,2,2,3,2,2,2,4,2,2,1,1)
# Counts above these typical depths receive a small cut-priority boost.
TARGET = (3,4,1,5,3,2,2,2,2,2,3,3,4,2,3,2,5,3,3,1,1)
PINS = {
    'DB_TEMPLATES.dat':'fdb1199897ef70058254d53474eb6c5de81e008d22c01fc58fd6a6237f771b02',
    'DB_TEAMS.dat':'cbde0dbf13e6d779ece8c62c8ccdc5af338b5cfc348841d634ce9ea4be5c070d',
}
STOCK_PAIR = {5:(9,6),6:(8,7),7:(6,8),8:(6,7),9:(5,8),
              10:(11,12),11:(10,12),12:(10,11),13:(15,14),14:(13,15),
              15:(13,14),17:(18,16),18:(17,16)}
SPECIAL = {21:(1,3,16),22:(1,3,16),23:(7,6,8),24:(0,20),25:(0,20)}


def trim(players, chart, injured):
    by_id = {p['PGID']:p for p in players}
    need(len(by_id)==len(players),'Duplicate team player ID')
    before=Counter(p['PPOS'] for p in players)
    need(all(0<=pos<len(POSITIONS) for pos in before),'Unexpected club position')
    floor={i:min(before[i],floor) for i,floor in enumerate(FLOORS)}
    counts=before.copy()
    roles=defaultdict(list)
    for row in chart:
        need(row['PGID'] in by_id,'Existing team chart points outside its roster')
        roles[row['PPOS']].append(row)
    starters={min(rows,key=lambda row:row['ddep'])['PGID'] for rows in roles.values()}
    cuts=[]
    while len(by_id)>CAP:
        pool=[p for p in by_id.values()
              if counts[p['PPOS']]>floor[p['PPOS']] and p['PGID'] not in starters|injured]
        need(bool(pool),'Cannot trim this club without removing a starter, injured player, or needed depth')
        def key(p):
            surplus=max(0,counts[p['PPOS']]-TARGET[p['PPOS']])
            return p['POVR']-min(6,2*surplus),p['POVR'],-surplus,p['PGID']
        victim=min(pool,key=key)
        del by_id[victim['PGID']]
        counts[victim['PPOS']]-=1
        cuts.append(victim)

    new_chart=[]
    for role, rows in roles.items():
        used={row['PGID'] for row in rows if row['PGID'] in by_id}
        choices=SPECIAL.get(role,(role,)+STOCK_PAIR.get(role,()))
        for row in sorted(rows,key=lambda row:row['ddep']):
            if row['PGID'] in by_id:
                new_chart.append(row)
                continue
            def order(p):
                role_pos=p['PPOS']
                return (choices.index(role_pos) if role_pos in choices else len(choices),-p['POVR'],p['PGID'])
            eligible=[p for p in by_id.values() if p['PGID'] not in used]
            need(bool(eligible),'No legal depth-chart replacement')
            replacement=min(eligible,key=order)
            used.add(replacement['PGID'])
            new_chart.append(dict(row,PGID=replacement['PGID']))
    by_slot={(r['PPOS'],r['ddep']):r for r in new_chart}
    need(len(by_slot)==len(chart),'Duplicate depth-chart slot')
    return list(by_id.values()),[by_slot[r['PPOS'],r['ddep']] for r in chart],cuts,before,counts


def digest(data):
    return sha256(data).hexdigest()


def changed_members(before,after):
    n=len(archive_layout(before)[1])
    need(len(archive_layout(after)[1])==n,'Archive member count changed')
    return {i for i in range(n) if member(before,i)!=member(after,i)}


def rows_by_id(rows):
    return {p['PGID']:p for p in rows}


def csv(path,rows):
    with path.open('x',encoding='utf-8-sig',newline='') as f:
        writer=DictWriter(f,list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def build(data0,out):
    a,b=[(data0/f).read_bytes() for f in PINS]
    need([digest(a),digest(b)]==list(PINS.values()),'Unexpected installed roster archives; no edits')
    central=member(a,5)
    all_players=records(central,'PLAY')
    central_chart=records(central,'DCHT')
    central_by_id=rows_by_id(all_players)
    need(len(central_by_id)==len(all_players),'Duplicate player IDs in defaults')
    names={t['TGID']:t['TDNA'] for t in records(central,'TEAM')}
    cuts, details, audits={},{},[]
    team_updates={}
    slot_updates={}
    for team in range(1,33):
        db=member(b,team-1)
        players=records(db,'PLAY')
        chart=records(db,'DCHT')
        need(all(p['TGID']==team for p in players) and {p['PGID']:p for p in all_players if p['TGID']==team}==rows_by_id(players),'Club/default roster mismatch')
        need([r for r in central_chart if r['TGID']==team]==chart,'Club/default depth chart mismatch')
        injuries={i['PGID'] for i in records(db,'INJY')}
        kept,updated,removed,was,now=trim(players,chart,injuries)
        for old in removed:
            pgid=old['PGID']
            cuts[pgid]=dict(old,TGID=FA)
            details[pgid]=dict(Team=names[team],Name=old['PFNA']+' '+old['PLNA'],Position=POSITIONS[old['PPOS']],OVR=old['POVR'],PGID=pgid)
        audits.append(dict(Team=names[team],Before=len(players),After=len(kept),Released=len(removed),
                           QB_before=was[0],QB_after=now[0]))
        if removed:
            # The pinned build has no pre-existing season stats/injury rows in these club packs.
            for key,t in unpack(db).items():
                if key not in ('PLAY','DCHT') and t.used and 'PGID' in t.fields:
                    need(not any(r['PGID'] in cuts for r in records(db,key)),f'Dangling references in {key}')
            team_updates[team-1]=rebuild(db,dict(PLAY=kept,DCHT=updated))
            for row in updated:
                slot_updates[team,row['PPOS'],row['ddep']]=row
    fa_member=member(b,228)
    old_fa=records(fa_member,'PLAY')
    need(len(old_fa)==400 and rows_by_id(old_fa)=={p['PGID']:p for p in all_players if p['TGID']==FA},'Free-agent copies disagree')
    new_fa=old_fa+list(cuts.values())
    team_updates[228]=rebuild(fa_member,{'PLAY':new_fa})
    combined=[cuts.get(p['PGID'],p) for p in all_players]
    charts=[slot_updates.get((r['TGID'],r['PPOS'],r['ddep']),r) for r in central_chart]
    charts.extend(dict(PGID=p['PGID'],TGID=FA,PPOS=p['PPOS'],ddep=0) for p in cuts.values())
    new_a=archive(a,{5:rebuild(central,dict(PLAY=combined,DCHT=charts))})
    new_b=archive(b,team_updates)
    need(changed_members(a,new_a)=={5} and changed_members(b,new_b)==set(team_updates),'Unrelated archive member changed')
    after=rows_by_id(records(member(new_a,5),'PLAY'))
    need(after.keys()==central_by_id.keys() and all(row==cuts.get(key,central_by_id[key]) for key,row in after.items()),'Unexpected change to a player record')
    need(rows_by_id(records(member(new_b,228),'PLAY'))=={key:p for key,p in after.items() if p['TGID']==FA},'Final free-agent copies disagree')
    valid_charts=records(member(new_a,5),'DCHT')
    for team in range(1,33):
        db=member(new_b,team-1)
        roster=rows_by_id(records(db,'PLAY'))
        chart=records(db,'DCHT')
        need(len(roster)<=CAP and roster=={key:p for key,p in after.items() if p['TGID']==team},'Final club copies/cap disagree')
        need([r for r in valid_charts if r['TGID']==team]==chart and all(r['PGID'] in roster for r in chart),'Final depth-chart mismatch')
    need(sum(r['Released'] for r in audits)==len(cuts)==172,'Unexpected cut count for pinned inputs')
    out.mkdir(parents=True,exist_ok=False)
    for filename,blob in zip(PINS,(new_a,new_b)):
        (out/filename).write_bytes(blob)
    csv(out/'club-audit.csv',audits)
    csv(out/'released.csv',list(details.values()))
    receipt=dict(before=PINS,after={f:digest(b) for f,b in zip(PINS,(new_a,new_b))},
                 clubs=32,cut_clubs=len(team_updates)-1,players_released=len(cuts),free_agents=len(new_fa))
    (out/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(receipt,indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('data0',type=Path)
    p.add_argument('out',type=Path)
    args=p.parse_args()
    build(args.data0,args.out)
