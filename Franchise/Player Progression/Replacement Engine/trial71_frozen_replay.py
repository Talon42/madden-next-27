"""Frozen Trial71 diagnostic: observed Week1 entrants vs sampled supply, identical paired seeds.
Retains original opener, frozen market/workload training and sampled market shape.
No fitting to Trial71 and no draft-day/causal claims.
"""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[k]='1'
import argparse,collections as C,concurrent.futures as cf,json,time,traceback
from pathlib import Path
import numpy as np
from types import SimpleNamespace
import nonqb_lowtier_screen_bank as N
S,V,M,L,F=N.S,N.V,N.M,N.L,N.F
ROOT=N.ROOT;T=ROOT/'Trial71';BANK=ROOT/'Trial71-NonQBAdaptiveScreen.json'
ARCHIVE='Run-20261223-224500-Trial71-Fresh'
BRIDGE=T/'OfflineModel.dll';SHA='76ac2a7927a9e67c66dd3ab26fdc5d4336419586ffe6b45db1f4cfaa0aef7630'
G=N.GROUP
POS=[(name,ids) for name,ids,_ in L.AUDIT_GROUPS]+[('K',(19,)),('P',(20,))]
STATE={}
def records_supply(source,year):
    return source[(source[:,F.Y]==year)&(source[:,F.EXP]==0)&(source[:,F.GEN]==1)]
def supply_summary(z):
    d={}
    for g,ids in POS:
        q=z[np.isin(z[:,F.POS],ids)]
        d[g]={'n':len(q),'club':int((q[:,F.TG]<32).sum()),'mean_ovr':float(q[:,F.OV].mean()) if len(q) else None,'75+':int((q[:,F.OV]>=75).sum()),'80+':int((q[:,F.OV]>=80).sum()),'85+':int((q[:,F.OV]>=85).sum())}
    return {'total':len(z),'club':int((z[:,F.TG]<32).sum()),'drafted':int(((z[:,F.ROUND]>=1)&(z[:,F.ROUND]<=7)).sum()) if hasattr(F,'ROUND') else int(((z[:,20]>=1)&(z[:,20]<=7)).sum()),'groups':d}
def replace_supply(supply,real):
    old,poids,_=supply;opening=old[old[:,F.Y]==2026].copy()
    maxuid=int(opening[:,F.UID].max());pid0=max(10000,int(opening[:,F.PID].max())+1);poid0=max(10000,int(poids[opening[:,F.UID]].max())+1)
    uid0=maxuid+1;pids=poids[:uid0].copy();blocks=[opening]
    for yr in range(2027,2041):
        q=records_supply(real,yr).copy();q=q[np.argsort(q[:,F.UID],kind='stable')]
        u=np.arange(uid0,uid0+len(q),dtype=np.int32);uid0+=len(q)
        q[:,F.UID]=u;q[:,F.PID]=pid0+u;pids=np.r_[pids,poid0+u]
        blocks.append(q)
    return np.vstack(blocks),pids,{'scope':'exact selected observed entry rows, synthetic identities as original protocol'}
def transitions(a):
    # Club-to-club exact same grouped position. An exit can include FA or missing;
    # simulated output contains club rows only, so never infer retirement.
    result={}
    for scope,(lo,hi) in [('full',(2026,2039)),('late',(2035,2039))]:
        cells={}
        for yr in range(lo,hi+1):
            old=a[a[:,0]==yr];new=a[a[:,0]==yr+1]
            ids={int(x[1]):x for x in new}
            for x in old:
                ov=int(x[5]);pos=int(x[2]);age=int(x[3]);exp=int(x[4])
                if ov<85:continue
                g=next(name for name,pp in POS if pos in pp)
                band='85-89' if ov<90 else '90-94' if ov<95 else '95+'
                ag='<26' if age<26 else '26-28' if age<29 else '29-31' if age<32 else '32+'
                ex='0-3' if exp<4 else '4-7' if exp<8 else '8+'
                v=ids.get(int(x[1]));same=v is not None and G[int(v[2])]==G[pos]
                for k in [(g,band,'ALL','ALL'),(g,band,ag,'ALL'),(g,band,'ALL',ex),(g,band,ag,ex)]:
                    key='|'.join(k);d=cells.setdefault(key,[0,0,0,0,0]);d[0]+=1
                    if same:d[1]+=1;d[2]+=int(v[5]>=90);d[3]+=int(v[5]>=95)
                    else:d[4]+=1
        result[scope]=cells
    return result
def initialize():
    pins=V.check_pins();cut=V.register_hold();M.RUNS.append(('T71-REPLAY',71,ARCHIVE));r=len(M.RUNS)-1
    real,_,realids,seed=L.load_source(r)
    market=V.FM.fit(V.CACHE,cut)
    V.verify_candidate(SimpleNamespace(candidate_library=BRIDGE,candidate_cal=71,candidate_sha=SHA),71)
    j=json.loads(BANK.read_text());STATE.update(cut=cut,real=real,realids=realids,seed=seed,market=market,bank={x['path']:x for x in j['records'] if x['arm']==71})
def case(i):
    started=time.monotonic();s=V.seeds(S.BANK_SEED,'screen',i);old=STATE['bank'][i];cut=STATE['cut']
    supply,shape,choice,_=V.make_prospective(cut-1,s,'screen',cut,30)
    assert s==old['seeds'] and supply[2]==old['classes'] and [list(x) for x in choice]==old['market_shapes']
    # Keep exact same original source rows through 2040. Full-year outcomes must
    # reproduce before interpreting supply-only changes.
    orig=(supply[0][supply[0][:,F.Y]<=2040],supply[1],supply[2][:14])
    realized=replace_supply(orig,STATE['real']);out=[]
    for mode,ss in [('prospective',orig),('realized_supply_only',realized)]:
        diag=[];wd=[]
        a=L.simulate(-1,i+1,71,False,archive_limit=cut,age_weight=1.,market_seed=s['market'],workload_seed=s['workload'],progression_seed=s['progression'],diagnostics=diag,workload_mode='calibrated_joint',draft_supply=ss,draft_pool_mode='absolute',persist_technical_age=True,seasons=15,market_schedule=shape[:15],workload_diagnostics=wd,market_override=STATE['market'],restore_fa=True)
        audit=json.loads(json.dumps(N.summarize(a,diag),default=lambda o:o.tolist() if isinstance(o,(np.ndarray,np.generic)) else str(o),allow_nan=False))
        if mode=='prospective':
            assert audit['annual']==old['audit']['annual'][:15],f'Original annual path {i} differs'
            assert audit['15']==old['audit']['15'],f'Original 15-year audit {i} differs'
        out.append({'path':i,'mode':mode,'seeds':s,'audit':audit,'transitions':transitions(a),'entry_summary':[supply_summary(records_supply(ss[0],yr)) for yr in range(2027,2041)]})
    print('Pair complete',i,round(time.monotonic()-started,1),flush=True)
    return out
def provenance():
    p=V.check_pins();j=json.loads(BANK.read_text());assert V.sha(BRIDGE)==SHA
    current={n:V.sha(f) for n,f in [('screen_bank',Path(S.__file__)),('validation',Path(V.__file__)),('feedback',Path(L.__file__)),('market',Path(V.FM.__file__)),('selector',Path(F.__file__)),('supply',Path(V.DS.__file__))]}
    assert current==j['meta']['source_shas'],'Original protocol source drift'
    return {'training':p,'bank_sha256':V.sha(BANK),'bridge_sha256':SHA,'source_shas':current}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);p.add_argument('--workers',type=int,default=4);p.add_argument('--smoke',action='store_true');args=p.parse_args()
    o=args.output.resolve();assert o.is_relative_to(M.ROOT) and not o.exists() and o.parent.exists()
    prov=provenance();meta={'scope':'Diagnostic realized Week1 supply only, no actual market shape, no refit, original opener and all 12 scenario seeds unchanged. Model club exits not native FA/retirement. Selected Week1 entry cohorts only.','provenance':prov,'n':1 if args.smoke else 12}
    out=[];fails=[];start=time.monotonic()
    with cf.ProcessPoolExecutor(max_workers=min(meta['n'],args.workers),initializer=initialize) as e:
        fs={e.submit(case,i):i for i in range(meta['n'])}
        for f in cf.as_completed(fs):
            try:out.extend(f.result())
            except Exception as exc:fails.append({'path':fs[f],'message':repr(exc),'trace':traceback.format_exc()});print('ERROR',fails[-1],flush=True)
            S.atomic(o,{'meta':meta,'records':out,'failures':fails,'elapsed':time.monotonic()-start})
    assert len(out)==2*meta['n'] and not fails
if __name__=='__main__':main()
