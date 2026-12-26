"""Read only installed archive and Week 1 checkpoints using the project parser."""
from collections import Counter, defaultdict
from dataclasses import dataclass, replace
from hashlib import sha256
from pathlib import Path
import json
import re
import sys

HERE = Path(__file__).resolve().parent
MODS = HERE.parents[1]
ROOT = MODS.parent
sys.path.insert(0, str(MODS / 'Rosters'))
from db_reader import directory, read_table, active_records, archive_layout

RUNS = {
    'latest': 'Run-20261221-105150-228341',
    'prior': 'Run-20261220-233448-4521',
    'modern30': 'Run-20261220-101236-11179',
    'joint30': 'Run-20261219-203935-15711',
}
POS = 'QB HB FB WR TE LT LG C RG RT LE RE DT LOLB MLB ROLB CB FS SS K P'.split()
GROUP = [0,1,2,3,4,5,6,7,6,5,8,8,9,10,11,10,12,13,14,15,16]
PERSON = 'POID PFNA PLNA PAGE PYRP PPOS POVR TGID PDRO PDPI PCON PCYL PTSA PSBO'.split()
PAY = [f'PS{x}{i}' for x in 'AB' for i in range(7)]


def tables(db, requested):
    out = {}
    for name, start, end in directory(db)[1]:
        if name in requested:
            table = read_table(db, start, end)
            fields = requested[name] or list(table.fields)
            out[name] = list(active_records(db, table, fields, name))
    return out


def member(archive, index):
    _, start, size = archive_layout(archive)[1][index]
    return archive[start:start+size]


def key(p):
    # PGID is a career row ID, POID can be reused after retirement. Names help
    # disambiguate that reuse; free agents need not accrue service with age.
    return (p['POID'], p['PFNA'], p['PLNA'])


def club(p):
    return 0 <= p['TGID'] < 32


def pick(p):
    if 1 <= p['PDRO'] <= 7 and 1 <= p['PDPI'] <= 32:
        return 32*(p['PDRO']-1)+p['PDPI']
    return None


def first_drafted_contract(p):
    """Draft slot plus zero service at inferred signing; term is irrelevant."""
    return bool(pick(p) and p['PCON']>0 and p['PYRP']==p['PCON']-p['PCYL'])


def injury_eligibility(rows):
    if rows is None:
        return 'unknown'
    if any(r['INIR'] for r in rows):
        return 'unavailable'
    if rows:
        return 'unknown'  # Injury duration alone does not establish active eligibility.
    return 'available'


def raw_schedule(p):
    return tuple(p[f'PSA{i}'] for i in range(p['PCON'])), tuple(p[f'PSB{i}'] for i in range(p['PCON']))


@dataclass
class Snapshot:
    year: int
    players: dict
    teams: dict
    cap: int
    bands: dict
    floors: list
    ceiling: int
    path: Path
    profile: str = 'captured'
    rookie_mode: str = 'legacy_native'


def read_save(path):
    data = tables(path.read_bytes(), {'PLAY': PERSON + PAY + ['PCSA','PGID'], 'INJY': ['PGID','TGID','INIR','INJL','INJT'],
        'TEAM': 'TGID TSNA TMSA TCP0 TCP1'.split(), 'SLRI': None,
        'SADP': None, 'SAYP': None, 'SEAI': ['SEYR']})
    people = [p for p in data['PLAY'] if club(p) or p['TGID'] == 1009]
    injuries=defaultdict(list)
    for row in data.get('INJY',[]): injuries[row['PGID'],row['TGID']].append(row)
    for p in people:
        p['eligibility']=injury_eligibility(injuries[p['PGID'],p['TGID']] if 'INJY' in data else None)
    players = {key(p): p for p in people}
    if len(players) != len(people):
        raise ValueError(f'Duplicate player identity: {path}')
    teams = {t['TGID']: t for t in data['TEAM'] if t['TGID'] < 32}
    assert len(teams) == 32
    rules = data['SLRI'][0]
    name=next((k for k,v in RUNS.items() if path.parent.name==v),'captured')
    return Snapshot(2026+data['SEAI'][0]['SEYR'], players, teams, rules['SCAD'],
        {(r['PDRP'],r['SRRI']): r for r in data['SADP']},
        [r['SMID'] for r in sorted(data['SAYP'], key=lambda r:r['PYRP'])], rules['SMAD'], path,
        'observed_'+name, 'slot4' if name=='latest' else 'legacy_native')


def pricing_profiles(opener):
    """Named archive profiles verified from the actual native table members."""
    profiles={}; rows=[]
    for name,path in [('installed',ROOT/'MaddenNext27/data0/DB_TEMPLATES.dat'),
                      ('staged',MODS/'Database/Build Data/Staged/data0/DB_TEMPLATES.dat')]:
        archive=path.read_bytes(); digest=sha256(archive).hexdigest()
        if name=='staged':
            receipt=json.loads((path.parents[1]/'receipt.json').read_text())
            if digest!=receipt['archives']['data0/DB_TEMPLATES.dat']['resultSha256']:
                raise ValueError('Staged salary archive does not match receipt')
        groups=[tables(member(archive,i),{'SADP':None,'SLRI':None,'SAYP':None}) for i in (3,6)]
        bands=[{(r['PDRP'],r['SRRI']):{k:r[k] for k in ('SIDO','SBID','SMID','SMAD')} for r in g['SADP']} for g in groups]
        if bands[0]!=bands[1] or groups[0]['SLRI']!=groups[1]['SLRI'] or groups[0]['SAYP']!=groups[1]['SAYP']:
            raise ValueError(f'{name} salary table mirrors differ')
        slri=groups[0]['SLRI'][0]
        prof=replace(opener,bands=bands[0],cap=slri['SCAD'],ceiling=slri['SMAD'],
                     floors=[r['SMID'] for r in sorted(groups[0]['SAYP'],key=lambda r:r['PYRP'])],profile=name)
        profiles[name]=prof
        growth=tables(member(archive,9),{'SAYR':None})['SAYR']
        for (g,t),band in sorted(bands[0].items()):
            rows.append(dict(profile=name,archive=str(path),archive_sha256=digest,PDRP=g,SRRI=t,
                             cap=prof.cap,ceiling=prof.ceiling,growth_pairs=str(sorted({(r['SCIP'],r['SLIP']) for r in growth})),**band))
    return profiles,rows


def read_run(name, limit=None):
    paths = sorted((ROOT/'FranchiseSim'/RUNS[name]).glob('Reg*.fra'))
    return [read_save(p) for p in paths[:limit]]


def installed():
    archive = (ROOT/'MaddenNext27/data0/DB_TEMPLATES.dat').read_bytes()
    r = tables(member(archive,5), {'PLAY': PERSON, 'TEAM': ['TGID','TSNA']})
    teams = {t['TGID']:t['TSNA'] for t in r['TEAM'] if 1 <= t['TGID'] <= 32}
    people = {key(p):p for p in r['PLAY'] if p['TGID'] in teams or p['TGID']==1009}
    rules = tables(member(archive,3), {'SADP':None,'SLRI':None,'SAYP':None})
    mirror = tables(member(archive,6), {'SADP':None,'SLRI':None,'SAYP':None})
    fields = 'PDRP SRRI SIDO SBID SMID SMAD'.split()
    assert [[r[k] for k in fields] for r in rules['SADP']] == [[r[k] for k in fields] for r in mirror['SADP']]
    assert rules['SLRI']==mirror['SLRI'] and rules['SAYP']==mirror['SAYP']
    growth = tables(member(archive,9), {'SAYR':None})['SAYR']
    return people, teams, rules, growth


def opener_check(opener):
    people, teams, rules, growth = installed()
    active = {k:p for k,p in people.items() if p['TGID'] in teams}
    observed = {k:p for k,p in opener.players.items() if club(p)}
    # Franchise initialization remaps team IDs and can introduce one or more reserve players.
    shared = active.keys() & observed.keys()
    equal = sum(all(active[k][f]==observed[k][f] for f in ('PCON','PCYL','PTSA','PSBO')) and
                teams[active[k]['TGID']]==opener.teams[observed[k]['TGID']]['TSNA'] for k in shared)
    journal=MODS/'Franchise/Simulator/Run Data/Runs'/RUNS['latest']/'run.json'
    pins=json.loads(journal.read_text())['pins']
    archive_matches=sum(sha256((ROOT/'MaddenNext27'/name).read_bytes()).hexdigest()==pins[name]
                        for name in ('data0/DB_TEAMS.dat','data0/DB_TEMPLATES.dat','data0/StreamedData.db'))
    return {'installed_clubs':len(teams),'installed_players':len(active),'week1_players':len(observed),
        'matched_identity':len(shared),'matched_team_contract':equal,
        'week1_ovr_changes':sum(active[k]['POVR']!=observed[k]['POVR'] for k in shared),
        'installed_archive_pins_matched':archive_matches,
        'installed_only':len(active.keys()-observed.keys()),'week1_only':len(observed.keys()-active.keys()),
        'cap':rules['SLRI'][0]['SCAD'],'growth': sorted({(r['SCIP'],r['SLIP']) for r in growth})}


def native_rookie_anchors():
    source=(MODS/'Franchise/Budgets/Source/RookieScale.h').read_text()
    block=source.split('constexpr Anchor kAnchors[]=',1)[1].split('};',1)[0]
    return [[int(v) for v in m] for m in re.findall(r'\{(\d+),(\d+),(\d+)\}',block)]


def run_metadata(name, snapshots):
    journal = MODS/'Franchise/Simulator/Run Data/Runs'/RUNS[name]/'run.json'
    pins = json.loads(journal.read_text())['pins']
    first, second = snapshots[:2]
    b = first.bands
    scale_rookies = [p for p in second.players.values() if club(p) and not p['PYRP'] and pick(p)]
    return {'run':name,'id':RUNS[name], 'seasons':len(snapshots), 'cap':first.cap,
        'cap_growth_pct':(second.cap/first.cap-1)*100,
        'salary_growth_pct':(second.bands[0,7]['SIDO']/b[0,7]['SIDO']-1)*100,
        'qb80':b[0,5]['SIDO']+b[0,5]['SBID'], 'qb90':b[0,6]['SIDO']+b[0,6]['SBID'],
        'qb99':b[0,7]['SIDO']+b[0,7]['SBID'],
        'band_sha256':sha256(json.dumps({str(k):[v[f] for f in ('SIDO','SBID','SMID','SMAD')] for k,v in sorted(b.items())}).encode()).hexdigest(),
        'rookies_four_year':sum(p['PCON']==4 for p in scale_rookies),'drafted_rookies':len(scale_rookies),
        'team_archive':pins['data0/DB_TEAMS.dat'],'template_archive':pins['data0/DB_TEMPLATES.dat'],
        'progression_stream':pins['data0/StreamedData.db'],
        'progression_build':{'latest':'OlbCbProgressionTrial.db (OLB loss reduced, CB upper positive awards increased)',
            'prior':'BeforeOlbCbProgressionTrial.db', 'modern30':'BeforeModernProgressionTrial.db (modern sim, joint progression)',
            'joint30':'first joint SPAD/PLLO/PWRA candidate, old sim engine'}[name],
        'rookie_build':'four-year slot scale' if name=='latest' else 'native variable length; no slot scale evidence',
        'manual_interventions':(ROOT/'FranchiseSim'/RUNS[name]/'Interventions.md').exists()}


def phase_reconciliation(runs):
    """Sample archived postseason and Camp ledgers without treating Camp as Week 1."""
    rows=[]; rollover=[]
    for name,snapshots in runs.items():
        by_year={s.year:s for s in snapshots}
        for year in sorted({2026,2030,2040,2055,snapshots[-1].year}&by_year.keys()):
            folder=by_year[year].path.parent
            checks={'Reg':by_year[year]}
            for phase,cal in [('Post',year),('Camp',year+1)]:
                path=folder/f'{phase}{cal}.fra'
                if path.is_file(): checks[phase]=read_save(path)
            for phase,snap in checks.items():
                grouped=defaultdict(list)
                for p in snap.players.values():
                    if club(p): grouped[p['TGID']].append(p)
                for i,t in snap.teams.items():
                    people=grouped[i]; charges=sum(p['PCSA'] for p in people)
                    slot_errors=0; schedule_total_errors=0; bonus_delta=0; large_bonus_residuals=0; base_residuals=0
                    for p in people:
                        a,b=raw_schedule(p); index=p['PCON']-p['PCYL']
                        slot_errors+=not (0<=index<len(a) and p['PCSA']==a[index]+b[index])
                        schedule_total_errors+=p['PTSA']!=sum(a+b) or p['PSBO']!=sum(b)
                        bonus_residual=p['PSBO']-sum(b)
                        bonus_delta+=abs(bonus_residual)
                        large_bonus_residuals+=abs(bonus_residual)>7
                        base_residuals+=p['PTSA']-p['PSBO']!=sum(a)
                    rows.append(dict(run=name,phase=phase,season=snap.year,team=t['TSNA'],players=len(people),
                        cap_usd=snap.cap,player_cap_usd=charges*10000,current_dead_usd=t['TCP0']*10000,
                        next_dead_usd=t['TCP1']*10000,cache_residual_usd=(t['TMSA']-charges-t['TCP0'])*10000,
                        slot_errors=slot_errors,schedule_total_errors=schedule_total_errors,
                        base_total_errors=base_residuals,bonus_absolute_residual_usd=bonus_delta*10000,
                        large_bonus_residual_players=large_bonus_residuals))
            if 'Post' in checks and 'Camp' in checks:
                post,camp=checks['Post'],checks['Camp']; matched=correct=0
                for k,p in post.players.items():
                    q=camp.players.get(k)
                    if not club(p) or not q or p['TGID']!=q['TGID'] or p['PCYL']<=1 or raw_schedule(p)!=raw_schedule(q):
                        continue
                    matched+=1; correct+=q['PCYL']==p['PCYL']-1 and q['PCSA']==p[f"PSA{p['PCON']-p['PCYL']+1}"]+p[f"PSB{p['PCON']-p['PCYL']+1}"]
                rollover.append(dict(run=name,from_season=year,to_season=year+1,
                    matched_same_team_schedule=matched,correct_rollover_slot=correct,
                    prior_next_dead_usd=sum(t['TCP1'] for t in post.teams.values())*10000,
                    camp_current_dead_usd=sum(t['TCP0'] for t in camp.teams.values())*10000))
    return rows,rollover
