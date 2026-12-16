"""Madden 05 PC member-5 field edits only. Applies no writes to game files."""
import csv
from pathlib import Path
from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP

STATE=dict(AZ='Arizona',GA='Georgia',MD='Maryland',NY='New York',NC='North Carolina',IL='Illinois',OH='Ohio',TX='Texas',CO='Colorado',MI='Michigan',WI='Wisconsin',FL='Florida',IN='Indiana',MO='Missouri',CA='California',NV='Nevada',MN='Minnesota',MA='Massachusetts',LA='Louisiana',NJ='New Jersey',PA='Pennsylvania',WA='Washington',TN='Tennessee')
ALIASES={'SD':'LAC','STL':'LAR','OAK':'LV','JAC':'JAX','WSH':'WAS'}
ALTERNATES={41:'DET',42:'MIA',43:'ARI',54:'JAX',69:'HOU'}
OLD_SEATS=('SCUE','SCLL','SCML','SCUL','SCCS')

def by_team(path):
    with path.open(encoding='utf-8-sig',newline='') as f:
        reader=csv.DictReader(f)
        # Friendly labels include database fields; the planner reads the stable keys.
        headers=tuple(column.split(" (",1)[0] for column in (reader.fieldnames or ()))
        expected=("team_key","stadium_name","venue_municipality","venue_state","opened",
                  "normal_nfl_capacity","capacity_2026","roof","playing_surface")
        if path.name == "stadiums-2026.csv" and headers != expected:
            raise ValueError(f"Unexpected stadium CSV columns: {path}")
        reader.fieldnames=headers
        rows=list(reader)
    out={r['team_key']:r for r in rows}
    if len(out)!=len(rows) or len(out)!=32: raise ValueError(f'Invalid team coverage: {path}')
    return out

def seats(old,target):
    weights=[old[k] for k in OLD_SEATS]
    avail=target-old['SCLB']
    total=sum(weights)
    if not (0<avail<=target and total>0): raise ValueError(('invalid seating',old['SGID']))
    q=[w*avail//total for w in weights]
    ranking=sorted(range(len(q)),key=lambda i:(-(weights[i]*avail%total),i))
    for i in ranking[:avail-sum(q)]: q[i]+=1
    if any(not 0<=v<(1<<bits) for v,bits in zip(q,[16,16,16,16,14])): raise ValueError(('bucket overflow',old['SGID'],q))
    return dict(zip(OLD_SEATS,q))

def plan(tables,stage):
    venues=by_team(Path(__file__).with_name('stadiums-2026.csv'))
    markets=by_team(stage/'Franchise'/'Markets'/'markets_2026.csv')
    teams={ALIASES.get(r['TSNA'],r['TSNA']):r for r in tables['TEAM'] if 1<=r['TOID']<=32 and r['TGID']==r['TOID']}
    if teams.keys()!=venues.keys() or markets.keys()!=venues.keys(): raise ValueError(('team crosswalk',sorted(teams.keys()^venues.keys())))
    st_map={r['SGID']:k for k,r in teams.items()}
    if len(st_map)!=32 or st_map.keys()&ALTERNATES.keys(): raise ValueError('unexpected team stadium map')
    st_map.update(ALTERNATES)
    plan=defaultdict(dict); city_values={}; seen=set()
    for i,r in enumerate(tables['STAD']):
        sid=r['SGID']
        if sid not in st_map: continue
        k=st_map[sid]; v=venues[k]; t=teams[k]
        if sid in seen or r['CYID']!=t['CYID']: raise ValueError(('unexpected stadium join',k,sid))
        seen.add(sid)
        capacity=int(v['capacity_2026'])
        value={'SNAM':v['stadium_name'],'SCAP':capacity}
        if capacity!=r['SCAP']: value.update(seats(r,capacity))
        plan['STAD'][i]={f:x for f,x in value.items() if r[f]!=x}
        city={'CYNM':v['venue_municipality'],'CYST':STATE[v['venue_state']],
              'CYAJ':int(Decimal(markets[k]['jan_temp_f']).quantize(Decimal(1),rounding=ROUND_HALF_UP)),
              'CYAS':int(Decimal(markets[k]['sep_temp_f']).quantize(Decimal(1),rounding=ROUND_HALF_UP))}
        # Only St. Louis -> Los Angeles changes time zones; inherit the existing Los Angeles counterpart's zone below.
        if r['CYID'] in city_values and city_values[r['CYID']]!=city: raise ValueError(('conflicting city join',k,r['CYID']))
        city_values[r['CYID']]=city
    if seen!=st_map.keys(): raise ValueError(('missing stadiums', st_map.keys()-seen))
    cityrows={r['CYID']:(i,r) for i,r in enumerate(tables['CITY'])}
    if len(cityrows)!=len(tables['CITY']): raise ValueError('CITY duplicate keys')
    if teams['LAR']['CYID']!=teams['LAC']['CYID']:
        city_values[teams['LAR']['CYID']]['CTIZ']=cityrows[teams['LAC']['CYID']][1]['CTIZ']
    for cid,v in city_values.items():
        i,r=cityrows[cid]
        plan['CITY'][i]={f:x for f,x in v.items() if r[f]!=x}
    return {t:{i:v for i,v in edits.items() if v} for t,edits in plan.items()}

OWNER_ALIASES={"OAK":"LV","SD":"LAC","STL":"LAR"}

def plan_age(t, data_csv):
    venue=by_team(data_csv)
    team={s["SGID"]:OWNER_ALIASES.get(s["TSNA"],s["TSNA"]) for s in t["TEAM"] if 1<=s["TGID"]<=32 and s["TGID"]==s["TOID"]}
    assert len(venue)==len(team)==32 and set(team.values())==set(venue)
    by_id={**team,**ALTERNATES}
    assert len(by_id)==37
    ed={}
    for i,s in enumerate(t["STAD"]):
        sid=s["SGID"]
        if sid not in by_id: continue
        k=by_id[sid]
        v=venue[k]
        age=max(1,2026-int(v["opened"]))
        assert 0<age<128
        assert s["SCAP"]==int(v["capacity_2026"]) and s["SNAM"]==v["stadium_name"], (k,sid)
        row={"SYRO":age}
        if k=="WAS" and s["TMNA"]=="Redskins": row["TMNA"]="Commanders"
        ed[i]=row
    assert len(ed)==37
    return {"STAD":ed}
