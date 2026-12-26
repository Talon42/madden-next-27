"""One preregistered bounded adaptive follow-up on the existing 12-parent bank.
Trial68/69 new arms only, with exact parent/source/cache verification; never
treat reused scenarios as an independent finalist test.
"""
import os
for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[name]='1'
import argparse,concurrent.futures as cf,json,time,traceback
from pathlib import Path
from types import SimpleNamespace
import numpy as np
import prospective_screen_bank as S
V,M,L,F=S.V,S.M,S.L,S.F
ROOT=S.ROOT;SEED=S.BANK_SEED
PRIMARY={68:('DE_90-94_club_to_95plus_age_lt29',4.),69:('QB_90-94_club_retained_age29-31',20.)}
STATE={}
def load_prior(prior):
    m=json.loads(prior.read_text())
    assert m['record_count']==36 and not m['failure_count'] and len(m['completed_paths'])==12
    assert m['meta']['mode']=='screen' and not m['meta']['smoke'] and m['meta']['master_seed']==SEED
    assert m['meta']['market_policy']=='fa768' and m['meta']['paths_requested']==12
    files={'screen_bank':Path(S.__file__),'validation':Path(V.__file__),'feedback':Path(L.__file__),'market':Path(V.FM.__file__),'selector':Path(F.__file__),'supply':Path(V.DS.__file__)}
    assert {k:V.sha(v) for k,v in files.items()}==m['meta']['source_shas'],'Prior model/source changed; no parent reuse'
    pin=V.check_pins();assert pin==m['meta']['provenance'],'Prior training or parent hash changed'
    pairs=[prior.with_name(prior.stem+f'-Trial{cal}'+prior.suffix) for cal in (66,67)]
    sets=[]
    for path,cal in zip(pairs,(66,67)):
        q=json.loads(path.read_text())
        assert len(q['records'])==24 and not q['failures'] and not q['gate_diagnostics'][str(cal)]['paired_9_of_12_signal']
        assert q['meta']['source_shas']==m['meta']['source_shas'] and q['meta']['provenance']==pin
        sets.append({r['path']:r for r in q['records'] if r['arm']==65})
    assert sets[0]==sets[1] and set(sets[0])==set(range(12))
    assert all(r['seeds']==V.seeds(SEED,'screen',i) for i,r in sets[0].items())
    return pin,sets[0],{str(x):V.sha(x) for x in [prior,*pairs]},m['meta']['source_shas']
def declare(cal,bridge_sha,evidence_sha):
    path=ROOT/f'Trial{cal}';dll=path/'OfflineModel.dll';proof=path/'Evidence.json'
    assert bridge_sha and evidence_sha and V.sha(dll)==bridge_sha.lower() and V.sha(proof)==evidence_sha.lower()
    e=json.loads(proof.read_text());name,threshold=PRIMARY[cal]
    assert e['candidate_sha256'].lower()==bridge_sha.lower() and e['parent_sha256'].lower()==V.sha(V.P/'OfflineModel.dll')
    assert e['primary_transition']==name and int(e['eligible_n'])>0
    direct=float(e['measured_effect_pp'])
    if -direct<threshold:return None,{'arm':cal,'reason':'Direct compiled primary effect below predeclared minimum; no forecast run','effect_pp':direct,'minimum_reduction_pp':threshold,'evidence_sha256':evidence_sha}
    h={'primary_transition':name,'direction':'decrease','min_effect_pp':threshold,
       'rationale':'Inherited unchanged preregistered meaningful threshold; bounded adaptive eligibility narrowing after previous screen rejection.',
       'candidate_sha256':bridge_sha.lower(),'compiled_effect_evidence':str(proof),'evidence_sha256':evidence_sha.lower(),'compiled_effect_measured':True,
       'bank_master_seed':SEED,'market_policy':'fa768','paths':12,'adaptive_followup':True}
    hfile=path/'AdaptiveScreenHypothesis.json'
    if hfile.exists():assert json.loads(hfile.read_text())==h,'Existing declaration differs; refuse silent refreeze'
    else:S.atomic(hfile,h)
    args=SimpleNamespace(hypothesis=hfile,hypothesis_sha=V.sha(hfile),candidate_library=dll,candidate_cal=cal,candidate_sha=bridge_sha.lower())
    h=V.verify_hypothesis(args)
    return {'cal':cal,'hypothesis':h,'args':vars(args)},None
def initialize(declared,parents):
    S.initialize(declared);STATE.update(S.STATE);STATE['parents']=parents
def case(i):
    start=time.monotonic();cutoff=STATE['cutoff'];parent=STATE['parents'][i];s=V.seeds(SEED,'screen',i)
    records=[];failures=[]
    try:
        supply,shape,choice,_=V.make_prospective(cutoff-1,s,'screen',cutoff,30)
        assert s==parent['seeds'] and supply[2]==parent['classes'] and [list(x) for x in choice]==parent['market_shapes'],'Rebuilt path supply differs'
    except Exception as exc:return i,[],[{'path':i,'arm':cal,'type':type(exc).__name__,'message':str(exc),'trace':traceback.format_exc()} for cal in STATE['declared']],time.monotonic()-start
    for cal,d in STATE['declared'].items():
        t=time.monotonic();diag=[];wd=[]
        try:
            V.verify_candidate(SimpleNamespace(**d['args']),cal)
            a=L.simulate(-1,i+1,cal,False,archive_limit=cutoff,age_weight=1.,market_seed=s['market'],workload_seed=s['workload'],progression_seed=s['progression'],diagnostics=diag,workload_mode='calibrated_joint',draft_supply=supply,draft_pool_mode='absolute',persist_technical_age=True,seasons=30,market_schedule=shape,workload_diagnostics=wd,market_override=STATE['market'],restore_fa=True)
            rec={'path':i,'arm':cal,'seeds':s,'classes':supply[2],'market_shapes':choice,'workload_room_diagnostics':wd,'audit':V.summarize(a,diag),'elapsed_seconds':time.monotonic()-t}
            records.append(rec);print('COMPLETE_ADAPTIVE',i,cal,round(rec['elapsed_seconds'],1),flush=True)
        except Exception as exc:failures.append({'path':i,'arm':cal,'type':type(exc).__name__,'message':str(exc),'trace':traceback.format_exc(),'partial_pool':V.diagnostics_summary(diag)})
    return i,records,failures,time.monotonic()-start
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--prior',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--workers',type=int,default=6)
    for cal in (68,69):
        p.add_argument(f'--bridge{cal}-sha',required=True);p.add_argument(f'--evidence{cal}-sha',required=True)
    args=p.parse_args();out=args.output.resolve();prior=args.prior.resolve()
    assert out.is_relative_to(M.ROOT) and prior.is_relative_to(M.ROOT) and not out.exists() and out.parent.exists() and 1<=args.workers<=6
    pins,parents,prior_hashes,sources=load_prior(prior)
    declared={};skipped=[]
    for cal in PRIMARY:
        d,skip=declare(cal,getattr(args,f'bridge{cal}_sha'),getattr(args,f'evidence{cal}_sha'))
        if skip:skipped.append(skip)
        else:declared[cal]=d
    start=time.monotonic();records=list(parents.values());failures=[];completed={}
    def save():
        meta={'mode':'screen','adaptive':True,'smoke':False,'paths_requested':12,'master_seed':SEED,'market_policy':'fa768',
          'provenance':pins,'prior_parent_bank_shas':prior_hashes,'source_shas':sources,'adaptive_entry_sha256':V.sha(Path(__file__)),
          'scenario_scope':'Adaptive follow-up: exactly reused verified prior 12-parent scenario bank; new arms only. Not an independent finalist. No combined arm.',
          'elapsed_seconds':time.monotonic()-start}
        for cal,d in declared.items():
            mm={**meta,'arms':[65,cal],'hypothesis':d['hypothesis'],'candidate':{'cal':cal,'sha256':d['hypothesis']['candidate_sha256'],'library':str(d['args']['candidate_library'])}}
            rr=[r for r in records if r['arm'] in (65,cal)];ff=[r for r in failures if r['arm']==cal]
            S.atomic(out.with_name(out.stem+f'-Trial{cal}'+out.suffix),{'meta':mm,'records':rr,'failures':ff,'summary':V.metric_summary(rr),'gate_diagnostics':V.gates(rr,mm,ff)})
        S.atomic(out,{'meta':meta,'eligible_arms':list(declared),'skipped_arms':skipped,'completed_paths':completed,'parent_records':12,'new_record_count':len(records)-12,'failure_count':len(failures),'failures':failures})
    print('Eligible',list(declared),'skipped',skipped,flush=True);save()
    if not declared:return
    with cf.ProcessPoolExecutor(max_workers=args.workers,initializer=initialize,initargs=(declared,parents)) as e:
        futures={e.submit(case,i):i for i in range(12)}
        for f in cf.as_completed(futures):
            i=futures[f]
            try:i,rr,ff,dur=f.result();records.extend(rr);failures.extend(ff);completed[str(i)]=round(dur,2)
            except Exception as exc:failures.extend({'path':i,'arm':cal,'type':type(exc).__name__,'message':str(exc),'trace':traceback.format_exc()} for cal in declared)
            save();print('ADAPTIVE_PROGRESS',len(completed),len(records)-12,len(failures),round(time.monotonic()-start,1),flush=True)
    assert len(records)==12+12*len(declared) and not failures
if __name__=='__main__':main()
