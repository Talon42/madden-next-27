"""Read-only 2026 contract research. Run from Rosters."""
import csv, re, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]/"Rosters"))
from collections import Counter, defaultdict
from current_roster import HERE, read_pair, verify_pair, CLUBS, FA, hashes, digest
out = HERE/'Working Data/SalaryResearch'
sys.path.insert(0,str(out))
import duckdb

teams = [''] + 'Bears Bengals Bills Broncos Browns Buccaneers Cardinals Chargers Chiefs Colts Cowboys Dolphins Eagles Falcons 49ers Giants Jaguars Jets Lions Packers Panthers Patriots Raiders Rams Ravens Commanders Saints Seahawks Steelers Titans Vikings Texans'.split()
positions = 'QB RB FB WR TE LT LG C RG RT LE RE DT LOLB MLB ROLB CB FS SS K P'.split()
def key(name):
    return re.sub('[^a-z0-9]', '', re.sub(r' (jr|sr|ii|iii|iv|v)\.?$', '', name.lower().strip()))
def usd(v):
    return round(v*1000000) if v is not None else ''

codes = [''] + 'CHI CIN BUF DEN CLE TB AZ LAC KC IND DAL MIA PHI ATL SF NYG JAX NYJ DET GB CAR NE LV LAR BAL WAS NO SEA PIT TEN MIN HOU'.split()
m27 = defaultdict(list)
with (HERE/'Working Data/M27/players.csv').open(encoding='utf-8-sig') as f:
    for m in csv.DictReader(f):
        m27[m['Team'],key(m['Name'])].append(m)
families = ['QB','RB FB','WR','TE','LT LG C RG RT','LE RE DT ED IDL LOLB ROLB MLB LB','CB FS SS S','K','P']

candidate = HERE.parent/'Franchise/Schedule/Research Inputs/Startup-Roster-Archives'
pair = read_pair(candidate)
pins = {
    'DB_TEMPLATES.dat': '145d7f082bc0ec137e83c34c16460e2554334a47dd2e8b652ca97236212be00d',
    'DB_TEAMS.dat': 'defce04dacb24e93b4d091215b42a2c4f671ac0f7a75e445ff9b95236528e4f3',
}
if hashes(pair) != pins:
    raise ValueError('Frozen salary-study archive pair changed')
db, groups, _ = verify_pair(pair)
contracts = out/'contracts.parquet'
if digest(contracts.read_bytes()) != 'db35a63b5a94d6ad98b0ec0ef411ce5548e94fae1fbb364cf083bb12ee6d7e1c':
    raise ValueError('Frozen salary-study contract input changed')
print(hashes(pair))
source = duckdb.read_parquet(str(contracts)).filter('is_active')
index = defaultdict(list)
for values in source.fetchall():
    row = dict(zip(source.columns,values))
    index[key(row['player'])].append(row)
players, seasons = [], []
for tid in sorted(CLUBS) + [FA]:
    team = teams[tid] if tid != FA else 'FA'
    for p in groups[tid]:
        name = (p['PFNA']+' '+p['PLNA']).strip()
        matches = index[key(name)]
        same = [r for r in matches if r['team']==team]
        pool = same or matches
        status = ('free agent' if tid==FA else 'no active match' if not pool else
                  'ambiguous' if len(pool)>1 else 'team review' if not same else 'same team')
        r = pool[0] if len(pool)==1 and tid!=FA else {}
        schedule = [s for s in r.get('season_history') or [] if str(s['year']).isdigit() and int(s['year'])>=2026]
        opening = [s for s in schedule if s['year']=='2026']
        first = opening[0] if len(opening)==1 else {}
        if status=='same team' and (first.get('team')!=team or not first.get('cap_number')):
            status='season review'
        pos = positions[p['PPOS']]
        if status in ('same team','season review') and not any(pos in g.split() and r['position'] in g.split() for g in families):
            status='position review'
        refs = m27[codes[tid] if tid!=FA else 'FA',key(name)]
        ref = refs[0] if len(refs)==1 else {}
        history = [h for h in r.get('contract_history') or [] if h['status']=='Active']
        kind = history[0]['contract_type'] if len(history)==1 else ''
        estimate = ''
        if status=='same team' and kind=='Drafted' and 2023<=r['year_signed']<=2026 and first.get('prorated_bonus') and any(s['year']==str(r['year_signed']) and s['prorated_bonus']==first['prorated_bonus'] for s in r['season_history']) and r['years']==4:
            estimate = usd(first['prorated_bonus']*4)

        ids = dict(PGID=p['PGID'],team=team,name=name,position=positions[p['PPOS']],status=status)
        for s in schedule:
            seasons.append(dict(**ids,otc_id=r['otc_id'],year=s['year'],season_team=s['team'],
                **{k:usd(v) for k,v in s.items() if k not in ('year','team','cap_percent')}))
        term, total = r.get('years'), usd(r.get('value'))
        apy = usd(r.get('apy'))
        players.append(dict(**ids,source_name=r.get('player'),source_position=r.get('position'),
            source_team=r.get('team'),otc_id=r.get('otc_id'),gsis_id=r.get('gsis_id'),
            signed=r.get('year_signed'),deal_years=term,total_usd=total,
            annual_usd=apy or (round(total/term) if total and term else ''),
            signing_bonus_usd=40000000 if r.get('otc_id')==8741 and r.get('year_signed')==2023 else '',
            base_2026=usd(first.get('base_salary')),prorated_bonus_2026=usd(first.get('prorated_bonus')),
            option_bonus_2026=usd(first.get('option_bonus')),cap_2026=usd(first.get('cap_number')),
            contract_type=kind,estimated_rookie_bonus_usd=estimate,m27_id=ref.get('PGID'),m27_pcsa_raw=ref.get('PCSA'),m27_psbo_raw=ref.get('PSBO'),source=r.get('player_page'),candidate_ids='|'.join(str(m['otc_id']) for m in matches)))
counts=Counter(r['otc_id'] for r in players if r['otc_id'])
for row in players+seasons:
    if counts[row['otc_id']]>1:
        row['status']='duplicate ID'
for file,rows in [('players',players),('seasons',seasons),('review',[r for r in players if r['status'] not in ('same team','free agent')])]:
    with (out/(file+'.csv')).open('w',newline='',encoding='utf-8-sig') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
print(Counter(r['status'] for r in players))
print(Counter((bool(r['deal_years']),bool(r['annual_usd']),r['prorated_bonus_2026']!='') for r in players if r['status']=='same team'))
