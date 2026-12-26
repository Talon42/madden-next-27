"""Validate prospective class variability, with no held-out future class inputs."""
import argparse,json
from pathlib import Path
from collections import Counter
import numpy as np
import feedback_league as L
import career_backtest as B
import draft_supply as D
F=L.F;M=L.M

def class_metrics(rows):
    z=rows[(rows[:,F.EXP]==0)&(rows[:,F.GEN]==1)]
    q=z[z[:,F.POS]==0];p=z[z[:,F.POS]<19]
    return np.r_[len(z),len(q),(q[:,F.OV]>=80).sum(),(p[:,F.OV]>=80).sum(),
        p[:,F.OV].mean(),q[:,F.OV].mean(),np.bincount(z[:,F.POS],minlength=21)]

def class_references(anchor,cal,allowed):
    actual=L.load_source(anchor)[0]
    observed={y:class_metrics(actual[actual[:,F.Y]==y]) for y in range(2027,2041)}
    pool={}
    for h in allowed:
        source=L.load_source(h)[0]
        for y in range(2027,2041):
            z=source[source[:,F.Y]==y]
            if cal>=50 and h in D.TEST8:z,_,_=D.qb_upper_map(z,F,L.J)
            pool[h,y]=class_metrics(z)
    return observed,pool

def variance_check(anchor,cal,mode,observed,pool,draws=1000):
    a=np.array(list(observed.values()))
    ids=sorted({h for h,_ in pool})
    m=np.asarray([[pool[z] for z in D.block_draw(ids,90000+i,mode)] for i in range(draws)])
    actual=a.mean(0);means=m.mean(1);ref=m.reshape(-1,m.shape[-1])
    limits=np.quantile(means,[.05,.5,.95],axis=0)
    # Quantiles are empirical scenario intervals conditional on archive library.
    return dict(actual_mean=actual.tolist(),actual_sd=a.std(0).tolist(),
        sampled_annual_mean=ref.mean(0).tolist(),sampled_annual_sd=ref.std(0).tolist(),
        path_mean_q05_q50_q95=limits.tolist(),actual_in_path_interval=((actual>=limits[0])&(actual<=limits[2])).tolist(),
        qb80_actual_classes_no=int((a[:,2]==0).sum()),qb80_sampled_classes_no=float(np.mean(ref[:,2]==0)),
        actual_qb80_total=int(a[:,2].sum()),sampled_qb80_total_quantiles=(limits[:,2]*14).tolist())

def unit():
    a=D.block_draw([2,3,4],12,'block3')
    assert a==D.block_draw([2,3,4],12,'block3') and a!=D.block_draw([2,3,4],13,'block3')
    assert all(h in [2,3,4] and 2027<=y<=2040 for h,y in a)
    assert all(a[i+1]==(a[i][0],a[i][1]+1) for i in range(13) if i%3!=2)
    assert D.block_draw([2],12,'whole')==[(2,yr) for yr in range(2027,2041)]
    assert D.compatible_sources(7,50)==[2,3,4,5,6]
    z=np.zeros((2,M.LEG),np.int32);z[:,F.EXP]=0;z[:,F.GEN]=1;z[:,F.POS]=[0,1]
    z[:,F.F:]=70;z[:,F.F+L.J.A['PAWR']]=70;z[:,F.F+L.J.A['PTHP']]=97;z[:,F.F+L.J.A['PTHA']]=85;z[:,F.OV]=70
    q,_,_=D.qb_upper_map(z,F,L.J)
    assert np.array_equal(q[1],z[1]) and q[0,F.F+L.J.A['PTHA']]>z[0,F.F+L.J.A['PTHA']]
    state={'pool_previous':[20,30,40],'pool_current':[22,26,50],'pool_low':[18,24,41],'pool_high':[25,40,47]}
    assert np.array_equal(D.delta_pool([19,29,40],[20,28,30],state),[21,28,47])
    assert 7 in D.compatible_sources(7,50,True) and 7 not in D.compatible_sources(7,50,False)
    print('DRAFT SUPPLY UNIT PASS',flush=True)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--holds',nargs='+',type=int,default=[7,6,5])
    ap.add_argument('--seeds',nargs='+',type=int,default=[1101,1102,1103,1104])
    ap.add_argument('--modes',nargs='+',default=['observed','block1','block3','whole'])
    ap.add_argument('--output',required=True,type=Path)
    ap.add_argument('--class-only',action='store_true')
    ap.add_argument('--pool-mode',choices=['absolute','delta'],default='absolute')
    args=ap.parse_args()
    assert args.output.is_absolute() and args.output.is_relative_to(M.ROOT)
    unit()
    with np.load(M.FOLDER/'Replacement Engine/Evidence Data/modern-career-transitions.npz') as f:roster=f['roster']
    result={'classes':[],'paths':[]}
    for h in args.holds:
        cal=L.RUNS[h][1];allowed=D.compatible_sources(h,cal)
        B.lib_for(cal);obs=B.observed(h,roster)
        observed,pool=class_references(h,cal,allowed)
        for mode in ['block1','block3','whole']:
            z=variance_check(h,cal,mode,observed,pool)
            result['classes'].append({'hold':h,'mode':mode,'pool_mode':args.pool_mode,'training':allowed,**z})
            print('CLASS',h,mode,'actual QB80',z['actual_qb80_total'],'scenario q05/median/q95',np.round(z['sampled_qb80_total_quantiles'],2),flush=True)
        args.output.write_text(json.dumps(result,indent=2))
        if args.class_only:continue
        # Same held-out calibration, paired market/workload/progression seeds,
        # independently drawn draft seed; no known archived replacement seed.
        for seed in args.seeds:
            for mode in args.modes:
                supply=None if mode=='observed' else D.make_supply(h,cal,seed+50000,mode,L)
                diag=[];room=[]
                try:
                    a=L.simulate(h,seed,cal,False,age_weight=0.,workload_mode='qb_rooms',
                        diagnostics=diag,workload_diagnostics=room,draft_supply=supply,draft_pool_mode=args.pool_mode)
                    r={'hold':h,'seed':seed,'draft_seed':seed+50000,'mode':mode,'pool_mode':args.pool_mode,'training':allowed,
                       'manifest':None if supply is None else supply[2],
                       'pool_shortfall':sum(z.get('pool_shortfall',0) for z in diag),
                       'forced_club':sum(z['forced_club'] for z in diag),
                       'forced_pool':sum(z['forced_pool'] for z in diag),
                       'rooms':sum(z[1] for z in room),'fallback':sum(z[2] for z in room),
                       **B.metrics(a,obs)}
                    print('PATH',h,seed,mode,'QB',r['summ'][4], 'QB age',r['qb_top']['top_age'],
                          'global',r['global_mae'],'shortfall',r['pool_shortfall'],flush=True)
                except ValueError as e:
                    r={'hold':h,'seed':seed,'mode':mode,'error':str(e)}
                    print('PATH FAIL',h,seed,mode,e,flush=True)
                result['paths'].append(r);args.output.write_text(json.dumps(result,indent=2))
        L.model.cache_clear();L.workload_model.cache_clear()
if __name__=='__main__':main()
