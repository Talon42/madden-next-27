"""Prospective progression experiment protocol (audit v2.8.3, no game writes).
Use python -B prospective_validation.py --help, and see Prospective Validation.md.
This is conditional on observed class and market-shape scenarios, not a native
franchise simulator. Stress and realized-supply results never enter prospective
failure probabilities. The canonical training cache is read-only in this tool.
"""
import argparse, csv, hashlib, json, sys, time, math
from pathlib import Path
import numpy as np
import feedback_league as L
import career_backtest as B
import draft_supply as DS
import fa768_market as FM

M,F=L.M,L.F
P=M.FOLDER/'Build Output/ReplacementProgressionTrial/Trial65'
CACHE=M.FOLDER/'Replacement Engine/Evidence Data/modern-career-transitions.npz'
FROZEN_CACHE_SHA='e721bdc3ec9b241ae11b22ab1f3418315d3bf3be24dede5a861b4ba53e18833c'
HOLD=('SIM-034',65,'Run-20261223-183400-Trial65-FA768')
THRESHOLDS=((86,126,106),(26,34,30),(3,7,5),(4,7,5))
LABELS=('90+','95+','99','QB90+')
MATURE=[(100*n/539-t,100*n/539+t,100*n/539) for n,t in zip((264,142,60,14),(5,5,3,2))]
AGES={'ALL':(25.48,26.48),'QB':(27.32,28.52),'HB':(24.63,25.63),'WR':(25.07,26.07),'TE':(25.6,26.6),'OT':(25.9,26.9),'OG':(25.6,26.6),'C':(26.11,27.31),'DE':(25.62,27.02),'DT':(25.82,27.02),'LB':(25.29,26.29),'CB':(24.90,25.90),'S':(25.43,26.43),'K':(27.46,29.46),'P':(27.03,29.43)}
POS_TARGETS={'QB':(4,7,5),'HB':(4,8,6),'WR':(10,16,13),'TE':(3,7,5),'OT':(6,14,10),'OG':(4,12,8),'C':(2,6,4),'DE':(8,16,12),'DT':(7,13,10),'OLB':(4,12,8),'MLB':(3,7,5),'CB':(8,14,11),'FS':(2,6,4),'SS':(2,6,4)}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def check_pins():
    assert sha(CACHE)==FROZEN_CACHE_SHA,'Frozen pre65 training cache hash changed; no silent re-freeze'
    pins=json.loads((P/'Installation.json').read_text())
    assert pins['calibration']==65 and sha(P/'OfflineModel.dll').upper()==pins['offline'] and sha(P/'MaddenMods.dll').upper()==pins['runtime']
    parity=[json.loads(p.read_text()) for p in sorted(P.glob('*Parity.json'))]
    assert len(parity)==30 and sum(x['cells'] for x in parity)==971698
    assert not any(any(x['model_ledger'].values()) or any(v for k,v in x['save_ledger_after_baseline'].items() if k!='PINJ') or x['overall_mismatch']!=x['unchanged_start_ovr'] for x in parity)
    # Immediate annual live check was established in Trial55; not a new Trial65 annual checkpoint.
    with np.load(CACHE) as cache:
        names=list(cache['runs'])
        assert names==[r[2] for r in M.RUNS]
        assert HOLD[2] not in names,"Trial65 must stay out of training for this experiment"
    return {'archive_cutoff':len(names),'training_runs':names,'cache_sha256':sha(CACHE),'parent_hashes':pins,'parent_live_parity_cells':971698,'immediate_annual_live_parity':'not independently captured in Trial65; unchanged annual code, Trial55 parity and exact compiled replay'}
def register_hold():
    # Process-local extension only. Market/workload fit is explicitly capped at
    # the original cache length by the adapter. Never change the cache on disk.
    cutoff=len(M.RUNS);assert HOLD not in M.RUNS
    M.RUNS.append(HOLD)
    orig=L.model
    def model(hold,archive_limit=None,market_mode='modern'):
        assert archive_limit is not None and archive_limit<=cutoff,'An explicit chronological cutoff is mandatory'
        tail=M.RUNS[cutoff:];del M.RUNS[cutoff:]
        try:return orig(hold,archive_limit,market_mode)
        finally:M.RUNS.extend(tail)
    model.cache_clear=orig.cache_clear
    L.model=model
    return cutoff
def seeds(master,kind,index):
    # Disjoint namespaces for screening, finalists, stress, realized. Each path's
    # class/shape/progression/market/workload RNG independently spawned.
    s=np.random.SeedSequence([master,{'screen':1,'finalist':2,'stress':3,'holdout':4,'baseline':5}[kind],index])
    vals=s.generate_state(5,dtype=np.uint64)
    return dict(zip(('class','shape','progression','market','workload'),[int(x)%(2**63-1) for x in vals]))
def bands(v,goal):
    lo,hi,_=goal
    return 'low' if v<lo else 'high' if v>hi else 'in'
def path_metric(values,goal):
    a=np.asarray(values,float);n=len(a);blocks=[float(a[i:i+5].mean()) for i in range(0,n,5)]
    # Same audited comparable periods (Y1,2-5,6-10,11-15,16-25,26-30);
    # separately use equal five-year blocks for drift.
    periods=[float(a[0]),float(a[1:5].mean()),float(a[5:10].mean()),float(a[10:15].mean())]
    if n==30:periods += [float(a[15:25].mean()),float(a[25:30].mean())]
    symbols=[bands(v,goal) for v in periods]
    sides=[bands(v,goal) for v in blocks]
    repeat=any(u==v and u!='in' for u,v in zip(symbols,symbols[1:]))
    lo,hi,center=goal
    # RAT-04 prefers 3-5 but has range 3-7. Anchor center 5 for trend diagnostics.
    drift=False
    for i in range(len(blocks)-2):
        x,y,z=blocks[i:i+3]
        if x<y<z and z>center and z-x>=(hi-center)/2:drift=True
        if x>y>z and z<center and x-z>=(center-lo)/2:drift=True
    return {'full':float(a.mean()),'late':blocks[-1],'blocks':blocks,'periods':periods,'full_status':bands(a.mean(),goal),'late_status':sides[-1],
       'period_status':symbols,'annual_min':float(a.min()),'annual_max':float(a.max()),'annual_oot':int(sum(bands(x,goal)!='in' for x in a)),'trend_per5':float(np.polyfit(np.arange(n),a,1)[0]*5),
       'repeat_outside':bool(repeat),'sustained_movement':bool(drift),'failed':bool(bands(a.mean(),goal)!='in' or sides[-1]!='in' or repeat)}
def diagnostics_summary(diag):
    keys=('pool_shortfall','absolute_shape_shortfall','absolute_shape_surplus','forced_club','forced_pool','trimmed_pool','forced_from_dropout','trimmed_from_available','cut','selected_fa_restored','selected_fa_unforced','selected_fa')
    result={k:int(sum(x.get(k,0) for x in diag)) for k in keys}
    result['fa_restored_share']=result['selected_fa_restored']/max(1,result['selected_fa'])
    result['years_with_shortfall']=sum(x.get('pool_shortfall',0)>0 for x in diag)
    result['shortfall_by_natural_position']={M.P[p]:int(sum(x.get('pool_positions',{}).get(p,{}).get('unfilled_pool',0) or 0 for x in diag)) for p in range(21) if p!=2}
    result['annual']=[{'year':z['year'],**{k:int(z.get(k,0)) for k in keys},'positions':{M.P[p]:v for p,v in z.get('pool_positions',{}).items()}} for z in diag]
    return result
PRIMARY={
 'QB_90-94_club_retained_age29-31':((0,),29,31,'QB90+','QB'),
 'DE_90-94_club_to_95plus_age_lt29':((10,11),0,28,None,'DE')}
def primary_transitions(a,n):
    """Week1 -> next Week1, all starting club denominator; no survivors-only bias."""
    data={}
    for name,(positions,lo,hi,_,_) in PRIMARY.items():
        den=num=late_den=late_num=0;annual=[]
        for y in range(2026,2026+n-1):
            z=a[(a[:,0]==y)&np.isin(a[:,2],positions)&(a[:,3]>=lo)&(a[:,3]<=hi)&(a[:,5]>=90)&(a[:,5]<95)]
            dest=95 if name=='DE_90-94_club_to_95plus_age_lt29' else 90
            q=a[(a[:,0]==y+1)&np.isin(a[:,2],positions)&(a[:,5]>=dest)]
            d=len(z);k=int(np.isin(z[:,1],q[:,1]).sum());den+=d;num+=k
            annual.append({'year':y,'start':d,'cross_or_remain':k})
            if y>=2026+n-6:late_den+=d;late_num+=k
        data[name]={'start':late_den,'cross_or_remain':late_num,'rate_pp':100*late_num/late_den if late_den else None,'full_start':den,'full_cross_or_remain':num,'full_rate_pp':100*num/den if den else None,'annual':annual}
    return data
def first90(a,n):
    """First observed club 90+ crossing from a previously tracked club player.
    Denominator includes unique first observed sub90 club careers and yearly
    eligible exposure; prior absent FA ratings are not fabricated."""
    data={}
    for name,ids in [('QB',(0,)),('DE',(10,11))]:
        seen=set();prior=set();opportunities=crossings=0;ages=[];annual=[]
        for y in range(2026,2026+n):
            z=a[(a[:,0]==y)&np.isin(a[:,2],ids)]
            below=set(map(int,z[z[:,5]<90,1]));above=z[z[:,5]>=90]
            if y==2026:seen.update(map(int,above[:,1]));prior=below;continue
            eligible=prior-seen;opportunities+=len(eligible)
            first=above[np.isin(above[:,1],list(eligible))]
            crossings+=len(first);ages.extend(first[:,3].astype(int).tolist())
            annual.append({'year':y,'exposures':len(eligible),'first90':len(first),'first90_under28':int((first[:,3]<28).sum())})
            seen.update(map(int,above[:,1]));prior=below
        data[name]={'exposures':opportunities,'first90':crossings,'first90_rate_pp':100*crossings/opportunities if opportunities else None,
         'first90_age_mean':float(np.mean(ages)) if ages else None,'first90_under28':sum(x<28 for x in ages),'annual':annual}
    return data
def wilson(k,n):
    """95% Wilson interval, descriptive conditional on scenario design."""
    if not n:return [None,None]
    z=1.95996398454;p=k/n;d=1+z*z/n
    c=(p+z*z/(2*n))/d;h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return [max(0.,c-h),min(1.,c+h)]
def verify_hypothesis(args):
    path=args.hypothesis.resolve()
    assert path.is_relative_to(M.ROOT) and args.hypothesis_sha and sha(path)==args.hypothesis_sha.lower()
    h=json.loads(path.read_text())
    assert h['primary_transition'] in PRIMARY and h['direction'] in ('decrease','increase')
    assert 0<float(h['min_effect_pp'])<=100
    assert args.candidate_sha and h['candidate_sha256'].lower()==args.candidate_sha.lower()
    ev=Path(h['compiled_effect_evidence']).resolve()
    assert ev.is_relative_to(M.ROOT) and sha(ev)==h['evidence_sha256'].lower()
    assert h['compiled_effect_measured'] is True
    # A hash alone does not establish a measured lever effect. Require signed
    # structured evidence tied to the exact parent/challenger bridges and metric.
    e=json.loads(ev.read_text());signed=float(e['measured_effect_pp'])
    assert e['parent_sha256'].lower()==sha(P/'OfflineModel.dll') and e['candidate_sha256'].lower()==args.candidate_sha.lower()
    assert e['primary_transition']==h['primary_transition'] and int(e['eligible_n'])>0
    assert (signed if h['direction']=='increase' else -signed)>=float(h['min_effect_pp']),'Compiled effect does not support preregistered threshold'
    return {**h,'hypothesis_sha256':sha(path)}
def distance(x,goal):
    lo,hi,_=goal;return max(lo-x,0,x-hi)/max(.001,(hi-lo)/2)
def paired_guardrails(parent,child,primary):
    """Protocol guardrails, not new gameplay audit tolerances."""
    core=PRIMARY[primary][3];pos=PRIMARY[primary][4]
    result={}
    for group,goals,exclude in [('target_metrics',dict(zip(LABELS,THRESHOLDS)),core),('pos_review',POS_TARGETS,pos),('age_proxy_review',{k:(*v,sum(v)/2) for k,v in AGES.items()},None)]:
        for k,g in goals.items():
            if k==exclude:continue
            if k not in parent.get(group,{}) or k not in child.get(group,{}):continue
            p,c=parent[group][k],child[group][k]
            result[group+'/'+k]=max(distance(c[v],g)-distance(p[v],g) for v in ('full','late'))
    for i,g in enumerate(MATURE):
        if parent.get('mature') is not None and child.get('mature') is not None:
            result['mature/'+str(i)]=distance(child['mature'][i],g)-distance(parent['mature'][i],g)
    if 'opening_bands' in parent and 'opening_bands' in child:
        for k,(lo,hi) in enumerate(L.AUDIT_BANDS):
            ref=parent['opening_bands'][k];tol=max(2,.15*ref)
            g=(max(0,ref-tol),ref+tol,ref)
            result['rating_band/'+str(lo)]=max(distance(child[v]['bands'][k],g)-distance(parent[v]['bands'][k],g) for v in ('full',))
            result['rating_band_late/'+str(lo)]=distance(child['blocks'][-1]['bands'][k],g)-distance(parent['blocks'][-1]['bands'][k],g)
    for k in LABELS:
        if k==core:continue
        if k in parent.get('target_metrics',{}) and k in child.get('target_metrics',{}):
            result['drift/'+k]=float(child['target_metrics'][k]['sustained_movement'])-float(parent['target_metrics'][k]['sustained_movement'])
    # Preserve emerging careers while targeting late elite maintenance. These
    # relative diagnostics supplement the explicit positional audit gate.
    for k in ('QB','DE'):
        if k not in parent.get('first90',{}) or k not in child.get('first90',{}):continue
        p,c=parent['first90'][k],child['first90'][k]
        if p['first90_rate_pp'] is not None and c['first90_rate_pp'] is not None:
            result[k+'/first90_rate']=(p['first90_rate_pp']-c['first90_rate_pp'])/max(.1,p['first90_rate_pp'])
        if k=='QB':
            result['QB/first90_under28']=(p['first90_under28']-c['first90_under28'])/max(1,p['first90_under28'])
        if k in parent.get('elite_ages',{}) and k in child.get('elite_ages',{}):
            p,c=parent['elite_ages'][k],child['elite_ages'][k]
            if k=='QB':
                result['QB/younger_top10']=(p['top_under28']-c['top_under28'])
                result['QB/95plus_viability']=(p['sup_n']-c['sup_n'])/max(1,p['sup_n'])
            if k==pos:
                # For target group, prevent moving the already-audited 90+
                # population farther away from its full/late envelope.
                g=POS_TARGETS[k];p,c=parent['pos_review'][k],child['pos_review'][k]
                result[k+'/90plus_envelope']=max(distance(c[v],g)-distance(p[v],g) for v in ('full','late'))
    if 'pool' in parent and 'pool' in child:
        p,c=parent['pool'],child['pool']
        result['fa_restored_share']=(c['fa_restored_share']-p['fa_restored_share'])/.5 # 0.1 normalized = 5pp
        for k in ('pool_shortfall','absolute_shape_shortfall','absolute_shape_surplus','forced_club','trimmed_pool'):
            result[k]=(c[k]-p[k])/max(10,p[k])
    return result
def summarize(a,diag):
    result=L.audit_horizons(a)
    for n in (15,30):
        if str(n) not in result:continue
        rows=result['annual'][:n];q=result[str(n)]
        vals=np.array([x['elite'] for x in rows]);groups=np.array([x['positions'] for x in rows])
        q['primary_transitions']=primary_transitions(a,n)
        q['first90']=first90(a,n)
        q['elite_ages']=L.elite_age_summary(a,2026+n-5,2026+n-1)
        q['opening_bands']=rows[0]['bands']
        q['target_metrics']={name:path_metric(vals[:,i],goal) for i,(name,goal) in enumerate(zip(LABELS,THRESHOLDS))}
        q['pos_review']={name:path_metric(groups[:,i],POS_TARGETS[name]) for i,(name,_,_) in enumerate(L.AUDIT_GROUPS)}
        q['mature_status']=None if q['mature'] is None else [bands(v,g) for v,g in zip(q['mature'],MATURE)]
        q['age_proxy_review']={name:path_metric(np.array([r['age'] if name=='ALL' else r['position_age'][i] for r in rows]),(*AGES[name],sum(AGES[name])/2)) for i,name in [(-1,'ALL'),*((i,name) for i,(name,_,_) in enumerate(L.AUDIT_GROUPS) if name in AGES and name not in ('K','P'))]}
        # LB and S target is pooled participants, not separate positional means.
        for group,ids in [('LB',(13,14,15)),('S',(17,18)),('K',(19,)),('P',(20,))]:
            v=[]
            for yr in range(2026,2026+n):
                b=a[(a[:,0]==yr)&np.isin(a[:,2],ids)];v.append(float(np.average(b[:,3],weights=b[:,7])))
            q['age_proxy_review'][group]=path_metric(v,(*AGES[group],sum(AGES[group])/2))
        q['verified_modelled_rating_targets_clear']=not any(x['failed'] for x in q['target_metrics'].values()) and q['mature_status'] is not None and all(v=='in' for v in q['mature_status'])
        q['sustained_rating_drift_diagnostic']=any(x['sustained_movement'] for x in q['target_metrics'].values())
        q['pool']=diagnostics_summary([d for d in diag if d['year']<2026+n])
        q['positional_failures']=[k for k,v in q['pos_review'].items() if v['failed']]
    return result
def market_shapes(training,seed,mode,years):
    ids=[i for i in training if 'FA768' in M.RUNS[i][2]]
    assert ids,"No training FA768 market archive"
    if mode=='stress':
        # Stress test: documented full current-regime shape, and independently
        # sampled classes. Deliberately not representative probability draw.
        choices=[(ids[0],y) for y in range(2027,2041)]
        while len(choices)<years-1:choices.extend((ids[0],y) for y in range(2031,2041))
        choices=choices[:years-1]
    else:choices=DS.block_draw(ids,seed,'block3',years)
    a=[L.load_source(ids[0])[0][L.load_source(ids[0])[0][:,F.Y]==2026]]
    for h,y in choices:
        x=L.load_source(h)[0];a.append(x[x[:,F.Y]==y])
    deltas=[]
    for h,y in choices:
        x=L.load_source(h)[0];deltas.append(np.bincount(x[x[:,F.Y]==y,F.POS],minlength=21)-np.bincount(x[x[:,F.Y]==y-1,F.POS],minlength=21))
    return a,choices,deltas
def make_prospective(anchor,seed,kind,cutoff,years):
    s=DS.make_supply(anchor,65,seed['class'],'block3',L,source_mode='exact',years=years,include_anchor=True)
    markets,choice,deltas=market_shapes(range(cutoff),seed['shape'],kind,years)
    return s,markets,choice,deltas
def observed_from_saves(run,years=15):
    root=M.ARCH/M.RUNS[run][2]
    out=[];uids={}
    for year in range(2026,2026+years):
        pl,_=M.snapshot(root/f'Reg{year}.fra');post,d=M.snapshot(root/f'Post{year}.fra')
        gp={x['PGID']:int(x['sgmp']>0) for x in d['PSNG'] if x['SEYR']==year-2026}
        if year==2026:initial=set(pl)
        out.extend([year,uids.setdefault(k,len(uids)),z['PPOS'],z['PAGE'],z['PYRP'],z['POVR'],int(k not in initial),gp.get(z['PGID'],0)] for i,(k,z) in enumerate(pl.items()) if z['TGID']<32 and z['PPOS']!=2)
    return np.array(out)
def metric_summary(records):
    result={}
    for horizon in ('15','30'):
        cases=[r for r in records if horizon in r['audit']]
        if not cases:continue
        result[horizon]={}
        for arm in sorted({r['arm'] for r in cases}):
            target=[r['audit'][horizon] for r in cases if r['arm']==arm]
            def summary(values):
                a=np.asarray(values,float);return {'n':len(a),'mean':float(a.mean()),'sd':float(a.std(ddof=1)) if len(a)>1 else None,'q05':float(np.quantile(a,.05)),'median':float(np.median(a)),'q95':float(np.quantile(a,.95)),'min':float(a.min()),'max':float(a.max())}
            result[horizon][str(arm)]={'paths':len(target),'rating_targets_all_clear':sum(t['verified_modelled_rating_targets_clear'] for t in target),'rating_drift_paths':sum(t['sustained_rating_drift_diagnostic'] for t in target),
                'pool_shortfall_paths':sum(t['pool']['pool_shortfall']>0 for t in target),'pool_shortfall':summary([t['pool']['pool_shortfall'] for t in target]),'forced_club':summary([t['pool']['forced_club'] for t in target]),'forced_pool':summary([t['pool']['forced_pool'] for t in target]),'trimmed_pool':summary([t['pool']['trimmed_pool'] for t in target]),
                'elite':{k:{'full':summary([t['target_metrics'][k]['full'] for t in target]),'late':summary([t['target_metrics'][k]['late'] for t in target]),'failure_paths':sum(t['target_metrics'][k]['failed'] for t in target)} for k in LABELS},'positional_late':{k:summary([t['pos_review'][k]['late'] for t in target]) for k in POS_TARGETS}}
        # Paired comparison on identical scenario IDs, never independent per arm.
        if len({r['arm'] for r in cases})>1:
            by={(r['path'],r['arm']):r['audit'][horizon] for r in cases}
            parent=65
            for arm in sorted({r['arm'] for r in cases}-{parent}):
                matched=[p for p,a in by if a==parent and (p,arm) in by]
                result[horizon][f'paired_{arm}_minus_{parent}']={k:summary([by[p,arm]['target_metrics'][k]['late']-by[p,parent]['target_metrics'][k]['late'] for p in matched]) for k in LABELS} if matched else {}
    return result
def gates(records,meta,failures):
    requested=meta['paths_requested']
    out={}
    def clear(t,k):return not t['target_metrics'][k]['failed']
    def cost(t,k):
        lo,hi,c=THRESHOLDS[LABELS.index(k)]
        x=t['target_metrics'][k]
        return np.mean([abs(x[v]-c)/(max(c-lo,hi-c)) for v in ('full','late')])
    by={(r['path'],r['arm']):r['audit'] for r in records}
    for arm in meta['arms']:
        paths=[r['audit'] for r in records if r['arm']==arm]
        if not paths:continue
        horizons=('15','30') if meta['mode']!='holdout' else ('15',)
        hr={}
        for h in horizons:
            hs=[r[h] for r in paths if h in r]
            if not hs:continue
            core={k:{'pass_paths':sum(clear(t,k) for t in hs),'fraction':sum(clear(t,k) for t in hs)/requested,'pass_frequency_wilson95':wilson(sum(clear(t,k) for t in hs),requested),'goal':THRESHOLDS[LABELS.index(k)][:2],
              'pooled_mean_pass':all(bands(np.mean([t['target_metrics'][k][x] for t in hs]),THRESHOLDS[LABELS.index(k)])=='in' for x in ('full','late'))} for k in LABELS}
            mature=[np.mean([t['mature'][i] for t in hs]) for i in range(4)] if all(t['mature'] is not None for t in hs) else None
            mp=mature is not None and all(bands(v,g)=='in' for v,g in zip(mature,MATURE))
            hr[h]={'core':core,'pooled_mature':mature,'pooled_mature_pass':mp,
              'all_core_clear_paths':sum(all(clear(t,k) for k in LABELS) for t in hs),
              'core_quorum_pass':all(v['fraction']>=.75 and v['pooled_mean_pass'] for v in core.values()) and mp}
        both=sum(all(h in r and all(clear(r[h],k) for k in LABELS) for h in horizons) for r in paths)
        out[str(arm)]={'horizons':hr,'all_core_clear_both_paths':both,'joint_fraction':both/requested,'joint_frequency_wilson95':wilson(both,requested),
            'rating_gate_pass':meta['mode']=='finalist' and not meta.get('smoke',False) and requested in (32,64) and len(meta['arms'])>=2 and arm!=65 and meta.get('hypothesis') is not None and meta.get('screen_verified',False) and not failures and len(paths)==requested and len(hr)==len(horizons) and all(v['core_quorum_pass'] for v in hr.values()) and both/requested>=.5,
            'review_required':'Sustained movement, positional/age distribution, and pool/forced/trimming diagnostics require explicit guardrail review; no automatic approval.'}
        if arm!=65 and meta['mode'] in ('screen','finalist'):
            matched=[i for i in range(requested) if (i,65) in by and (i,arm) in by]
            improved={k:sum(all(cost(by[i,arm][h],k)<cost(by[i,65][h],k) for h in horizons) for i in matched) for k in LABELS}
            out[str(arm)]['paired_core_cost_improvements_both_horizons']=improved
            h=meta.get('hypothesis')
            if h:
                primary=h['primary_transition'];sign=-1 if h['direction']=='decrease' else 1
                effects=[];guard={}
                for i in matched:
                    effect=[]
                    for horizon in horizons:
                        parent,child=by[i,65][horizon],by[i,arm][horizon]
                        p=parent['primary_transitions'][primary]['rate_pp'];c=child['primary_transitions'][primary]['rate_pp']
                        effect.append(None if p is None or c is None else sign*(c-p))
                        for k,v in paired_guardrails(parent,child,primary).items():guard.setdefault(horizon+'/'+k,[]).append(v)
                    effects.append(effect)
                wins=sum(all(v is not None and v>=h['min_effect_pp'] for v in e) for e in effects)
                bad={k:float(np.mean(v)) for k,v in guard.items() if np.mean(v)>.10}
                out[str(arm)].update(primary_transition=primary,paired_primary_effect_pp=effects,primary_effect_wins=wins,
                    primary_effect_wilson95=wilson(wins,requested),unrelated_guardrail_material_deterioration=bad,
                    paired_9_of_12_signal=meta['mode']=='screen' and not meta.get('smoke',False) and not failures and requested==12 and len(matched)==12 and wins>=9 and not bad)
                if meta['mode']=='finalist' and (bad or len(matched)!=requested):out[str(arm)]['rating_gate_pass']=False
            else:out[str(arm)]['paired_9_of_12_signal']=False
    return out
def verify_candidate(args,cal):
    if args.candidate_library and cal==args.candidate_cal:
        path=args.candidate_library.resolve();assert path.is_relative_to(M.ROOT) and sha(path)==args.candidate_sha.lower()
        import ctypes as C
        L.lib=C.CDLL(str(path))
        for name,params in [('RP_Start',[L.p,L.p,L.p,L.i,L.i,L.q]),('RP_Book',[L.p,L.p,L.p,L.p,L.p,L.i,L.i,L.q,L.i,L.i,L.i]),('RP_AgeCal',[L.p,L.i,L.i,L.q,L.i,L.i])]:
            f=getattr(L.lib,name);f.argtypes=params;f.restype=L.i
        assert L.lib.RP_StateSize()==216
        return
    if cal not in (55,65):raise ValueError("Non-pinned calibration requires explicit candidate DLL and SHA")
    B.lib_for(cal)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mode',choices=('screen','finalist','stress','holdout','baseline'),required=True)
    p.add_argument('--arms',nargs='+',type=int,default=[65])
    p.add_argument('--paths',type=int,default=None)
    p.add_argument('--master-seed',type=int,default=20261223)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--candidate-library',type=Path);p.add_argument('--candidate-cal',type=int);p.add_argument('--candidate-sha')
    p.add_argument('--market-policy',choices=('legacy','fa768','fa768-unforced','fa768-continuity'),default='fa768')
    p.add_argument('--hypothesis',type=Path);p.add_argument('--hypothesis-sha')
    p.add_argument('--screen-result',type=Path);p.add_argument('--screen-result-sha')
    p.add_argument('--smoke',action='store_true',help='Test entry point only; never a screen/finalist result')
    args=p.parse_args();out=args.output.resolve()
    assert out.is_relative_to(M.ROOT) and not out.exists() and out.parent.exists(),'New output path under Madden 05 required'
    counts={'screen':12,'finalist':32,'stress':4,'holdout':2,'baseline':12}
    n=args.paths or counts[args.mode]
    assert n>0 and len(set(args.arms))==len(args.arms)
    if not args.smoke:
        assert args.mode not in ('screen','baseline') or n==12
        assert args.mode!='finalist' or n in(32,64)
    if args.mode in ('holdout','baseline'):assert args.arms==[65]
    elif not args.smoke and args.mode in ('screen','finalist'):assert 65 in args.arms and len(args.arms)>=2,'A paired comparison requires Trial65 parent and challenger'
    if args.candidate_library:assert args.candidate_cal not in (55,65) and args.candidate_sha and args.candidate_cal in args.arms
    provenance=check_pins();cutoff=register_hold();anchor=cutoff
    market=None if args.market_policy=='legacy' else FM.fit(CACHE,cutoff)
    hypothesis=verify_hypothesis(args) if args.hypothesis else None;screen_verified=False
    if not args.smoke and args.mode in ('screen','finalist'):
        assert hypothesis is not None and args.candidate_library is not None and set(args.arms)=={65,args.candidate_cal},'Exactly one frozen challenger and primary-transition hypothesis required'
        if args.mode=='finalist':
            assert args.screen_result and args.screen_result_sha and args.screen_result.resolve().is_relative_to(M.ROOT) and sha(args.screen_result)==args.screen_result_sha.lower()
            screen=json.loads(args.screen_result.read_text());m=screen['meta'];assert m['mode']=='screen' and not m['smoke'] and m['paths_requested']==12
            assert m['hypothesis']['hypothesis_sha256']==hypothesis['hypothesis_sha256'] and m['market_policy']==args.market_policy and m['provenance']['cache_sha256']==FROZEN_CACHE_SHA
            assert screen['gate_diagnostics'][str(args.candidate_cal)]['paired_9_of_12_signal'],'No preregistered paired screening pass'
            screen_verified=True
    # No Trial65 rows used for prospective opening source: use pinned Trial55 opener.
    # Its exact same opening roster is known, not post-treatment Trial65 supply.
    records=[];failures=[]
    started=time.monotonic()
    meta={'mode':args.mode,'paths_requested':n,'smoke':args.smoke,'master_seed':args.master_seed,'arms':args.arms,'provenance':provenance,'scenario_scope':'Conditional observed Week1 class and market-shape bootstrap; individual paths are stochastic draws, not independent real franchises. Stress/holdout separate from forecasts. Not a native cap, injury-fill, full PRG-04 or game stability check.',
    'market_policy':args.market_policy,'hypothesis':hypothesis,'screen_result_sha256':args.screen_result_sha,'screen_verified':screen_verified,'candidate':None if args.candidate_library is None else {'cal':args.candidate_cal,'library':str(args.candidate_library.resolve()),'sha256':args.candidate_sha}}
    def save():
        meta['elapsed_seconds']=round(time.monotonic()-started,2)
        tmp=out.with_suffix(out.suffix+'.pending')
        tmp.write_text(json.dumps({'meta':meta,'records':records,'failures':failures,'summary':metric_summary(records),'gate_diagnostics':gates(records,meta,failures)},indent=1,allow_nan=False,default=lambda o:o.tolist() if isinstance(o,(np.ndarray,np.generic)) else str(o)))
        tmp.replace(out)
    if args.mode=='holdout':
        meta['actual']=summarize(observed_from_saves(anchor),[])
    for i in range(n):
        s=seeds(args.master_seed,args.mode,i)
        if args.mode=='holdout':
            supply=None;shape=None;choice=None;deltas=None;hold=anchor;years=15
        else:
            supply,shape,choice,deltas=make_prospective(cutoff-1,s,args.mode,cutoff,30)
            hold=-1;years=30
        for cal in args.arms:
            diag=[];wd=[]
            print('START',args.mode,i,cal,flush=True)
            try:
                verify_candidate(args,cal)
                a=L.simulate(hold,i+1,cal,args.mode=='holdout',archive_limit=cutoff,age_weight=1.,market_seed=s['market'],workload_seed=s['workload'],progression_seed=None if args.mode=='holdout' else s['progression'],diagnostics=diag,workload_mode='calibrated_joint',draft_supply=supply,draft_pool_mode='absolute',persist_technical_age=True,seasons=years,market_schedule=shape,workload_diagnostics=wd,market_override=market,restore_fa=args.market_policy!='fa768-unforced',continuity_pool=args.market_policy=='fa768-continuity',market_deltas=deltas)
                record={'path':i,'arm':cal,'seeds':s,'classes':None if supply is None else supply[2],'market_shapes':choice,'workload_room_diagnostics':wd,'audit':summarize(a,diag)}
                records.append(record)
                print('RESULT',i,cal,[(h,np.round(record['audit'][h]['full']['elite'],2).tolist(),np.round(record['audit'][h]['blocks'][-1]['elite'],2).tolist(),record['audit'][h]['pool']['pool_shortfall']) for h in ('15','30') if h in record['audit']],flush=True)
            except (ValueError,AssertionError) as exc:
                failures.append({'path':i,'arm':cal,'type':type(exc).__name__,'message':str(exc),'seeds':s,'recorded_market_years':len(diag),'partial_pool':diagnostics_summary(diag)})
                print('FAIL',i,cal,repr(exc),flush=True)
            save()
    # Fail closed; incomplete scenarios are listed, not discarded when interpreting path counts.
    if failures:raise SystemExit(f'{len(failures)} execution/slot failures; output saved, no complete approval')
if __name__=='__main__':main()

