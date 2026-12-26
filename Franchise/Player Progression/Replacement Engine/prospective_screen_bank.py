"""Shared 12-pair DE66 / QB67 exploratory scenario bank, offline only.
Reuses one exact parent per scenario; independently gates each declared arm.
"""
import os
# Prevent stacked BLAS thread pools on the user's desktop.
for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[name]='1'
import argparse, concurrent.futures as cf, hashlib, json, time, traceback
from pathlib import Path
from types import SimpleNamespace
import numpy as np
import prospective_validation as V

M,F,L=V.M,V.F,V.L
ROOT=V.P.parent/'Prospective Candidates'
EXPECTED={66:('DE_90-94_club_to_95plus_age_lt29',4.,'953d9e81d5336513a550f58f24a8b38ab14009db593aa96169c3d1a976a1a912'),
67:('QB_90-94_club_retained_age29-31',20.,'a14ff8a2b2bb5b1ab338728f4baf86268b06c2a914701677abfbaf8084ae1025')}
BANK_SEED=20261223
STATE={}
def atomic(path,obj):
    tmp=path.with_suffix(path.suffix+'.pending')
    tmp.write_text(json.dumps(obj,indent=1,allow_nan=False,default=lambda o:o.tolist() if isinstance(o,(np.ndarray,np.generic)) else str(o)))
    tmp.replace(path)
def declare(cal):
    name,threshold,expected=EXPECTED[cal]
    path=ROOT/f'Trial{cal}';dll=path/'OfflineModel.dll';proof=path/'Evidence.json'
    assert V.sha(dll)==expected and proof.is_file()
    hfile=path/'ScreenHypothesis.json'
    h={'primary_transition':name,'direction':'decrease','min_effect_pp':threshold,
       'rationale':'DE: one crossing among observed 21 late opportunities is 4.76pp; choose 4pp (about one) before predictions.' if cal==66 else 'QB: one retained elite loss among observed five late opportunities is 20pp; choose that minimum before predictions.',
       'candidate_sha256':expected,'compiled_effect_evidence':str(proof),'evidence_sha256':V.sha(proof),'compiled_effect_measured':True,
       'bank_master_seed':BANK_SEED,'market_policy':'fa768','paths':12}
    if hfile.exists():assert json.loads(hfile.read_text())==h,'Existing declaration differs; refuse silent refreeze'
    else:atomic(hfile,h)
    args=SimpleNamespace(hypothesis=hfile,hypothesis_sha=V.sha(hfile),candidate_library=dll,candidate_cal=cal,candidate_sha=expected)
    h=V.verify_hypothesis(args)
    return {'cal':cal,'hypothesis':h,'args':vars(args)}
def initialize(declared):
    p=V.check_pins();cutoff=V.register_hold()
    STATE.update(pins=p,cutoff=cutoff,market=V.FM.fit(V.CACHE,cutoff),declared=declared)
def run_case(i):
    start=time.monotonic();s=V.seeds(BANK_SEED,'screen',i);cutoff=STATE['cutoff'];records=[];failures=[]
    try:supply,shape,choice,deltas=V.make_prospective(cutoff-1,s,'screen',cutoff,30)
    except Exception as exc:return i,records,[{'path':i,'arm':65,'type':type(exc).__name__,'message':str(exc),'trace':traceback.format_exc()}],time.monotonic()-start
    for cal in (65,*STATE['declared']):
        t=time.monotonic();diag=[];wd=[]
        try:
            args=SimpleNamespace(candidate_library=None,candidate_cal=None,candidate_sha=None) if cal==65 else SimpleNamespace(**STATE['declared'][cal]['args'])
            V.verify_candidate(args,cal)
            a=L.simulate(-1,i+1,cal,False,archive_limit=cutoff,age_weight=1.,market_seed=s['market'],workload_seed=s['workload'],progression_seed=s['progression'],diagnostics=diag,workload_mode='calibrated_joint',draft_supply=supply,draft_pool_mode='absolute',persist_technical_age=True,seasons=30,market_schedule=shape,workload_diagnostics=wd,market_override=STATE['market'],restore_fa=True)
            rec={'path':i,'arm':cal,'seeds':s,'classes':supply[2],'market_shapes':choice,'workload_room_diagnostics':wd,'audit':V.summarize(a,diag),'elapsed_seconds':time.monotonic()-t}
            records.append(rec)
            print('COMPLETE_ARM',i,cal,round(rec['elapsed_seconds'],1),flush=True)
        except Exception as exc:
            failures.append({'path':i,'arm':cal,'type':type(exc).__name__,'message':str(exc),'trace':traceback.format_exc(),'partial_pool':V.diagnostics_summary(diag)})
            print('FAIL_ARM',i,cal,repr(exc),flush=True)
    return i,records,failures,time.monotonic()-start
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--workers',type=int,default=6);p.add_argument('--output',type=Path,required=True);p.add_argument('--smoke',action='store_true');args=p.parse_args()
    out=args.output.resolve();assert out.is_relative_to(M.ROOT) and not out.exists() and out.parent.exists()
    assert 1<=args.workers<=6
    pins=V.check_pins();declared={cal:declare(cal) for cal in EXPECTED}
    start=time.monotonic();records=[];failures=[];completed={}
    sources={name:V.sha(path) for name,path in [('screen_bank',Path(__file__)),('validation',Path(V.__file__)),('feedback',Path(L.__file__)),('market',Path(V.FM.__file__)),('selector',Path(F.__file__)),('supply',Path(V.DS.__file__))]}
    n=1 if args.smoke else 12
    def save():
        meta={'mode':'screen','smoke':args.smoke,'paths_requested':n,'master_seed':BANK_SEED,'market_policy':'fa768','provenance':pins,'scenario_scope':'Shared exact parent and independent candidate arms on calibrated absolute FA768 market; conditional archive supply, not game outcomes. No combined arm.','source_shas':sources,'elapsed_seconds':time.monotonic()-start}
        for cal,d in declared.items():
            mm={**meta,'arms':[65,cal],'hypothesis':d['hypothesis'],'candidate':{'cal':cal,'sha256':EXPECTED[cal][2],'library':str(d['args']['candidate_library'])}}
            rr=[r for r in records if r['arm'] in (65,cal)];ff=[r for r in failures if r['arm'] in (65,cal)]
            atomic(out.with_name(out.stem+f'-Trial{cal}'+out.suffix),{'meta':mm,'records':rr,'failures':ff,'summary':V.metric_summary(rr),'gate_diagnostics':V.gates(rr,mm,ff)})
        atomic(out,{'meta':meta,'completed_paths':completed,'record_count':len(records),'failure_count':len(failures),'failures':failures})
    print('Frozen candidate declarations:',[(k,v['hypothesis']['hypothesis_sha256']) for k,v in declared.items()],flush=True)
    save()
    with cf.ProcessPoolExecutor(max_workers=min(args.workers,n),initializer=initialize,initargs=(declared,)) as executor:
        future={executor.submit(run_case,i):i for i in range(n)}
        for f in cf.as_completed(future):
            i=future[f]
            try:i,rr,ff,duration=f.result();records.extend(rr);failures.extend(ff);completed[str(i)]=round(duration,2)
            except Exception as exc:failures.append({'path':i,'arm':65,'type':type(exc).__name__,'message':str(exc),'trace':traceback.format_exc()})
            save();print('BANK_PROGRESS',len(completed),n,len(records),len(failures),round(time.monotonic()-start,1),flush=True)
    assert len(records)==3*n and not failures, 'Incomplete bank; outputs remain for review, no approval'
if __name__=='__main__':main()
