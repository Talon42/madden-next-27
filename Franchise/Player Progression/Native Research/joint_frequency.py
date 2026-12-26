"""Research-only joint calibration of fixed per-position cutoffs and native payouts.
Parent SIM-018. RAT-02/03/04/05/07, PRG-03. No changes to loss cutoff, draft,
aging, scoring, stamina/return awards, neutral/loss awards or installed files.
Two independent historical donor profiles; paired current score sensitivity.
"""
import json, itertools
import numpy as np
import joint_candidate as C
J,F,R,E,A=C.J,C.F,C.R,C.E,C.A
SHARES=[(50,25,15,10),(60,22,12,6),(40,30,20,10),(30,35,20,15),
        (20,40,25,15),(10,40,30,20),(40,20,20,20),(60,15,10,15)]
# payout families: original, previous selected alternatives, and targeted scaling
# of the selected package [development, upper routine, upper high, elite high]
ARMS=['native','refined','robust',(.8,.6,.8,1.25),(.8,.4,.65,2.0),
      (1.25,.3,.75,1.6),(1.5,.2,.65,2.0),(.65,.25,.5,1.5),
      (1.4,.5,1.3,2.0),(1.15,.15,.45,2.8),(.5,.2,.4,.85)]
GROUPS=[g for g in range(17) if g!=2]
def fit(s,loss,target):
    options=np.arange(max(1,loss+1),min(256,max(int(s.max())+3,loss+4)))
    rates=np.array([np.mean(s>=t) for t in options])
    high=np.flatnonzero((rates>=target[3]/100)&(np.arange(len(rates))>=2))[-1]
    ix=np.array([(i,j,high) for i,j in itertools.combinations(range(high),2)])
    a=rates[ix];d=np.column_stack([1-a[:,0],a[:,0]-a[:,1],a[:,1]-a[:,2],a[:,2]])
    return options[ix[np.argmin(((d-np.array(target)/100)**2).sum(1))]]
def amounts(g,arm,B,refined,robust):
    if arm=='native':return B[g].copy()
    if arm=='refined':return refined[g].copy()
    if arm=='robust':return robust[g].copy()
    x=refined[g].copy();d,r,u,e=arm
    for q in range(6):
        for lev in range(3):
            factor=(e if lev==0 else r) if q==0 else (u if lev==0 else r) if q==1 else d
            for f in R.DEV.values():
                i=A[f]
                if f not in ('PSTA','PKRT') and x[q,lev,i]>0:x[q,lev,i]=min(15,int(np.floor(x[q,lev,i]*factor+.5)))
    return x
def main():
    base,evidence=C.fixed_cutoffs();T,B,Y=base
    refi=np.load(E/'FixedCutoffAwardRefined.npz')['awards'];rob=np.load(E/'FixedCutoffAwardRobust.npz')['awards']
    source=F.load('sim018');op,tr=J.load_data('sim018');w=C.window_scores('sim018')
    profiles=('retention','refined');prep={p:F.prepare_forecast(p) for p in profiles}
    ref=J.reference_group();rr=[r for a in ref.values() for r in a]
    rb=np.histogram([r['POVR'] for r in rr],J.OVR_BINS)[0]/len(rr)
    posref=np.array([sum(a['POVR']>=q and a['PPOS']==p for a in rr) for q in (90,95) for p in range(21)])
    opt={};settings={}
    for g in GROUPS:
        m=(w['group']==g)&(w['coverage']>=.5);s=w['score'][m]
        src=source[source[:,F.G]==g];o=op[op[:,3]==g];d0=tr[tr[:,3]==g]
        choices=[];vals=[];seen={}
        for i,sh in enumerate(SHARES):
            t=fit(s,int(T[g,:,:,0].max()),sh)
            for k,arm in enumerate(ARMS):
                a=amounts(g,arm,B,refi,rob);key=(tuple(t),a.tobytes())
                if key in seen:
                    choices.append((i,k,t.tolist(),a));vals.append(vals[seen[key]]);continue
                tc=T.copy();bc=B.copy();tc[g,:,:,1:]=t;bc[g]=a;cfg=tc,bc,Y
                v=[];lc=[]
                for prof,seed in zip(profiles,(0,1)):
                    r,_=F.forecast_profile('sim018',cfg,seed,prof,source_override=src,prepared=prep[prof])
                    v.append(C.stat(r));lc.append(C.local(r,ref[g],g))
                r=J.forecast(o,d0,cfg);v.append(C.stat(r));lc.append(C.local(r,ref[g],g))
                seen[key]=len(vals);choices.append((i,k,t.tolist(),a));vals.append((np.mean(lc),v))
        opt[g]=vals;settings[g]=choices
        print('group',g,'arms',len(vals),'unique',len(seen),'best',sorted([(round(v[0],2),choices[i][:2]) for i,v in enumerate(vals)])[:4],flush=True)
    def obj(sel):
        errors=[]
        for i in range(3):
            z=[opt[g][sel[g]][1][i] for g in GROUPS]
            count,n,mat,bins,pos=[sum(x[k] for x in z) for k in range(5)]
            sc=count.astype(float);sc[:,:3]*=1759/n[:,None]
            periods=np.array([sc[0],sc[1:5].mean(0),sc[5:10].mean(0),sc[10:].mean(0)])
            mt=(100*mat[:,1:]/mat[:,0,None]).mean(0)
            v=J.loss((periods,mt,sc[:,0].max(),None))+max(0,29-periods[-1,1])/3+max(0,periods[1,2]-5)/2
            v+=4*np.sum(abs(bins[10:].sum(0)/n[10:].sum()-rb))
            tol=np.maximum(1,posref*.3);v+=.25*np.sum(np.maximum(abs(pos[10:].mean(0)-posref)-tol,0)/tol)
            errors.append(v)
        return np.mean(errors)+.25*max(errors)+.075*sum(opt[g][sel[g]][0] for g in GROUPS)
    def solve(allowed,tries=3):
        allowed={g:[i for i,(s,k,*_) in enumerate(settings[g]) if allowed(s,k)] for g in GROUPS}
        best=None
        for init in range(tries):
            rng=np.random.default_rng(411+init)
            sel={g:min(allowed[g],key=lambda i:opt[g][i][0]) if init==0 else int(rng.choice(allowed[g])) for g in GROUPS}
            for _ in range(7):
                before=obj(sel)
                for g in GROUPS:
                    win=sel[g];v=obj(sel)
                    for i in allowed[g]:
                        sel[g]=i;s=obj(sel)
                        if s<v-1e-9:win=i;v=s
                    sel[g]=win
                if obj(sel)>=before-1e-8:break
            v=obj(sel)
            if best is None or v<best[0]:best=v,sel.copy()
        return best
    results={};configs={}
    for name,rule in [('fixed-refined',lambda s,k:s==0 and k==1),('example-only',lambda s,k:s==5 and k==1),
                      ('frequency-only',lambda s,k:k==1),('amount-only',lambda s,k:s==0),
                      *[(f'uniform-{i}',lambda s,k,i=i:s==i) for i in range(1,len(SHARES))],
                      ('mixed',lambda s,k:True)]:
        score,sel=solve(rule);tc=T.copy();bc=B.copy();groups={}
        for g in GROUPS:
            i,k,t,a=settings[g][sel[g]];tc[g,:,:,1:]=t;bc[g]=a
            scores=w['score'][(w['group']==g)&(w['coverage']>=.5)]
            groups[str(g)]={'target':SHARES[i],'cutoffs':t,'actual_sample':C.cutoff_distribution(scores,t),'payout':ARMS[k]}
        assert np.array_equal(tc[:,:,:,0],T[:,:,:,0]) and np.array_equal(tc[2],T[2])
        assert np.all(np.diff(tc,axis=-1)>0) and np.array_equal(bc[:,:,3:],B[:,:,3:]) and np.array_equal(bc[2],B[2])
        for f in ('PSTA','PKRT'):assert np.array_equal(bc[:,:,:,A[f]],B[:,:,:,A[f]])
        configs[name]=(tc,bc,Y);results[name]={'screen_objective':float(score),'groups':groups}
        print('SCREEN',name,round(score,3),flush=True)
    winners=['fixed-refined','example-only','frequency-only','amount-only','mixed',min((n for n in results if n.startswith('uniform')),key=lambda n:results[n]['screen_objective'])]
    for name in winners:
        cfg=configs[name];rows=[]
        for profile in profiles:
            for seed in (2,3,4):
                r,_=F.forecast_profile('sim018',cfg,seed,profile,prepared=prep[profile]);m=J.metrics(r)
                rows.append({'case':'historical','profile':profile,'seed':seed,'period':m[0].tolist(),'mature':m[1].tolist(),'peak':float(m[2]),'late':m[3].tolist(),'loss':J.loss(m)})
        r=J.forecast(op,tr,cfg);m=J.metrics(r)
        rows.append({'case':'paired','period':m[0].tolist(),'mature':m[1].tolist(),'peak':float(m[2]),'late':m[3].tolist(),'loss':J.loss(m)})
        counts=np.array([x['period'] for x in rows if x['case']=='historical']);p=np.mean(counts,0)
        print('VERIFY',name,'period',p.round(2).tolist(),'peak',round(np.mean([x['peak'] for x in rows[:-1]]),2),'loss',round(np.mean([x['loss'] for x in rows[:-1]]),2),'paired',rows[-1]['period'],flush=True)
        results[name]['evaluation']=rows
        np.savez_compressed(E/('JointFrequency-'+name+'.npz'),thresholds=cfg[0],awards=cfg[1],aging=cfg[2])
    (E/'JointFrequencyAwardEvaluation.json').write_text(json.dumps({'parent':evidence['pin'],'shares':SHARES,'payout_arms':ARMS,'results':results},indent=1),encoding='ascii')
def sensitivity():
    """Current-score donor environment (in-sample) and older rookie supply check."""
    _,tr=J.load_data('sim018')
    offsets=np.load(E/'Joint18FinalParameters.npz')['draft']
    results={}
    for name in ('fixed-refined','amount-only','uniform-2','mixed'):
        p=np.load(E/('JointFrequency-'+name+'.npz'));cfg=p['thresholds'],p['awards'],p['aging'];details=[]
        for profile in ('retention','refined'):
            p=F.prepare_forecast(profile);_,_,rook,contracts=p['context'];ctx=(tr,F.fine_donor_map(tr) if profile=='refined' else J.persistent_donor_map(tr),rook,contracts)
            for seed in (2,3,4):
                r,_=F.dynamic('sim018',p['train'],p['models'],p['roles'],cfg,seed,context=ctx,feature_fn=p['feature_fn'],donor_sampler=p['donor_sampler']);m=J.metrics(r)
                details.append(dict(case='current-score',profile=profile,seed=seed,period=m[0].tolist(),mature=m[1].tolist(),peak=float(m[2]),late=m[3].tolist(),loss=J.loss(m)))
                r,_=F.forecast_profile('holdout',cfg,seed,profile,draft=offsets,prepared=p);m=J.metrics(r)
                details.append(dict(case='older-entry',profile=profile,seed=seed,period=m[0].tolist(),mature=m[1].tolist(),peak=float(m[2]),late=m[3].tolist(),loss=J.loss(m)))
        for case in ('current-score','older-entry'):
            z=[d for d in details if d['case']==case]
            print(name,case,np.mean([d['period'] for d in z],0).round(2).tolist(),'peak',round(np.mean([d['peak'] for d in z]),2),'mature',np.mean([d['mature'] for d in z],0).round(2).tolist(),'loss',round(np.mean([d['loss'] for d in z]),2),flush=True)
        results[name]=details
    (E/'JointFrequencyAwardSensitivity.json').write_text(json.dumps(results,indent=1),encoding='ascii')

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument('stage',nargs='?',choices=('screen','sensitivity'),default='screen')
    (main if p.parse_args().stage=='screen' else sensitivity)()
