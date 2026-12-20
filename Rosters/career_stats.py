"""Build verified opening-roster career-stat archive candidates (never deploy).

From the repo root: python -B Rosters/career_stats.py
Inputs: matched regular-season NFLverse player seasons and optional exact PBP
supplement under Rosters/Working Data/CareerStats. Output stays in its Candidate dir.
"""
from collections import Counter, defaultdict
import csv
from decimal import Decimal, ROUND_HALF_UP
from hashlib import sha256
import json
from pathlib import Path

from build_roster import archive, member, rebuild, unpack, records
from db_reader import archive_layout, directory, need

HERE = Path(__file__).resolve().parent
WORK = HERE / 'Working Data' / 'CareerStats'
GAME = HERE.parents[1] / 'MaddenNext27' / 'data0'
OPENING_YEAR = 2026
PINS = {
    'DB_TEMPLATES.dat':'964b05d8c4072f61f8ef275f8335cbd9a7245748e4b5a707e52880cd35e76a65',
    'DB_TEAMS.dat':'54a4572a80398c46b925cfe73096f154000f587679148369c380e38f3302cecc',
}
INDICES = (*range(32),228)
MAPPINGS = {
    'PCOF': {
        'ccca':'receptions','casa':'sacks_suffered','caya':'passing_yards',
        'ccya':'receiving_yards','cuya':'rushing_yards','ccyc':'receiving_yards_after_catch',
        'catd':'passing_tds','cctd':'receiving_tds','cutd':'rushing_tds','cacm':'completions',
        'cain':'passing_interceptions','caat':'attempts','cuat':'carries',
        'cufu':'fumbles_total','cu2y':'rushing_20',
    },
    'PCDE': {
        'clsa':'def_safeties','cdta':('def_tackles_solo','def_tackle_assists'),
        'cdpd':'def_pass_defended','clff':'def_fumbles_forced','clsk':'def_sacks',
        'clbl':('def_punt_blocks','def_pat_blocks','def_fg_blocks'),
        'cdtl':'def_tackles_for_loss','csin':'def_interceptions','clfr':'fumble_recovery_opp',
        'clfy':'fumble_recovery_yards_opp','csiy':'def_interception_yards',
    },
    'PCKI': {
        'ckea':'pat_att','ckfa':'fg_att','cpya':'pt_yards','ckeb':'pat_blocked',
        'ckfb':'fg_blocked','cptb':'pt_touchback','cpbl':'pt_blocked','ckem':'pat_made',
        'ckfm':'fg_made','cpat':'pt_att','cppt':'pt_inside_20','cpny':'pt_net_yards',
    },
    'PCKP': {'crka':'kickoff_returns','crpa':'punt_returns','crky':'kickoff_return_yards','crpy':'punt_return_yards'},
    'PCNG': {'cgmp':'best_observed_gp'},
    'PCOL': {},
}
MAXIMA = {'PCKI':{'ckfL':'fg_long','cplN':'pt_long'}}
FG_BANDS = dict(a=(1,29),c=(30,39),d=(40,49),e=(50,999))
EXTRA = {
    'PCOF':{'ccrL':('receiving_long',True),'calN':('passing_long',True),'culN':('rushing_long',True)},
    'PCDE':{'cslR':('interception_return_long',True),'clft':('def_fumble_return_tds',False),'csit':('interception_return_tds',False)},
    'PCKI':{'cknk':('kickoffs',False),'cktb':('kickoff_touchbacks',False)},
    'PCKP':{'crkL':('kickoff_return_long',True),'crpL':('punt_return_long',True),
            'crkt':('kickoff_return_tds',False),'crpt':('punt_return_tds',False)},
}
UNKNOWN = {
    'cuyh':'Yards after contact','ccdr':'Drops','cubt':'Broken tackles',
    'copa':'Pancakes','cosa':'Offensive-line sacks allowed',
}

def digest(raw):
    return sha256(raw).hexdigest()

def read_csv(path):
    with path.open(encoding='utf-8-sig',newline='') as f:
        yield from csv.DictReader(f)

def number(row, key):
    x = row.get(key,'').strip()
    if x in ('','NA','NaN','null'):
        return None
    n = Decimal(x)
    need(n.is_finite(),f'Non-finite {key}: {x}')
    return n

def whole(n):
    return int(n.quantize(Decimal(1),rounding=ROUND_HALF_UP))

def active_players(templates,teams):
    opening = {p['PGID']:p for p in records(member(templates,5),'PLAY') if p['TGID'] in (*range(1,33),1009)}
    per_member = {i:records(member(teams,i),'PLAY') for i in INDICES}
    by_id = {}
    for i,players in per_member.items():
        for p in players:
            k = p['PGID']
            need(k not in by_id and k in opening, f'Duplicate or orphan team player {k}')
            need(all(p[f]==opening[k][f] for f in ('PGID','POID','TGID','PFNA','PLNA','PPOS')),f'Player mirror mismatch {k}')
            need(p['TGID']==(1009 if i==228 else i+1),f'Wrong team member for {k}')
            by_id[k] = p
    need(set(by_id)==set(opening) and len(by_id)==2381,'Expected 2381 unique opening players in both archives')
    return by_id,per_member

def fg_distances(row,coverage):
    counts = [number(row,k) for k in ('fg_made','fg_missed','fg_blocked','fg_att')]
    if not counts[-1]:
        return {}
    dist = [[int(s) for s in row.get(k,'').split(';') if s] for k in
            ('fg_made_list','fg_missed_list','fg_blocked_list')]
    if counts[:3]!=list(map(len,dist)) or sum(map(len,dist))!=counts[-1] or any(d<=0 for a in dist for d in a):
        coverage['fg_seasons_missing_complete_distances'] += 1
        return {}
    coverage['fg_seasons_complete_distances'] += 1
    return {p+b:sum(lo<=d<=hi for d in ds) for b,(lo,hi) in FG_BANDS.items()
            for p,ds in (('cka',sum(dist,[])),('ckm',dist[0]))}

def transform(players,crosswalk,stats,extras,advanced=()):
    ids = {}
    for x in crosswalk:
        pid = int(x['PGID'])
        need(pid in players and pid not in ids, f'Crosswalk duplicate/unknown {pid}')
        old = players[pid]
        need(all(str(old[k]) == x[k] for k in ('POID','TGID','PFNA','PLNA','PPOS','PYRP','PAGE')),f'Stale crosswalk {pid}')
        if x['GSIS_ID']:
            ids[pid] = x['GSIS_ID']
        else:
            ids[pid] = ''
    need(set(ids)==set(players),'Crosswalk does not cover the opening roster')
    need(len(set(ids.values())- {''})==sum(bool(x) for x in ids.values()),'Duplicate NFL identity')
    totals = defaultdict(lambda:defaultdict(dict))
    seen = set()
    coverage = Counter()
    fields = defaultdict(Counter)
    eligible = defaultdict(lambda:defaultdict(dict))
    maximums = {(t,f) for t, m in MAXIMA.items() for f in m}
    maximums |= {(t,f) for t,m in EXTRA.items() for f,(_,ismax) in m.items() if ismax}
    def put(pid,t,f,value):
        if value is None:
            return
        target = totals[pid][t]
        value=Decimal(value)
        target[f] = max(value,target[f]) if (t,f) in maximums and f in target else value + target.get(f,0)
        fields[t][f] += 1
    for x in stats:
        pid = int(x['PGID'])
        year = int(x['season'])
        need(1999<=year<OPENING_YEAR and x['season_type']=='REG','Invalid launch-season or postseason row')
        need(pid in ids and ids[pid] and ids[pid]==x['player_id'] and str(players[pid]['POID'])==x['POID'],f'Wrong stat owner {pid}')
        need((pid,year) not in seen,f'Duplicate player season {pid}/{year}')
        seen.add((pid,year));coverage['matched_seasons']+=1
        if number(x,'carries'):
            eligible[pid]['rush'][year]=(number(x,'carries'),)
        if number(x,'targets') or number(x,'receptions'):
            eligible[pid]['rec'][year]=(number(x,'targets'),number(x,'receptions'))
        for t,m in MAPPINGS.items():
            for f,src in m.items():
                parts = [number(x,s) for s in src] if isinstance(src,tuple) else [number(x,src)]
                if all(v is not None for v in parts):
                    put(pid,t,f,sum(parts))
        for t,m in MAXIMA.items():
            for f,src in m.items():
                put(pid,t,f,number(x,src))
        for f,v in fg_distances(x,coverage).items():
            put(pid,'PCKI',f,v)
    reverse = {gsis:pid for pid,gsis in ids.items() if gsis}
    extra_seen=set()
    for x in extras:
        year = int(x['season'])
        need(1999<=year<OPENING_YEAR,'Invalid supplemental year')
        k = x['player_id'],year
        need(k not in extra_seen,f'Duplicate supplemental year {k}')
        extra_seen.add(k)
        if k[0] not in reverse:
            continue
        for t,m in EXTRA.items():
            for f,(src,_) in m.items():
                put(reverse[k[0]],t,f,number(x,src))
        coverage['supplemented_seasons'] += 1
    pfr={}
    for x in advanced:
        k=(int(x['PGID']),int(x['season']))
        need(k not in pfr and k in seen, f'Unmatched or duplicate PFR season {k}')
        pfr[k]=x
    match_fields={'rush':('pfr_rush_att',),'rec':('pfr_rec_tgt','pfr_rec_rec')}
    for pid,groups in eligible.items():
        for grp,years in groups.items():
            for f,src in (('cuyh','pfr_rush_yac'),('cubt','pfr_rush_brk_tkl')) if grp=='rush' else (('ccdr','pfr_rec_drop'),):
                sourced=[]
                for year, expected in years.items():
                    row=pfr.get((pid,year),{})
                    v=number(row,src)
                    if v is None or tuple(number(row,s) for s in match_fields[grp])!=expected:
                        break
                    sourced.append(v)
                if len(sourced)==len(years):
                    for v in sourced:
                        put(pid,'PCOF',f,v)
                    coverage[f'{f}_full_volume_matched_players']+=1
    rounded = Counter()
    result = {t:[] for t in MAPPINGS}
    for pid,ts in sorted(totals.items()):
        for t,fs in sorted(ts.items()):
            row = {f:whole(n) for f,n in fs.items()}
            for f,n in fs.items():
                if row[f]!=n:
                    rounded[f]+=1
            if any(row.values()):
                result[t].append(dict(PGID=pid,**row))
    coverage['matched_identities']=sum(bool(x) for x in ids.values())
    coverage['players_with_stats']=len({x['PGID'] for rows in result.values() for x in rows})
    return result,coverage,fields,rounded

def native(field,value):
    kind,_,bits = field
    need(kind in (2,3),'Expected native numeric career field')
    lo,hi = (-(1<<(bits-1)),(1<<(bits-1))-1) if kind==2 else (0,(1<<bits)-1)
    need(lo<=value<=hi,f'Cannot store {value} in kind {kind}/{bits} bits')
    return value & ((1<<bits)-1)

def table_bytes(db):
    return {n:db[s+4:e+4] for n,s,e in directory(db)[1]}

def replace_member(src,rows,players=None):
    tables = unpack(src)
    edits = {}
    for name, ps in rows.items():
        t = tables[name]
        need(t.used==0,f'Refuse to replace populated source {name}')
        selected = []
        for p in ps:
            if players is not None and p['PGID'] not in players:
                continue
            try:
                decoded = {f:native(loc,p.get(f,0)) for f,loc in t.fields.items()}
            except ValueError as e:
                raise ValueError(f"{name} PGID {p['PGID']}: {e}") from e
            selected.append(decoded)
        if selected:
            edits[name]=selected
    out = rebuild(src,edits) if edits else src
    before,after = table_bytes(src),table_bytes(out)
    need(before.keys()==after.keys(),'Unexpected native table inventory change')
    need({k for k in before if before[k]!=after[k]}==set(edits),'Changed bytes outside target PC tables')
    for n,expected in edits.items():
        need(records(out,n)==expected,f'{n}: readback differs')
        need(unpack(out)[n].fields==tables[n].fields,f'{n}: altered schema')
    return out

def verify_archive(old,new,indices):
    a,b = archive_layout(old)[1],archive_layout(new)[1]
    need(len(a)==len(b),'Archive member count changed')
    for i,((_,s,z),(_,t,y)) in enumerate(zip(a,b)):
        if i not in indices:
            need(old[s:s+z]==new[t:t+y],f'Unrelated archive member changed: {i}')

def build():
    pin_inputs = {n:(GAME/n).read_bytes() for n in PINS}
    need(all(digest(b)==PINS[n] for n,b in pin_inputs.items()),'Test build changed since verified stage')
    templates,teams = (pin_inputs[n] for n in PINS)
    players,by_member = active_players(templates,teams)
    crosswalk,stats = (WORK/n for n in ('opening_identity_crosswalk.csv','opening_player_seasons.csv'))
    extra=WORK/'pbp_player_reg_2004_2025.csv'
    advanced=WORK/'opening_pfr_advanced_seasons.csv'
    rows,cov,fields,rounded = transform(players,read_csv(crosswalk),read_csv(stats),
                                      read_csv(extra) if extra.is_file() else (),
                                      read_csv(advanced) if advanced.is_file() else ())
    names = set(rows)
    t3 = unpack(member(templates,3))
    for n in names:
        need(t3[n].used==0 and len(rows[n])<t3[n].cap,f'{n}: no available native franchise capacity')
    tnew=archive(templates,{9:replace_member(member(templates,9),rows)})
    dnew=archive(teams,{i:replace_member(member(teams,i),rows,{p['PGID'] for p in by_member[i]}) for i in INDICES})
    verify_archive(templates,tnew,{9});verify_archive(teams,dnew,set(INDICES))
    for n in rows:
        full = {r['PGID']:r for r in records(member(tnew,9),n)}
        for i in INDICES:
            small = records(member(dnew,i),n)
            expected_ids = set(full) & {p["PGID"] for p in by_member[i]}
            need(len(small)==len(expected_ids) and {r["PGID"] for r in small}==expected_ids,
                 f"{n}: missing or duplicate mirror rows in member {i}")
            for row in small:
                need(all(full[row['PGID']][f]==v for f,v in row.items()),f'{n}: inconsistent mirror')
    out=WORK/'Candidate'
    out.mkdir(exist_ok=True)
    result = dict(zip(PINS,(tnew,dnew)))
    for n,b in result.items():
        p=out/n;p.write_bytes(b);need(p.read_bytes()==b,f'{n}: file readback differs')
    (out/'semantic_rows.json').write_text(json.dumps(rows,separators=(',',':'))+'\n',encoding='utf-8')
    unknown = {f:desc for f,desc in UNKNOWN.items() if not any(z[f] for z in fields.values())}
    for n, options in EXTRA.items():
        unknown.update({f:key for f,(key,_) in options.items() if not fields[n][f]})
    receipt=dict(scope='Candidate only; archive readback verified; native franchise inheritance not tested',
                 inputs=PINS,outputs={n:digest(b) for n,b in result.items()},
                 source_files={p.name:digest(p.read_bytes()) for p in (crosswalk,stats,extra,advanced) if p.is_file()},
                 row_counts={n:len(rs) for n,rs in rows.items()},coverage=cov,
                 source_season_observations_by_field=fields,rounded_career_counts=rounded,
                 unknown_fields_left_native_zero=unknown)
    (out/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:receipt[k] for k in ('outputs','row_counts','coverage','rounded_career_counts','unknown_fields_left_native_zero')},indent=2))
    print(out)

if __name__=='__main__':
    build()
