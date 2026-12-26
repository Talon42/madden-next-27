"""Targeted exceptional-award boosts, independent of award eligibility.
Parent: JointFrequency-uniform-2 (40/30/20/10). RAT-02/03/04/05/07/08, PRG-03.
Only positive high awards in 82-89 and 90+ buckets of underrepresented
position groups. Keep every other amount, cutoff, aging, draft and scoring fixed.
"""
import numpy as np,json,itertools
import joint_frequency as C
J,F,R,E,A=C.J,C.F,C.R,C.E,C.A
G=[0,1,4,5,6,7,8,10,11,13,14,15,16]
ARMS=list(itertools.product((1.,1.5,2.,3.,4.),(1.,1.5,2.,3.)))
def apply(b,g,arm):
    a=b.copy()
    for q,mult in zip((1,0),arm):
        for f in R.DEV.values():
            i=A[f]
            if f not in ('PSTA','PKRT') and a[g,q,0,i]>0:
                a[g,q,0,i]=min(15,int(np.floor(a[g,q,0,i]*mult+.5)))
    return a
def hist(r):
    return np.array([np.histogram(o,J.OVR_BINS)[0]*1759/len(o) for m,x,o in r])
def validate(cfg,p,case,seed,profile,ctx=None,draft=None):
    if case=='current':
        r,_=F.dynamic('sim018',p['train'],p['models'],p['roles'],cfg,seed,context=ctx,feature_fn=p['feature_fn'],donor_sampler=p['donor_sampler'])
    else:r,_=F.forecast_profile('holdout' if case=='older' else 'sim018',cfg,seed,profile,draft=draft,prepared=p)
    return r
def summary(r):
    m=J.metrics(r);b=hist(r)
    return dict(period=m[0].tolist(),mature=m[1].tolist(),peak=float(m[2]),late=m[3].tolist(),loss=J.loss(m),bins=[b[0].tolist(),b[1:5].mean(0).tolist(),b[5:10].mean(0).tolist(),b[10:].mean(0).tolist()],mean=[float(np.mean([np.mean(o) for _,_,o in sel])) for sel in (r[:1],r[1:5],r[5:10],r[10:])])
def main():
    p=np.load(E/'JointFrequency-uniform-2.npz');T,B,Y=p['thresholds'],p['awards'],p['aging'];base=(T,B,Y)
    source=F.load('sim018');op,tr=J.load_data('sim018');ref=J.reference_group();groups=C.GROUPS
    profiles=('retention','refined');preps={p:F.prepare_forecast(p) for p in profiles}
    choices={};metrics={}
    for g in groups:
        src=source[source[:,F.G]==g];o=op[op[:,3]==g];d=tr[tr[:,3]==g]
        opts=ARMS if g in G else [(1.,1.)]
        vals=[];used=[];seen=set()
        for arm in opts:
            b=apply(B,g,arm);key=b[g].tobytes()
            if key in seen:continue
            seen.add(key);used.append(arm);cfg=(T,b,Y);z=[]
            for prof,seed in zip(profiles,(0,1)):
                r,_=F.forecast_profile('sim018',cfg,seed,prof,source_override=src,prepared=preps[prof]);z.append(C.C.stat(r))
            r=J.forecast(o,d,cfg);z.append(C.C.stat(r))
            vals.append(z)
        choices[g]=used;metrics[g]=vals
        print('group',g,len(used),'late 90/95 baseline',np.mean([x[0][10:,:2].mean(0) for x in vals[0]],0).round(2).tolist(),flush=True)
    rr=[a for v in ref.values() for a in v]
    rb=np.histogram([a['POVR'] for a in rr],J.OVR_BINS)[0]/len(rr);posref=np.array([sum(a['POVR']>=q and a['PPOS']==p for a in rr) for q in (90,95) for p in range(21)])
    def objective(sel,early=1.):
        errs=[]
        for i in range(3):
            ss=[metrics[g][sel[g]][i] for g in groups]
            count,n,mat,bins,pos=[sum(x[k] for x in ss) for k in range(5)]
            sc=count.astype(float);sc[:,:3]*=1759/n[:,None]
            periods=np.array([sc[0],sc[1:5].mean(0),sc[5:10].mean(0),sc[10:].mean(0)])
            mt=(100*mat[:,1:]/mat[:,0,None]).mean(0)
            v=J.loss((periods,mt,sc[:,0].max(),None))
            # Explicit charge for adding to the inherited peak and 99 excess.
            v+=early*(max(0,sc[:,0].max()-168)/20+max(0,periods[1,0]-153)/30+max(0,periods[1,2]-5)/3)
            # Keep the late 95+ target and positional elite shortages visible.
            v+=max(0,29-periods[-1,1])/4+max(0,4-periods[-1,3])/2
            tol=np.maximum(1,posref*.3)
            v+=.35*np.sum(np.maximum(abs(pos[10:].mean(0)-posref)-tol,0)/tol)
            v+=4*np.sum(abs(bins[10:].sum(0)/n[10:].sum()-rb))
            errs.append(v)
        return float(np.mean(errs)+.25*max(errs))
    def solve(early):
        best=None
        for start in range(4):
            rng=np.random.default_rng(533+start);sel={g:(0 if start==0 else int(rng.integers(len(choices[g])))) for g in groups}
            for _ in range(6):
                before=objective(sel,early)
                for g in groups:
                    win=sel[g];v=objective(sel,early)
                    for k in range(len(choices[g])):
                        sel[g]=k;z=objective(sel,early)
                        if z<v-1e-9:win=k;v=z
                    sel[g]=win
                if objective(sel,early)>=before-1e-8:break
            v=objective(sel,early)
            if best is None or v<best[0]:best=v,sel.copy()
        return best
    outcomes={}
    for name,early in [('balanced',1.),('peak-guard',3.),('late-priority',0.)]:
        score,sel=solve(early);b=B.copy()
        for g in groups:b[g]=apply(B,g,choices[g][sel[g]])[g]
        assert np.array_equal(B[:,:,1:],b[:,:,1:]) and np.array_equal(B[:,2:],b[:,2:])
        assert np.all(b>=B)
        for f in ('PSTA','PKRT'):assert np.array_equal(b[:,:,:,A[f]],B[:,:,:,A[f]])
        for g in groups:
            if g not in G:assert np.array_equal(b[g],B[g])
        cfg=T,b,Y;selected={g:choices[g][sel[g]] for g in G}
        print('selected',name,round(score,3),selected,flush=True)
        z=[]
        for prof in profiles:
            prep=preps[prof];_,_,rook,contracts=prep['context']
            ctx=tr,(F.fine_donor_map(tr) if prof=='refined' else J.persistent_donor_map(tr)),rook,contracts
            for seed in (2,3,4):
                for case in ('historical','current','older'):
                    offsets=np.load(E/'Joint18FinalParameters.npz')['draft'] if case=='older' else None
                    r=validate(cfg,prep,case,seed,prof,ctx,offsets);v=summary(r);v.update(case=case,seed=seed,profile=prof);z.append(v)
        v=summary(J.forecast(op,tr,cfg));v['case']='paired';z.append(v)
        for case in ('historical','current','older','paired'):
            zz=[v for v in z if v['case']==case]
            print(name,case,'period',np.mean([v['period'] for v in zz],0).round(2).tolist(),'peak',round(np.mean([v['peak'] for v in zz]),1),'mature',np.mean([v['mature'] for v in zz],0).round(2).tolist(),'loss',round(np.mean([v['loss'] for v in zz]),2),'late',np.mean([v['late'] for v in zz],0).round(2).tolist(),flush=True)
        outcomes[name]={'selected':selected,'score':score,'fields':int(np.sum(B!=b)),'results':z}
        np.savez_compressed(E/('TargetedHighAward-'+name+'.npz'),thresholds=T,awards=b,aging=Y)
    (E/'TargetedHighAwardEvaluation.json').write_text(json.dumps(outcomes,indent=1),encoding='ascii')
if __name__=='__main__':main()
