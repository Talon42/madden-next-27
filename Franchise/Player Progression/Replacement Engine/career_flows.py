"""Read-only career stock/flow and compiled progression leverage dashboard.

Runs on pinned Week 1/Post archive pairs, never the game or model cache.
Use python -B career_flows.py [--trials 53 54 55 65] [--self-test].
"""
from __future__ import annotations
import argparse, collections as C, csv, hashlib, json, statistics as S
from pathlib import Path
import numpy as np
import feedback_league as L
import career_backtest as B
M=L.M; J=M.J
ROOT=M.ROOT; REPO=M.REPO
OUT=M.FOLDER/'Build Output/ReplacementProgressionTrial/Career Flows'
RUNS={53:'Run-20261223-133000-Trial53',54:'Run-20261223-152400-Trial54-Retry',
      55:'Run-20261223-165000-Trial55-FA768',65:'Run-20261223-183400-Trial65-FA768'}
G='QB HB FB WR TE OT OG C OG OT DE DE DT OLB MLB OLB CB FS SS K P'.split()
GROUPS=list(dict.fromkeys(g for g in G if g!='FB'))
TH=(80,85,90,95,99)
BANDS=(0,40,50,60,65,70,75,80,85,90,95,99,100)
FIELDS=('PGID','POID','PFNA','PLNA','PHGT','PCOL')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ident(z,y):
    return tuple(z[k] for k in FIELDS)+(y-z['PAGE'],y-z['PYRP'])
def group(z):return G[z['PPOS']]
def status(z):
    if z is None:return 'missing'
    if z['TGID']<32:return 'club'
    if z['TGID']==1009:return 'FA'
    if z['TGID']==1014:return 'inactive'
    return 'other'
def role(z):
    if status(z)!='club':return status(z)
    return 'depth0' if z['depth']==0 else 'depth1' if z['depth']==1 else 'depth2plus' if z['depth']<99 else 'unassigned'
def band(v):return next((f'{a}-{b-1}' if b-a>1 else str(a) for a,b in zip(BANDS,BANDS[1:]) if a<=v<b),'invalid')
def ages(a):return '<23' if a<23 else '23-25' if a<26 else '26-28' if a<29 else '29-31' if a<32 else '32+'
def service(e):return '0-1' if e<2 else '2-3' if e<4 else '4-7' if e<8 else '8+'
def percent(x,n):return round(100*x/n,4) if n else None
def fmt(x):return '-' if x is None else f'{x:.2f}'
def csvout(path,data):
    if not data:return
    names=list(dict.fromkeys(k for row in data for k in row))
    with open(path,'w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,names);w.writeheader();w.writerows(data)
def jsonout(path,data):path.write_text(json.dumps(data,indent=2),encoding='utf-8')
def active(z):return z['PPOS']!=2 and status(z) in ('club','FA')
def snapshot(p,y):
    pl,r=M.snapshot(p); d={}
    for z in pl.values():
        if z['PPOS']==2:continue
        k=ident(z,y)
        if k in d:raise ValueError(f'duplicate verified identity in {p.name}: {k}')
        d[k]=z
    return d,r
def load(cal):
    name=RUNS[cal];folder=M.ARCH/name
    journal=M.REPO/'Franchise/Simulator/Run Data/Runs'/name
    state=json.loads((journal/'state.json').read_text()); manifest=json.loads((journal/'run.json').read_text())
    assert state['step']=='complete'
    snaps=[];posts=[];pins=[]
    for y in range(15):
        for phase,out in [('Reg',snaps),('Post',posts)]:
            stem=f'{phase}{2026+y}';p=folder/(stem+'.fra');ledger=folder/'Progression'/(stem+'.fra.progression')
            digest=sha(p);assert digest==state['checkpoint_hashes'][stem],stem
            seed,_=L.ledger(ledger,y)
            pins.append(dict(stem=stem,save=digest,ledger=sha(ledger),seed=seed))
            out.append(snapshot(p,y))
    assert len({p['seed'] for p in pins})==1
    return folder,snaps,posts,dict(run=name,calibration=cal,runtime=manifest.get('runtime_pins'),database=manifest.get('pins'),pins=pins)
def flow_one(old,new,g,t):
    # Partition the exact stock and explain every addition/removal.
    prior={k for k,z in old.items() if status(z)=='club' and group(z)==g and z['POVR']>=t}
    nxt={k for k,z in new.items() if status(z)=='club' and group(z)==g and z['POVR']>=t}
    add=nxt-prior;sub=prior-nxt;d=C.Counter()
    for k in add:
        z=old.get(k);s=status(z)
        reason=('cross_up' if group(z)==g else 'position_switch') if s=='club' else 'from_'+s
        d['in_'+reason]+=1
    for k in sub:
        z=new.get(k);s=status(z)
        reason=('cross_down' if group(z)==g else 'position_switch') if s=='club' else 'to_'+s
        d['out_'+reason]+=1
    assert len(prior)+sum(v for k,v in d.items() if k.startswith('in_'))-sum(v for k,v in d.items() if k.startswith('out_'))==len(nxt)
    return dict(prior=len(prior),next=len(nxt),retained=len(prior&nxt),inflow=len(add),outflow=len(sub),**d)
def get_flows(cal,snaps):
    result=[];trans=C.Counter()
    for y in range(1,15):
        a,b=snaps[y-1][0],snaps[y][0]
        for g in GROUPS:
            for t in TH:
                result.append(dict(trial=cal,year=2026+y,position=g,threshold=t,**flow_one(a,b,g,t)))
        for k,z in a.items():
            if not active(z):continue
            zz=b.get(k)
            after=status(zz)
            g2=group(zz) if zz else ''
            o2=band(zz['POVR']) if zz else ''
            trans[(cal,2026+y,group(z),z['PPOS'],ages(z['PAGE']),service(z['PYRP']),band(z['POVR']),role(z),after,g2,o2,role(zz) if zz else 'missing')]+=1
    cols='trial year position natural_index age_band service_band from_band from_depth to_status to_position to_band to_depth'.split()
    return result,[dict(zip(cols,k),n=v) for k,v in sorted(trans.items())]
def stock(cal,snaps,posts,refs):
    rows=[];skill=[]
    for y,((a,_),(_,r)) in enumerate(zip(snaps,posts)):
        gps={z['PGID']:(z['sgmp'],z['sgms']) for z in r['PSNG'] if z['SEYR']==y}
        # Use Week 1 club IDs; exclude duplicated identity matches before interpreting stats.
        ids=C.Counter(z['PGID'] for z in a.values() if active(z))
        populations=C.defaultdict(list)
        for z in a.values():
            if not active(z):continue
            populations[(group(z),role(z))].append(z)
            if status(z)=='club':
                populations[(group(z),'all_club')].append(z)
                populations[(M.P[z['PPOS']],'natural_club')].append(z)
        for (g,rr),q in sorted(populations.items()):
            v=np.array([z['POVR'] for z in q]);aa=np.array([z['PAGE'] for z in q]);ss=np.array([z['PYRP'] for z in q])
            confirmed=[gps.get(z['PGID'],(0,0)) for z in q if ids[z['PGID']]==1] if rr!='FA' else []
            row=dict(trial=cal,year=2026+y,position=g,role=rr,n=len(q),mean_ovr=float(v.mean()),mean_age=float(aa.mean()),age30plus=int((aa>=30).sum()),age33plus=int((aa>=33).sum()),service8plus=int((ss>=8).sum()),matched_week1_gp_n=len(confirmed),games_played=sum(p[0] for p in confirmed),games_started=sum(p[1] for p in confirmed))
            for t in TH:
                sel=v>=t;row[f'ge{t}']=int(sel.sum());row[f'age_ge{t}']=float(aa[sel].mean()) if sel.any() else None
                if rr=='all_club' and g in refs:row[f'norm_ge{t}']=float(sel.sum()*refs[g]/len(q)) if g!='QB' else int(sel.sum())
            for i,j in zip(BANDS,BANDS[1:]):row['band_'+band(i)]=int(((v>=i)&(v<j)).sum())
            rows.append(row)
            for attr in J.ATTR:
                values=[z[attr] for z in q];q10,q50,q90=np.percentile(values,[10,50,90])
                skill.append(dict(trial=cal,year=2026+y,position=g,role=rr,attribute=attr,n=len(q),p10=float(q10),median=float(q50),p90=float(q90)))
    return rows,skill
def history(cal,snaps):
    # Track unique identity over all observation years (including inactive/nonmarket).
    h=C.defaultdict(dict)
    for y,(d,_) in enumerate(snaps):
        for k,z in d.items():h[k][y]=z
    cohorts=C.defaultdict(lambda:C.Counter());entrants=[]
    first=[];spells=[];survival=[]
    for k,obs in h.items():
        avail=[y for y,z in obs.items() if active(z)]
        if not avail:continue
        y0=min(avail);z0=obs[y0]
        entrant=y0>0 and z0['PYRP']==0 and 1<=z0['PDRO']<=7
        initial=y0==0
        # Other first observed players excluded from selected rookie cohort denominator.
        career_id=hashlib.sha256(repr((cal,k)).encode()).hexdigest()[:24]
        if entrant:
            entrants.append(dict(trial=cal,career_id=career_id,entry_year=2026+y0,position=group(z0),natural_position=M.P[z0['PPOS']],draft_round=z0['PDRO'],entry_age=z0['PAGE'],entry_ovr=z0['POVR'],entry_status=status(z0),entry_depth=role(z0),**{a:z0[a] for a in J.ATTR}))
            for n in (0,2,4,6,8,10):
                if y0+n>=15:continue
                z=obs.get(y0+n);st=status(z);co=(cal,2026+y0,group(z0),n)
                dd=cohorts[co];dd['denominator']+=1;dd[st]+=1
                if st in ('club','FA'):
                    dd['market_ovr_sum']+=z['POVR'];dd['market_n']+=1
                    for t in TH:dd[f'market_ge{t}']+=z['POVR']>=t
                    if st=='club':
                        dd['club_ovr_sum']+=z['POVR'];dd['club_entry_ovr_sum']+=z0['POVR']
                        for t in TH:dd[f'club_ge{t}']+=z['POVR']>=t
                if any(active(v) for y,v in obs.items() if y>y0+n) and st not in ('club','FA'):dd['later_market_return']+=1
            # Event timing cannot be inferred after the observation window.
            for t in TH:
                ys=[y for y,z in obs.items() if status(z)=='club' and z['POVR']>=t]
                if ys:
                    y=min(ys);z=obs[y];first.append(dict(trial=cal,career_id=career_id,entry_year=2026+y0,position=group(z0),elite_position=group(z),threshold=t,event='observed',first_year=2026+y,first_age=z['PAGE'],first_pro=z['PYRP'],years_observed=y-y0,entry_ovr=z0['POVR']))
                else:
                    last=max(avail);first.append(dict(trial=cal,career_id=career_id,entry_year=2026+y0,position=group(z0),elite_position='',threshold=t,event='right_censored' if last==14 else 'unobserved_exit',first_year=None,first_age=None,first_pro=None,years_observed=last-y0,entry_ovr=z0['POVR']))
        # Club elite spells: split at position switch, rating exit, and absence.
        for t in (90,95):
            starts=[]
            for y in range(y0,15):
                z=obs.get(y);qual=status(z)=='club' and z['POVR']>=t
                prev=obs.get(y-1);pqual=status(prev)=='club' and prev['POVR']>=t
                if qual and (not pqual or group(z)!=group(prev)):
                    starts.append((y,group(z)))
            for y,g in starts:
                end=y
                while end+1<15:
                    z=obs.get(end+1)
                    if status(z)!='club' or group(z)!=g or z['POVR']<t:break
                    end+=1
                nz=obs.get(end+1);reason='right_censored' if end==14 else ('position_switch' if group(nz)!=g else 'cross_down') if status(nz)=='club' else status(nz)
                spells.append(dict(trial=cal,career_id=career_id,position=g,threshold=t,start_year=2026+y,end_year=2026+end,observed_seasons=end-y+1,start_age=obs[y]['PAGE'],start_pro=obs[y]['PYRP'],left_censored=(y==0 or (y==y0 and not entrant)),exit=reason,later_elite_return=any(k> end and status(z)=='club' and group(z)==g and z['POVR']>=t for k,z in obs.items()),selected_drafted_entrant=entrant))
    for (trial,year,g,n),d in sorted(cohorts.items()):
        row=dict(trial=trial,entry_year=year,position=g,followup=n,**d)
        row['club_pct']=percent(d['club'],d['denominator']);row['market_pct']=percent(d['club']+d['FA'],d['denominator']);row['mean_club_ovr']=d['club_ovr_sum']/d['club'] if d['club'] else None
        row['mean_entry_ovr_of_survivors']=d['club_entry_ovr_sum']/d['club'] if d['club'] else None
        survival.append(row)
    return survival,first,spells,entrants
def reconstruct(a,ss,seed,cal,feedback=1,positive_scale=1.0):
    B.lib_for(cal);out=a.copy()
    for stage in range(5):
        mask=ss['stage']==stage
        if not mask.any():continue
        aa=np.ascontiguousarray(a[mask]);s2=np.ascontiguousarray(ss[mask])
        s2['last']=0;s2['stage']=stage-1
        if 1<=stage<=3:s2['work']-=.15
        positive=s2['rate']>0;s2['rate'][positive]*=positive_scale
        z=np.zeros(len(aa));b=np.zeros(len(aa),np.int32)
        rc=L.lib.RP_Book(L.ptr(aa),L.ptr(s2),L.ptr(z),L.ptr(z),L.ptr(b),len(aa),stage,seed,0,feedback,cal)
        if rc!=0:raise ValueError(f'RP_Book rejected row {rc}, stage {stage}')
        out[mask]=aa
    return out[:,9:].copy()
def leverage(cal,folder,posts,rows,checks):
    for y,(pl,_) in enumerate(posts):
        file=folder/f'Post{2026+y}.fra';p=folder/'Progression'/f'{file.name}.progression'
        seed,states=L.ledger(p,y);st={int(z['k']):z for z in states}
        q=[(z,st[L.key(z,y)]) for z in pl.values() if status(z)=='club' and L.key(z,y) in st and z['PPOS']==st[L.key(z,y)]['pos']]
        a=np.asarray([[z['PGID'],z['POID'],z['TGID'],z['PPOS'],s['age'],s['exp'],s['ovr'],0,z['depth'],*s['base']] for z,s in q],np.int32)
        ss=np.asarray([s for z,s in q],dtype=L.D).copy();actual=np.array([[z[f] for f in M.ATTR] for z,s in q],np.int32);tgh=np.array([z['PTGH'] for z,s in q])
        expect=np.clip(ss['base']+ss['last'],0,99)
        baseline=reconstruct(a,ss,seed,cal)
        bad=int((baseline!=expect).sum())
        if bad:raise ValueError(f'Trial{cal} {y} ledger reconstruct mismatch {bad}')
        native=np.array([z['POVR'] for z,s in q]);calc=J.overall_np(a[:,3],np.column_stack([actual,tgh]))
        cases={'control':baseline,'positive_half':reconstruct(a,ss,seed,cal,positive_scale=.5),'positive_off':reconstruct(a,ss,seed,cal,positive_scale=0),'performance_off':reconstruct(a,ss,seed,cal,feedback=0),'both_off':reconstruct(a,ss,seed,cal,feedback=0,positive_scale=0)}
        if cal in (55,65):
            # Exact same observed state, compare pinned bridges only.
            cases.update(arm55=reconstruct(a,ss,seed,55),arm65=reconstruct(a,ss,seed,65))
        ovr={}
        for name,value in cases.items():
            traits=np.clip(actual+value-baseline,0,99)
            ovr[name]=np.clip(native+J.overall_np(a[:,3],np.column_stack([traits,tgh]))-calc,12,99)
        assert np.array_equal(ovr['control'],native)
        ag=a.copy();ag[:,4]=np.array([z['PAGE'] for z,s in q]);ag[:,5]=np.array([z['PYRP'] for z,s in q]);ag[:,6]=native;ag[:,9:]=actual
        B.lib_for(cal);rc=L.lib.RP_AgeCal(L.ptr(ag),len(ag),y,seed,1,cal)
        assert rc==0
        ovr['annual_age_only']=np.clip(native+J.overall_np(a[:,3],np.column_stack([ag[:,9:],tgh]))-calc,12,99)
        checks.append(dict(trial=cal,year=2026+y,ledger_rows=len(q),ledger_cells=int(expect.size),ledger_mismatches=bad,bridge_sha=sha(getattr(M,f'LIB{cal}'))))
        # Position and age/band denominators; no pooling of rare strata without counts.
        groups=C.defaultdict(list)
        for i,(z,s) in enumerate(q):
            groups[(group(z),band(int(s['ovr'])),ages(int(s['age'])))].append(i)
            groups[(group(z),band(int(s['ovr'])),'all')].append(i)
        for (g,b,age),ii in groups.items():
            sl=np.array(ii);start=ss['ovr'][sl];base=native[sl]
            for name,v in ovr.items():
                if name=='control':continue
                cf=v[sl];delta=cf-base
                row=dict(trial=cal,year=2026+y,position=g,start_band=b,age_band=age,case=name,n=len(sl),sum_delta=int(delta.sum()),changed=int((delta!=0).sum()),improved=int((delta>0).sum()),decreased=int((delta<0).sum()))
                for t in TH:
                    row[f'control_ge{t}']=int((base>=t).sum());row[f'case_ge{t}']=int((cf>=t).sum())
                    row[f'control_cross_up{t}']=int(((start<t)&(base>=t)).sum());row[f'case_cross_up{t}']=int(((start<t)&(cf>=t)).sum())
                    row[f'control_cross_down{t}']=int(((start>=t)&(base<t)).sum());row[f'case_cross_down{t}']=int(((start>=t)&(cf<t)).sum())
                rows.append(row)
def references():
    data=csv.DictReader(open(REPO/'Database/Research/Rosters/Distribution/ratings.csv',encoding='utf-8-sig'))
    refs=C.Counter()
    for r in data:
        if r['population']=='active' and r['kind']=='integer' and r['position'] in M.P:
            refs[G[M.P.index(r['position'])]]+=int(r['target'])
    assert sum(refs.values())==1759 and refs['K']==32 and refs['P']==32
    return refs
def report(cals,flows,stocks,survivals,first,spells,lever,checks):
    out=['# Career flow and mechanical leverage dashboard','','Trial65 remains a provisional comparison parent. Audit v2.8.3: RAT-02/03/04/05, RAT-07/08, DRF-02/03, PRG-03/03b/04/05.','This is a diagnostic, not a new audit target or a prospective forecast. Rows are correlated; franchise paths are the independent unit.','Only observed Week 1 selected drafted entrants (PYRP=0, PDRO1-7, club/FA) are included. No full-pool survival or proven retirement claim. A missing identity may later return; terminal active spells are right-censored.','','## Late five annual transitions (ending 2036-40), raw club 90+ flows','','| Trial | Position | Starting observations | Remained elite | Inflow | Outflow | End minus start | Crossing up | Crossing down | Retained % |','| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
    for cal in cals:
        for g in GROUPS:
            z=[x for x in flows if x['trial']==cal and x['position']==g and x['threshold']==90 and x['year']>=2036]
            d=C.Counter()
            for x in z:d.update({k:v for k,v in x.items() if isinstance(v,int) and k not in ('trial','year','threshold')})
            out.append(f"| {cal} | {g} | {d['prior']} | {d['retained']} | {d['inflow']} | {d['outflow']} | {d['inflow']-d['outflow']} | {d['in_cross_up']} | {d['out_cross_down']} | {fmt(percent(d['retained'],d['prior']))} |")
    out += ['','## Selected entrant career follow-up, equal follow-up availability by horizon','','| Trial | Position | Year 4 eligible | Club % | Year 8 eligible | Club % | Observed first club 90+ | Mean first age | Mean first service | Complete 90+ spell mean years |','| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
    for cal in cals:
        for g in GROUPS:
            a=[x for x in survivals if x['trial']==cal and x['position']==g and x['followup']==4];b=[x for x in survivals if x['trial']==cal and x['position']==g and x['followup']==8]
            na=sum(x['denominator'] for x in a);nb=sum(x['denominator'] for x in b)
            fs=[x for x in first if x['trial']==cal and x['position']==g and x['threshold']==90 and x['event']=='observed']
            sp=[x['observed_seasons'] for x in spells if x['trial']==cal and x['position']==g and x['threshold']==90 and not x['left_censored'] and x['exit']!='right_censored']
            out.append(f"| {cal} | {g} | {na} | {fmt(percent(sum(x.get('club',0) for x in a),na))} | {nb} | {fmt(percent(sum(x.get('club',0) for x in b),nb))} | {len(fs)} | {fmt(S.mean(x['first_age'] for x in fs) if fs else None)} | {fmt(S.mean(x['first_pro'] for x in fs) if fs else None)} | {fmt(S.mean(sp) if sp else None)} |")
    out += ['','Completed-spell means are descriptive and downward-biased under censoring. See elite_spells.csv for left/right censoring and reentry; do not mistake a complete spell for a complete career.','','## Calibration65 fixed-input leverage, Y6-15, start OVR 85-89','','| Position | Input (n) | Arm55 vs65 mean OVR difference | 90+ 55→65 | Half positive mean change vs65 | No performance mean change | Annual age only mean change |','| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
    for g in GROUPS:
        rows=[x for x in lever if x['trial']==65 and x['year']>=2031 and x['position']==g and x['start_band']=='85-89' and x['age_band']=='all']
        sums={}
        for x in rows:
            d=sums.setdefault(x['case'],C.Counter());d.update({k:v for k,v in x.items() if isinstance(v,int) and k not in ('trial','year')})
        q=sums.get('arm55',{});r=sums.get('arm65',{});n=q.get('n',0)
        if n:
            md=lambda k: sums[k]['sum_delta']/sums[k]['n']
            out.append(f"| {g} | {n} | {md('arm55')-md('arm65'):+.3f} | {q['case_ge90']}→{r['case_ge90']} | {md('positive_half'):+.3f} | {md('performance_off'):+.3f} | {md('annual_age_only'):+.3f} |")
    out+=['','Perturbations use actual postseason ledger state, reconstruct cumulative awards with the original bridge, preserve external native trait changes and the stored-OVR offset, then use the pinned compiled model on identical data. These are fixed-input one-season counterfactuals, not full career effects. Positive-scale tests change only positive State.rate prior to ordinary learning; performance_off uses the compiled feedback flag; annual_age_only applies the actual annual routine to current club traits, no market/retirement. Components need not add because integer rounding, clipping and trait allocation interact. Historical AnnualAge is modeled, not validated by this checkpoint alone.','','| Trial | Verified postseason ledger players | Checked trait cells | Replayed trait differences |','| ---: | ---: | ---: | ---: |']
    for cal in cals:
        q=[x for x in checks if x['trial']==cal]
        out.append(f"| {cal} | {sum(x['ledger_rows'] for x in q)} | {sum(x['ledger_cells'] for x in q)} | {sum(x['ledger_mismatches'] for x in q)} |")
    out+=['','## Detailed outputs','','- stock.csv: Week1 stocks, all OVR bins, age/service, raw and normalized thresholds, actual matched Reg-to-Post regular-season workload by depth. Natural sides are diagnostic.','- skills.csv: p10/median/p90 by trait, position, depth and year.','- flows.csv: exact raw inflow/outflow by threshold, crossing, market exit/entry and position switch.','- transitions.csv: grouped and natural position, age, service, OVR and depth transitions with destination statuses.','- entry_quality.csv: observed selected drafted entrant input traits, age, round, natural position and status; anonymized stable within-trial career ID links first_elite and elite_spells.','- survival.csv, first_elite.csv, elite_spells.csv: selected entrant denominators, outcome status, first reaching elite, residence and censoring.','- leverage.csv: compiled fixed-input counterfactuals by age/OVR/position/year and threshold transitions; checks.json and manifest.json record integrity.','']
    return '\n'.join(out)
def self_test():
    def z(g,ovr,t=0):
        p=G.index(g);return dict(PPOS=p,POVR=ovr,TGID=t)
    old={1:z('QB',91),2:z('QB',86),3:z('QB',93),4:z('QB',95),5:z('DE',91),6:z('QB',92)}
    new={1:z('QB',91),2:z('QB',90),3:z('QB',89),4:z('QB',95,1009),5:z('QB',91),7:z('QB',90)}
    d=flow_one(old,new,'QB',90);assert d['prior']==4 and d['next']==4 and d['retained']==1 and d['in_cross_up']==1 and d['in_position_switch']==1 and d['in_from_missing']==1 and d['out_cross_down']==1 and d['out_to_FA']==1 and d['out_to_missing']==1
    assert band(39)=='0-39' and band(99)=='99' and band(95)=='95-98' and band(100)=='invalid'
    for c in (53,54,55,65):B.lib_for(c)
    print('Synthetic flow conservation, boundary bins, pinned compiled bridges: PASS')
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--trials',type=int,nargs='+',choices=RUNS,default=list(RUNS));p.add_argument('--self-test',action='store_true');p.add_argument('--no-leverage',action='store_true');a=p.parse_args()
    self_test()
    if a.self_test:return
    assert OUT.resolve().is_relative_to(ROOT.resolve())
    OUT.mkdir(parents=True,exist_ok=True)
    # Explicit per-study output avoids overwriting a complete dashboard with a subset.
    o=OUT/('Trials-'+'-'.join(map(str,a.trials))+('-flows-only' if a.no_leverage else ''))
    o.mkdir(exist_ok=True)
    tables={k:[] for k in ('flows','transitions','stock','skills','survival','first_elite','elite_spells','entry_quality','leverage')};checks=[];pins=[];refs=references()
    for cal in a.trials:
        folder,snaps,posts,meta=load(cal);pins.append(meta)
        for names,result in [(('flows','transitions'),get_flows(cal,snaps)),(('stock','skills'),stock(cal,snaps,posts,refs)),(('survival','first_elite','elite_spells','entry_quality'),history(cal,snaps))]:
            for n,z in zip(names,result):tables[n]+=z
        if not a.no_leverage:leverage(cal,folder,posts,tables['leverage'],checks)
        print(f'Trial{cal}: 30 verified saves, {len(snaps)} years, complete',flush=True)
    for name,data in tables.items():csvout(o/(name+'.csv'),data)
    jsonout(o/'checks.json',checks);jsonout(o/'manifest.json',dict(audit='2.8.3',trials=pins,rows={k:len(v) for k,v in tables.items()}))
    (o/'Career Flow Report.md').write_text(report(a.trials,tables['flows'],tables['stock'],tables['survival'],tables['first_elite'],tables['elite_spells'],tables['leverage'],checks),encoding='utf-8')
    print('Outputs:',o)
if __name__=='__main__':main()
