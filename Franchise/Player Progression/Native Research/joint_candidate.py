
"""SIM-018: native positional/career-stage calibration on roster-aware model.

Comparison baseline SIM-016. SIM-017 is an uninstalled comparison only.
Train retention on SIM-014; choose on two seeded SIM-016 paths, then
validate whole-league on fresh seeds and the SIM-013 archive. Do not change
base roster, audit, sim scoring, salary/cap, or native roster quotas.
"""
import argparse,json
import numpy as np
import joint_feedback as F
import joint_talent as J
R=J.R;E=J.E;A=J.A;K=J.K
P=J.POS
def native_arm(base,g,arm):
 s,t,e,u,gate,late,age,df=arm
 c=[x.copy() for x in base];T,B,Y=c
 for q in (0,1,2):
  for l in range(3):
   if q==0:factor=u if l==0 else e
   elif q==1:factor=t if l==0 else s
   else:factor=1. if l==0 else .5+.5*s
   for f in R.DEV.values():
    i=A[f]
    if f not in ('PSTA','PKRT') and B[g,q,l,i]>0:
     B[g,q,l,i]=min(15,int(np.floor(B[g,q,l,i]*factor+.5)))
 for ph in (0,1,2):
  shift=gate if ph<2 else late
  for q in (0,1):
   # Native performance cutoffs remain score-based; use phase-specific positive thresholds.
   for j in (1,2,3):
    n=shift if q==1 else (shift//2 if j<3 else shift)
    T[g,q,ph,j]=np.clip(T[g,q,ph,j]+n,T[g,q,ph,0]+1,255)
 if age and g<15:
  for q in (0,1):
   for x in range(8,18):
    for a in [A[f] for f in ('PSPD','PAGI','PACC','PSTR','PTHP','PJMP')]:
     if J.W[np.array(R.GROUP)==g,a].max()>0:Y[g,q,x,a]=max(80,Y[g,q,x,a]-age)
 return c
def choices():
 # Explicit tested family: ordinary awards, exceptional awards, age-phase eligibility.
 # Each tuple: 82-89 routine/top, 90+ routine/top, prime/late gate, veteran decline, draft translation.
 arms=[(1,1,1,1,0,0,0,1)]
 for s in (.15,.4,.75):
  for t,u in ((1,1),(1.35,1.5),(1.65,2.0)):
   for e,gate,late,age in ((.4,2,-2,0),(.7,5,-3,0),(.4,3,0,1)):
    arms.append((s,t,e,u,gate,late,age,1))
 # guardrails: modest draft adjustment for positions where reference entry is badly missed;
 # not a free degree of freedom on every arm.
 arms += [(s,t,e,u,gate,late,age,df) for s,t,e,u,gate,late,age,df in [
 (.5,1.25,.5,1.5,3,-3,0,.75),(.5,1.25,.5,1.5,3,-3,0,1.15),
 (.8,1.5,.5,1.5,5,-3,0,.75),(.8,1.5,.5,1.5,5,-3,0,1.15),
 (.25,1,.25,1.5,0,-3,0,1),(.25,1,.25,2,3,-3,0,1),
 (.5,1,.5,1.5,6,-5,0,1),(.7,1.25,.7,1.75,4,-4,0,1),
 (.25,.75,.25,1.0,0,-2,0,1),(.4,1.25,.4,1.25,0,-2,1,1),
 (.25,1.5,.4,2.25,3,-5,0,1),(.5,1.25,.4,2.25,3,-5,0,1),
 (.7,1.0,.4,1.75,3,-5,0,1),(.5,.75,.5,1.75,3,-5,0,1),
 (1.0,1.0,.5,1.5,8,-5,0,1),(.6,1.0,.5,1.25,6,-3,1,1)]]
 return arms
def stat(r):
 count=np.array([[sum(o>=t) for t in (90,95,99)]+[sum((m[:,2]==0)&(o>=90))] for m,x,o in r])
 n=np.array([len(o) for m,x,o in r])
 mat=np.zeros((7,5))
 for m,x,o in r:
  for yr in range(2027,2034):
   q=(m[:,9]==1)&(m[:,5]>=4)&(m[:,5]<=7)&(m[:,0]-m[:,5]==yr)
   mat[yr-2027]+=np.array([sum(q)]+[sum(q&(o>=t)) for t in (80,85,90,95)])
 bins=np.array([np.histogram(o,J.OVR_BINS)[0] for m,x,o in r])
 pos=np.array([[sum((m[:,2]==p)&(o>=t)) for t in (90,95) for p in range(21)] for m,x,o in r])
 return count,n,mat,bins,pos
def local(r,reference,g):
 # count and shape targets derived from the opening group; no new hard position quotas.
 v=J.group_cost(r,reference,g)
 st=stat(r);late=st[0][10:].mean(0);ref=np.array([a['POVR'] for a in reference])
 # avoid buying an early improvement by losing the late 95+ tail.
 v+=max(0,np.sum(ref>=95)-late[1])*.8
 return v
def select():
 train=F.load('train');models=F.fit_retention(train);roles=F.fit_roles(train);_,tr=J.load_data('train')
 ctx=(tr,J.persistent_donor_map(tr),F.fit_rookie(train),F.contract_proxies(train))
 source=F.load('holdout');base=J.arrays(J.cfg(J.RUNS['holdout'][1]));ref=J.reference_group()
 prev=np.load(E/'JointTalentCandidateParameters.npz');old=(prev['thresholds'],prev['awards'],prev['aging']);offset=prev['draft']
 prev2=np.load(E/'JointFeedbackCandidateParameters.npz');old2=(prev2['thresholds'],prev2['awards'],prev2['aging'])
 arms=choices();groups=[g for g in range(17) if ref[g]];opt={}
 for g in groups:
  src=source[source[:,F.G]==g];results=[]
  for i,arm in enumerate([*arms,'SIM017','feedback']):
   if arm=='SIM017':c=old;draft=offset
   elif arm=='feedback':c=old2;draft=offset
   else:
    c=native_arm(base,g,arm);draft=np.clip(np.rint(offset*arm[-1]),-12,12).astype(np.int16)
   try:
    vals=[];ls=[]
    # One group only. No fitted game logic changes or future identities.
    for seed in (0,1):
     r,_=F.dynamic('holdout',train,models,roles,c,seed,draft=draft,source_override=src,context=ctx)
     vals.append(stat(r));ls.append(local(r,ref[g],g))
    results.append((sum(ls)/2,i,vals))
   except ValueError:continue
  if not results:raise ValueError(f'no eligible options for group {g}')
  opt[g]=results
  print('group screen',g,len(results),'best',[(round(a,2),i) for a,i,_ in sorted(results,key=lambda x:x[0])[:3]],flush=True)
 allref=np.array([r['POVR'] for z in ref.values() for r in z]);rb=np.histogram(allref,J.OVR_BINS)[0]/len(allref)
 posref=np.array([sum(a['POVR']>=q and a['PPOS']==p for z in ref.values() for a in z) for q in (90,95) for p in range(21)])
 def obj(sel):
  v=0
  for seed in (0,1):
   stats=[opt[g][sel[g]][2][seed] for g in groups]
   count,n,mat,bins,pos=[sum(x[k] for x in stats) for k in range(5)]
   sc=count.astype(float);sc[:,:3]*=1759/n[:,None]
   periods=np.array([sc[0],sc[1:5].mean(0),sc[5:10].mean(0),sc[10:].mean(0)])
   mt=(100*mat[:,1:]/mat[:,0,None]).mean(0)
   v+=J.loss((periods,mt,sc[:,0].max(),None))
   lb=bins[10:].sum(0)/n[10:].sum()
   v+=4*np.sum(abs(lb-rb))+max(0,29-periods[-1,1])/3
   tol=np.maximum(1,posref*.3);v+=.20*np.sum(np.maximum(abs(pos[10:].mean(0)-posref)-tol,0)/tol)
  return v/2+.045*sum(opt[g][sel[g]][0] for g in groups)
 best=1e9;selected=None
 for init in range(3):
  sel={g:min(range(len(opt[g])),key=lambda i:opt[g][i][0]+np.random.default_rng(300+g+init).random(len(opt[g]))[i]*init*2) for g in groups}
  for sweep in range(6):
   before=obj(sel)
   for g in groups:
    win=obj(sel);w=sel[g]
    for i in range(len(opt[g])):
     sel[g]=i;s=obj(sel)
     if s<win:win=s;w=i
    sel[g]=w
   if obj(sel)>=before-1e-8:break
  value=obj(sel)
  if value<best:best=value;selected=sel.copy()
 chosen={g:[*arms,'SIM017','feedback'][opt[g][selected[g]][1]] for g in groups}
 print('selected',best,chosen,flush=True)
 c=[x.copy() for x in base];d=offset.copy()
 for g,arm in chosen.items():
  if arm=='SIM017':x=old
  elif arm=='feedback':x=old2
  else:x=native_arm(base,g,arm);d[g]=np.clip(np.rint(offset[g]*arm[-1]),-12,12)
  for k in range(3):c[k][g]=x[k][g]
 np.savez_compressed(E/'Joint18GroupParameters.npz',thresholds=c[0],awards=c[1],aging=c[2],draft=d)
 (E/'Joint18GroupSelection.json').write_text(json.dumps({'arms':chosen,'score':best},indent=1),encoding='ascii')
 return c,d
def evaluate(path='Joint18GroupParameters.npz'):
 p=np.load(E/path);c=[p['thresholds'],p['awards'],p['aging']];d=p['draft']
 train=F.load('train');models=F.fit_retention(train);roles=F.fit_roles(train);_,tr=J.load_data('train')
 ctx=(tr,J.persistent_donor_map(tr),F.fit_rookie(train),F.contract_proxies(train))
 ref=list(J.snapshot(J.REF)[0].values());results=[]
 for arm in ('holdout','confirm'):
  for seed in (2,3,4,5,6):
   r,counts=F.dynamic(arm,train,models,roles,c,seed,draft=d,context=ctx)
   J.print_metrics(arm+' seed '+str(seed),J.metrics(r))
   results.append((arm,seed,float(F.cost(r,ref)),[np.array(x).tolist() for x in stat(r)]))
   print('cost',results[-1][2],'forced',sum(a[3] for a in counts),flush=True)
 (E/'Joint18GroupEvaluation.json').write_text(json.dumps(results),encoding='ascii')
 return results

def elite_cutoff(base,train,percent,phase2,bonus,primegate):
 c=[x.copy() for x in base];T,B,Y=c
 for g in range(17):
  if g==2:continue
  for ph in range(3):
   x=train[(train[:,3]==g)&(train[:,8]>=90)&(train[:,6]==ph)&(train[:,7]==0)]
   if len(x)<15:x=train[(train[:,3]==g)&(train[:,8]>=90)&(train[:,7]==0)]
   if len(x)<15:continue
   rates=np.trunc((x[:,[14,17,20]]+x[:,[15,18,21]]*T[g,0,ph,0])/x[:,[16,19,22]]).ravel()
   # Fixed cutoff computed from observed training archive, not dynamic percentile quotas in game.
   pct=phase2 if ph==2 else percent
   top=max(int(T[g,0,ph,0])+3,int(np.ceil(np.percentile(rates,pct))))
   top=min(int(T[g,0,ph,3]),top)
   T[g,0,ph,3]=top
   T[g,0,ph,2]=min(int(T[g,0,ph,2]),top-1)
   T[g,0,ph,1]=min(int(T[g,0,ph,1]),int(T[g,0,ph,2])-1)
   if ph<2:
    T[g,1,ph,1:]=np.minimum(255,T[g,1,ph,1:]+primegate)
  # Only modest exceptional increases; ordinary and negative awards unchanged.
  if bonus:
   for f in R.DEV.values():
    if f not in ('PSTA','PKRT') and B[g,0,0,A[f]]>0:
     B[g,0,0,A[f]]=min(15,B[g,0,0,A[f]]+bonus)
 return c
def tail_sweep():
 p=np.load(E/'Joint18GroupParameters.npz');base=[p['thresholds'],p['awards'],p['aging']];d=p['draft']
 train=F.load('train');models=F.fit_retention(train);roles=F.fit_roles(train);_,tr=J.load_data('train');ctx=(tr,J.persistent_donor_map(tr),F.fit_rookie(train),F.contract_proxies(train));ref=list(J.snapshot(J.REF)[0].values())
 arms=[(100,100,0,0)]
 for pct,late in ((90,85),(93,80),(95,85),(90,90),(95,75),(85,85)):
  for bonus,gate in ((0,0),(1,0),(1,3)):
   arms.append((pct,late,bonus,gate))
 vals=[]
 for arm in arms:
  c=elite_cutoff(base,tr,*arm);out=[]
  for seed in (0,1):
   r,_=F.dynamic('holdout',train,models,roles,c,seed,draft=d,context=ctx);s=F.cost(r,ref);m=J.metrics(r);out.append((s,m))
  score=np.mean([s for s,m in out]);vals.append((float(score),arm));print('elite cutoffs',arm,round(float(score),2),'period',np.round(np.mean([m[0] for s,m in out],0),1).tolist(),flush=True)
 vals.sort();print('best elite tail',vals[:5],flush=True)
 chosen=vals[0][1];c=elite_cutoff(base,tr,*chosen)
 for arm in ('holdout','confirm'):
  for seed in (2,3,4,5,6):
   r,counts=F.dynamic(arm,train,models,roles,c,seed,draft=d,context=ctx)
   J.print_metrics('tail '+arm+' '+str(seed),J.metrics(r));print('cost',F.cost(r,ref),flush=True)
 np.savez_compressed(E/'Joint18TailParameters.npz',thresholds=c[0],awards=c[1],aging=c[2],draft=d)
 (E/'Joint18TailSelection.json').write_text(json.dumps({'chosen':chosen,'scores':vals},indent=1),encoding='ascii')
 return c,d


def group_tail():
 p=np.load(E/'Joint18GroupParameters.npz');base=[p['thresholds'],p['awards'],p['aging']];d=p['draft']
 train=F.load('train');models=F.fit_retention(train);roles=F.fit_roles(train);_,tr=J.load_data('train');ctx=(tr,J.persistent_donor_map(tr),F.fit_rookie(train),F.contract_proxies(train))
 source=F.load('holdout');ref=J.reference_group();groups=[g for g in range(17) if ref[g]]
 # Existing selected group arm or one of a small set of elite-only cutoff adjustments.
 arms=[None,(100,80,0,0),(100,70,0,0),(100,80,1,0),(100,70,1,0),
       (95,85,0,0),(93,80,0,0),(90,85,0,0),(95,80,1,0),(93,80,1,0),
       (95,80,1,3),(90,85,1,3),(95,75,0,0),(100,60,1,0)]
 configs=[base if a is None else elite_cutoff(base,tr,*a) for a in arms]
 opt={}
 for g in groups:
  src=source[source[:,F.G]==g];results=[]
  for i,c in enumerate(configs):
   try:
    vals=[];ls=[]
    for seed in (0,1):
     r,_=F.dynamic('holdout',train,models,roles,c,seed,draft=d,source_override=src,context=ctx)
     vals.append(stat(r));ls.append(local(r,ref[g],g))
    results.append((sum(ls)/2,i,vals))
   except ValueError:continue
  opt[g]=results
  print('tail group',g,[(round(a,2),i) for a,i,_ in sorted(results,key=lambda x:x[0])[:3]],flush=True)
 allref=np.array([r['POVR'] for z in ref.values() for r in z]);rb=np.histogram(allref,J.OVR_BINS)[0]/len(allref)
 posref=np.array([sum(a['POVR']>=q and a['PPOS']==p for z in ref.values() for a in z) for q in (90,95) for p in range(21)])
 def obj(sel):
  v=0
  for seed in (0,1):
   z=[opt[g][sel[g]][2][seed] for g in groups]
   count,n,mat,bins,pos=[sum(x[k] for x in z) for k in range(5)]
   sc=count.astype(float);sc[:,:3]*=1759/n[:,None]
   periods=np.array([sc[0],sc[1:5].mean(0),sc[5:10].mean(0),sc[10:].mean(0)])
   mt=(100*mat[:,1:]/mat[:,0,None]).mean(0)
   v+=J.loss((periods,mt,sc[:,0].max(),None))
   lb=bins[10:].sum(0)/n[10:].sum()
   v+=4*np.sum(abs(lb-rb))+max(0,29-periods[-1,1])/3
   tol=np.maximum(1,posref*.3);v+=.25*np.sum(np.maximum(abs(pos[10:].mean(0)-posref)-tol,0)/tol)
  return v/2+.045*sum(opt[g][sel[g]][0] for g in groups)
 best=1e9;selected=None
 for init in range(3):
  sel={g:min(range(len(opt[g])),key=lambda i:opt[g][i][0]+np.random.default_rng(300+g+init).random(len(opt[g]))[i]*init*2) for g in groups}
  for sweep in range(6):
   before=obj(sel)
   for g in groups:
    win=obj(sel);w=sel[g]
    for i in range(len(opt[g])):
     sel[g]=i;s=obj(sel)
     if s<win:win=s;w=i
    sel[g]=w
   if obj(sel)>=before-1e-8:break
  value=obj(sel)
  if value<best:best=value;selected=sel.copy()
 chosen={g:opt[g][selected[g]][1] for g in groups};print('group tail selected',best,{g:arms[i] for g,i in chosen.items()},flush=True)
 c=[x.copy() for x in base]
 for g,i in chosen.items():
  for k in range(3):c[k][g]=configs[i][k][g]
 np.savez_compressed(E/'Joint18GroupTailParameters.npz',thresholds=c[0],awards=c[1],aging=c[2],draft=d)
 (E/'Joint18GroupTailSelection.json').write_text(json.dumps({'chosen':{g:arms[i] for g,i in chosen.items()},'score':best},indent=1),encoding='ascii')
 for arm in ('holdout','confirm'):
  for seed in (2,3,4,5,6):
   r,counts=F.dynamic(arm,train,models,roles,c,seed,draft=d,context=ctx)
   J.print_metrics('group tail '+arm+' '+str(seed),J.metrics(r));print('cost',F.cost(r,list(a for z in ref.values() for a in z)),flush=True)
 return c,d


def entry_and_top(base,draft,train,pct,boost,gate):
 c=[x.copy() for x in base];d=draft.copy();T,B,Y=c
 # Underrepresented late offensive groups, with archived retained-rookie deficits
 # and unrealistically rare exceptional 82-89 performance thresholds.
 for g in (0,1,5,6,7):
  for ph in (0,1,2):
   x=train[(train[:,3]==g)&(train[:,8]>=82)&(train[:,8]<90)&(train[:,6]==ph)&(train[:,7]==0)]
   if len(x)<15:x=train[(train[:,3]==g)&(train[:,8]>=82)&(train[:,8]<90)&(train[:,7]==0)]
   if len(x)<10:continue
   rates=np.trunc((x[:,[14,17,20]]+x[:,[15,18,21]]*T[g,1,ph,0])/x[:,[16,19,22]]).ravel()
   # cap only the exceptional cutoff where needed; preserve threshold order.
   top=min(int(T[g,1,ph,3]),max(int(T[g,1,ph,0])+3,int(np.ceil(np.percentile(rates,pct+gate if ph<2 else pct)))))
   T[g,1,ph,3]=top;T[g,1,ph,2]=min(int(T[g,1,ph,2]),top-1);T[g,1,ph,1]=min(int(T[g,1,ph,1]),int(T[g,1,ph,2])-1)
 if boost:
  for g,fs in [(0,('PTHP','PTHA')),(1,('PCAR','PSPD')),(5,('PPBK','PRBK')),(6,('PPBK','PRBK'))]:
   for f in fs:d[g,A[f]]=np.clip(d[g,A[f]]+boost,-12,12)
 return c,d
def entry_sweep():
 p=np.load(E/'Joint18GroupTailParameters.npz');base=[p['thresholds'],p['awards'],p['aging']];d=p['draft']
 train=F.load('train');models=F.fit_retention(train);roles=F.fit_roles(train);_,tr=J.load_data('train');ctx=(tr,J.persistent_donor_map(tr),F.fit_rookie(train),F.contract_proxies(train));ref=list(J.snapshot(J.REF)[0].values())
 arms=[None,(90,0,5),(90,1,5),(90,2,5),(85,1,10),(90,1,0),(95,2,5),(95,1,5),(95,2,0),(85,0,10)]
 scores=[]
 for arm in arms:
  c,dd=(base,d) if arm is None else entry_and_top(base,d,tr,*arm);out=[]
  for seed in (0,1,7):
   r,_=F.dynamic('holdout',train,models,roles,c,seed,draft=dd,context=ctx);m=J.metrics(r)
   out.append((F.cost(r,ref),m))
  v=float(np.mean([s for s,m in out]));scores.append((v,arm));print('entry and top',arm,round(v,2),'period',np.round(np.mean([m[0] for s,m in out],0),1).tolist(),flush=True)
 scores.sort(key=lambda x:x[0]);best=scores[0][1];c,dd=(base,d) if best is None else entry_and_top(base,d,tr,*best)
 print('entry selection',best,scores[:4],flush=True)
 np.savez_compressed(E/'Joint18FinalParameters.npz',thresholds=c[0],awards=c[1],aging=c[2],draft=dd)
 (E/'Joint18FinalSelection.json').write_text(json.dumps({'arm':best,'scores':scores},indent=1),encoding='ascii')
 return c,dd

# Fixed per-position positive progression cutoffs, separate from OVR-dependent awards.
def window_scores(arm,config=None):
 _,a=J.load_data(arm)
 if config is None:config=J.arrays(J.cfg(J.RUNS[arm][1]))
 T,B,_=config;m=a[:,:10];x=a[:,J.START:J.OBS].copy();ov=m[:,8].copy()
 w=a[:,14:23].reshape(-1,3,3);scores=[];levels=[]
 for j in range(3):
  q=J.tier_np(ov);t=T[m[:,3],q,m[:,6]]
  s=np.trunc((w[:,j,0]+w[:,j,1]*t[:,0])/w[:,j,2]).astype(int)
  l=np.where(s>=t[:,3],0,np.where(s>=t[:,2],1,np.where(s>=t[:,1],2,np.where(s<t[:,0],4,3))))
  scores.append(s);levels.append(l)
  x=np.clip(x+B[m[:,3],q,l],0,99);ov=np.where(l==3,ov,J.overall_np(m[:,2],x))
 return dict(group=np.repeat(m[:,3],3),year=np.repeat(m[:,0],3),phase=np.repeat(m[:,6],3),
             window=np.tile(np.arange(3),len(m)),coverage=((w[:,:,2]-w[:,:,1])/w[:,:,2]).ravel(),
             score=np.stack(scores,1).ravel(),level=np.stack(levels,1).ravel())

def cutoff_fit(scores,loss_max):
 from itertools import combinations
 # Integer score ties cannot be randomly split by the existing native threshold table.
 # Minimize squared error of the four mutually exclusive award shares, not award magnitude.
 if not len(scores):raise ValueError('no qualifying score windows')
 options=np.arange(max(1,loss_max+1),min(256,max(int(scores.max())+3,loss_max+4)))
 rates=np.array([np.mean(scores>=t) for t in options])
 # Jacob prefers the closest achievable high share at or above 10%.
 eligible=np.flatnonzero((rates>=.10)&(np.arange(len(rates))>=2))
 if not len(eligible):raise ValueError('no distinct valid cutoffs meeting the high-tier floor')
 high=eligible[-1]
 ids=np.array([(i,j,high) for i,j in combinations(range(high),2)])
 a=rates[ids];d=np.column_stack([1-a[:,0],a[:,0]-a[:,1],a[:,1]-a[:,2],a[:,2]])
 return options[ids[np.argmin(((d-np.array([.50,.25,.15,.10]))**2).sum(1))]]

def cutoff_distribution(scores,t):
 if not len(scores):return None
 v=np.array([np.mean(scores>=k) for k in t])
 return (100*np.r_[1-v[0],v[0]-v[1],v[1]-v[2],v[2]]).round(2).tolist()

def fixed_cutoffs():
 # Fit only the current SIM-018 career (most directly relevant engine/talent mix).
 # Earlier archives are a drift check, not a claim of a universal performance distribution.
 current=window_scores('sim018')
 prior=[window_scores(a) for a in ('train','holdout','confirm')]
 old={k:np.concatenate([a[k] for a in prior]) for k in current}
 T,B,Y=J.arrays(J.cfg(J.RUNS['sim018'][1]));fixed=T.copy();rows=[]
 def select(d,g,cov=.5,mask=None):
  m=(d['group']==g)&(d['coverage']>=cov)
  if mask is not None:m&=mask
  return d['score'][m]
 for g in range(17):
  if g==2:continue # retired position, keep its unused native table rows intact
  s=select(current,g);loss=int(T[g,:,:,0].max())
  t=cutoff_fit(s,loss);fixed[g,:,:,1:]=t
  test=(current['year']-2026)%3==2
  th=cutoff_fit(select(current,g,.5,~test),loss)
  m=(current['group']==g)&(current['coverage']>=.5);lev=current['level'][m]
  rows.append(dict(group=g,positions=[J.POS[p] for p in range(21) if R.GROUP[p]==g],
   cutoffs=t.tolist(),eligible_windows=len(s),all_windows=int(np.sum(current['group']==g)),
   current=(100*np.array([np.mean((lev==3)|(lev==4)),np.mean(lev==2),np.mean(lev==1),np.mean(lev==0)])).round(2).tolist(),
   fitted=cutoff_distribution(s,t),heldout_cutoffs=th.tolist(),heldout=cutoff_distribution(select(current,g,.5,test),th),
   prior=cutoff_distribution(select(old,g),t),early=cutoff_distribution(select(current,g,.5,current['year']<=2030),t),
   middle=cutoff_distribution(select(current,g,.5,(current['year']>=2031)&(current['year']<=2035)),t),
   late=cutoff_distribution(select(current,g,.5,current['year']>=2036),t),
   by_window=[cutoff_distribution(select(current,g,.5,current['window']==w),t) for w in range(3)],
   by_career_phase=[cutoff_distribution(select(current,g,.5,current['phase']==ph),t) for ph in range(3)]))
 replay=window_scores('sim018',(fixed,B,Y))
 for row in rows:
  g=row['group'];t=row['cutoffs']
  row['replayed']=cutoff_distribution(select(replay,g),t)
  row['coverage75']=cutoff_distribution(select(replay,g,.75),t)
  row['all_player_windows']=cutoff_distribution(select(replay,g,0),t)
  assert row['replayed'][3]>=10.0, (g,row['replayed'])
  assert np.all(fixed[g,:,:,1:]==np.array(t))
 assert np.array_equal(fixed[:,:,:,0],T[:,:,:,0]) and np.array_equal(fixed[2],T[2])
 assert np.all(fixed[:,:,:,0]<fixed[:,:,:,1]) and np.all(np.diff(fixed[:,:,:,1:],axis=-1)>0)
 assert np.all((fixed>=0)&(fixed<=255))
 out=dict(parent=J.RUNS['sim018'][1],pin=J.PIN[J.RUNS['sim018'][1]],archive=J.RUNS['sim018'][0],
          target=[50,25,15,10],high_tier_policy='closest achievable rate at or above 10 percent',eligibility='at least half scheduled games have relevant stat rows (opportunity proxy, not snaps)',
          fit='all 15 SIM-018 seasons; five every-third seasons held out for separate sensitivity; prior three archives drift check',
          positive_fields_changed=int(np.sum(fixed!=T)),groups=rows)
 path=E/'FixedPositionalCutoffs.json';payload=json.dumps(out,indent=1,sort_keys=True)+'\n'
 if path.exists():
  previous=json.loads(path.read_text(encoding='ascii'))
  if previous!=out:
   # One explicit recalibration authorized after initial SIM-018 fit:
   # the earlier symmetric objective is superseded, and its values remain in history.
   if previous.get('parent')!=out['parent'] or previous.get('pin')!=out['pin'] or previous.get('positive_fields_changed')!=829 or 'high_tier_policy' in previous:
    raise ValueError('existing cutoff evidence differs; specify a deliberate recalibration')
   path.write_text(payload,encoding='ascii')
 else:path.write_text(payload,encoding='ascii')
 print('fixed cutoffs',out['positive_fields_changed'],'fields',sum(r['eligible_windows'] for r in rows),'qualified player windows')
 for row in rows:print(row['positions'],row['cutoffs'],row['replayed'],'holdout',row['heldout'],'prior',row['prior'])
 return (fixed,B,Y),out


# Progression-only search under the fixed performance thresholds.
def award_curve_arms():
 # Nominal uncapped OVR-equivalent positive awards, not direct OVR edits.
 # Each arm: developmental high, upper/development ratio, elite/upper ratio,
 # routine mid/high and low/high ratio. q0 elite low is always zero.
 arms=[(d,u,e,.40,.12) for d in (1.5,2.2,3.0,3.8) for u in (.55,.85) for e in (.35,.70,.95)]
 arms += [(d,u,e,mid,low) for d,u,e,mid,low in [
 (1.8,.75,.6,.65,.25),(2.5,.75,.6,.65,.25),(3.2,.75,.6,.65,.25),
 (2.2,.85,.8,.55,.22),(3.0,.85,.8,.55,.22),(3.8,.85,.8,.55,.22),
 (2.2,.65,.9,.25,.05),(3.0,.65,.9,.25,.05),(3.8,.65,.9,.25,.05),
 (2.8,1.0,1.0,.4,.12),(3.6,1.0,1.0,.4,.12),
 (4.5,.8,.8,.45,.15)]]
 return [None,*arms]

def nominal_weights(g):
 p=np.array([i for i in range(21) if R.GROUP[i]==g])
 return (J.W[p]/J.den[p,None]).mean(0)

def award_curve(base,g,arm):
 T,B,Y=base;out=B.copy()
 if arm is None:return (T,out,Y)
 d,u,e,mid,low,*shaping=arm
 high=np.array([d*u*e,d*u,d,d*1.10,d*1.20,d*1.25])
 weight=nominal_weights(g)
 editable=np.array([A[f] for f in R.DEV.values() if f not in ('PSTA','PKRT') and weight[A[f]]>0])
 # Use only native awarded skills for this group. Match relative high-package
 # emphasis across the existing six OVR bands; avoid inventing physical boosts.
 shape=np.maximum(B[g,:,0,:][:,editable],0).mean(0)
 assert len(editable) and np.sum(shape*weight[editable])>0
 wx=weight[editable];shape=shape/max(np.dot(shape,wx),1e-9)
 for q in range(6):
  if q==0:targets=(0.,high[q]*(shaping[1] if shaping else min(mid,.20)),high[q])
  elif q==1 and shaping:targets=(high[q]*low*shaping[0],high[q]*mid*shaping[0],high[q])
  else:targets=(high[q]*low,high[q]*mid,high[q])
  prev=np.zeros(len(editable),dtype=int)
  for l,tgt in zip((2,1,0),targets):
   # Same per-band skill mix for low/mid/high, monotone in each writable trait.
   # Round to native signed integer fields, then greedily reduce weighted error.
   v=np.clip(np.floor(shape*tgt+.5).astype(int),prev,15)
   for _ in range(30):
    error=abs(v@wx-tgt);best=error;change=None
    for i in range(len(v)):
     if shape[i]<=0:continue
     for delta in (-1,1):
      if not prev[i]<=v[i]+delta<=15:continue
      err=abs(v@wx+delta*wx[i]-tgt)
      # stable tie-break: closest to original normalized skill mix
      if err<best-1e-8:best=err;change=(i,delta)
    if change is None:break
    v[change[0]]+=change[1]
   out[g,q,l,editable]=v;prev=v
 return (T,out,Y)

def fixed_award_search(refine=False):
 c,evidence=fixed_cutoffs();T,B,Y=c
 groups=[g for g in range(17) if g!=2]
 ref=J.reference_group();source=F.load('sim018')
 profiles=('retention','refined');prep={p:F.prepare_forecast(p) for p in profiles}
 arms=award_curve_arms()
 incumbent=B
 if refine:
  p=np.load(E/'FixedCutoffAwardScreen.npz');incumbent=p['awards']
  # Separate q1 routine awards from exceptional q0 maintenance.
  arms=[None]+[(d,u/d,e/u,.45,.15,.15,0.) for d in (1.,1.7,2.6,3.7)
                                   for u in (.45,.95) for e in (.7,1.5,2.3)]
  arms += [(d,u/d,e/u,.55,.20,.35,0.) for d,u,e in [(1.4,.7,1.6),(2.2,.7,1.6),(3.2,.7,1.6),(2.2,1.4,2.0),(3.2,1.4,2.0),(4.2,1.4,2.0)]]
 def arm_config(g,arm):
  return (T,incumbent,Y) if arm is None else award_curve(c,g,arm)
 opt={}
 # Both profiles, one predeclared distinct seed each for screening.
 for g in groups:
  src=source[source[:,F.G]==g];out=[]
  for i,arm in enumerate(arms):
   cfg=arm_config(g,arm);metrics=[];costs=[]
   for profile,seed in zip(profiles,(0,1)):
    r,_=F.forecast_profile('sim018',cfg,seed,profile,source_override=src,prepared=prep[profile])
    metrics.append(stat(r));costs.append(local(r,ref[g],g))
   out.append((i,float(np.mean(costs)),metrics))
  opt[g]=out;print('award screen',g,len(out),'best',[(i,round(s,2)) for i,s,_ in sorted(out,key=lambda v:v[1])[:4]],flush=True)
 refrows=[r for q in ref.values() for r in q];rb=np.histogram([r['POVR'] for r in refrows],J.OVR_BINS)[0]/len(refrows)
 posref=np.array([sum(a['POVR']>=q and a['PPOS']==p for a in refrows) for q in (90,95) for p in range(21)])
 def objective(sel):
  total=0.
  for i in (0,1):
   ss=[opt[g][sel[g]][2][i] for g in groups]
   count,n,mat,bins,pos=[sum(x[k] for x in ss) for k in range(5)]
   sc=count.astype(float);sc[:,:3]*=1759/n[:,None]
   periods=np.array([sc[0],sc[1:5].mean(0),sc[5:10].mean(0),sc[10:].mean(0)])
   mt=(100*mat[:,1:]/mat[:,0,None]).mean(0)
   total+=J.loss((periods,mt,sc[:,0].max(),None))
   # Explicit pressure on excess 99 and deficient late 95+, rather than average count alone.
   total+=max(0,29-periods[-1,1])/3+max(0,periods[1,2]-5)/2
   lb=bins[10:].sum(0)/n[10:].sum();total+=4*np.sum(abs(lb-rb))
   tol=np.maximum(1,posref*.3);total+=.25*np.sum(np.maximum(abs(pos[10:].mean(0)-posref)-tol,0)/tol)
  return total/2+.075*sum(opt[g][sel[g]][1] for g in groups)
 best=None
 for init in range(4):
  rng=np.random.default_rng(381+init)
  sel={g:min(range(len(arms)),key=lambda i:opt[g][i][1]) if init==0 else int(rng.integers(len(arms))) for g in groups}
  for sweep in range(8):
   before=objective(sel)
   for g in groups:
    winner=sel[g];val=objective(sel)
    for i in range(len(arms)):
     sel[g]=i;s=objective(sel)
     if s<val-1e-9:winner=i;val=s
    sel[g]=winner
   if objective(sel)>=before-1e-8:break
  val=objective(sel)
  if best is None or val<best[0]:best=(val,sel.copy())
 score,sel=best;candidate=B.copy()
 for g in groups:candidate[g]=arm_config(g,arms[sel[g]])[1][g]
 assert np.array_equal(candidate[:,:,4],B[:,:,4]) and np.array_equal(candidate[:,:,3],B[:,:,3])
 assert np.array_equal(candidate[2],B[2]) and np.array_equal(candidate[:,:,:,A['PSTA']],B[:,:,:,A['PSTA']]) and np.array_equal(candidate[:,:,:,A['PKRT']],B[:,:,:,A['PKRT']])
 print('selected',score,{g:arms[sel[g]] for g in groups},flush=True)
 stem='FixedCutoffAwardRefined' if refine else 'FixedCutoffAwardScreen'
 path=E/(stem+'.npz');np.savez_compressed(path,thresholds=T,awards=candidate,aging=Y)
 details={'parent':evidence['pin'],'cutoff_policy':evidence['high_tier_policy'],'arms':{str(g):arms[sel[g]] for g in groups},'screen_objective':score,'candidate_fields':int(np.sum(candidate!=B)),
          'group_costs':{str(g):opt[g][sel[g]][1] for g in groups},'group_options':{str(g):[(i,s) for i,s,_ in opt[g]] for g in groups}}
 (E/(stem+'.json')).write_text(json.dumps(details,indent=1),encoding='ascii')
 return (T,candidate,Y)

def fixed_award_evaluate(refine=False):
 p=np.load(E/('FixedCutoffAwardRefined.npz' if refine else 'FixedCutoffAwardScreen.npz'));c,e=fixed_cutoffs();cfg=(p['thresholds'],p['awards'],p['aging'])
 assert np.array_equal(cfg[0],c[0]) and np.array_equal(cfg[2],c[2])
 profiles=('retention','refined');preps={p:F.prepare_forecast(p) for p in profiles};results={}
 ref=list(J.snapshot(J.REF)[0].values())
 # SIM-018 contains the current native draft recipe so no synthetic offset.
 # Earlier SIM-016 path uses the verified native draft translation as sensitivity only.
 offsets=np.load(E/'Joint18FinalParameters.npz')['draft']
 for arm in ('sim018','holdout'):
  for name,config in ([('refined',cfg)] if refine else [('control',c),('selected',cfg)]):
   vv=[];detail=[]
   for profile in profiles:
    for seed in (2,3,4):
     r,n=F.forecast_profile(arm,config,seed,profile,draft=None if arm=='sim018' else offsets,prepared=preps[profile])
     m=J.metrics(r);vv.append(m);detail.append(dict(profile=profile,seed=seed,period=m[0].tolist(),mature=m[1].tolist(),peak=float(m[2]),late=m[3].tolist(),loss=J.loss(m),stats=[x.tolist() for x in stat(r)]))
     J.print_metrics(arm+' '+name+' '+profile+' '+str(seed),m)
   mean=[np.mean([m[i] for m in vv],0) for i in range(4)]
   print('VALIDATED',arm,name,'mean',*[np.round(x,2).tolist() for x in mean],'loss',round(float(np.mean([J.loss(m) for m in vv])),2),flush=True)
   results[arm+'_'+name]=detail
 (E/('FixedCutoffAwardRefinedEvaluation.json' if refine else 'FixedCutoffAwardEvaluation.json')).write_text(json.dumps(results,indent=1),encoding='ascii')
 return results


def fixed_award_robust():
 # Candidate selection under both historical and current score environments.
 # The current-score path is an in-sample counterfactual, not independent validation.
 c,e=fixed_cutoffs();T,B,Y=c
 first=np.load(E/'FixedCutoffAwardScreen.npz')['awards']
 second=np.load(E/'FixedCutoffAwardRefined.npz')['awards']
 source=F.load('sim018');op,tr=J.load_data('sim018')
 ref=J.reference_group();groups=[g for g in range(17) if g!=2]
 old=F.prepare_forecast('refined');current=F.prepare_forecast('retention')
 _,_,rook,contracts=current['context'];curctx=(tr,J.persistent_donor_map(tr),rook,contracts)
 opt={};choice={}
 for g in groups:
  src=source[source[:,F.G]==g];o=op[op[:,3]==g];d0=tr[tr[:,3]==g]
  w=nominal_weights(g);high=second[g,:,0,:]@w
  dev=max(.5,float(high[2]));upper=max(.35,float(high[1]));elite=max(.35,float(high[0]))
  arms=['first','second']+[(max(.5,dev*ds),max(.25,upper*us),max(.25,elite*es)) for ds in (.65,1.,1.4) for us in (.6,1.15) for es in (.65,1.,1.35)]
  arrays=[];metrics=[]
  for arm in arms:
   if arm=='first':a=first
   elif arm=='second':a=second
   else:
    dv,uv,ev=arm;a=award_curve(c,g,(dv,uv/dv,ev/uv,.42,.13,.20,0.))[1]
   arrays.append(a[g].copy());cfg=(T,a,Y);v=[];localcost=[]
   # Paired recorded score/rating histories, plus two independent donor scenarios.
   r=J.forecast(o,d0,cfg);v.append(stat(r));localcost.append(local(r,ref[g],g))
   r,_=F.forecast_profile('sim018',cfg,1,'refined',source_override=src,prepared=old);v.append(stat(r));localcost.append(local(r,ref[g],g))
   r,_=F.dynamic('sim018',current['train'],current['models'],current['roles'],cfg,0,source_override=src,
                 context=curctx,feature_fn=current['feature_fn'],donor_sampler=current['donor_sampler']);v.append(stat(r));localcost.append(local(r,ref[g],g))
   metrics.append((float(np.mean(localcost)),v))
  opt[g]=metrics;choice[g]=(arms,arrays)
  print('robust screen',g,len(arms),'best',[(i,round(v[0],2)) for i,v in sorted(enumerate(metrics),key=lambda k:k[1][0])[:3]],flush=True)
 rr=[r for z in ref.values() for r in z];rb=np.histogram([r['POVR'] for r in rr],J.OVR_BINS)[0]/len(rr)
 posref=np.array([sum(a['POVR']>=q and a['PPOS']==p for a in rr) for q in (90,95) for p in range(21)])
 def obj(sel):
  errors=[]
  for i in range(3):
   ss=[opt[g][sel[g]][1][i] for g in groups]
   count,n,mat,bins,pos=[sum(x[k] for x in ss) for k in range(5)]
   sc=count.astype(float);sc[:,:3]*=1759/n[:,None]
   periods=np.array([sc[0],sc[1:5].mean(0),sc[5:10].mean(0),sc[10:].mean(0)])
   mt=(100*mat[:,1:]/mat[:,0,None]).mean(0)
   v=J.loss((periods,mt,sc[:,0].max(),None))+max(0,29-periods[-1,1])/3+max(0,periods[1,2]-5)/2
   v+=4*np.sum(abs(bins[10:].sum(0)/n[10:].sum()-rb))
   tol=np.maximum(1,posref*.3);v+=.25*np.sum(np.maximum(abs(pos[10:].mean(0)-posref)-tol,0)/tol)
   errors.append(v)
  return float(np.mean(errors)+.25*max(errors)+.075*sum(opt[g][sel[g]][0] for g in groups))
 best=None
 for init in range(4):
  rng=np.random.default_rng(382+init)
  sel={g:min(range(len(opt[g])),key=lambda i:opt[g][i][0]) if init==0 else int(rng.integers(len(opt[g]))) for g in groups}
  for sweep in range(8):
   before=obj(sel)
   for g in groups:
    win=sel[g];v=obj(sel)
    for i in range(len(opt[g])):
     sel[g]=i;s=obj(sel)
     if s<v-1e-9:win=i;v=s
    sel[g]=win
   if obj(sel)>=before-1e-8:break
  val=obj(sel)
  if best is None or val<best[0]:best=val,sel.copy()
 score,sel=best;out=B.copy()
 for g in groups:out[g]=choice[g][1][sel[g]]
 assert np.array_equal(out[:,:,3:],B[:,:,3:]) and np.array_equal(out[2],B[2])
 for f in ('PSTA','PKRT'):assert np.array_equal(out[:,:,:,A[f]],B[:,:,:,A[f]])
 np.savez_compressed(E/'FixedCutoffAwardRobust.npz',thresholds=T,awards=out,aging=Y)
 (E/'FixedCutoffAwardRobust.json').write_text(json.dumps({'screen_objective':score,'arms':{g:choice[g][0][sel[g]] for g in groups},'fields':int(np.sum(out!=B))},indent=1),encoding='ascii')
 print('robust selected',score,{g:choice[g][0][sel[g]] for g in groups},flush=True)
 return T,out,Y

def fixed_award_robust_evaluate():
 b=np.load(E/'FixedCutoffAwardRobust.npz');cfg=(b['thresholds'],b['awards'],b['aging'])
 base,_=fixed_cutoffs();assert np.array_equal(cfg[0],base[0]) and np.array_equal(cfg[2],base[2])
 op,tr=J.load_data('sim018');r=J.forecast(op,tr,cfg);m=J.metrics(r);J.print_metrics('robust paired',m)
 data=[dict(case='paired',profile='observed',seed=-1,period=m[0].tolist(),mature=m[1].tolist(),peak=float(m[2]),late=m[3].tolist(),loss=J.loss(m))]
 for profile in ('retention','refined'):
  p=F.prepare_forecast(profile);_,_,rook,contracts=p['context']
  ctx=tr,(F.fine_donor_map(tr) if profile=='refined' else J.persistent_donor_map(tr)),rook,contracts
  for case in ('historical','current'):
   for seed in (2,3,4):
    if case=='historical':r,_=F.forecast_profile('sim018',cfg,seed,profile,prepared=p)
    else:r,_=F.dynamic('sim018',p['train'],p['models'],p['roles'],cfg,seed,context=ctx,feature_fn=p['feature_fn'],donor_sampler=p['donor_sampler'])
    m=J.metrics(r);J.print_metrics('robust '+case+' '+profile+' '+str(seed),m)
    data.append(dict(case=case,profile=profile,seed=seed,period=m[0].tolist(),mature=m[1].tolist(),peak=float(m[2]),late=m[3].tolist(),loss=J.loss(m),stats=[x.tolist() for x in stat(r)]))
 (E/'FixedCutoffAwardRobustEvaluation.json').write_text(json.dumps(data,indent=1),encoding='ascii')
 for case in ('historical','current'):
  d=[x for x in data if x['case']==case]
  print('ROBUST',case,'period',np.mean([x['period'] for x in d],0).round(2).tolist(),'mature',np.mean([x['mature'] for x in d],0).round(2).tolist(),'peak',np.mean([x['peak'] for x in d]),'late',np.mean([x['late'] for x in d],0).round(2).tolist(),'loss',np.mean([x['loss'] for x in d]),flush=True)
 return data


if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('stage',choices=['select','evaluate','tail','group-tail','entry','fixed-cutoffs','award-search','award-evaluate','award-refine','award-refine-evaluate','award-robust','award-robust-evaluate']);a=p.parse_args()
 if a.stage=='select':select()
 elif a.stage=='evaluate':evaluate()
 elif a.stage=='tail':tail_sweep()
 elif a.stage=='group-tail':group_tail()
 elif a.stage=='fixed-cutoffs':fixed_cutoffs()
 elif a.stage=='award-search':fixed_award_search()
 elif a.stage=='award-evaluate':fixed_award_evaluate()
 elif a.stage=='award-refine':fixed_award_search(True)
 elif a.stage=='award-refine-evaluate':fixed_award_evaluate(True)
 elif a.stage=='award-robust':fixed_award_robust()
 elif a.stage=='award-robust-evaluate':fixed_award_robust_evaluate()
 else:entry_sweep()
