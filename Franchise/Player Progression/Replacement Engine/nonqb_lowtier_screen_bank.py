"""Preregistered Trial71 non-QB low-tier adaptive screen; run only after direct gate.
Original parent seeds/model/cache preserved; rerun parents to reconstruct new
primary transitions and compare prior audited aggregates exactly.
"""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[k]='1'
import argparse, concurrent.futures as cf, json, time, traceback
from pathlib import Path
from types import SimpleNamespace
import numpy as np
import adaptive_screen_bank as A
S,V,M,L,F=A.S,A.V,A.M,A.L,A.F
NAME='YOUNG60-64_nonQB_club_to65-69_ageLE25_proLE3'
PROTO=V.P/'NonQB Low-Tier Screen Preregistration.json'
PROTOSHA='e2deed07eed8a53e81cdfdb266a56e946dfc6426d380af8e5170c435488e89e6'
CAL=71;SEED=S.BANK_SEED;ROOT=S.ROOT
STATE={}
IDS=tuple(i for i in range(19) if i not in (0,2))
GROUP=np.array([0,1,2,3,4,5,6,7,6,5,10,10,12,13,14,13,16,17,18,19,20])
def normalize(x):return json.loads(json.dumps(x,default=lambda o:o.tolist() if isinstance(o,(np.ndarray,np.generic)) else str(o)))
def metric(a,n):
    den=hit=ge65=ge75=0;fd=fh=fg=f75=0;annual=[]
    for y in range(2026,2026+n-1):
        src=a[(a[:,0]==y)&np.isin(a[:,2],IDS)&(a[:,3]<=25)&(a[:,4]<=3)&(a[:,5]>=60)&(a[:,5]<=64)]
        nxt=a[a[:,0]==y+1];total=len(src);hits=at65=at75=0
        for group in np.unique(GROUP[src[:,2].astype(int)]):
            p=src[GROUP[src[:,2].astype(int)]==group];q=nxt[GROUP[nxt[:,2].astype(int)]==group]
            hits+=int(np.isin(p[:,1],q[(q[:,5]>=65)&(q[:,5]<=69),1]).sum())
            at65+=int(np.isin(p[:,1],q[q[:,5]>=65,1]).sum())
            at75+=int(np.isin(p[:,1],q[q[:,5]>=75,1]).sum())
        annual.append({'year':y,'start':total,'cross_or_remain':hits,'ge65club':at65,'ge75club':at75})
        fd+=total;fh+=hits;fg+=at65;f75+=at75
        if y>=2026+n-6:den+=total;hit+=hits;ge65+=at65;ge75+=at75
    return {'start':den,'cross_or_remain':hit,'rate_pp':100*hit/den if den else None,'ge65club':ge65,'ge65_rate_pp':100*ge65/den if den else None,'ge75club':ge75,
            'full_start':fd,'full_cross_or_remain':fh,'full_rate_pp':100*fh/fd if fd else None,'full_ge65club':fg,'full_ge75club':f75,'annual':annual}
def qb_detail(a,n):
    annual=[]
    for y in range(2026,2026+n):
        q=a[(a[:,0]==y)&(a[:,2]==0)];o=q[:,5];age=q[:,3];d=len(q)
        v={'year':y,'club_n':d,'mean_age':float(age.mean()) if d else None}
        for name,m in [('65-79',(o>=65)&(o<=79)),('65-69',(o>=65)&(o<=69)),('70-74',(o>=70)&(o<=74)),('75-79',(o>=75)&(o<=79)),('80+',o>=80),('85+',o>=85),('90+',o>=90),('95+',o>=95)]:
            v[name]=int(m.sum());v[name+'_pct']=float(100*m.mean()) if d else None
            v[name+'_age']=float(age[m].mean()) if m.any() else None
            v[name+'_under26']=int((m&(age<=25)).sum());v[name+'_under28']=int((m&(age<28)).sum())
        annual.append(v)
    def aggregate(rows):
        return {k:float(np.mean([x[k] for x in rows if x[k] is not None])) if any(x[k] is not None for x in rows) else None for k in rows[0] if k!='year'}
    return {'annual':annual,'full':aggregate(annual),'late':aggregate(annual[-5:])}
def group_band_stock(a,n):
    """Full / late / five-year group OVR distributions including specialists,
    non-QB aggregate, and opening reference. No invented position-band targets."""
    groups={name:ids for name,ids,_ in L.AUDIT_GROUPS}
    groups.update({'K':(19,),'P':(20,),'non_QB':IDS})
    result={}
    for name,ids in groups.items():
        annual=[]
        for y in range(2026,2026+n):
            q=a[(a[:,0]==y)&np.isin(a[:,2],ids)];o=q[:,5];age=q[:,3]
            if not len(q):raise ValueError('Empty modeled natural-position group '+name)
            r={'n':len(q),'mean_age':float(age.mean()),'mean_ovr':float(o.mean())}
            for lo,hi in L.AUDIT_BANDS:
                m=(o>=lo)&(o<hi);r[f'{lo}-{hi-1}']=float(100*m.mean())
            for t in (65,75,80,85,90,95,99):
                m=o>=t;r[f'{t}+']=int(m.sum());r[f'{t}+_age']=float(age[m].mean()) if m.any() else None
                r[f'{t}+_under28']=int((m&(age<28)).sum())
            annual.append(r)
        def agg(rows):
            return {k:float(np.mean([x[k] for x in rows if x[k] is not None])) if any(x[k] is not None for x in rows) else None for k in rows[0]}
        result[name]={'opening':annual[0],'full':agg(annual),'late':agg(annual[-5:]),'blocks':[agg(annual[i:i+5]) for i in range(0,n,5)]}
    return result
def summarize(a,diag):
    result=V.summarize(a,diag)
    for h in ('15','30'):
        if h in result:
            result[h]['primary_transitions'][NAME]=metric(a,int(h))
            result[h]['qb_detail']=qb_detail(a,int(h))
            result[h]['group_band_stock']=group_band_stock(a,int(h))
    return result
def declare(dll_sha,proof_sha):
    assert V.sha(PROTO)==PROTOSHA
    spec=json.loads(PROTO.read_text());assert spec['primary_transition']==NAME and spec['min_effect_pp']==3
    folder=ROOT/f'Trial{CAL}';dll=folder/'OfflineModel.dll';proof=folder/'Evidence.json'
    assert V.sha(dll)==dll_sha.lower() and V.sha(proof)==proof_sha.lower()
    e=json.loads(proof.read_text())
    corroboration=folder/'ComparativeEvidence.json';corroboration_sha='ff9a998d5f3eb5d1790cbd3cc1c3634bcb7ecfca0316e962ead605a225a7100f'
    assert V.sha(corroboration)==corroboration_sha
    tests=json.loads(corroboration.read_text());assert {q['trial'] for q in tests}=={55,65}
    for q in tests:
        assert q['primary_transition']==NAME and q['measured_effect_pp']>=spec['min_effect_pp'] and q['candidate_ge65']>=q['parent_ge65']
        assert all(q['candidate_ge'+str(t)]<=q['parent_ge'+str(t)] for t in (75,85,90))
        assert q['all_outside_eligibility_match'] and q['unaffected_positions_verified'] and q['all_other_positions_match'] and q['baseline_mismatches']==0
    assert e['parent_sha256'].lower()==V.sha(V.P/'OfflineModel.dll') and e['candidate_sha256'].lower()==dll_sha.lower() and e['primary_transition']==NAME and int(e['eligible_n'])==361
    if float(e['measured_effect_pp'])<spec['min_effect_pp']:
        raise ValueError('Direct effect below frozen minimum: do not screen')
    h={'primary_transition':NAME,'direction':'increase','min_effect_pp':spec['min_effect_pp'],'rationale':spec['rationale'],
       'candidate_sha256':dll_sha.lower(),'compiled_effect_evidence':str(proof),'evidence_sha256':proof_sha.lower(),'compiled_effect_measured':True,
       'corroboration_sha256':corroboration_sha,'preregistration_sha256':PROTOSHA,'bank_master_seed':SEED,'market_policy':'fa768','paths':12,'adaptive_followup':True}
    hfile=folder/'AdaptiveScreenHypothesis.json'
    if hfile.exists():assert json.loads(hfile.read_text())==h
    else:S.atomic(hfile,h)
    args=SimpleNamespace(hypothesis=hfile,hypothesis_sha=V.sha(hfile),candidate_library=dll,candidate_cal=CAL,candidate_sha=dll_sha.lower())
    V.PRIMARY[NAME]=(IDS,0,25,None,None)
    try:h=V.verify_hypothesis(args)
    finally:del V.PRIMARY[NAME]
    return {'cal':CAL,'hypothesis':h,'args':vars(args)}
def initialize(d,parents):
    S.initialize({CAL:d});STATE.update(S.STATE);STATE['parents']=parents
def run_case(i):
    start=time.monotonic();s=V.seeds(SEED,'screen',i);cutoff=STATE['cutoff'];old=STATE['parents'][i];records=[];failures=[]
    try:
        supply,shape,choice,_=V.make_prospective(cutoff-1,s,'screen',cutoff,30)
        assert s==old['seeds'] and supply[2]==old['classes'] and [list(x) for x in choice]==old['market_shapes']
    except Exception as exc:return i,[],[{'path':i,'arm':65,'type':type(exc).__name__,'message':str(exc),'trace':traceback.format_exc()}],time.monotonic()-start
    for cal in (65,CAL):
        t=time.monotonic();diag=[];wd=[]
        try:
            cfg=SimpleNamespace(candidate_library=None,candidate_cal=None,candidate_sha=None) if cal==65 else SimpleNamespace(**STATE['declared'][CAL]['args'])
            V.verify_candidate(cfg,cal)
            a=L.simulate(-1,i+1,cal,False,archive_limit=cutoff,age_weight=1.,market_seed=s['market'],workload_seed=s['workload'],progression_seed=s['progression'],diagnostics=diag,workload_mode='calibrated_joint',draft_supply=supply,draft_pool_mode='absolute',persist_technical_age=True,seasons=30,market_schedule=shape,workload_diagnostics=wd,market_override=STATE['market'],restore_fa=True)
            audit=summarize(a,diag)
            if cal==65:
                # Validate exact earlier summaries, seed, supply and market,
                # excluding only the newly reconstructed transition metric.
                for h in ('15','30'):new=audit[h]['primary_transitions'].pop(NAME);audit[h]['_new_metric_temp']=new
                cmp=normalize(audit)
                for h in ('15','30'):
                    del cmp[h]['_new_metric_temp'];del cmp[h]['qb_detail'];del cmp[h]['group_band_stock']
                assert cmp==old['audit'],'Prior parent audited summaries differ; stop paired case'
                for h in ('15','30'):audit[h]['primary_transitions'][NAME]=audit[h].pop('_new_metric_temp')
            records.append({'path':i,'arm':cal,'seeds':s,'classes':supply[2],'market_shapes':choice,'workload_room_diagnostics':wd,'audit':audit,'elapsed_seconds':time.monotonic()-t,'prior_parent_exact':cal==65})
            print('COMPLETE_NONQB',i,cal,round(time.monotonic()-t,1),flush=True)
        except Exception as exc:
            failures.append({'path':i,'arm':cal,'type':type(exc).__name__,'message':str(exc),'trace':traceback.format_exc()});break
    return i,records,failures,time.monotonic()-start
def additional(records):
    by={(r['path'],r['arm']):r['audit'] for r in records};matched=[i for i in range(12) if (i,65) in by and (i,CAL) in by];out={}
    if not matched:return {'matched_paths':0,'passed':False}
    for h in ('15','30'):
        p=[by[i,65][h] for i in matched];c=[by[i,CAL][h] for i in matched]
        avg=lambda a,field:float(np.mean([field(z) for z in a]))
        low=lambda z:z['blocks'][-1]['bands'][3];bottom=lambda z:z['blocks'][-1]['bands'][2]
        stp=avg(p,low);stc=avg(c,low);e50=avg(c,bottom)-avg(p,bottom)
        hi={}
        for v in ('full','late'):
            fn=lambda z:sum((z['full'] if v=='full' else z['blocks'][-1])['bands'][8:])
            hi[v]=avg(c,fn)-avg(p,fn)
        nonqb=lambda z:z['group_band_stock']['non_QB']['late']['60-64']
        nonqb_p=avg(p,nonqb);nonqb_c=avg(c,nonqb)
        x65=lambda z:z['primary_transitions'][NAME]['ge65_rate_pp']
        secondary=avg(c,x65)-avg(p,x65)
        out[h]={'late60_64_parent':stp,'late60_64_candidate':stc,'late60_64_reduction_pp':stp-stc,'late60_64_inside_audit':2.94<=stc<=6.94,
          'late50_59_rise_pp':e50,'85plus_rise_pp':hi,'secondary65plus_effect_pp':secondary,'late_nonQB60_64_parent':nonqb_p,'late_nonQB60_64_candidate':nonqb_c,'late_nonQB60_64_reduction_pp':nonqb_p-nonqb_c,
          'passed':stp-stc>=.15 and stc>=2.94 and e50<=.25 and all(z<=.5 for z in hi.values()) and secondary>=0 and nonqb_c<nonqb_p}
    out['matched_paths']=len(matched);out['passed']=len(matched)==12 and all(out[h]['passed'] for h in ('15','30'))
    return out
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--prior',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--bridge-sha',required=True);p.add_argument('--evidence-sha',required=True);p.add_argument('--workers',type=int,default=6);p.add_argument('--reviewed-direct-evidence',action='store_true')
    args=p.parse_args();out=args.output.resolve();prior=args.prior.resolve()
    assert out.is_relative_to(M.ROOT) and prior.is_relative_to(M.ROOT) and not out.exists() and out.parent.exists() and 1<=args.workers<=6
    assert args.reviewed_direct_evidence,'Direct evidence spillover and guardrails must be reviewed before execution'
    pins,parents,prior_hashes,sources=A.load_prior(prior);d=declare(args.bridge_sha,args.evidence_sha)
    start=time.monotonic();records=[];failures=[];completed={}
    def save():
        meta={'mode':'screen','adaptive':True,'smoke':False,'paths_requested':12,'master_seed':SEED,'market_policy':'fa768','provenance':pins,'prior_parent_bank_shas':prior_hashes,
          'source_shas':sources,'lowtier_entry_sha256':V.sha(Path(__file__)),'hypothesis':d['hypothesis'],'arms':[65,CAL],'candidate':{'cal':CAL,'sha256':d['hypothesis']['candidate_sha256'],'library':str(d['args']['candidate_library'])},
          'scenario_scope':'Adaptive repeated bank; parents rerun and previous aggregates verified exactly; new primary added. Not independent finalist.','elapsed_seconds':time.monotonic()-start}
        V.PRIMARY[NAME]=(IDS,0,25,None,None)
        try:g=V.gates(records,meta,failures)
        finally:del V.PRIMARY[NAME]
        extra=additional(records)
        if str(CAL) in g:g[str(CAL)]['paired_9_of_12_signal']=g[str(CAL)]['paired_9_of_12_signal'] and extra['passed']
        S.atomic(out,{'meta':meta,'records':records,'failures':failures,'completed_paths':completed,'summary':V.metric_summary(records),'gate_diagnostics':g,'additional_stock_guardrails':extra})
    save()
    with cf.ProcessPoolExecutor(max_workers=args.workers,initializer=initialize,initargs=(d,parents)) as ex:
        futures={ex.submit(run_case,i):i for i in range(12)}
        for f in cf.as_completed(futures):
            i=futures[f]
            try:i,rr,ff,dur=f.result();records.extend(rr);failures.extend(ff);completed[str(i)]=round(dur,2)
            except Exception as exc:failures.append({'path':i,'arm':65,'type':type(exc).__name__,'message':str(exc),'trace':traceback.format_exc()})
            save();print('NONQB_PROGRESS',len(completed),len(records),len(failures),round(time.monotonic()-start,1),flush=True)
    assert len(records)==24 and not failures
if __name__=='__main__':main()
