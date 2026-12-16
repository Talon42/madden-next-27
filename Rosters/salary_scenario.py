"""Generate a research scenario only. Run from Rosters with python -B salary_scenario.py."""
from salary_research import *
minimum = [885000,1005000,1075000,1145000,1215000,1215000,1215000,1300000]
# Reviewed aliases and clipped names. Restrict each ID to its roster name.
aliases = dict(line.rsplit(' ',1) for line in """
Greg Rousseau 9494
Cam Heyward 1585
Matthew Stafford 1060
Pat Surtain II 9473
Sam Cosmi 9515
John Franklin-Mye 7020
Sauce Gardner 10049
Camryn Bynum 9589
Riq Woolen 10198
Kam Curl 8956
Jeremiah Owusu-Koramo 9516
Mike Onwenu 8922
Dani Dennis-Sutto 13264
Emmanuel McNeil-Warre 13202
Mike Jackson 7949
Dax Hill 10076
Jacory Croskey-Merr 12605
Sean Murphy-Bunti 7830
Kenny Gainwell 9614
Jackson Powers-Johns 11652
Vega Ioane 13158
Cam Lewis 8399
Joshua Palmer 9541
Dru Phillips 11678
Kris Abrams-Drain 11753
Mike Hall Jr 11662
Tyrion Ingram-Dawki 12499
Dadrion Taylor-Demer 11712
Akeem Davis-Gaithe 8847
Ben Skowronek 9713
Roy Robertson-Ha 5389
Bam Knight 10531
T.J. Slaton Jr 9637
Chris Roland-Walla 11932
Chris Brooks 11433
KeAndre Lambert-Smit 12518
Sedrick Van Pran-Gra 11749
DJ Glaze 11685
Felix Anudike-Uzom 10855
Chukwuebuk Godrick 11326
Robert Spears-Jenni 13368
Jacob Hummel 10773
Cam Jackson 12500
Drew Ogletree 10237
John Micha Schmitz Jr 10881
Quintayvio Hutchins 13391
Brandon Crenshaw-Dic 12675
Benjamin Chukwuma 12947
""".strip().splitlines())
roster={p['PGID']:p for t in CLUBS for p in groups[t]}
data=duckdb.read_parquet(str(out/'contracts.parquet')).filter('is_active or year_signed=2026')
by_id=defaultdict(list)
by_name=defaultdict(list)
for values in data.fetchall():
    d=dict(zip(data.columns,values))
    by_id[d['otc_id']].append(d)
    by_name[key(d['player'])].append(d)
rows=[]
for r in players:
    if r['team']=='FA': continue
    p=roster[r['PGID']]
    exp=p['PYRP']
    floor=minimum[min(7,exp)]
    name=r['name']
    oid=aliases.get(name)
    choices=by_id[int(oid)] if oid else by_name[key(name)]
    code=codes[p['TGID']].replace('AZ','ARI')
    def club(d):
        return d['team']==r['team'] or code in d['team'].split('/')
    def compatible(d):
        return any(r['position'] in g.split() and d['position'] in g.split() for g in families)
    candidates=[d for d in choices if d['years'] and (d['apy'] or d['value']) and
        (club(d) or (d['is_active'] and compatible(d))) and
        usd(d['apy'] or d['value']/d['years'])>=885000]
    candidates.sort(key=lambda d:(club(d),d['is_active'],d['year_signed'],d['apy'] or 0),reverse=True)
    d=candidates[0] if candidates else None
    if d and not club(d): d=None
    years=d['years'] if d else 1
    annual=usd(d['apy'] or d['value']/years) if d else floor
    method=('minimum' if not d else
        'historical 2026' if not d['is_active'] else 'multi-team' if '/' in d['team'] else 'active')
    bonus=0
    basis='assumed zero'
    if d:
        schedule=d['season_history'] or []
        initial=[s for s in schedule if s['year']==str(d['year_signed']) and s['team']==r['team']]
        reported={(8741,2023):40000000,(4848,2024):80000000,(4714,2024):73000000,
                  (6892,2025):56745000,(5614,2025):40000000,(6917,2023):72500000,(8766,2024):75000000}
        deal=(d['otc_id'],d['year_signed'])
        if deal==(5594,2026):
            bonus,basis=54450000,'2026 conversion proxy'
        elif deal in reported:
            bonus,basis=reported[deal],'reported'
        elif len(initial)==1 and initial[0]['prorated_bonus'] is not None and club(d):
            # Proration can include older bonuses. Use only as a scenario estimate.
            guess=usd(initial[0]['prorated_bonus']*min(years,5))
            if 0<=guess<annual*years:
                bonus,basis=guess,'estimated from first year proration'
    rows.append(dict(PGID=p['PGID'],team=r['team'],name=name,position=r['position'],overall=p['POVR'],
        experience=exp,minimum_usd=floor,years=years,annual_usd=annual,bonus_usd=bonus,bonus_basis=basis,
        method=method,source_name=d['player'] if d else '',source_team=d['team'] if d else '',
        source_position=d['position'] if d else '',otc_id=d['otc_id'] if d else '',
        source=d['player_page'] if d else 'https://operations.nfl.com/calendar-events/nfl-free-agency/types-of-free-agents/',
        review='position' if d and not compatible(d) else 'below experience minimum' if annual<floor else ''))
assert len(rows)==len(roster)==len({r['PGID'] for r in rows})
ids=[r['otc_id'] for r in rows if r['otc_id']]
assert len(set(ids))==len(ids),Counter(ids).most_common(4)
for file,items in [('scenario',rows),('minimum',sorted([r for r in rows if r['method']=='minimum'],key=lambda r:-r['overall']))]:
    with (out/(file+'.csv')).open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=rows[0])
        w.writeheader()
        w.writerows(items)
print(Counter(r['method'] for r in rows),Counter(r['bonus_basis'] for r in rows))
print([(r['name'],r['source_name']) for r in rows if r['review']=='position'])
print([(r['name'],r['experience']) for r in items[:15]])
