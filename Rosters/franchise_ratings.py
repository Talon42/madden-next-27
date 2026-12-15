"""Read-only comparison of supplied PC franchise snapshots and 2026 ratings."""
from pathlib import Path
from statistics import mean, median
from collections import Counter
import json
from db_reader import directory, read_table, u32
from distribution import SOURCE, read, BASE, POSITIONS

ROOT = Path('../../_FranchiseScheduleScratch/Saves/Saved')
OUT = Path('Local/Franchise')
SAVES = ['ScheduleStockReg','Fresh2026W1','FreshY2W1','FreshY3W1',
         'StressTestTime','StressTest']
FIELDS = ['POVR','PIMP'] + BASE


def save(name):
    raw = (ROOT/(name+'.fra')).read_bytes()
    db = raw[:u32(raw,8)]
    tables = {n:list(t.records(db,t.fields)) for n,s,e in directory(db)[1]
              if n in ('SEAI','TEAM','PLAY','INJY') and (t:=read_table(db,s,e))}
    clubs = {r['TGID'] for r in tables['TEAM'] if r['LGID']==0 and r['DGID']<8 and r['TTYP'] in (0,5)}
    assert clubs == set(range(32))
    state = tables['SEAI'][0]
    assert state['SEWN']==0 and state['SEWT']==(0 if name=='StressTestTime' else 25)
    return tables


def identity(row):
    return int(row['POID']),row['PFNA'],row['PLNA']


def export(name, rows):
    import csv
    with (OUT/(name+'.csv')).open('w',newline='',encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f,list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def compare():
    OUT.mkdir(exist_ok=True)
    stock = read(SOURCE.parent/'Stock/NFL.csv')
    original = {identity(r) for r in stock}
    team = [r for r in stock if r['Team']!='FA']
    groups = {'Stock roster':team}
    groups['2026 matched'] = [r for r in read(SOURCE/'ratings05_matched.csv') if r['Team']!='FA']
    source = {r['PGID']:r for r in read(SOURCE/'candidate_pool.csv')}
    for row in groups['2026 matched']:
        p = source[row['SourcePGID']]
        row['PYRP'] = int(p['PYRP'] or 0)
    metadata = []
    cohorts = []
    baseline = {}
    tracked = []
    for name in SAVES:
        tables = save(name)
        state = tables['SEAI'][0]
        rows = [r for r in tables['PLAY'] if r['TGID']<32]
        ids = {r['PGID'] for r in rows}
        assert len(ids)==len(rows)
        injured = {r['PGID'] for r in tables['INJY'] if r['INIR'] and r['PGID'] in ids}
        year = state['SEYR']+1
        label = f'Y{year} '+('preseason' if not state['SEWT'] else 'week 1')
        if name=='ScheduleStockReg':
            label = 'Stock '+label
        groups[label]=rows
        fa = [r for r in tables['PLAY'] if r['TGID']==1009]
        metadata.append(dict(Snapshot=label,File=name+'.fra',SEYR=year-1,SEWT=state['SEWT'],
                             SEWN=state['SEWN'],Teams=len(rows),IR=len(injured),FA=len(fa),
                             OtherExcluded=len(tables['PLAY'])-len(rows)-len(fa)))
        subsets = {'All team players':rows,'Non-IR':[r for r in rows if r['PGID'] not in injured],
                   'Original':[r for r in rows if identity(r) in original],
                   'Later':[r for r in rows if identity(r) not in original],
                   'Rookies':[r for r in rows if r['PYRP']==0],
                   'Age 25-29':[r for r in rows if 25<=r['PAGE']<=29],
                   'Free agents':fa}
        for low, high in [(0,2),(3,5),(6,9),(10,11),(12,31)]:
            subsets[f'Pro years {low}-{high}'] = [r for r in rows if low<=r['PYRP']<=high]
        if name == 'StressTestTime':
            baseline = {identity(r):r for r in rows}
        if name == 'StressTest':
            for r in rows:
                earlier = baseline.get(identity(r))
                if not earlier:
                    continue
                if any(r[k]-earlier[k]!=6 for k in ('PAGE','PYRP')):
                    raise ValueError('Ambiguous longitudinal match')
                pair = dict(Name=r['PFNA']+' '+r['PLNA'], POID=r['POID'],
                            Origin='Original' if identity(r) in original else 'Later')
                for k in ['PAGE','PYRP','POVR','PIMP']+BASE:
                    pair['Y7_'+k], pair['Y13_'+k] = earlier[k],r[k]
                tracked.append(pair)
        for group,subset in subsets.items():
            if not subset:
                continue
            ratings = [r['POVR'] for r in subset]
            cohorts.append(dict(Snapshot=label,Group=group,N=len(subset),
                OVR=round(mean(ratings),2),N90=sum(x>=90 for x in ratings),
                N95=sum(x>=95 for x in ratings),N99=ratings.count(99),
                **{k:round(mean(r[k] for r in subset),2) for k in ['PAGE','PYRP']+BASE}))
    export('tracked',tracked)
    export('snapshots',metadata)
    export('cohorts',cohorts)
    stats, curves = [], []
    for label,players in groups.items():
        for position in ['All']+POSITIONS:
            rows = [r for r in players if position=='All' or POSITIONS[int(r['PPOS'])]==position]
            for k in FIELDS:
                vals = sorted(int(r[k]) for r in rows)
                n = len(vals)
                counts = Counter(vals)
                if position=='All':
                    curves.extend(dict(Snapshot=label,Field=k,Rating=i,Count=counts[i],
                                       Percent=round(100*counts[i]/n,4)) for i in range(100))
                stats.append(dict(Snapshot=label,Position=position,Field=k,N=n,
                                  Mean=round(mean(vals),2),Median=median(vals),
                                  Top32Mean=round(mean(vals[-32:]),2),
                                  P10=vals[round(.1*(n-1))],P90=vals[round(.9*(n-1))],
                                  **{'N'+str(c):sum(v>=c for v in vals) for c in [80,85,90,95,99]},
                                  Pct90=round(100*sum(v>=90 for v in vals)/n,2)))
    export('ratings',stats)
    export('distributions',curves)
    experience = []
    for label, players in groups.items():
        for lo,hi in [(0,0),(0,2),(3,5),(6,9),(10,11),(12,31)]:
            subset = [p for p in players if lo<=int(p['PYRP'])<=hi]
            n = len(subset)
            count = sum(int(p['POVR'])>=90 for p in subset)
            experience.append(dict(Snapshot=label, ProYears=f'{lo} to {hi}', N=n,
                                   N90=count, Pct90=round(100*count/n,2),
                                   **{k:round(mean(int(p[k]) for p in subset),2) for k in FIELDS}))
    export('experience',experience)
    return stats,curves,cohorts


if __name__=='__main__':
    stats,curves,cohorts=compare()
    template = Path('franchise_curve.html').read_text(encoding='utf-8-sig')
    data = {'stats':stats,'curves':curves,'cohorts':cohorts}
    (OUT/'index.html').write_text(template.replace('/*DATA*/',json.dumps(data)),encoding='utf8')
