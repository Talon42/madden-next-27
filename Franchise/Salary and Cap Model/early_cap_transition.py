"""Retrospective Week1 cap transition diagnosis; archived saves only."""
import csv,json
from collections import defaultdict,Counter
from statistics import mean,median,quantiles
from pathlib import Path
from functools import lru_cache
from contract_economics import *
from native_finance_trace_plan import min_hit_for_floor

TRANS=OUT/'Early Transition'
PAIR={'P':'Run-Pair-Trial65CoreAA-P','C':'Run-Pair-Trial65CoreAA-C'}
GROUPS=('inherited_2026','native_first_draft_proxy','native_first_undrafted_proxy','native_veteran_other')
@lru_cache(None)
def floor_bound(floor_usd):
    return min(x['overall_bound'] for x in min_hit_for_floor(floor_usd//UNIT))*UNIT

def player_summary(rows,cap):
    n=len(rows)
    if not rows:return dict(n=0,players_per_club=0,share_pp=0)
    return dict(n=n,players_per_club=n/32,share_pp=sum(p['PCSA']*UNIT for p in rows)/cap*100/32,
      mean_ovr=mean(p['POVR'] for p in rows),mean_age=mean(p['PAGE'] for p in rows),
      mean_service=mean(p['PYRP'] for p in rows),mean_term=mean(p['PCON'] for p in rows),
      mean_remaining=mean(p['PCYL'] for p in rows),mean_hit_pp=mean(p['PCSA']*UNIT/cap*100 for p in rows),
      mean_aav_pp=mean(p['PTSA']*UNIT/p['PCON']/cap*100 for p in rows))

def match_orig(p,initial,y):
    return (initial is not None and 0 <= p['PAGE']-initial['PAGE']<=y-2026 and
        0<=p['PYRP']-initial['PYRP']<=y-2026 and
        signature(initial)==signature(p) and initial['PCYL']-(y-2026)==p['PCYL'])

def type_of(p,initial,y):
    if match_orig(p,initial,y): return 'inherited_2026'
    if p['PYRP']==p['PCON']-p['PCYL']:
        return 'native_first_draft_proxy' if pick(p) else 'native_first_undrafted_proxy'
    return 'native_veteran_other'

def write_csv(file,rows):
    if not rows:return
    fields=list(dict.fromkeys(k for row in rows for k in row))
    with file.open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)

def next_charge(p):
    if p is None or p['PCYL']<=1:return 0
    a,b=raw_schedule(p);i=p['PCON']-p['PCYL']+1
    return (a[i]+b[i])*UNIT

def run_analysis(label,run,through=2040):
    folder=ROOT/'FranchiseSim'/run;journal=MODS/'Franchise/Simulator/Run Data/Runs'/run
    state=json.loads((journal/'state.json').read_text());pins=json.loads((journal/'run.json').read_text())
    candidates=[ROOT/'MaddenNext27/data0/DB_TEMPLATES.dat',
      MODS/'Franchise/Depth Chart/Build Output/MarketCapacity768/BeforeDB_TEMPLATES.dat',
      MODS/'Franchise/Depth Chart/Build Output/MarketCapacity768/DB_TEMPLATES.dat']
    minimum=None
    for path in candidates:
        if path.is_file():
            data=path.read_bytes()
            if sha256(data).hexdigest()==pins['pins']['data0/DB_TEMPLATES.dat']:
                minimum=tables(member(data,9),{'DRPS':['PDRP','PPIR','PPIA']})['DRPS'];break
    if minimum is None:raise ValueError('Pinned historical DRPS unavailable '+run)
    caps=[]; cohort_rows=[]; team_rows=[]; bridges=[]; first_rows=[]
    opening=None; prior=None
    for year in range(2026,through+1):
        stem='Reg'+str(year)
        if stem not in state['checkpoint_hashes']:break
        s=load(folder/(stem+'.fra'),state['checkpoint_hashes'][stem],incident=True)
        roster={k:p for k,p in s['players'].items() if club(p) and 1<=p['PCYL']<=p['PCON']<=7}
        if opening is None:opening=dict(roster); opening_cap=s['cap']
        cap=s['cap']; ac=accounting(s)
        rooms=sorted(c['room_usd'] for c in ac)
        floor_usd=min(r['SMID'] for r in s['SAYP'])
        legal_floor=floor_bound(floor_usd)
        caps.append(dict(run=label,year=year,cap=cap,mean_usage=mean(c['usage'] for c in ac),
            median_room_pct=median(rooms)*100/cap,p10_room_pct=quantiles(rooms,n=10,method='inclusive')[0]*100/cap,
            min_room_pct=rooms[0]*100/cap,min_room_usd=rooms[0],minimum_legal_bound_usd=legal_floor,
            rounded_single_year_floor_usd=(floor_usd+UNIT//2)//UNIT*UNIT,
            below_universal_lower_bound=sum(((cap+UNIT//2)//UNIT-c['stored_usd']//UNIT)*UNIT<legal_floor for c in ac),
            below_one_year_floor=sum(((cap+UNIT//2)//UNIT-c['stored_usd']//UNIT)*UNIT<(floor_usd+UNIT//2)//UNIT*UNIT for c in ac),below_2pct=sum(c['room_usd']<cap*.02 for c in ac),
            below_1pct=sum(c['room_usd']<cap*.01 for c in ac),current_penalties_pct=mean(c['dead_current_usd']*100/cap for c in ac),
            roster_size=mean(c['headcount'] for c in ac),cache_residual_clubs=sum(c['residual_usd']!=0 for c in ac)))
        cohort=defaultdict(list); first=defaultdict(list)
        for k,p in roster.items():
            kind=type_of(p,opening.get(k),year);cohort[kind].append(p)
            if year>2026 and p['PCYL']==p['PCON']:
                first[kind].append(p)
        for typ in GROUPS:
            q=cohort[typ]; row=dict(run=label,year=year,kind=typ,**player_summary(q,cap))
            if typ=='inherited_2026':
                # Same surviving identities/roster, freeze their opener cap-normalized cost.
                frozen=sum(opening[identity(p)]['PCSA']*UNIT/opening_cap*100 for p in q)/32
                row.update(same_survivor_frozen_opener_share_pp=frozen,schedule_growth_vs_frozen_pp=row['share_pp']-frozen)
            cohort_rows.append(row)
            if year>2026:first_rows.append(dict(run=label,year=year,kind=typ,**player_summary(first[typ],cap)))
        for t in ac:
            tid=next(i for i,p in s['clubs'].items() if p['TSNA']==t['team'])
            q=[p for p in roster.values() if p['TGID']==tid]; init=[p for p in q if type_of(p,opening.get(identity(p)),year)=='inherited_2026']
            inj=[p for p in q if (tid,p['PGID']) in s['injuries']]
            # Certain long injury/IR: native class 0 path verified for lengths >9
            # and IR. Minor injury classifications require live interpretation.
            certain=[p for p in inj if s['injuries'][tid,p['PGID']]['INJL']>9 or s['injuries'][tid,p['PGID']]['INIR']]
            raw=Counter(GROUP[p['PPOS']] for p in q); unavailable=Counter(GROUP[p['PPOS']] for p in certain)
            # DRPS is pinned per run. Use historical same table if available only; no substitution.
            need='' ; raw_need=''
            need=';'.join(GRP[x['PDRP']] for x in minimum if raw[x['PDRP']]-unavailable[x['PDRP']]<x['PPIA'])
            raw_need=';'.join(GRP[x['PDRP']] for x in minimum if raw[x['PDRP']]<x['PPIR'])
            team_rows.append(dict(run=label,year=year,team=t['team'],cap=cap,room_usd=t['room_usd'],room_pct=100*t['room_usd']/cap,
                usage=t['usage'],players=t['headcount'],current_dead_usd=t['dead_current_usd'],next_dead_usd=t['dead_next_usd'],
                inherited_n=len(init),inherited_cap_pp=sum(p['PCSA']*UNIT*100/cap for p in init),injury_n=len(inj),certain_unavailable=len(certain),
                raw_short_groups=raw_need,certain_active_short_groups=need))
            if prior is not None:
                old={k:p for k,p in prior['players'].items() if p['TGID']==tid and 1<=p['PCYL']<=p['PCON']<=7}; new={identity(p):p for p in q}
                projected=sum(next_charge(p) for p in old.values())
                removed=replaced=added=matched=0
                # Fixed same-player bridge; if prior slot expired the projection is zero.
                for k,p in old.items():
                    r=new.get(k)
                    if r is None or not coherent(p,r): removed+=next_charge(p)
                    elif signature(p)==signature(r) and p['PCYL']==r['PCYL']+1:
                        matched+=1
                    else:replaced+=r['PCSA']*UNIT-next_charge(p)
                for k,p in new.items():
                    if k not in old or not coherent(old[k],p):added+=p['PCSA']*UNIT
                actual=sum(p['PCSA']*UNIT for p in q)
                assert projected-removed+replaced+added==actual
                bridges.append(dict(run=label,year=year,team=t['team'],cap=cap,post_prior_pcsa=sum(p['PCSA']*UNIT for p in old.values()),
                    scheduled_next_all_unexpired=projected,removed_scheduled_charge=removed,changed_returnee_delta=replaced,
                    new_arrival_charge=added,actual_reg_pcsa=actual,matched_unchanged=matched,dead_current=t['dead_current_usd'],room=t['room_usd']))
        # Prior Post, not Reg: transactions can happen during the season.
        post='Post'+str(year)
        prior=load(folder/(post+'.fra'),state['checkpoint_hashes'][post]) if post in state['checkpoint_hashes'] else None
        print(label,year,flush=True)
    return caps,cohort_rows,team_rows,bridges,first_rows

def main():
    TRANS.mkdir(parents=True,exist_ok=True)
    # Validate historical template once per run wherever it still matches.
    names=('yearly_room','cohorts','clubs','rollover_bridge','first_slot_prices')
    all_rows=[[] for _ in names]
    for label,run in (RUNS|PAIR).items():
        data=run_analysis(label,run,through=2027 if label in PAIR else 2040)
        for dest,src in zip(all_rows,data):dest.extend(src)
    for name,rows in zip(names,all_rows):write_csv(TRANS/(name+'.csv'),rows)

if __name__=='__main__': main()
