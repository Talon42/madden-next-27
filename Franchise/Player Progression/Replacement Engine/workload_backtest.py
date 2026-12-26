"""Paired, archive-isolated workload/room backtests; no native gameplay writes."""
import argparse,json
from pathlib import Path
import numpy as np
import feedback_league as L
import career_backtest as B
import selection_validation as V
from workload_feedback import WorkloadPersistence,QBRooms,OUT

def unit():
    # Two synthetic archives reuse the same player and team identifiers.
    d=np.zeros((8,19));d[:,0]=0;d[:,1]=np.tile([0,1],4)
    d[:,2]=np.tile([83,72],4);d[:,3]=1;d[:,4]=np.tile([4.,.5],4)
    d[:,5]=np.tile([1.,.2],4);d[:,6]=4;d[:,7]=np.tile([17,2],4)
    d[:,8]=np.tile([15,2],4);d[:,9]=np.repeat([25,26,25,26],2)
    d[:,10]=np.tile([0,1],4);d[:,11]=np.repeat([2026,2027,2026,2027],2)
    d[:,15]=0;d[:,16]=np.repeat([0,0,1,1],2);d[:,17]=np.tile([60,85],4);d[:,18]=np.tile([-2,0],4)
    p=WorkloadPersistence(d);assert p.back=={2:0,3:1,6:4,7:5}
    q=QBRooms(p);assert len(q.groups[2])==4
    z=q.pick([80,73],[25,26],None,.5)
    assert d[z,8].sum()==17 and np.array_equal(d[z][:,OUT][:,7],[-2,0])
    assert p.prior(3,4,0,{3:(2,0,[1,2,3])}) is None
    assert p.prior(3,4,1,{3:(3,0,[1,2,3])}) is None
    assert p.prior(3,4,0,{3:(3,0,[1,2,3])})==[1,2,3]
    V.unit_tests();print('WORKLOAD UNIT PASS',flush=True)

def assignment_check(trans):
    """Conditional veteran QB destination diagnostic, not a new signing rule.
    Observed veteran arrival slots and returning QBs define the alternatives;
    an entire archive is held out. Unknown offer timing and budget are omitted.
    """
    F=L.F;M=L.M
    qb=trans[(trans[:,F.POS]==0)&(trans[:,F.NSTATE]==1)]
    def feat(ov,age,best):
        gap=np.clip(ov-best,-25,25)/10;elite=ov>=80;young=age<30
        return np.column_stack([gap,gap*elite,gap*elite*young,ov>=best,
            (ov>=best)*elite,(ov>=best)*elite*young,best==0])
    ex=[]
    for h in range(len(M.RUNS)):
        for yr in range(2027,2041):
            a=qb[(qb[:,M.RUN]==h)&(qb[:,M.Y2]==yr)]
            same=a[(a[:,M.ENDTEAM]==a[:,M.NTEAM])&(a[:,M.ENDTEAM]<32)]
            best={int(t):max(same[same[:,M.NTEAM]==t,M.AGED]) for t in np.unique(same[:,M.NTEAM])}
            moved=a[a[:,M.ENDTEAM]!=a[:,M.NTEAM]]
            if len(moved)<2:continue
            team=moved[:,M.NTEAM];v=np.array([best.get(int(t),0) for t in team])
            for j,z in enumerate(moved):ex.append((h,feat(z[M.AGED],z[M.NAGE],v),j,team))
    def fit(rows):
        w=np.zeros(7)
        for _ in range(20):
            g=-5*w;H=np.eye(7)*5
            for _,a,j,_ in rows:
                y=a@w;y=np.exp(y-y.max());p=y/y.sum();mu=p@a
                g+=a[j]-mu;H+=(a-mu).T@((a-mu)*p[:,None])
            d=np.linalg.solve(H,g);w+=d
            if max(abs(d))<1e-6:break
        return w
    out=[]
    for h in range(len(M.RUNS)):
        w=fit([z for z in ex if z[0]!=h]);vals=[]
        for _,a,j,t in [z for z in ex if z[0]==h]:
            y=a@w;y=np.exp(y-y.max());p=y/y.sum()
            vals.append([-np.log(p[t==t[j]].sum()),-np.log(np.mean(t==t[j]))])
        fitloss,base=np.mean(vals,0)
        out.append({'hold':h,'n':len(vals),'fit_nll':float(fitloss),'random_nll':float(base),'weights':w.tolist()})
    return out

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--holds',nargs='+',type=int,default=[7,6,5])
    ap.add_argument('--seeds',nargs='+',type=int,default=[1101,1102])
    ap.add_argument('--modes',nargs='+',default=['independent','persistent','qb_rooms','joint'])
    ap.add_argument('--age-weight',type=float,default=0.)
    ap.add_argument('--output',required=True,type=Path)
    ap.add_argument('--assignment-only',action='store_true')
    args=ap.parse_args()
    assert args.output.is_absolute() and args.output.is_relative_to(L.M.ROOT)
    unit()
    with np.load(L.M.FOLDER/'Replacement Engine/Evidence Data/modern-career-transitions.npz') as f:
        if args.assignment_only:
            result=assignment_check(f['trans']);args.output.write_text(json.dumps(result,indent=2));print(json.dumps(result));return
        roster=f['roster']
    results=[]
    for h in args.holds:
        cal=L.RUNS[h][1];B.lib_for(cal);obs=B.observed(h,roster)
        p,q=L.workload_model(h)
        print('TRAIN',h,len(p.d),'linked',len(p.back),'QBROOMS',{k:len(v) for k,v in q.groups.items()},'correlations',p.correlation(),flush=True)
        # Verify whole archive is excluded, and use same draws for each arm.
        assert h not in set(p.d[:,16])
        for seed in args.seeds:
            for mode in args.modes:
                details=[]
                a=L.simulate(h,seed,cal,True,workload_mode=mode,workload_diagnostics=details,age_weight=args.age_weight)
                r={'hold':h,'seed':seed,'mode':mode,'weight':args.age_weight,'qb_joint_rooms':sum(z[1] for z in details),'qb_fallback_rooms':sum(z[2] for z in details),**B.metrics(a,obs)}
                results.append(r);args.output.write_text(json.dumps(results,indent=2));print('RESULT',h,seed,mode,r['global_mae'],r['pos_mae'],r['band_mae'],r['qb_age_abs'],flush=True)
        L.model.cache_clear();L.workload_model.cache_clear()
if __name__=='__main__':main()
