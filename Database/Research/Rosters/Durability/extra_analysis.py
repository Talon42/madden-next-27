"""Additional transition, cohort and arithmetic diagnostics; no game writes."""
from collections import defaultdict, Counter
from pathlib import Path
import csv
import gzip
import itertools
import math
import statistics as st
from summarize import HERE, LOCAL, csv_rows, out, numeric, identity, gate, POSITIONS


def extra():
    fields='PGID POID PFNA PLNA PHGT PCOL PAGE PYRP PPOS TGID POVR PIMP PSTA PINJ PTGH calculated_PIMP PCSA PCON PCYL PMOR depth injury_rows'.split()
    all_moves=[]; entry=[]; transitions=[]
    with gzip.open(LOCAL/'checkpoints.csv.gz','rt',encoding='utf8',newline='') as f:
        for run, rows in itertools.groupby(csv.DictReader(f),key=lambda x:x['run']):
            cache={}
            for cp, players in itertools.groupby(rows,key=lambda x:x['checkpoint']):
                current=[]
                for row in players:
                    r=numeric({k:row[k] for k in fields})
                    if r['TGID']<32 or r['TGID']==1009: current.append(r)
                cache[cp]={identity(r):r for r in current}
                for state,rr in [('club',[r for r in current if r['TGID']<32]),('FA',[r for r in current if r['TGID']==1009])]:
                    for experience in ('rookies','veterans'):
                        q=[r for r in rr if (r['PYRP']==0)==(experience=='rookies')]
                        if q:
                            entry.append(dict(run=run,checkpoint=cp,state=state,experience=experience,n=len(q),mean_PIMP=st.mean(r['PIMP'] for r in q),mean_PSTA=st.mean(r['PSTA'] for r in q),mean_PINJ=st.mean(r['PINJ'] for r in q),mean_PTGH=st.mean(r['PTGH'] for r in q),n_PIMP_zero=sum(r['PIMP']==0 for r in q),native_exact=sum(r['PIMP']==r['calculated_PIMP'] for r in q)))
            ordered=[]
            for y in range(2026,2056):
                ordered.extend(f'{phase}{y}' for phase in ('Camp','Pre','Reg','Post','RFA','ReSign','BeforeFA','AfterFA') if f'{phase}{y}' in cache)
            for old,new in zip(ordered,ordered[1:]):
                a,b=cache[old],cache[new]; summary=defaultdict(Counter)
                for key,r in a.items():
                    v=b.get(key)
                    if v is None or (v['PAGE']-r['PAGE'],v['PYRP']-r['PYRP']) not in ((0,0),(1,1)):continue
                    if r['TGID']<32 and v['TGID']==1009: typ='club_to_FA'
                    elif r['TGID']==1009 and v['TGID']<32:typ='FA_to_club'
                    elif r['TGID']<32 and v['TGID']<32 and r['TGID']!=v['TGID']:typ='club_to_club'
                    elif r['TGID']==1009 and v['TGID']==1009:typ='FA_to_FA'
                    else:typ='same_club'
                    z=summary[typ]; z['n']+=1; z['same_imp']+=int(r['PIMP']==v['PIMP']); z['new_exact']+=int(v['PIMP']==v['calculated_PIMP']); z['same_ovr']+=int(r['POVR']==v['POVR'])
                    if typ!='same_club' and typ!='FA_to_FA':
                        all_moves.append(dict(run=run,start=old,end=new,type=typ,PGID=r['PGID'],POID=r['POID'],name=r['PFNA']+' '+r['PLNA'],old_team=r['TGID'],new_team=v['TGID'],old_IMP=r['PIMP'],new_IMP=v['PIMP'],old_OVR=r['POVR'],new_OVR=v['POVR'],new_native_IMP=v['calculated_PIMP'],old_age=r['PAGE'],new_age=v['PAGE']))
                for typ,z in summary.items():transitions.append(dict(run=run,start=old,end=new,type=typ,**{k:z[k] for k in ('n','same_imp','new_exact','same_ovr')}))
            del cache
    out(HERE/'movement_summary.csv',transitions);out(LOCAL/'movement_players.csv',all_moves);out(HERE/'rookie_summary.csv',entry)
    cohorts=defaultdict(list)
    for row in csv_rows(LOCAL/'player_seasons.csv'):
        r=numeric(row)
        if r['TGID']!=r['post_TGID'] or r['PPOS']!=r['post_PPOS']:continue
        age='<=24' if r['PAGE']<=24 else '25-29' if r['PAGE']<=29 else '30-34' if r['PAGE']<=34 else '35+'
        exp='0' if r['PYRP']==0 else '1-3' if r['PYRP']<=3 else '4-7' if r['PYRP']<=7 else '8+'
        depth='unknown' if r['depth'] is None else 'first' if r['depth']==0 else 'reserve'
        opening='original identity' if r['opening_identity'] else 'later identity'
        for dimension,key in [('age',age),('experience',exp),('depth',depth),('cohort',opening),('position',POSITIONS[r['PPOS']])]:
            cohorts[(r['run'],dimension,key,'healthy' if r['injury_rows']==0 else 'listed_at_open')].append(r)
    result=[]
    for (run,dim,key,health),rr in cohorts.items():
        games=[r['post_sgmp'] for r in rr if r['post_sgmp'] is not None]
        result.append(dict(run=run,dimension=dim,group=key,open_health=health,n=len(rr),post_injury=sum(r['post_injury_rows']>0 for r in rr),game_count_observed=len(games),mean_games=st.mean(games) if games else None,**{k+'_mean':st.mean(r[k] for r in rr) for k in ('PIMP','PSTA','PINJ','PTGH')},**{k+'_delta_mean':st.mean(r[k+'_delta'] for r in rr) for k in ('PIMP','PSTA','PINJ','PTGH')}))
    out(HERE/'cohorts.csv',result)


def cases():
    # Magic multipliers reproduce signed x86 division for nonnegative input.
    for r in range(100):
        x=r*255; hi=(x*(0xa57eb503-2**32))>>32
        assert ((hi+x)>>6)==x//99
    for n in range(4*256):
        assert (n*0x2aaaaaab)>>32==n//6
    rows=[]
    for inj in (0,50,75,90,99):
        for sta in (0,50,75,90,99):
            for event in (7,12,22,32):
                rows.append(dict(PINJ=inj,PSTA=sta,event_threshold=event,scaled_inj=inj*255//99,scaled_sta=sta*255//99,second_gate_pass=gate(inj,sta),pre_facility_pre_cap_attempt_probability=event/256*gate(inj,sta)))
    out(HERE/'quick_sim_cases.csv',rows)


if __name__=='__main__':
    cases();extra()
