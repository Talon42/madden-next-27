"""Read-only contract economics and renewal study; use -B. No model or game writes."""
import argparse
import csv
import json
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
from statistics import mean, median
from math import ceil

from data import ROOT, MODS, HERE, GROUP, POS, club, pick, raw_schedule, tables, member
from model import UNIT

RUNS = {
    '54': 'Run-20261223-152400-Trial54-Retry',
    '55': 'Run-20261223-165000-Trial55-FA768',
    '65': 'Run-20261223-183400-Trial65-FA768',
}
OUT = HERE / 'Model Outputs' / 'Veteran Economics'
INCIDENT = MODS / 'Franchise/Player Progression/Build Output/ReplacementProgressionTrial/Trial65/CapWarning2027Week8.fra'
GRP = 'QB HB FB WR TE OT OG C DE DT OLB MLB CB FS SS K P'.split()
PLAYER = 'PGID POID PFNA PLNA PHGT PCOL TGID PAGE PYRP PPOS POVR PDRO PDPI PCON PCYL PTSA PSBO PCSA PFHO PCPH PLPL PIMP'.split() + [f'PS{x}{i}' for x in 'AB' for i in range(7)]
FIELDS = {'PLAY': PLAYER, 'INJY': ['PGID','TGID','INIR','INJL','INJT'], 'TEAM': ['TGID','TSNA','TMSA','TCP0','TCP1'],
          'SLRI': ['SCAD','SMAD'], 'SEAI': ['SEYR','SEWN','SEWT'], 'SAYP': ['PYRP','SMID'],
          'SADP': ['PDRP','SRRI','SIDO','SBID']}

def identity(p):
    # PGID is reused. Match multiple stable attributes, and separately reject jumps in age/service.
    return tuple(p[k] for k in ('PGID','POID','PFNA','PLNA','PHGT','PCOL'))

def coherent(p,q):
    return (p is not None and 0 <= q['PAGE']-p['PAGE'] <= 1 and
            0 <= q['PYRP']-p['PYRP'] <= 1)

def cohort(exp):
    return '0-3' if exp <= 3 else '4-7' if exp <= 7 else '8+'

def age_band(age):
    return '<25' if age < 25 else '25-27' if age < 28 else '28-30' if age < 31 else '31+'

def ovr_band(ovr):
    return '<70' if ovr < 70 else '70-74' if ovr < 75 else '75-79' if ovr < 80 else '80-84' if ovr < 85 else '85-89' if ovr < 90 else '90+'

def signature(p):
    return p['PCON'],p['PTSA'],p['PSBO'],raw_schedule(p)

def effective_charge(p, ir):
    return 0 if (p['TGID'],p['PGID']) in ir else p['PCSA']

def load(path, expected=None, incident=False):
    raw = path.read_bytes()
    digest = sha256(raw).hexdigest()
    if expected is not None and expected.lower() != digest: raise ValueError(f'Archived checkpoint hash mismatch: {path}')
    requested = FIELDS | ({'FAPL':['PGID','PESA','PEBO','PECL','PECS','PPOS','POVR','FABD','PTSA','PSBO','PCON'],
        'OWNR':['TGID','CFUC','CFFA','CFFR'], 'MOIN':None,'PLIA':None,'MOPT':['MMFA']} if incident else {})
    d=tables(raw,requested)
    people=[p for p in d['PLAY'] if club(p) or p['TGID']==1009]
    players={identity(p):p for p in people}
    if len(players)!=len(people): raise ValueError('Matching identity collision: '+str(path))
    d['players']=players
    d['clubs']={i:t for i,t in [(t['TGID'],t) for t in d['TEAM']] if 0<=i<32}
    if len(d['clubs'])!=32: raise ValueError('Wrong team population')
    d['year']=2026+d['SEAI'][0]['SEYR']; d['cap']=d['SLRI'][0]['SCAD']; d['sha256']=digest
    d['ir']={(r['TGID'],r['PGID']) for r in d['INJY'] if r['INIR']}
    d['injuries']={(r['TGID'],r['PGID']):r for r in d['INJY'] if r['INJL'] or r['INIR']}
    return d

def accounting(s):
    grouped=defaultdict(list)
    for p in s['players'].values():
        if club(p): grouped[p['TGID']].append(p)
    out=[]
    for i,t in s['clubs'].items():
        q=grouped[i]; gross=sum(p['PCSA'] for p in q); native=sum(effective_charge(p,s['ir']) for p in q)
        slot_errors=sum(not (0<=p['PCON']-p['PCYL']<p['PCON'] and p['PCSA']==p[f"PSA{p['PCON']-p['PCYL']}"]+p[f"PSB{p['PCON']-p['PCYL']}"]) for p in q)
        eff=(native+t['TCP0'])*UNIT
        out.append(dict(team=t['TSNA'],headcount=len(q),gross_usd=gross*UNIT,ir_relief_usd=(gross-native)*UNIT,
          dead_current_usd=t['TCP0']*UNIT,dead_next_usd=t['TCP1']*UNIT,effective_usd=eff,stored_usd=t['TMSA']*UNIT,
          residual_usd=t['TMSA']*UNIT-eff,slot_errors=slot_errors,room_usd=s['cap']-eff,usage=100*eff/s['cap']))
    return out

def renewal_kind(previous,p,y):
    if p['PCON']<=0 or p['PCON']>7 or p['PCYL']!=p['PCON']: return None
    if p['PYRP']==0 and pick(p): return 'observed_drafted_entry'
    if y==2026: return None  # opener's pre-existing contracts are not observed new deals
    if not coherent(previous,p): return 'newly_observed_veteran' if p['PYRP'] else 'newly_observed_undrafted'
    if previous['TGID']==1009: return 'from_FA'
    if not club(previous): return 'other'
    # Distinguish same terms with decremented slot, including trades. Do not infer events on no evidence.
    if previous['PCYL']>1 and signature(previous)==signature(p): return 'ambiguous_reset'
    if previous['TGID']!=p['TGID']: return 'club_change_new_schedule'
    return 'first_drafted_renewal_proxy' if previous['PCYL']<=1 and pick(previous) and previous['PYRP']==previous['PCON']-previous['PCYL'] else ('first_renewal_proxy' if p['PYRP'] in (4,5) and previous['PCYL']<=1 else ('expiring_incumbent' if previous['PCYL']<=1 else 'early_extension_proxy'))

def metrics(p,s,caps):
    term,remaining=p['PCON'],p['PCYL']; vintage=s['year']-(term-remaining)
    a,b=raw_schedule(p)
    cap=s['cap']; hit=p['PCSA']*UNIT; effective=effective_charge(p,s['ir'])*UNIT
    aav=p['PTSA']*UNIT/term
    start_cap=caps.get(vintage)  # Do not back-project unknown pre-opener signing caps.
    next_hit=(a[term-remaining+1]+b[term-remaining+1])*UNIT if remaining>1 else None
    return dict(pos=GRP[GROUP[p['PPOS']]],natural=POS[p['PPOS']],cohort=cohort(p['PYRP']),exp=p['PYRP'],age=p['PAGE'],
        age_band=age_band(p['PAGE']),ovr=p['POVR'],ovr_band=ovr_band(p['POVR']),term=term,remaining=remaining,
        slot=term-remaining,vintage=vintage,vintage_age=s['year']-vintage,
        inferred_drafted_first=bool(pick(p) and p['PYRP']==term-remaining),hit_pct=100*hit/cap,
        effective_pct=100*effective/cap,aav_now_pct=100*aav/cap,
        aav_vintage_pct=100*aav/start_cap if start_cap else None,cap_growth_discount=(start_cap/cap if start_cap else None),
        hit_to_aav=hit/aav if aav else None,hit_vintage_pct=100*hit/start_cap if start_cap else None,
        next_scheduled_hit_usd=next_hit,next_scheduled_pct_current=100*next_hit/cap if next_hit is not None else None,
        next_scheduled_pct_vintage=100*next_hit/start_cap if next_hit is not None and start_cap else None,headline_total_usd=p['PTSA']*UNIT,bonus_total_usd=p['PSBO']*UNIT,
        slot_error=hit!=(a[term-remaining]+b[term-remaining])*UNIT,
        headline_total_residual_usd=(p['PTSA']-sum(a+b))*UNIT)

def summarize(rows, seasons=1):
    def m(f):
        q=[r[f] for r in rows if r[f] is not None]
        return mean(q) if q else None
    return dict(n=len(rows),players_per_club=len(rows)/32/seasons,
      cap_contribution_pp=sum(r['effective_pct'] for r in rows)/32/seasons,mean_ovr=m('ovr'),mean_age=m('age'),
      mean_term=m('term'),mean_remaining=m('remaining'),mean_vintage_age=m('vintage_age'),
      mean_hit_pct=m('hit_pct'),mean_effective_pct=m('effective_pct'),median_hit_pct=median(r['hit_pct'] for r in rows) if rows else None,
      mean_aav_now_pct=m('aav_now_pct'),median_aav_now_pct=median(r['aav_now_pct'] for r in rows) if rows else None,
      mean_aav_vintage_pct=m('aav_vintage_pct'),median_aav_vintage_pct=median(r['aav_vintage_pct'] for r in rows if r['aav_vintage_pct'] is not None) if any(r['aav_vintage_pct'] is not None for r in rows) else None,
      known_vintage_n=sum(r['aav_vintage_pct'] is not None for r in rows),mean_hit_to_aav=m('hit_to_aav'),
      mean_hit_vintage_pct=m('hit_vintage_pct'),mean_next_scheduled_pct_current=m('next_scheduled_pct_current'),
      mean_next_scheduled_pct_vintage=m('next_scheduled_pct_vintage'),mean_next_scheduled_pct_next_year=m('next_scheduled_pct_next_year'),
      next_schedule_n=sum(r['next_scheduled_hit_usd'] is not None for r in rows),
      inferred_drafted_first=sum(r['inferred_drafted_first'] for r in rows))

def period(year):
    return 'early' if year <= 2030 else 'mid' if year <= 2035 else 'late'


PERIOD_SEASONS = {'early':4, 'mid':5, 'late':5}


def renewal_cell_rows(renewals):
    cells=defaultdict(list)
    for r in renewals:
        if r['year']==2026: continue  # opener is not an observed signing period
        cells[(period(r['year']),r['event'],r['pos'],r['ovr_band'],r['cohort'])].append(r)
    return [dict(zip(('period','event','pos','ovr_band','cohort'),k))|summarize(v,PERIOD_SEASONS[k[0]])
            for k,v in sorted(cells.items())]


def extension_route(previous, current):
    """Bounds only: unobserved intermediate terms/holdouts can change eligibility."""
    if not coherent(previous,current) or not (1 < previous['PCYL'] <= previous['PCON'] <= 7):
        return {}
    a,b=raw_schedule(previous); slot=previous['PCON']-previous['PCYL']
    old_now=previous['PCSA']*UNIT; old_next=(a[slot+1]+b[slot+1])*UNIT
    new_hit=current['PCSA']*UNIT
    return dict(prior_term=previous['PCON'],prior_remaining=previous['PCYL'],prior_holdout=previous['PFHO'],
                prior_personality=previous['PCPH'],prior_plpl=previous['PLPL'],prior_importance=previous['PIMP'],
                prior_charge_usd=old_now,prior_next_charge_usd=old_next,new_first_hit_usd=new_hit,
                higher_or_equal_both_slots=new_hit>=max(old_now,old_next),
                savings_both_slots=new_hit<min(old_now,old_next), savings_vs_scheduled_next=new_hit<old_next,
                remaining_under_half_both_slots=2*previous['PCYL']<previous['PCON'], remaining_under_half_after_rollover=2*(previous['PCYL']-1)<previous['PCON'],
                old_remaining_bonus_usd=sum(b[slot:])*UNIT)


def decompose(left,right,keys,ly=1,ry=5):
    # Midpoint decomposition per comparable cell. Unmatched cells are pure composition because
    # no counterfactual within-cell price is observed; preserve overlap diagnostics.
    groups=[]
    for rows in (left,right):
        d=defaultdict(list)
        for r in rows: d[tuple(r[k] for k in keys)].append(r)
        groups.append(d)
    composition=price=overlap_l=overlap_r=unmatched=0
    for k in groups[0].keys() | groups[1].keys():
        a,b=groups[0][k],groups[1][k]
        na,nb=len(a)/32/ly,len(b)/32/ry
        pa=mean(r['effective_pct'] for r in a) if a else None
        pb=mean(r['effective_pct'] for r in b) if b else None
        if pa is None or pb is None:
            delta=nb*(pb or 0)-na*(pa or 0)
            composition+=delta; unmatched+=delta
        else:
            composition+=(nb-na)*(pa+pb)/2
            price+=(pb-pa)*(na+nb)/2
            overlap_l+=len(a); overlap_r+=len(b)
    actual=sum(r['effective_pct'] for r in right)/32/ry-sum(r['effective_pct'] for r in left)/32/ly
    assert abs(actual-composition-price)<1e-7
    return dict(delta_pp=actual,composition_pp=composition,within_cell_price_pp=price,
                unmatched_composition_pp=unmatched,overlap_open_n=overlap_l,overlap_late_n=overlap_r,
                open_n=len(left),late_n=len(right))

def quote_anchor(s,p):
    g=GROUP[p['PPOS']]; x=max(0,min(7,(p['POVR']-30)/10)); i=int(x); j=min(7,i+1); w=x-i
    a={(r['PDRP'],r['SRRI']):r for r in s['SADP']}
    base=(1-w)*a[g,i]['SIDO']+w*a[g,j]['SIDO']
    bonus=(1-w)*a[g,i]['SBID']+w*a[g,j]['SBID']
    floors={r['PYRP']:r['SMID'] for r in s['SAYP']}; floor=floors[min(p['PYRP'],max(floors))]
    # Sensitivity only, not native ask reconstruction (SAMU, term, bonus adjustments etc not applied).
    return max(floor,min(s['SLRI'][0]['SMAD'],base+bonus))

def incident(path):
    s=load(path,incident=True); team=next(i for i,t in s['clubs'].items() if t['TSNA']=='CIN'); t=next(t for t in accounting(s) if t['team']=='CIN')
    roster=[p for p in s['players'].values() if p['TGID']==team]
    archive=(ROOT/'MaddenNext27/data0/DB_TEMPLATES.dat').read_bytes()
    commit=json.loads((MODS/'Franchise/Simulator/Run Data/Runs'/RUNS['65']/'run.json').read_text())
    pin=commit['pins']['data0/DB_TEMPLATES.dat']
    if sha256(archive).hexdigest()!=pin: raise ValueError('Installed DRPS differs from Trial65 pinned template; exact incident group minima unavailable')
    drps=tables(member(archive,9),{'DRPS':['PDRP','PPIR','PPIA']})['DRPS']
    room=t['room_usd']; candidates=[]
    floor_map={r['PYRP']:r['SMID'] for r in s['SAYP']}
    max_exp=max(floor_map)
    counts=Counter(GROUP[p['PPOS']] for p in roster)
    injury_groups=Counter(GROUP[p['PPOS']] for p in roster if (team,p['PGID']) in s['injuries'])
    for row in drps:
        g=row['PDRP']; raw=counts[g]; avail=raw-injury_groups[g]
        if raw>=row['PPIR'] and avail>=row['PPIA']: continue
        pool=[p for p in s['players'].values() if p['TGID']==1009 and GROUP[p['PPOS']]==g and (1009,p['PGID']) not in s['injuries']]
        # Bound is illustrative single-year raw floor and price anchor, not native PECS/actual offer.
        candidates.append(dict(group=GRP[g],PPIR=row['PPIR'],PPIA=row['PPIA'],raw=raw,not_in_injury_table=avail,
           absence_deficit=max(0,row['PPIA']-avail),pool_n=len(pool),pool_best_ovr=max((p['POVR'] for p in pool),default=None),
           minimum_floor_usd=min((floor_map[min(max_exp,p['PYRP'])] for p in pool),default=None),
           lowest_anchor_proxy_usd=min((quote_anchor(s,p) for p in pool),default=None),quote_rows=sum(GROUP[f['PPOS']]==g for f in s['FAPL']),
           caveat='INJY non-IR availability requires native injury classification; no direct bid trace'))
    injured=[dict(name=p['PFNA']+' '+p['PLNA'],pos=POS[p['PPOS']],ovr=p['POVR'],current_hit_usd=p['PCSA']*UNIT,
                  **s['injuries'][team,p['PGID']]) for p in roster if (team,p['PGID']) in s['injuries']]
    hill=next(p for p in roster if p['PFNA']=='B.J.' and p['PLNA']=='Hill')
    slot=hill['PCON']-hill['PCYL']; remaining_bonus=sum(raw_schedule(hill)[1][slot:])*UNIT
    return dict(source=path.name,source_hash=s['sha256'],year=s['year'],phase=s['SEAI'][0],team=t,healthy_candidates=candidates,
       injury_rows=injured,owner_flags=next(x for x in s['OWNR'] if x['TGID']==team),plia_rows=[x for x in s['PLIA'] if x['TGID']==team],
       fapl_rows=len(s['FAPL']),release=dict(name='B.J. Hill',observed_hit_usd=hill['PCSA']*UNIT,remaining_bonus_usd=remaining_bonus,
       projected_room_before_replacements_usd=room+hill['PCSA']*UNIT,term=hill['PCON'],remaining=hill['PCYL']),
       conclusion='Observed operator recovery after one release. FAPL empty, no candidate-specific actual quotes or failure-filter trace. Room constraint is demonstrated; do not infer exact minimum offer or all failed filters.')

def audit(run, output):
    name=RUNS[run]; folder=ROOT/'FranchiseSim'/name
    journal=MODS/'Franchise/Simulator/Run Data/Runs'/name
    state=json.loads((journal/'state.json').read_text()); cfg=json.loads((journal/'run.json').read_text())
    hashes=state['checkpoint_hashes']; snapshots=[]; rows=[]; renewals=[]; teams=[]; rollover=Counter(); extension_rows=[]
    years=sorted(int(x.stem[3:]) for x in folder.glob('Reg*.fra'))
    if years!=list(range(2026,2041)) or state['step']!='complete': raise ValueError('Need completed 15 seasons')
    caps={}; prior_post=None
    for y in years:
        for phase in ('Reg','Post'):
            stem=f'{phase}{y}'; s=load(folder/(stem+'.fra'),hashes[stem]); caps[y]=s['cap']
            if s['year']!=y: raise ValueError('Year mismatch')
            ac=accounting(s)
            teams.extend(dict(run=run,year=y,phase=phase,**x) for x in ac)
            snapshots.append(dict(year=y,phase=phase,cap=s['cap'],ceiling=s['SLRI'][0]['SMAD'],
               salary_anchor_qb90=s['SADP'][next(i for i,r in enumerate(s['SADP']) if r['PDRP']==0 and r['SRRI']==6)]['SIDO'],
               native_usage=mean(x['usage'] for x in ac),gross_usage=100*sum(x['gross_usd']+x['dead_current_usd'] for x in ac)/(32*s['cap']),
               median_usage=median(x['usage'] for x in ac),count_below80=sum(x['usage']<80 for x in ac),residual_clubs=sum(x['residual_usd']!=0 for x in ac),
               ir_exempt_usd=sum(x['ir_relief_usd'] for x in ac),slot_errors=sum(x['slot_errors'] for x in ac)))
            if phase=='Post': prior_post=s; continue
            for key,p in s['players'].items():
                if not club(p): continue
                if not (1<=p['PCYL']<=p['PCON']<=7): rollover['invalid_contract_rows']+=1; continue
                m=metrics(p,s,caps) | {'run':run,'year':y}; rows.append(m)
                prev=prior_post['players'].get(key) if prior_post else None
                kind=renewal_kind(prev,p,y)
                if coherent(prev,p) and club(prev) and prev['PCYL']>1 and prev['TGID']==p['TGID'] and signature(prev)==signature(p) and prev['PCYL']==p['PCYL']+1:
                    rollover['comparable_unchanged_schedule']+=1
                    rollover['correct_slot']+=not m['slot_error']
                if kind:
                    event=m|{'event':kind,'prior_ovr':prev['POVR'] if coherent(prev,p) else None,
                      'prior_aav_vintage_pct':None,'prior_hit_pct':None,'draft_slot':pick(p)}
                    if coherent(prev,p) and club(prev) and 1<=prev['PCYL']<=prev['PCON']<=7 and prior_post:
                        pm=metrics(prev,prior_post,caps); event['prior_aav_vintage_pct']=pm['aav_vintage_pct'];event['prior_hit_pct']=pm['hit_pct']
                    renewals.append(event)
                    if kind=='early_extension_proxy':
                        extension_rows.append(event|extension_route(prev,p))
        print(run,y,flush=True)
    for row in rows+renewals:
        row['next_scheduled_pct_next_year']=(row['next_scheduled_hit_usd']/caps[row['year']+1]*100 if row['next_scheduled_hit_usd'] is not None and row['year']+1 in caps else None)
    output.mkdir(parents=True,exist_ok=True)
    # every row is a player-season observation, not an independent signing or a cash payment.
    def write(name,rs):
        with (output/name).open('w',newline='',encoding='utf-8-sig') as f:
            if rs:
                w=csv.DictWriter(f,fieldnames=list(rs[0])); w.writeheader(); w.writerows(rs)
    write('club_years.csv',teams)
    write('observed_first_slot_contracts.csv',renewals)
    cells=defaultdict(list); details=[]
    for r in rows:
        bucket='opening' if r['year']==2026 else 'early' if r['year']<=2030 else 'mid' if r['year']<=2035 else 'late'
        cols=(bucket,r['pos'],r['cohort'],r['ovr_band'],r['age_band'],r['term'],r['slot'],r['remaining'])
        cells[cols].append(r)
    for k,v in sorted(cells.items()):
        details.append(dict(zip(('period','pos','cohort','ovr_band','age_band','term','slot','remaining'),k)) | summarize(v,{'opening':1,'early':4,'mid':5,'late':5}[k[0]]))
    write('contract_cells.csv',details)
    by_cohort={}; decompositions={}; vintage_stage={}
    opener=[r for r in rows if r['year']==2026]; late=[r for r in rows if r['year']>=2036]
    for g in ('all','0-3','4-7','8+'):
        a=[r for r in opener if g=='all' or r['cohort']==g]; b=[r for r in late if g=='all' or r['cohort']==g]
        by_cohort[g]={'opening':summarize(a),'late':summarize(b,5)}
        vintage_stage[g]={}
        for label,q,period in [('opening',a,1),('late',b,5)]:
            known=[r for r in q if r['aav_vintage_pct'] is not None]
            vintage_stage[g][label]=dict(n=len(q),known_vintage_n=len(known),
                actual_aav_current_pp=sum(r['aav_now_pct'] for r in q)/32/period,
                charge_minus_aav_current_pp=sum(r['hit_pct']-r['aav_now_pct'] for r in q)/32/period,
                ir_relief_pp=sum(r['hit_pct']-r['effective_pct'] for r in q)/32/period,
                known_vintage_aav_growth_discount_pp=sum(r['aav_vintage_pct']-r['aav_now_pct'] for r in known)/32/period,
                hypothetical_known_vintage_hit_discount_pp=sum(r['hit_vintage_pct']-r['hit_pct'] for r in known)/32/period)
        
        decompositions[g]={lab:decompose(a,b,keys) for lab,keys in [('cohort_only',()),('position_OVR',('pos','ovr_band')),('position_OVR_age',('pos','ovr_band','age_band')),('position_OVR_age_term_stage',('pos','ovr_band','age_band','term','slot'))]}
    write('renewal_cells.csv',renewal_cell_rows(renewals))
    write('early_extension_routes.csv',extension_rows)
    extension_summary={}
    for label,lo,hi in [('early',2027,2030),('mid',2031,2035),('late',2036,2040)]:
        ex=[r for r in extension_rows if lo<=r['year']<=hi]
        extension_summary[label]=dict(n=len(ex),
            higher_or_equal_both_slots=sum(r['higher_or_equal_both_slots'] for r in ex),
            savings_both_slots=sum(r['savings_both_slots'] for r in ex), savings_vs_scheduled_next=sum(r['savings_vs_scheduled_next'] for r in ex),
            remaining_under_half_both_slots=sum(r['remaining_under_half_both_slots'] for r in ex), remaining_under_half_after_rollover=sum(r['remaining_under_half_after_rollover'] for r in ex),
            prior_holdout=sum(r['prior_holdout']!=0 for r in ex),
            prior_personality_zero=sum(r['prior_personality']==0 for r in ex))
        
    event_summary={}
    for label in sorted({r['event'] for r in renewals}):
        event_summary[label]={period:summarize([r for r in renewals if r['event']==label and lo<=r['year']<=hi],hi-lo+1)
          for period,lo,hi in [('early',2027,2030),('mid',2031,2035),('late',2036,2040)]}
    drafted=[r for r in renewals if r['event']=='observed_drafted_entry' and r['year']>2026]
    first_gen=[r for r in rows if r['inferred_drafted_first'] and r['exp']==0 and r['year']>2026]
    rookie_terms=dict(Counter(r['term'] for r in first_gen))
    # Like-for-like AAV changes in first-slot veteran deals: exact position/OVR/age/term cells,
    # no extrapolation to unseen cells. Equal-year weights and overlap counts expose thin samples.
    first_slot_match={}
    for label in ('first_drafted_renewal_proxy','first_renewal_proxy','early_extension_proxy','expiring_incumbent','club_change_new_schedule','from_FA','all_veteran'):
        orig=[r for r in renewals if r['exp']>=4 and (r['event']==label or label=='all_veteran')]
        a=[r for r in orig if 2027<=r['year']<=2030]; b=[r for r in orig if 2036<=r['year']<=2040]
        matches={}
        for keynames in [('pos','ovr_band'),('pos','ovr_band','age_band','term')]:
            groups=[]
            for q in (a,b):
                d=defaultdict(list)
                for row in q: d[tuple(row[k] for k in keynames)].append(row)
                groups.append(d)
            joint=groups[0].keys()&groups[1].keys(); w=sum(min(len(groups[0][k])/4,len(groups[1][k])/5) for k in joint)
            def matched_mean(i,field): return sum(min(len(groups[0][k])/4,len(groups[1][k])/5)*mean(r[field] for r in groups[i][k]) for k in joint)/w if w else None
            matches['+'.join(keynames)]=dict(open_n=len(a),late_n=len(b),overlap_open_n=sum(len(groups[0][k]) for k in joint),overlap_late_n=sum(len(groups[1][k]) for k in joint),cells=len(joint),
                early_aav_pct=matched_mean(0,'aav_now_pct'),late_aav_pct=matched_mean(1,'aav_now_pct'),early_first_hit_pct=matched_mean(0,'hit_pct'),late_first_hit_pct=matched_mean(1,'hit_pct'))
        first_slot_match[label]=matches
    reg=[x for x in snapshots if x['phase']=='Reg']
    rolling=[dict(year=x['year'],pct=mean(q['native_usage'] for q in reg[i-2:i+1]),reconciled=all(not q['residual_clubs'] for q in reg[i-2:i+1])) for i,x in enumerate(reg) if i>=2]
    result=dict(run=name,pins=cfg['pins'],runtime_pins=cfg.get('runtime_pins'),verified_checkpoint_hashes=30,
       seasons=snapshots,rolling_three=rolling,whole_run_native_usage=mean(r['native_usage'] for r in reg),
       late_five_native_usage=mean(x['native_usage'] for x in reg[-5:]),late_median_usage=mean(x['median_usage'] for x in reg[-5:]),
       by_cohort=by_cohort,decomposition=decompositions,vintage_and_stage=vintage_stage,first_slot_matched=first_slot_match,renewals=event_summary,extension_route_bounds=extension_summary,rookie_terms=rookie_terms,
       observed_rookie_entry_count=len(drafted),rollover=dict(rollover),caveats=[
       'First-slot terms and annual AAV are observed saved contract proxies, not actual asks or exact signing timestamps.',
       'FA/club transitions use preceding Post snapshot; unresolved intermediate transactions cannot be reconstructed.',
       'First drafted renewal proxy matches a prior expiring drafted initial schedule (service equals elapsed term), not all possible first renewals. Other first renewal proxy uses 4-5 service years. Opening history and intermediate transactions remain incomplete.',
       'Opening inherited deals with pre-2026 inferred vintage lack observed cap-at-signing denominator.',
       'Price/composition decomposition is descriptive; unmatched cells recorded separately and assigned composition.',
       'CAP-05 effective native payroll excludes verified same-club IR charges and includes current dead money once. Unreconciled seasons are flagged; not counted as fully verified rolling gate.',
       'Age/year/OVR cells are observations, not independent players or causal estimates.',
       'No new salary scale, filing, build, or simulation performed.'])
    (output/'summary.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    return result

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--run',choices=list(RUNS)+['all'],default='65')
    ap.add_argument('--incident-only',action='store_true')
    args=ap.parse_args()
    OUT.mkdir(parents=True,exist_ok=True)
    if args.incident_only or args.run in ('65','all'):
        inc=incident(INCIDENT); (OUT/'incident65.json').write_text(json.dumps(inc,indent=2),encoding='utf-8'); print('CIN room',inc['team']['room_usd'],flush=True)
    if args.incident_only: return
    for r in RUNS if args.run=='all' else [args.run]:
        x=audit(r,OUT/f'Trial{r}'); print('Trial',r,'full/late',x['whole_run_native_usage'],x['late_five_native_usage'],flush=True)

if __name__=='__main__': main()