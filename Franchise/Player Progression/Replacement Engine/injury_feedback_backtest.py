"""Chronological held-out native PINJ loss calibration and paired career sensitivity."""
import argparse,json
from pathlib import Path
import numpy as np
import feedback_league as L,career_backtest as B
M=L.M
def score(obs,pred):
    actual=obs[:,L.INJURY_DELTA];gp=obs[:,7];inj=obs[:,13]
    good=np.isfinite(actual)
    actual=actual[good];gp=gp[good];inj=inj[good];pred=pred[good];pos=obs[good,0]
    loss_pos=[abs(np.mean(pred[pos==p,0])-np.mean(actual[pos==p])) for p in np.unique(pos)]
    return dict(n=int(good.sum()),actual_mean=float(actual.mean()),predicted_mean=float(pred[:,0].mean()),
       actual_loss_rate=float(np.mean(actual<0)),predicted_loss_rate=float(pred[:,1].mean()),
       position_loss_bias_mae=float(np.mean(loss_pos)),loss_brier=float(np.mean((pred[:,1]-(actual<0))**2)),
       loss_mae=float(np.mean(np.abs(pred[:,0]-actual))),gp_mae=float(np.mean(np.abs(pred[:,2]-gp))),
       injury_brier=float(np.mean((pred[:,3]-inj)**2)))
def run():
    ap=argparse.ArgumentParser();ap.add_argument('--holds',type=int,nargs='+',default=[6,7,8]);ap.add_argument('--career',action='store_true');ap.add_argument('--output',type=Path,required=True);args=ap.parse_args()
    assert args.output.resolve().is_relative_to(M.ROOT)
    sources=[L.load_source(h)[1] for h in range(max(args.holds)+1)]
    result=dict(archive_summary=[],conditional=[],career=[])
    for h,d in enumerate(sources):
        a=d[:,L.INJURY_DELTA];valid=np.isfinite(a)
        assert np.all(a[valid]<=0), (h,a[valid].max())
        result['archive_summary'].append(dict(run=M.RUNS[h][0],rows=len(d),verified=int(valid.sum()),loss_count=int((a<0).sum()),points_lost=int(-np.nansum(a)),mean=float(np.nanmean(a))))
    for hold in args.holds:
        obs=sources[hold];train=np.concatenate(sources[:hold])
        assert np.all(train[:,16]<hold)
        pred_all={}
        for label,weight in [('joint',0.),('conditioned',.1)]:
            pools=L.AgePools(train,1.,weight);cache={};p=[]
            for z in obs:
                k=tuple(int(x) for x in z[[0,1,2,3,9]])+((int(z[L.DURABILITY]),) if weight else ())
                if k not in cache:
                    sample=pools[k];v=sample[:,7];valid=np.isfinite(v)
                    cache[k]=[float(np.mean(v[valid])) if valid.any() else 0.,float(np.mean(v[valid]<0)) if valid.any() else 0.,float(sample[:,3].mean()),float(sample[:,6].mean())]
                p.append(cache[k])
            pred=np.asarray(p);pred_all[label]=pred
            row={'hold':hold,'mode':label,**score(obs,pred)};result['conditional'].append(row);print('CONDITIONAL',row,flush=True)
        off=pred_all['joint'].copy();off[:,:2]=0
        row={'hold':hold,'mode':'off',**score(obs,off)};result['conditional'].append(row);print('CONDITIONAL',row,flush=True)
        args.output.write_text(json.dumps(result,indent=2))
    if args.career:
        h=max(args.holds);cal=M.RUNS[h][1];B.lib_for(cal)
        actual=sources[h]
        for mode in ('off','joint','conditioned'):
            diag=[];a=L.simulate(h,1101,cal,True,archive_limit=h,age_weight=1.,workload_mode='joint',injury_mode=mode,injury_diagnostics=diag)
            rows=np.vstack([np.column_stack([np.full(len(d['rows']),d['year']),d['rows']]) for d in diag])
            late=rows[rows[:,0]>=2036];obs=actual[actual[:,11]>=2036]
            row=dict(mode=mode,hold=h,late_opening_PINJ=float(late[:,5].mean()),late_actual_PINJ=float(obs[:,L.DURABILITY].mean()),late_loss_mean=float((late[:,6]-late[:,5]).mean()),late_actual_loss_mean=float(np.nanmean(obs[:,L.INJURY_DELTA])),late_PINJ_position_mae=float(np.mean([abs(late[late[:,2]==p,5].mean()-obs[obs[:,0]==p,L.DURABILITY].mean()) for p in np.unique(obs[:,0])])),late_90_95_99=L.audit_summary(a)[:3].tolist(),missing=sum(d['missing'] for d in diag))
            result['career'].append(row);print('CAREER',row,flush=True);args.output.write_text(json.dumps(result,indent=2))
if __name__=='__main__':run()
