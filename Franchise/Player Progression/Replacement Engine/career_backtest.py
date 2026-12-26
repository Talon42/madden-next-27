"""Trial50 matched archive and optional age-aware donor validation.
All tested archive rows are excluded from market and workload fit.
Observed entrant supply, room counts and native game seed are conditional inputs.
"""
from pathlib import Path
import sys,json,ctypes as C,argparse,statistics as S,hashlib
import numpy as np
import feedback_league as L
M=L.M
def lib_for(cal):
    if cal in (70,71):
        pins={70:'3e2435bc264870ed66b85129fe879815787f9ffb6f87edacba409c1f77377c98',71:'76ac2a7927a9e67c66dd3ab26fdc5d4336419586ffe6b45db1f4cfaa0aef7630'}
        arm=M.FOLDER/f'Build Output/ReplacementProgressionTrial/Prospective Candidates/Trial{cal}/OfflineModel.dll'
        assert hashlib.sha256(arm.read_bytes()).hexdigest()==pins[cal], f'Pinned Trial{cal} offline bridge changed'
        L.lib=C.CDLL(str(arm))
    else:
        L.lib=M.lib65 if cal==65 else M.lib55 if cal==55 else M.lib54 if cal==54 else M.lib53 if cal==53 else M.lib52 if cal==52 else M.lib51 if cal==51 else M.lib50 if cal==50 else M.lib
    i=C.c_int;p=C.c_void_p;q=C.c_uint64
    for name,params in [('RP_Start',[p,p,p,i,i,q]),('RP_Book',[p,p,p,p,p,i,i,q,i,i,i]),('RP_AgeCal',[p,i,i,q,i,i])]:
        fn=getattr(L.lib,name);fn.argtypes=params;fn.restype=i
    assert L.lib.RP_StateSize()==216
def observed(h,roster):
    """Week1 roster and its season participants, not all season participants."""
    r=roster[roster[:,0]==h]
    return np.column_stack([r[:,1],np.arange(len(r)),r[:,2],r[:,3],r[:,4],r[:,5],np.ones(len(r)),r[:,6]])
def actual_mature(a):
    m=a[(a[:,6]==1)&(a[:,4]>=4)&(a[:,4]<=7)&(a[:,2]<19)]
    return [100*np.mean([np.mean(m[(m[:,0]-m[:,4])==y,5]>=t) for y in range(2027,2034) if np.any(m[:,0]-m[:,4]==y)]) for t in (80,85,90,95)]
def vet(a):
    return L.elite_age_summary(a)['QB']
def metrics(a,b):
    q=L.audit_summary(a);v=L.audit_summary(b)
    return dict(summ=q.round(3).tolist(),actual=v.round(3).tolist(),
        global_mae=float(np.abs(q[:3]-v[:3]).mean()),
        pos_mae=float(np.abs(q[4:18]-v[4:18]).mean()),
        band_mae=float(np.abs(q[18:]-v[18:]).mean()),
        participant_age_abs=float(abs(q[3]-v[3])),
        participant_age_scope="Week1 club participants only; not full PRG-04",
        qb_age_abs=float(abs(vet(a)['top_age']-vet(b)['top_age'])),
        qb_top=vet(a),qb_actual=vet(b),mature=np.round(actual_mature(a),3).tolist())
def conditional_backtest():
    """One-year calibration using actual prior-year data, not a career forecast."""
    F=M.F
    with np.load(M.FOLDER/'Replacement Engine/Evidence Data/modern-career-transitions.npz') as f:
        assert list(f['runs'])==[z[2] for z in M.RUNS]
        x=f['trans'];roster=f['roster']
    result=[]
    for h in range(len(M.RUNS)):
        train=x[x[:,M.RUN]!=h];test=x[x[:,M.RUN]==h]
        keep=train[:,F.NSTATE]==1
        y,yp,fa,played=M.participation_masks(test)
        ref=M.observed_participant_cohorts(test,roster[roster[:,0]==h])
        qb=(test[:,F.POS]==0)&(test[:,M.ENDAGE]>=30)&(test[:,M.AGED]>=80)
        de=np.isin(test[:,F.POS],[10,11,14])&(test[:,M.AGED]>=80)
        for mode in ('modern','interaction'):
            a=M.features(train,mode);b=M.features(test,mode)
            w=F.logistic(a,keep,8);wp=F.logistic(a[keep],train[keep,M.NPART]>0,8)
            q=F.probability(b,w);conditional=F.probability(b,wp);part=q*conditional
            vals=[np.mean((q-y)**2),np.mean((part-yp)**2)]
            for mask in (qb,de):
                vals.extend([np.mean((q[mask]-y[mask])**2),abs(np.mean(q[mask])-np.mean(y[mask]))])
            item={'hold':h,'mode':mode,'metrics':np.round(vals,6).tolist(),
                'participation_definition':'Joint Week1 club membership and regular-season GP>0',
                'conditional_club_participant_brier':float(np.mean((conditional[y]-yp[y])**2)),
                'legacy_mismatched_brier':float(np.mean((part-played)**2)),
                'observed_in_season_fa_participants':int(fa.sum()),
                'observed_participant_reference':ref}
            print('CONDITIONAL',M.RUNS[h][0],{k:v for k,v in item.items() if k!='observed_participant_reference'},flush=True)
            result.append(item)
    for mode in ('modern','interaction'):
        cases=[z for z in result if z['mode']==mode]
        print('CONDITIONAL MEAN',mode,np.mean([z['metrics'] for z in cases],axis=0).round(6).tolist(),
            'legacy mismatched participation Brier',round(S.mean(z['legacy_mismatched_brier'] for z in cases),6),
            'conditional club participant Brier',round(S.mean(z['conditional_club_participant_brier'] for z in cases),6),flush=True)
    return result
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--holds',type=int,nargs='+',default=list(range(len(M.RUNS)-1,max(-1,len(M.RUNS)-4),-1)))
    ap.add_argument('--seeds',type=int,nargs='+',default=[1101,1102])
    ap.add_argument('--output',type=Path,default=None)
    ap.add_argument('--prior-limit',type=int,default=len(M.RUNS)-1)
    ap.add_argument('--conditional',action='store_true',help='Eight-fold one-year retention and participation comparison')
    ap.add_argument('--variants',nargs='+',choices=['prior','updated','age-weight1','market','market-age'],default=['prior','updated','age-weight1'])
    args=ap.parse_args()
    if args.output and (not args.output.is_absolute() or not args.output.is_relative_to(M.ROOT)):ap.error('Output must remain under Madden 05.')
    if args.conditional:
        result=conditional_backtest()
        if args.output:args.output.write_text(json.dumps(result,indent=2))
        return
    if not 1<args.prior_limit<len(M.RUNS):ap.error('Prior cutoff must leave at least one newer archive.')
    if any(h>args.prior_limit or h<0 for h in args.holds):ap.error('Hold must be an older archive or the first newer archive.')
    with np.load(M.FOLDER/'Replacement Engine/Evidence Data/modern-career-transitions.npz') as f:
        assert list(f['runs'])==[z[2] for z in M.RUNS]
        roster=f['roster'];x=f['trans']
    results=[]
    for h in args.holds:
        cal=M.RUNS[h][1];lib_for(cal);obs=observed(h,roster)
        ref=M.observed_participant_cohorts(x[x[:,M.RUN]==h],roster[roster[:,0]==h])
        for mode,limit,weight,market in [('prior',args.prior_limit,0,'modern'),('updated',args.prior_limit+1,0,'modern'),('age-weight1',args.prior_limit+1,1.0,'modern'),('market',args.prior_limit+1,0,'interaction'),('market-age',args.prior_limit+1,1.0,'interaction')]:
            if mode not in args.variants:continue
            if h==args.prior_limit and mode=='updated':continue # same data as prior for latest holdout.
            for seed in args.seeds:
                print('START',h,mode,seed,flush=True)
                a=L.simulate(h,seed,cal,True,archive_limit=limit,age_weight=weight,market_mode=market)
                record={'hold':h,'cal':cal,'mode':mode,'seed':seed,**metrics(a,obs),'observed_participant_reference':ref}
                results.append(record)
                print('RESULT',json.dumps(record),flush=True)
                if args.output:
                    assert args.output.is_absolute() and args.output.is_relative_to(M.ROOT)
                    args.output.write_text(json.dumps(results,indent=2))
        L.model.cache_clear()
    for mode in sorted({z['mode'] for z in results}):
        cases=[z for z in results if z['mode']==mode and z['hold']!=args.prior_limit]
        print('MATCHED OLDER',mode,{k:round(S.mean(z[k] for z in cases),3) for k in ('global_mae','pos_mae','band_mae','participant_age_abs','qb_age_abs')} if cases else {},flush=True)
if __name__=='__main__':main()
