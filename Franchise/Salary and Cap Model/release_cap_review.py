"""Read-only release-gate finance review for SIM035–041, including exact incidents."""
from contract_economics import *
from early_cap_transition import match_orig
from native_finance_trace_plan import min_hit_for_floor
from statistics import quantiles
from functools import lru_cache

BASE=OUT/'Release Candidate Review'
RUNS_RC={
 '035':'Run-20261223-224500-Trial71-Fresh','036':'Run-20261223-234500-Trial71-Replicate',
 '037':'Run-20261224-000000-Trial71-Holdout1','038':'Run-20261224-000000-Trial71-Holdout2',
 '039':'Run-20261224-120000-Trial71-Native30','040':'Run-20261224-151000-Trial76-Native30',
 '041':'Run-20261224-183000-T76Comprehensive-Native30',
}
CONTEXT={ '035':0,'036':0,'037':0,'038':0,'039':0,'040':0,'041':3 }
PIN='3b18a0cb08acd1a28c3990ef5c75b982f294743d8e25366acb7c25a0fae0761f'
@lru_cache(None)
def lower(floor_usd):
    return min(r['overall_bound'] for r in min_hit_for_floor(floor_usd//UNIT))*UNIT

def write_csv(path,rows):
    if rows:
        fields=list(dict.fromkeys(k for r in rows for k in r))
        with path.open('w',newline='',encoding='utf-8-sig') as f:
            w=csv.DictWriter(f,fields);w.writeheader();w.writerows(rows)

def main():
    a=(MODS/'Franchise/Depth Chart/Build Output/MarketCapacity768/DB_TEMPLATES.dat').read_bytes()
    if sha256(a).hexdigest()!=PIN:raise ValueError('Historical DRPS pin mismatch')
    drps=tables(member(a,9),{'DRPS':['PDRP','PPIR','PPIA']})['DRPS']
    annual=[]; team_rows=[]; summaries={}
    for label,run in RUNS_RC.items():
        folder=ROOT/'FranchiseSim'/run;j=MODS/'Franchise/Simulator/Run Data/Runs'/run
        state=json.loads((j/'state.json').read_text());cfg=json.loads((j/'run.json').read_text())
        assert cfg['pins']['data0/DB_TEMPLATES.dat']==PIN
        assert state['step']=='complete'
        hashes=state['checkpoint_hashes']; opener=None; checks=0
        for y in range(2026,2056):
            if 'Reg'+str(y) not in hashes:break
            for phase in ('Reg','Post'):
                stem=phase+str(y);s=load(folder/(stem+'.fra'),hashes[stem]);checks+=1
                cap=s['cap']; rosters=defaultdict(list)
                for k,p in s['players'].items():
                    if club(p):rosters[p['TGID']].append(p)
                if opener is None:opener=dict(s['players'])
                teams=accounting(s)
                floor_usd=min(x['SMID'] for x in s['SAYP'])
                b=lower(floor_usd)
                rows=[]
                for tid,t in s['clubs'].items():
                    team=next(t0 for t0 in teams if t0['team']==t['TSNA'])
                    roster=rosters[tid]
                    raw=Counter(GROUP[p['PPOS']] for p in roster)
                    unavailable=Counter(GROUP[p['PPOS']] for p in roster if (tid,p['PGID']) in s['injuries'] and
                       (s['injuries'][(tid,p['PGID'])]['INIR'] or s['injuries'][(tid,p['PGID'])]['INJL']>9))
                    # Known definite long/IR only. Phase-specific raw minima at Week1.
                    rshort=[GRP[x['PDRP']] for x in drps if raw[x['PDRP']]<x['PPIR']]
                    ashort=[GRP[x['PDRP']] for x in drps if raw[x['PDRP']]-unavailable[x['PDRP']]<x['PPIA']]
                    inherit=[p for p in roster if 1<=p['PCYL']<=p['PCON']<=7 and match_orig(p,opener.get(identity(p)),y)]
                    any_injury=Counter(GROUP[p['PPOS']] for p in roster if (tid,p['PGID']) in s['injuries'])
                    row=dict(sim=label,year=y,phase=phase,team=team['team'],team_id=tid,cap=cap,room_usd=team['room_usd'],
                       room_pct=100*team['room_usd']/cap,usage=team['usage'],roster=team['headcount'],
                       inherited_count=len(inherit),inherited_cap_pct=sum(p['PCSA']*UNIT/cap*100 for p in inherit),
                       dead_now=team['dead_current_usd'],dead_next=team['dead_next_usd'],cache_residual=team['residual_usd'],
                       raw_short=';'.join(rshort),active_short_triage=';'.join(ashort),
                       healthy_K=raw[15]-any_injury[15],healthy_P=raw[16]-any_injury[16],
                       below_legal_floor=team['room_usd']<b)
                    rows.append(row);team_rows.append(row)
                room=[r['room_pct'] for r in rows]
                annual.append(dict(sim=label,year=y,phase=phase,cap=cap,mean_usage=mean(100-x for x in room),median_room=median(room),
                 p10_room=quantiles(room,n=10,method='inclusive')[0],min_room=min(room),clubs_below_0_5pct=sum(x<.5 for x in room),
                 clubs_below_1pct=sum(x<1 for x in room),clubs_below_2pct=sum(x<2 for x in room),clubs_below_legal_floor=sum(r['below_legal_floor'] for r in rows),
                 mean_roster=mean(r['roster'] for r in rows),mean_inherited_cap_pct=mean(r['inherited_cap_pct'] for r in rows),
                 mean_dead_pct=mean(r['dead_now']/cap*100 for r in rows),raw_short_clubs=sum(bool(r['raw_short']) for r in rows),
                 active_short_clubs=sum(bool(r['active_short_triage']) for r in rows),double_specialist_clubs=sum(r['healthy_K']>1 or r['healthy_P']>1 for r in rows),
                 cache_residual_clubs=sum(r['cache_residual']!=0 for r in rows)))
            print(label,y,flush=True)
        reg=[r for r in annual if r['sim']==label and r['phase']=='Reg'];post=[r for r in annual if r['sim']==label and r['phase']=='Post']
        tr=[r for r in team_rows if r['sim']==label and r['phase']=='Reg']
        early=[r for r in reg if r['year']<=2030]; late=reg[-5:]
        def ag(q):return dict(years=len(q),mean_usage=mean(r['mean_usage'] for r in q),mean_median_room=mean(r['median_room'] for r in q),
                      mean_p10_room=mean(r['p10_room'] for r in q),minimum_room=min(r['min_room'] for r in q),
                      below_05=sum(r['clubs_below_0_5pct'] for r in q),below_1=sum(r['clubs_below_1pct'] for r in q),below_2=sum(r['clubs_below_2pct'] for r in q),
                      below_legal=sum(r['clubs_below_legal_floor'] for r in q),overcap=sum(r['min_room']<0 for r in q),
                      raw_short=sum(r['raw_short_clubs'] for r in q),active_short=sum(r['active_short_clubs'] for r in q),
                      double_special=sum(r['double_specialist_clubs'] for r in q))
        summaries[label]=dict(run=run,verified=checks,runtime=cfg['runtime_pins']['MaddenMods.dll'],
          interventions=CONTEXT[label],full=ag(reg),early=ag(early),late=ag(late),post=ag(post),cin=[
          {k:r[k] for k in ('year','room_pct','room_usd','roster','inherited_count','inherited_cap_pct','dead_now','dead_next','raw_short','active_short_triage','healthy_K','healthy_P')}
          for r in tr if r['team']=='CIN' and r['year']<=2035])
    BASE.mkdir(parents=True,exist_ok=True)
    write_csv(BASE/'annual.csv',annual);write_csv(BASE/'teams.csv',team_rows)
    (BASE/'summary.json').write_text(json.dumps(summaries,indent=2),encoding='utf-8')

if __name__=='__main__':main()
