"""Rebalance built-in NFL rosters; stage only, never edits a save or launches Madden."""
import argparse,csv,json,re,unicodedata
from collections import Counter,defaultdict
from pathlib import Path
from shutil import copyfile

import current_roster as c
import build_roster as b
from appearance import fit_build
from derived import POSITIONS,overall,importance
from ratings import BASE,translate
from limit_builtin_specialists import checked_rebuild
from distribution import curve, FIXED, GLOBAL, GROUPS, ATHLETIC

PINS={'DB_TEMPLATES.dat':'2b2939802b71fe24bb20a5f817c3c5ff861d842803a15baabc284a23e8cc687f',
      'DB_TEAMS.dat':'5acf7ab24830371304003e7e924fd0f02911ce569dd7d950dd88edb2ed52a94e'}
FLOOR={0:2,1:3,2:0,3:4,4:2,5:4,6:4,7:2,10:4,12:3,13:4,14:2,16:4,17:2,18:2,19:1,20:1}
GROUP={9:5,8:6,11:10,15:13}
CONTRACTS='PCON PCYL PTSA PVTS PVSB PVCO PSBO'.split()
# Explicitly sourced OLB usages, in role-confidence order, not sorted by OVR.
# Pittsburgh depth chart; Vikings and Eagles position previews; Panthers defense
# preview; Patriots bio; Bills bio; Seattle OLB unit review; Jaguars Campanile.
ROLE_IDS=(12205,1667,1184,15741,1363,844,14816,12086,1289,14243,1414,1312,947,14254,1668)
ROLE_NAMES={
'haroldlandryiii': 'NE role-based',
}
ROLE_URLS=[
'https://www.steelers.com/team/depth-chart/app',
'https://www.vikings.com/news/2025-depth-chart-unofficial-week-1-bears',
'https://www.philadelphiaeagles.com/news/eagles-acquire-olb-jonathan-greenard-vikings',
'https://www.panthers.com/news/panthers-pre-training-camp-2026-positional-preview-defense',
'https://www.patriots.com/team/players-roster/harold-landry-iii/',
'https://www.buffalobills.com/team/players-roster/bradley-chubb/',
'https://www.seahawks.com/news/seahawks-olbs-take-pride-in-physical-run-defense-we-want-to-be-violent-we-want-to-be-dominant',
'https://www.jaguars.com/news/thursday-quick-hits-an-incredibly-rare-luxury',
]
def name(p): return p['PFNA']+' '+p['PLNA']
def norm(s): return re.sub('[^a-z0-9]','',unicodedata.normalize('NFKD',s).lower())
def converted_name(p):
    surname=p['PLNA']
    if len(surname)>12 and surname.split()[-1] in ('Jr','Sr','II','III','IV'):
        surname=surname.rsplit(' ',1)[0]
    return norm(p['PFNA'][:10]+surname[:12])
def gp(pos): return GROUP.get(pos,pos)
def counts(rs): return Counter(p['PPOS'] for p in rs)
def totals(rs): return Counter(gp(p['PPOS']) for p in rs)
def read(path): return list(csv.DictReader(path.open(encoding='utf-8-sig')))
def write(path,rows):
    with path.open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,list(rows[0])); w.writeheader(); w.writerows(rows)

def supplements(rows, old, pair, tmp):
    if not rows:return []
    # Run the established player converter on just the new pool. Use the same
    # selective rating scale against the original active reference population;
    # never refit the existing roster or peg the new pool to an artificial OVR quota.
    import bio, distribution
    src=c.HERE/'Local'/'M27'
    tmp.mkdir()
    for f in ('appearance.json','equipment.csv'):
        copyfile(src/f,tmp/f)
    write(tmp/'candidate_pool.csv',rows)
    bio.SOURCE=tmp; distribution.SOURCE=tmp; bio.project(len(rows))
    lookup=json.loads((src/'appearance.json').read_text(encoding='utf8'))
    peers=read(c.HERE/'Local'/'Stock'/'NFL.csv')
    active=[p for p in read(src/'candidate_pool.csv') if p['TGID']!='1009']
    raw=[dict(translate(p),PPOS=int(p['PositionCode']),Team=p['Team']) for p in active]
    samples={}
    rates=[]; bodies=[]
    for p in rows:
        pid=p['PGID']; pos=int(p['PositionCode']); v=translate(p)
        for k,x in v.copy().items():
            if k in FIXED or pos in (19,20):
                continue
            group='' if k in GLOBAL else GROUPS[pos]
            key=k,group
            if key not in samples:
                samples[key]=[sorted(int(q[k]) for q in srcs if q['Team']!='FA' and
                                     (not group or GROUPS[int(q['PPOS'])]==group)) for srcs in (peers,raw)]
            oldr,newr=samples[key]
            if x==99 and newr.count(99)/len(newr)<=.005:
                continue
            weight={'PAWR':.90,'PSTA':.6,'PTGH':.6}.get(k)
            if weight is None:
                weight=(.90 if k in ATHLETIC else .95) if group in ('DE','DT','TE') else (.30 if k in ATHLETIC else .50)
            v[k]=max(x-10,min(x+10,round(x+weight*(curve(oldr,newr,x)-x))))
        ovr=overall(pos,v)
        rates.append(dict(SourcePGID=pid,**v,POVR=ovr,PIMP=importance(pos,ovr,0)))
        _, sliders, _, _=fit_build([q for q in peers if int(q['PPOS'])==pos],
                                  int(p['PHGT']),lookup[pid][1]['WLBS'],pid)
        bodies.append(dict(SourcePGID=pid,**sliders))
    write(tmp/'ratings05_matched.csv',rates); write(tmp/'body05_trial.csv',bodies)
    stock=b.member((b.ROOT/'DB_TEMPLATES.dat').read_bytes(),5)
    donors=[dict(p,TGID=500) for p in b.records(stock,'PLAY') if p['TGID'] in c.CLUBS|{c.FA}]
    blocked={p[k] for p in old for k in ('PGID','POID')}
    for i in range(len(b.archive_layout(pair[1])[1])):
        d=b.member(pair[1],i)
        if d[:4]==b'DB\0\x08' and 'PLAY' in b.unpack(d):
            blocked.update(v[k] for v in b.records(d,'PLAY') for k in ('PGID','POID'))
    b.SOURCE=tmp
    _, converted, _ = b.convert(donors, blocked,len(rows))
    return [converted[p['PGID']] for p in rows]

def chart(team, original, players, edited_roles):
    result=[]; byid={p['PGID']:p for p in players}
    roles=defaultdict(list)
    for r in original: roles[r['PPOS']].append(r)
    for role, rows in roles.items():
        rows=sorted(rows,key=lambda r:r['ddep'])
        if role not in edited_roles and all(r['PGID'] in byid for r in rows):
            result.extend(rows); continue
        c.need(role<=20 or role in range(21,26),f'Unexpected depth role {role}')
        if role in (19,20,23):
            c.need(all(r['PGID'] in byid for r in rows),'Specialist chart should stay unchanged')
            result.extend(rows);continue
        byold={r['PGID']:r['ddep'] for r in rows}
        nats=[]
        if role<=20 and role in edited_roles:
            nats=sorted((p for p in players if p['PPOS']==role),key=lambda p:(-p['POVR'],byold.get(p['PGID'],99),p['PGID']))
        chosen=[p['PGID'] for p in nats[:len(rows)]]
        preferred={21:(1,3,16,17,18),22:(1,3,16,17,18),24:(7,6,8,4,5,9),25:(1,)}.get(role,())
        # Preserve surviving cross-position backups and original specialists,
        # then use closely related positions only as fallback.
        remaining=[r['PGID'] for r in rows if r['PGID'] in byid and r['PGID'] not in chosen]
        chosen.extend(remaining[:len(rows)-len(chosen)])
        ranked=sorted(players,key=lambda p:(p['PPOS']!=role,gp(p['PPOS'])!=gp(role),
                   preferred.index(p['PPOS']) if p['PPOS'] in preferred else 99,
                   -p['POVR'],p['PGID']))
        for p in ranked:
            if len(chosen)==len(rows):break
            if p['PGID'] not in chosen:chosen.append(p['PGID'])
        result.extend(dict(r,PGID=pid) for r,pid in zip(rows,chosen,strict=True))
    c.need(len(result)==len(original) and len({(r['PPOS'],r['PGID']) for r in result})==len(result),'Bad chart')
    indexed={(r['PPOS'],r['ddep']):r for r in result}
    return [indexed[r['PPOS'],r['ddep']] for r in original]

def stage(install,out,tmp):
    pair,db,clean=c.check(install,c.CURRENT)
    c.need(clean and c.hashes(pair)==PINS,'Unexpected roster state or pending edits')
    _,oldteams,oldcharts=c.verify_pair(pair)
    names={r['TGID']:r['TDNA'] for r in b.records(db,'TEAM')}
    old=b.records(db,'PLAY')
    hist=c.HERE/'Local'/'History'/'2026-12-15'/'Cap55-Dec15'
    old_full=(hist/'DB_TEMPLATES.dat.original').read_bytes()
    release_audit={int(p['PGID']) for p in read(hist/'released.csv')}
    past={p['PGID']:p for p in b.records(b.member(old_full,5),'PLAY') if p['PGID'] in release_audit}
    c.need(len(past)==len(release_audit)==172,'Invalid cap audit')
    for p in oldteams[c.FA]:
        if p['PGID'] in past:
            q=past[p['PGID']]
            c.need((p['POID'],name(p),p['PPOS'])==(q['POID'],name(q),q['PPOS']),'Cap audit player changed identity')
    occupied={norm(name(p)) for p in old if p['TGID'] in c.CLUBS|{c.FA}}
    available=[p for p in read(c.HERE/'Local'/'M27'/'players.csv') if p['TGID']=='1009'
               and int(p['PositionCode']) in (7,8,9,13,15) and converted_name(p) not in occupied
               and norm(name(p)) not in occupied]
    thin={7:2,8:6,9:5}
    ordered=sorted(available,key=lambda p:(-int(p['POVR']),int(p['PGID'])))
    available=[p for p in ordered if int(p['PositionCode']) in (13,15)]+[
        p for j,n in thin.items() for p in [q for q in ordered if int(q['PositionCode'])==j][:n]]
    added=supplements(sorted(available,key=lambda p:(-int(p['POVR']),int(p['PGID']))),old,pair,tmp)
    c.need(len({norm(name(p)) for p in added})==len(added) and not {norm(name(p)) for p in added}&occupied,
           'New free agent has a duplicate name')
    FA={p['PGID']:p for p in oldteams[c.FA]+added}
    moves=[]; all_new={}; new_charts={}; changed={}
    def record(kind,oldp,newp):
        moves.append(dict(action=kind,name=name(newp),pgid=newp['PGID'],before_team=names.get(oldp['TGID'],oldp['TGID']),
             after_team=names.get(newp['TGID'],newp['TGID']),before_pos=POSITIONS[oldp['PPOS']],
             after_pos=POSITIONS[newp['PPOS']],old_ovr=oldp['POVR'],new_ovr=newp['POVR'],
             review_ovr=int(abs(oldp['POVR']-newp['POVR'])>=5)))
    for team in sorted(c.CLUBS):
        club=b.member(pair[1],team-1); roster={p['PGID']:p for p in b.records(club,'PLAY')}
        injuries={r['PGID'] for r in b.records(club,'INJY')}
        prior=dict(roster); edited=set(); signed=set()
        ordering=[roster[pid] for pid in ROLE_IDS if pid in roster]
        ordering.extend(p for p in roster.values() if norm(name(p)) in ROLE_NAMES and p not in ordering)
        def move(p,pos,reason):
            v=overall(pos,p)
            q=dict(p,PPOS=pos,POPS=pos,POVR=v,PIMP=importance(pos,v,0))
            roster[p['PGID']]=q; edited.update((p['PPOS'],pos))
            record(reason,p,q)
        for p in ordering:
            n=counts(roster.values())
            if n[13]+n[15]>=4 or p['PPOS'] not in (10,11) or n[10]+n[11]<=4 or n[p['PPOS']]<=1:
                continue
            # Watt's documented left side, otherwise fill the thinner side.
            side=13 if p['PGID']==12205 or n[13]<=n[15] else 15
            move(p,side,'documented OLB role')
        for left,right in [(13,15),(15,13)]:
            while counts(roster.values())[left]<2 and counts(roster.values())[right]>2:
                choices=[p for p in roster.values() if p['PPOS']==right and p['PGID']!=12205]
                # Keep starter on the original side. This is not a DE/MLB conversion.
                p=min(choices,key=lambda p:(p['POVR'],p['PGID']))
                move(p,left,'balance OLB sides')
        requirements=[(pos,req) for pos,req in FLOOR.items() if pos not in (2,13)]+[(13,2),(15,2)]
        for pos,req in requirements:
            def need_count():
                return (counts(roster.values()) if pos in (13,15) else totals(roster.values()))[pos]
            while need_count()<req:
                n=counts(roster.values())
                candidates=[p for p in FA.values() if (p['PPOS']==pos if pos in (13,15) else gp(p['PPOS'])==pos)]
                # Restore a confirmed original club player before making a roster assignment.
                # For new placements, prefer the thinner side and higher OVR.
                if not candidates and pos in (13,15):
                    other=15 if pos==13 else 13
                    candidates=[p for p in FA.values() if p['PPOS']==other]
                c.need(candidates,f"No free agent for {names[team]} {POSITIONS[pos]}")
                p=min(candidates,key=lambda p:(past.get(p['PGID'],{}).get('TGID')!=team,n[p['PPOS']],-p['POVR'],p['PAGE'],p['PGID']))
                signed.add(p['PGID'])
                original=past.get(p['PGID'],{})
                contract={k:original[k] for k in CONTRACTS} if original.get('TGID')==team else {}
                if not contract:
                    # One-year minimum-style deal using the site's existing low-value
                    # contract scale; no stock veteran pay or rating is overwritten.
                    pay=max(27, 35+max(0,p['POVR']-67)*4)
                    contract=dict(PCON=1,PCYL=1,PTSA=pay,PVTS=0,PVSB=0,PVCO=1,PSBO=0)
                q=dict(p,TGID=team,**contract)
                # Protect a unique/specialist jersey number when a team assignment
                # would collide; existing players' jerseys never change.
                used={r['PJEN'] for r in roster.values()}
                if q['PJEN'] in used:
                    posnums={13:list(range(40,60))+list(range(90,100)),15:list(range(40,60))+list(range(90,100)),
                             7:list(range(50,80)),5:list(range(60,80)),9:list(range(60,80)),
                             6:list(range(60,80)),8:list(range(60,80)),17:list(range(20,50)),18:list(range(20,50))}
                    q['PJEN']=next(k for k in posnums.get(pos,[])+list(range(1,100)) if k not in used)
                if pos in (13,15) and q['PPOS']!=pos:
                    v=overall(pos,q)
                    q.update(PPOS=pos,POPS=pos,POVR=v,PIMP=importance(pos,v,0))
                roster[p['PGID']]=q; del FA[p['PGID']]; edited.add(q['PPOS'])
                record('restored original club' if original.get('TGID')==team else 'added from free agency',p,q)
        starters={r['PGID'] for r in oldcharts[team] if r['ddep']==0 and
                  (r['PPOS']>=19 or (r['PGID'] in prior and prior[r['PGID']]['PPOS']==r['PPOS']))}
        while len(roster)>55:
            gs=totals(roster.values()); ns=counts(roster.values())
            pool=[p for p in roster.values() if p['PGID'] not in signed|starters|injuries
                  and p['PPOS'] not in (19,20)
                  and (p['PPOS']!=0 or ns[0]>3)
                  and gs[gp(p['PPOS'])]>FLOOR[gp(p['PPOS'])]
                  and (p['PPOS'] not in (13,15) or ns[p['PPOS']]>2)
                  and (p['PPOS'] not in (5,6,8,9,10,11) or ns[p['PPOS']]>1)]
            c.need(pool,f"No safe roster cut on {names[team]}")
            p=min(pool,key=lambda p:(p['POVR']-min(6,2*max(0,gs[gp(p['PPOS'])]-FLOOR[gp(p['PPOS'])]-1)),
                                      p['POVR'],p['PGID']))
            q=dict(p,TGID=c.FA,**dict.fromkeys(CONTRACTS,0))
            del roster[p['PGID']]; FA[p['PGID']]=q; edited.add(p['PPOS'])
            record('released roster surplus',p,q)
        players=list(roster.values()); all_new.update(roster)
        if roster!=prior:
            chart_rows=chart(team,oldcharts[team],players,edited)
            new_charts[team]=chart_rows
            for k,t in b.unpack(club).items():
                if k not in ('PLAY','DCHT') and t.used and 'PGID' in t.fields:
                    c.need(not any(r['PGID'] in prior.keys()-roster.keys() for r in b.records(club,k)),
                           f'Dangling club reference {names[team]} {k}')
            changed[team-1]=checked_rebuild(club,{'PLAY':players,'DCHT':chart_rows})
    # Left/right is interchangeable for some modern source OLBs. Rebalance
    # only the lower-rated depth candidates remaining in FA, not NFL starters.
    for left,right in [(13,15),(15,13)]:
        while counts(FA.values())[left]<15 and counts(FA.values())[right]>15:
            p=min((p for p in FA.values() if p['PPOS']==right),key=lambda p:(p['POVR'],-p['PAGE'],p['PGID']))
            v=overall(left,p)
            q=dict(p,PPOS=left,POPS=left,POVR=v,PIMP=importance(left,v,0))
            FA[p['PGID']]=q; record('balance free-agent OLB sides',p,q)
    old_ids={p['PGID'] for p in old}
    all_new.update(FA)
    c.need(set(all_new)=={p['PGID'] for p in old if p['TGID'] in c.CLUBS|{c.FA}}|{p['PGID'] for p in added},'Identity loss')
    for p in old:
        if p['PGID'] in all_new:
            q=all_new[p['PGID']]
            c.need(all(p[k]==q[k] for k in BASE+['POID','PFNA','PLNA','PAGE','PYRP','PWGT','PHGT']),'Existing player changed')
    new_db=checked_rebuild(db,{'PLAY':[all_new.get(p['PGID'],p) for p in old]+
                                     [all_new[p['PGID']] for p in added],
                              'DCHT':[r for r in b.records(db,'DCHT') if r['TGID'] not in set(new_charts)|{c.FA}]+
                                     [r for rs in new_charts.values() for r in rs]+
                                     [dict(TGID=c.FA,PPOS=p['PPOS'],PGID=p['PGID'],ddep=0) for p in FA.values()]})
    changed[228]=checked_rebuild(b.member(pair[1],228),{'PLAY':list(FA.values())})
    result=(b.archive(pair[0],{5:new_db}),b.archive(pair[1],changed))
    c.need(c.changed_members(pair[0],result[0])=={5} and c.changed_members(pair[1],result[1])==set(changed),'Unexpected archive change')
    _,club_players,club_charts=c.verify_pair(result)
    c.need(sum(len(club_charts[i]) for i in c.CLUBS)<=b.unpack(b.member(pair[0],3))['DCHT'].cap,'Franchise chart overflow')
    c.need(sum(len(club_players[i]) for i in c.CLUBS|{c.FA})<b.unpack(b.member(pair[0],3))['PROR'].cap,'Offseason player overflow')
    stat=[]
    for t in sorted(c.CLUBS):
        n=counts(club_players[t]); g=totals(club_players[t])
        c.need(len(club_players[t])<=55 and all(g[i]>=req for i,req in FLOOR.items()) and
               n[19]==n[20]==1 and n[13]>=2 and n[15]>=2,f'Final floor failure: {names[t]}')
        c.need(len(club_charts[t])==len(oldcharts[t]),f'Chart shape changed: {names[t]}')
        stat.append(dict(team=names[t],count=len(club_players[t]),**{p:n[i] for i,p in enumerate(POSITIONS)}))
    before,after=counts(oldteams[c.FA]),counts(club_players[c.FA])
    reserves={j:min(15 if j in (13,15) else 10,before[j]) for j in range(21) if j!=2}
    reserves.update({7:12,8:12,9:12,13:15,15:15})
    c.need(all(after[j]>=floor for j,floor in reserves.items()),f'Thin free-agent pool: {after}')
    out.mkdir(exist_ok=False)
    for n,blob in zip(c.NAMES,result):(out/n).write_bytes(blob)
    write(out/'transactions.csv',moves)
    write(out/'clubs.csv',stat)
    write(out/'free-agency.csv',[dict(position=p,before=before[j],after=after[j],floor=reserves.get(j,0),
                   at_least_70=sum(q['PPOS']==j and q['POVR']>=70 for q in FA.values()))
                   for j,p in enumerate(POSITIONS)])
    write(out/'supplement.csv',[dict(source_id=p['PGID'],name=name(p),position=POSITIONS[int(p['PositionCode'])],
                    source_overall=p['POVR'],converted_id=q['PGID'],imported_ovr=q['POVR']) for p,q in zip(
                        sorted(available,key=lambda p:(-int(p['POVR']),int(p['PGID']))),added,strict=True)])
    rep=dict(before=c.hashes(pair),after=c.hashes(result),roster_sha256=c.digest(new_db),sources=ROLE_URLS,
             moves=dict(Counter(r['action'] for r in moves)),added=len(added),FA_before=sum(before.values()),
             FA_after=sum(after.values()),FA_by_position={p:[before[j],after[j]] for j,p in enumerate(POSITIONS)},
             position_reviews=[r for r in moves if r['review_ovr']])
    (out/'receipt.json').write_text(json.dumps(rep,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(rep,indent=2))
    print('Original club restorations: '+', '.join(f"{r['name']} ({r['after_team']})" for r in moves if r['action']=='restored original club'))

if __name__=='__main__':
    import tempfile
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('install',type=Path)
    cli.add_argument('output',type=Path)
    args=cli.parse_args()
    with tempfile.TemporaryDirectory(prefix='mnext-roster-convert-') as tmp:
        stage(args.install,args.output,Path(tmp)/'M27')
