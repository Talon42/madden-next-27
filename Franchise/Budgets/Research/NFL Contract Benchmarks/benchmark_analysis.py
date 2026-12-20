import argparse
import collections
import csv
import re
from pathlib import Path
parser = argparse.ArgumentParser(description='Regenerate research tables from public NFL source snapshots.')
parser.add_argument('--data', type=Path, required=True, help='Folder with downloaded NFL source files')
parser.add_argument('--audit', type=Path, required=True)
parser.add_argument('--out', type=Path, required=True, help='New project-local output directory')
a = parser.parse_args()
root = Path(__file__).resolve().parents[5]
if not a.out.resolve().is_relative_to(root) or a.out.exists():
    parser.error('Output must be new and located under the Madden project root')
import numpy as np
import pyarrow.parquet as pq
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

a.out.mkdir(parents=True, exist_ok=False)

cap = {2024:255400000, 2025:279200000, 2026:301200000}
cross = {'QB':'QB','RB':'HB','FB':'FB','WR':'WR','TE':'TE','LT':'LT','RT':'RT','LG':'LG','RG':'RG','C':'C','ED':'LE/RE or LOLB/ROLB (rush)','IDL':'DT or 3-4 LE/RE (interior)','LB':'MLB or LOLB/ROLB (off-ball)','CB':'CB','S':'FS/SS','K':'K','P':'P','LS':'LS (separate specialist, no native position assumed)'}
off = {'QB','RB','FB','WR','TE','LT','RT','LG','RG','C'}
special = {'K','P','LS'}
source = 'https://github.com/nflverse/nflverse-data/releases/download/contracts/historical_contracts.parquet'

def write(name, rows):
    if not rows: return
    with (a.out/name).open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

def norm(name):
    return re.sub(r'[^a-z0-9]', '', name.lower())

def dollars(x):
    return round(x*1e6) if x is not None else None

def rookie_bucket(p, r):
    if p == 1: return '1'
    for lo, hi in [(2,5),(6,10),(11,20),(21,32)]:
        if lo <= p <= hi: return f'{lo}-{hi}'
    return f'R{r}'

usage = collections.defaultdict(lambda: collections.defaultdict(list))
for year in range(2023,2026):
    with (a.data/f'snaps_{year}.csv').open(encoding='utf-8-sig') as f:
        for row in csv.DictReader(f):
            if row['game_type'] == 'REG':
                usage[(year,norm(row['player']))][row['pfr_player_id']].append(row)

def prior_usage(year, name, pos):
    candidates = usage.get((year-1,norm(name)), {})
    if len(candidates)!=1: return None, None
    rows = next(iter(candidates.values()))
    if pos in special:
        return len({r['week'] for r in rows})/17*100, len(rows)
    field = 'offense_pct' if pos in off else 'defense_pct'
    return sum(float(r[field] or 0) for r in rows)/17*100, len(rows)

# Original notes verified separately from the history ledger. Values are dollars.
notes = {
 ('Dak Prescott',2024): (80000000,129000000,231000000,'2024-09-08','extension; later restructure; void years','https://overthecap.com/player/dak-prescott/4848'),
 ('Jordan Love',2024): (75000000,100800000,160300000,'2024-07-27','base 220M; maximum 221.5M; options and void years','https://overthecap.com/player/jordan-love/8766'),
 ('Trevor Lawrence',2024): (37500000,142000000,200000000,'2024-06-14','new money starts 2026; option bonuses','https://www.nbcsports.com/nfl/profootballtalk/rumor-mill/news/inside-the-trevor-lawrence-deal'),
 ('Tua Tagovailoa',2024): (42000000,93171000,167171000,'2024-07-26','later terminated; options; guarantees reported','https://www.nbcsports.com/nfl/profootballtalk/rumor-mill/news/inside-the-tua-tagovailoa-deal'),
 ('Jared Goff',2024): (73000000,113611832,170611832,'2024-05-16','later restructure; void years','https://overthecap.com/category/uncategorized/page/30'),
 ('Matt Stafford',2026): (None,90000000,90000000,'2026-05-21','50M new-money guarantee; 5M incentives; options and void years','https://overthecap.com/player/matt-stafford/1060'),
 ('Baker Mayfield',2026): (None,70000000,120000000,'2026-09-09','roster bonuses and void year','https://overthecap.com/player/baker-mayfield/6886'),
 ('Brock Purdy',2025): (40000000,100000000,182550000,'2025-05-20','177.2M new-money guarantee; 2025 precedes extension; options','https://overthecap.com/player/brock-purdy/10307'),
}
raw = pq.read_table(a.data/'historical_contracts.parquet').to_pylist()
players = {}
for r in raw:
    players.setdefault(r['otc_id'],r)
events=[]; seen=set(); exclusions=collections.Counter()
valid = {'Extension','UFA','SFA','Drafted','UDFA'}
for p in players.values():
    history = p['contract_history'] or []
    pos=p['position']
    if pos not in cross: continue
    for h in history:
        y=h['year_signed']; typ=h['contract_type']; term=h['yrs']; value=dollars(h['total']); apy=dollars(h['apy'])
        if y not in cap: continue
        if typ not in valid: exclusions[typ]+=1; continue
        if not term or not value or not apy or abs(value/term-apy)>5: exclusions['invalid APY identity']+=1; continue
        if typ=='Drafted' and p['draft_team'] and h['team']!=p['draft_team']:
            exclusions['drafted assignment on later team']+=1; continue
        key=(p['otc_id'],y,h['team'],typ,term,value)
        if key in seen: exclusions['duplicate key']+=1; continue
        if typ not in ('Drafted','UDFA') and any(e['year_signed']==y and e['contract_type']==typ and dollars(e['total'])==value and e['team']!=h['team'] and e['status'] in ('Claimed','Traded') for e in history[:history.index(h)]):
            exclusions['likely carried contract after claim/trade']+=1; continue
        seen.add(key)
        isrook=typ in {'Drafted','UDFA'}
        earlier=[e for e in history if e['year_signed'] is not None and e['year_signed']<y]
        prev=max(earlier,key=lambda e:e['year_signed'])['team'] if earlier else None
        market_class=typ if typ not in ('UFA','SFA') else ('same_team_resign_inferred' if prev==h['team'] else 'new_team_veteran_inferred' if prev else 'veteran_team_unknown')
        pick=p['draft_overall']; rnd=p['draft_round']
        if typ=='Drafted' and (not pick or not rnd or y!=p['draft_year'] or term!=4): exclusions['invalid drafted identity']+=1; continue
        share,games=prior_usage(y,p['player'],pos)
        role='unknown_usage' if share is None else ('established_usage' if share>=60 else 'rotation_usage' if share>=25 else 'depth_usage')
        independent_role=role
        bucket=rookie_bucket(pick,rnd) if typ=='Drafted' else 'UDFA' if typ=='UDFA' else ''
        if isrook: role=bucket
        # The original cap year is safe to label for rookie deals, but history may reflect later changes.
        years=[s for s in p['season_history'] or [] if s['year']==str(y) and s['team']==h['team']]
        observed=years[0] if len(years)==1 else {}
        rookie_cap=dollars(observed.get('cap_number')) if typ=='Drafted' else None
        bonus=None; full=None; total_guarantee=None; date=None; flag='event details unverified'; note_url=None
        if typ=='Drafted' and observed.get('prorated_bonus') is not None and h['status'] not in ('Renegotiated','Extended'):
            # Four-year drafted contracts with unchanged, equal annual signing proration and no option bonus.
            sched=[s for s in p['season_history'] or [] if s['year'] in [str(y+i) for i in range(4)] and s['team']==h['team']]
            if len(sched)==4 and all(s['prorated_bonus']==observed['prorated_bonus'] and not s['option_bonus'] for s in sched):
                bonus=dollars(observed['prorated_bonus']*4); flag='rookie signing bonus reconstructed from equal four-year proration'
        if typ=='Drafted': full=dollars(h['guarantees'])
        if (p['player'],y) in notes and typ=='Extension':
            bonus,full,total_guarantee,date,flag,note_url=notes[(p['player'],y)]
        events.append(dict(player=p['player'],otc_id=p['otc_id'],position=pos,madden_mapping=cross[pos],team=h['team'],signed_year=y,signed_date=date,event_type=typ,market_class=market_class,event_status=h['status'],role=role,independent_usage_role=independent_role,draft_year=p['draft_year'],draft_round=rnd,draft_overall=pick,term=term,value_usd=value,apy_usd=apy,cap_usd=cap[y],apy_cap_pct=apy/cap[y]*100,prior_usage_pct=share,prior_games=games,actual_signing_bonus_usd=bonus if note_url else None,reconstructed_rookie_signing_bonus_usd=bonus if not note_url else None,bonus_share_pct=(bonus/value*100 if bonus is not None else None),bonus_cap_pct=(bonus/cap[y]*100 if bonus is not None else None),source_guarantees_usd=dollars(h['guarantees']),fully_guaranteed_at_signing_usd=full,total_guarantees_usd=total_guarantee,rookie_first_cap_hit_usd=rookie_cap,rookie_first_cap_year=y if rookie_cap is not None else None,rookie_first_cash_usd=dollars(observed.get('cash_paid')) if typ=='Drafted' else None,flags=flag,source_url=p['player_page'],verification_url=note_url,confidence='verified notes' if note_url else 'historical database; structural details incomplete'))

# Separately identify the premium-extension market by pay rank within each position's extension sample.
for pos in cross:
    ext=[r for r in events if r['position']==pos and r['event_type']=='Extension']
    if not ext: continue
    cutoff=18 if pos=='QB' else np.quantile([r['apy_cap_pct'] for r in ext],.67)
    for r in ext:
        if r['apy_cap_pct']>=cutoff and not (pos=='QB' and r['player']=='Josh Allen'): r['role']='premium_extension_pay_rank'
        elif pos=='QB' and r['player']=='Josh Allen': r['role']='unknown_usage'; r['flags']='replacement six-year deal; incremental new money unverified; excluded from premium tier'

write('ContractObservations.csv',events)
write('PositionCrosswalk.csv',[dict(nfl_position=k,madden_positions=v) for k,v in cross.items()])
write('Exclusions.csv',[dict(reason=k,count=v) for k,v in exclusions.items()])

def stats(rows, label, pos):
    n=len(rows); shares=[r['apy_cap_pct'] for r in rows]; bonuses=[r for r in rows if r['bonus_cap_pct'] is not None]; latest=[r['apy_cap_pct'] for r in rows if r['signed_year']==2026]
    def q(xs,p): return float(np.quantile(xs,p)) if xs else None
    med=q(shares,.5); lo=q(shares,.25) if n>=8 else None; hi=q(shares,.75) if n>=8 else None
    b=[r['bonus_cap_pct'] for r in bonuses]; supported=(len(b)>=5 or (label=='1' and len(b)==3)) and len(b)/n>=.5 if n else False
    return dict(position=pos,role=label,n=n,year_mix=str(dict(sorted(collections.Counter(r['signed_year'] for r in rows).items()))),market_mix=str(dict(collections.Counter(r['event_type'] for r in rows))),apy_median_usd=q([r['apy_usd'] for r in rows],.5),target_apy_cap_pct=med if n>=3 else None,p25_cap_pct=lo,p75_cap_pct=hi,observed_min_cap_pct=min(shares) if shares else None,observed_max_cap_pct=max(shares) if shares else None,p10_cap_pct=q(shares,.1) if n>=20 else None,p90_cap_pct=q(shares,.9) if n>=20 else None,lower_delta_pct=(lo/med-1)*100 if lo is not None else None,upper_delta_pct=(hi/med-1)*100 if hi is not None else None,median_term=q([r['term'] for r in rows],.5),bonus_n=len(b),bonus_coverage_pct=100*len(b)/n if n else None,median_bonus_usd=q([r['actual_signing_bonus_usd'] if r['actual_signing_bonus_usd'] is not None else r['reconstructed_rookie_signing_bonus_usd'] for r in bonuses],.5) if supported else None,median_bonus_share_pct=q([r['bonus_share_pct'] for r in bonuses],.5) if supported else None,bonus_target_cap_pct=q(b,.5) if supported else None,latest_n=len(latest),latest_median_cap_pct=q(latest,.5) if latest else None,confidence='moderate' if n>=20 else 'limited' if n>=8 else 'sparse; no acceptance range',median_total_usd=q([r['value_usd'] for r in rows],.5),median_first_cap_hit_usd=q([r['rookie_first_cap_hit_usd'] for r in rows if r['rookie_first_cap_hit_usd'] is not None],.5),median_first_cap_hit_cap_pct=q([r['rookie_first_cap_hit_usd']/r['cap_usd']*100 for r in rows if r['rookie_first_cap_hit_usd'] is not None],.5),median_guarantees_usd=q([r['source_guarantees_usd'] for r in rows if r['source_guarantees_usd'] is not None],.5))

veterans=[]; rookies=[]
for pos in cross:
    for role in ['premium_extension_pay_rank','established_usage','rotation_usage','depth_usage','unknown_usage']:
        veterans.append(stats([r for r in events if r['position']==pos and r['role']==role],role,pos))
for role in ['1','2-5','6-10','11-20','21-32','R2','R3','R4','R5','R6','R7','UDFA']:
    rookies.append(stats([r for r in events if r['role']==role],role,'ALL'))
write('VeteranBands.csv',veterans); write('RookieBands.csv',rookies)

with a.audit.open(encoding='utf-8-sig') as f:
    caps={int(r['season']):int(r['cap_usd']) for r in csv.DictReader(f) if r['run']=='wide' and r['stage']=='Reg'}
assert len(caps)==30
cap_rows=[]; targets=[]
for y,c in sorted(caps.items()):
    formula=301200000*1.08**(y-2026)
    cap_rows.append(dict(year=y,audited_cap_usd=c,formula_cap_usd=round(formula),difference_usd=round(c-formula)))
    for b in veterans+rookies:
        def scale(k): return round(c*b[k]/100) if b[k] is not None else None
        apy=scale('target_apy_cap_pct'); bonus=scale('bonus_target_cap_pct'); term=b['median_term']; total=round(apy*term) if apy is not None and term else None
        targets.append(dict(year=y,cap_usd=c,position=b['position'],role=b['role'],n=b['n'],apy_target_usd=apy,observed_min_apy_usd=scale('observed_min_cap_pct'),observed_max_apy_usd=scale('observed_max_cap_pct'),apy_low_usd=scale('p25_cap_pct'),apy_high_usd=scale('p75_cap_pct'),lower_delta_pct=b['lower_delta_pct'],upper_delta_pct=b['upper_delta_pct'],typical_term=term,illustrative_total_usd=total,signing_bonus_target_usd=bonus,rookie_first_cap_hit_usd=scale('median_first_cap_hit_cap_pct'),wide_total_limit_exceeded=total>2621430000 if total is not None else None,wide_bonus_limit_exceeded=bonus>1310710000 if bonus is not None else None,wide_flat_charge_limit_exceeded=apy>1310710000 if apy is not None else None,confidence=b['confidence']))
write('CapProjection.csv',cap_rows); write('MaddenTargets2026-2055.csv',targets)

# Independent schedule-slot affordability check under flat base and bonus proration.
schedule=[]
for r in targets:
    if r['apy_target_usd'] is None or r['signing_bonus_target_usd'] is None or not r['typical_term']: continue
    bonus_charge=r['signing_bonus_target_usd']/min(r['typical_term'],5)
    base_charge=r['apy_target_usd']-r['signing_bonus_target_usd']/r['typical_term']
    schedule.append(dict(year=r['year'],position=r['position'],role=r['role'],term=r['typical_term'],flat_base_charge_usd=round(base_charge),flat_bonus_charge_usd=round(bonus_charge),old_base_slot0_exceeded=base_charge>163830000,old_bonus_slot0_exceeded=bonus_charge>81910000,wide_base_slot0_exceeded=base_charge>655350000,wide_bonus_slot0_exceeded=bonus_charge>327670000,illustrative_total_signed32_exceeded=r['illustrative_total_usd']>2147483647))
write('ScheduleLimitChecks.csv',schedule)

# Compare the explanatory power of broad draft slot versus position using group means.
draft_events=[r for r in events if r['event_type']=='Drafted']
assert len(draft_events)==len({(r['signed_year'],r['draft_overall']) for r in draft_events})
values=np.array([r['apy_cap_pct'] for r in draft_events]); variance=sum((values-values.mean())**2)
fit=[]
for field in ['role','position']:
    groups=collections.defaultdict(list)
    for r in draft_events: groups[r[field]].append(r['apy_cap_pct'])
    residual=sum(sum((np.array(xs)-np.mean(xs))**2) for xs in groups.values())
    fit.append(dict(grouping=field,n=len(draft_events),r_squared=1-residual/variance))
write('RookieSlotSensitivity.csv',fit)

def saveplot(name):
    plt.tight_layout(); plt.savefig(a.out/(name+'.png'),dpi=180); plt.savefig(a.out/(name+'.svg')); plt.close()
plt.figure(figsize=(9,5)); plt.plot(list(caps),np.array(list(caps.values()))/1e9,label='Audited cap'); plt.plot(list(caps),[301200000*1.08**(y-2026)/1e9 for y in caps],'--',label='Formula'); plt.ylabel('Cap ($ billions)'); plt.legend(); saveplot('CapProjection')
plot=[b for b in veterans if b['p25_cap_pct'] is not None and b['role']!='unknown_usage']; plt.figure(figsize=(10,max(8,len(plot)*.24))); ys=np.arange(len(plot)); med=np.array([b['target_apy_cap_pct'] for b in plot]); plt.errorbar(med,ys,xerr=[med-np.array([b['p25_cap_pct'] for b in plot]),np.array([b['p75_cap_pct'] for b in plot])-med],fmt='o',capsize=2); plt.yticks(ys,[f"{b['position']} {b['role']} (n={b['n']})" for b in plot],fontsize=8); plt.xlabel('APY (% of signing-year cap), central 50%'); plt.gca().invert_yaxis(); saveplot('VeteranBands')
draft=[r for r in events if r['event_type']=='Drafted']; plt.figure(figsize=(9,5)); plt.scatter([r['draft_overall'] for r in draft],[r['apy_cap_pct'] for r in draft],s=5,label='APY'); bs=[r for r in draft if r['bonus_cap_pct'] is not None]; plt.scatter([r['draft_overall'] for r in bs],[r['bonus_cap_pct'] for r in bs],s=5,label='Signing bonus total'); plt.xlabel('Overall pick'); plt.ylabel('% signing-year cap'); plt.legend(); saveplot('RookiePick')
plt.figure(figsize=(9,5));
for pos in ['QB','ED','WR','LT','CB','RB','K']:
    rows=[r for r in targets if r['position']==pos and r['role']=='premium_extension_pay_rank' and r['apy_target_usd'] is not None]
    if rows: plt.plot([r['year'] for r in rows],[r['apy_target_usd']/1e6 for r in rows],label=pos)
plt.ylabel('Target APY ($ millions)'); plt.legend(); saveplot('ProjectedAPY')
print('events',len(events),'QB premium',next(b for b in veterans if b['position']=='QB' and b['role']=='premium_extension_pay_rank')); print('2040',next(r for r in targets if r['year']==2040 and r['position']=='QB' and r['role']=='premium_extension_pay_rank')); print('rookie pick 1',rookies[0]); print('sparse',[(b['position'],b['role'],b['n']) for b in veterans if b['n']<8 and b['role']!='unknown_usage'])
