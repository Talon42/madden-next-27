"""Feedback model for joint talent calibration, offline only.
Fit SIM-014; evaluate SIM-016 and SIM-013 without fitting them.
Archive team/position slot counts and rookie market entries are exogenous.
"""
import argparse
import numpy as np
from collections import defaultdict,Counter
import joint_talent as J
R=J.R;E=J.E;A=J.A;K=J.K
# Row schema: metadata then aligned native attributes.
Y,UID,PID,POS,G,TG,AGE,EXP,PH,DEP,OV,GEN,TERM,SHARE,INJ,GP,GS,P_OV,P_TG,NSTATE,DROUND=range(21)
F=21
def extract(arm):
 run,_=J.RUNS[arm];u={};years=[];keys=[]
 for yr in range(2026,2041):
  pre,b=J.snapshot(J.ARCH/run/f'Reg{yr}.fra',True);post,p=J.snapshot(J.ARCH/run/f'Post{yr}.fra',True)
  if yr==2026:initial=set(pre)
  injuries={r['PGID'] for r in R.rows('INJY',b)}
  gp={r['PGID']:(r['sgmp'],r['sgms']) for r in R.rows('PSNG',p) if r['SEYR']==yr-2026}
  rows=[];status={}
  for key,r in pre.items():
   if key not in u:u[key]=len(u)
   uid=u[key];tg=r['TGID'];status[uid]=1 if tg<32 else 0 if tg==1009 else -1
   if tg>=32 and tg!=1009:continue
   z=post.get(key,r);pg,gs=gp.get(r['PGID'],(0,0))
   # PCSA is in $10k. Store the cap share in basis points. This is an observed input, not a demand model.
   share=int(round(10000*r['PCSA']/(30120*1.06**(yr-2026)))) if tg<32 else 0
   rows.append([yr,uid,r['PGID'],r['PPOS'],R.GROUP[r['PPOS']],tg,r['PAGE'],r['PYRP'],r['PCPH'],min(9,r['depth']),r['POVR'],int(key not in initial),r['PCYL'],share,int(r['PGID'] in injuries),pg,gs,z['POVR'],z['TGID'],-2,r['PDRO'],*J.raw_array(r).tolist()])
  years.append(np.array(rows,dtype=np.int32));keys.append(status)
  print('extract feedback',arm,yr,len(rows),flush=True)
 for y,x in enumerate(years[:-1]):
  x[:,NSTATE]=[keys[y+1].get(int(uid),-1) for uid in x[:,UID]]
 np.savez_compressed(E/f'JointFeedback-{arm}.npz',rows=np.concatenate(years),attrs=np.array(J.ATTR),run=np.array(run))
def load(arm):
 f=np.load(E/f'JointFeedback-{arm}.npz');assert list(f['attrs'])==J.ATTR
 assert str(f['run'])==J.RUNS[arm][0],'stale feedback cache'
 return f['rows']
def features(r,post=True,salary=True):
 o=r[:,P_OV if post else OV];a=r[:,AGE];e=r[:,EXP];g=r[:,G];x=r[:,F:];club=r[:,TG]<32;prim=r[:,DEP]==0
 # Rating/age nonlinearities and position-specific effects, not a hard-coded retirement or salary rule.
 v=[np.ones(len(r)),(o-75)/10,np.maximum(0,o-82)/10,np.maximum(0,70-o)/10,(a-26)/5,np.maximum(0,a-30)/5,np.maximum(0,a-34)/5,e/8,club,prim,(x[:,A['PSTA']]-75)/20,(x[:,A['PINJ']]-75)/20,r[:,INJ]]
 if salary:v.extend([np.minimum(r[:,TERM],5)/3,np.log1p(np.maximum(0,r[:,SHARE]))/5,club*(r[:,TERM]<=1)])
 for j in range(17):
  b=g==j
  v.extend([b,b*(o-75)/10,b*np.maximum(0,a-30)/5])
 return np.column_stack(v).astype(float)
def logistic(X,y,penalty=3):
 w=np.zeros(X.shape[1])
 for _ in range(25):
  p=1/(1+np.exp(-np.clip(X@w,-25,25)))
  W=np.maximum(p*(1-p),1e-6)
  h=(X.T*W)@X+np.eye(X.shape[1])*penalty
  grad=X.T@(y-p)-penalty*w
  delta=np.linalg.solve(h,grad);w+=delta
  if np.linalg.norm(delta)<1e-6:break
 return w
def probability(X,w):
 return 1/(1+np.exp(-np.clip(X@w,-25,25)))
def evaluate(p,y):
 p=np.clip(p,1e-6,1-1e-6)
 _,inverse,cnt=np.unique(p,return_inverse=True,return_counts=True);ranks=(np.cumsum(cnt)-(cnt-1)/2)[inverse]
 n=int(y.sum());m=len(y)-n
 auc=(ranks[y].sum()-n*(n+1)/2)/(n*m) if n*m else np.nan
 return [round(float(np.mean((p-y)**2)),4),round(float(-np.mean(y*np.log(p)+(~y)*np.log(1-p))),4),round(float(auc),3),round(float(p.mean()),3),round(float(y.mean()),3)]
def fit_retention(train,feature_fn=features):
 x=train[train[:,NSTATE]>=-1];y=x[:,NSTATE]==1;av=x[:,NSTATE]>=0
 models={}; 
 for salary in (False,True):
  X=feature_fn(x,True,salary);models[salary]=(logistic(X,y),logistic(X,av))
 return models
def validate_retention(train,hold,model):
 x=hold[hold[:,NSTATE]>=-1];y=x[:,NSTATE]==1;av=x[:,NSTATE]>=0
 for use in (False,True):
  X=features(x,True,use);p=probability(X,model[use][0]);q=probability(X,model[use][1])
  print('retention salary',use,'club',evaluate(p,y),'available',evaluate(q,av))
 # Comparison: fixed retention rate by group+experience stage+club/FA, with smooth fallback.
 a=train[train[:,NSTATE]>=-1]
 def key(r):return (int(r[G]),int(J.stage(r[EXP])),int(r[TG]<32))
 d=defaultdict(list)
 for r in a:d[key(r)].append(r[NSTATE]==1)
 p=np.array([np.mean(d[key(r)]) if key(r) in d else .5 for r in x])
 print('retention baseline',evaluate(p,y))
 # Decision quality by actual after-season OVR and age.
 p=probability(features(x,True,True),model[True][0])
 for old in (False,True):
  for lo,hi in [(0,70),(70,80),(80,90),(90,100)]:
   m=(x[:,P_OV]>=lo)&(x[:,P_OV]<hi)&((x[:,AGE]>=30)==old)&(x[:,TG]<32)
   if m.any():print('club age30+',old,'ovr',lo,hi,'n',m.sum(),'actual/pred retained',round(float(y[m].mean()),3),round(float(p[m].mean()),3))
def role_features(x):
 o=x[:,OV];a=x[:,AGE];attrs=x[:,F:]
 return np.column_stack([(o-75)/10,(a-26)/5,x[:,EXP]/8,(attrs[:,A['PAWR']]-70)/20,(attrs[:,A['PSTA']]-75)/20,(attrs[:,A['PINJ']]-75)/20,x[:,INJ],x[:,TERM]/4])
def rooms(x,archive_ids=None):
 m=x[:,TG]<32;b=x[m]
 k=b[:,Y]*1000+b[:,TG]*21+b[:,POS]
 # The same season/team/position in different runs is a different depth-chart room.
 # Stable grouping also retains the input order of players within each room.
 if archive_ids is None:order=np.argsort(k,kind='stable');keys=k[order,None]
 else:
  ids=np.asarray(archive_ids)
  if ids.shape!=(len(x),):raise ValueError('archive_ids must align with rows')
  _,a=np.unique(ids[m],return_inverse=True)
  order=np.lexsort((k,a));keys=np.column_stack((a[order],k[order]))
 if not len(order):return
 for ix in np.split(order,np.flatnonzero(np.any(keys[1:]!=keys[:-1],axis=1))+1):
  yield b[ix]
def fit_roles(train,archive_ids=None,diagnostics=None):
 pair=defaultdict(list);eligible=players=total=0
 for z in rooms(train,archive_ids):
  total+=1
  a=z[z[:,DEP]==0];b=z[z[:,DEP]!=0]
  if len(a)!=1 or not len(b):continue
  eligible+=1;players+=len(z)
  f=role_features(a)[0]-role_features(b);pair[int(a[0,G])].extend(f)
 if diagnostics is not None:diagnostics.update(total_rooms=total,eligible_rooms=eligible,eligible_players=players,eligible_pairs=players-eligible)
 if archive_ids is not None:print('archive-aware role fit:',eligible,'eligible rooms /',players,'player rows /',total,'rooms',flush=True)
 assert pair
 # symmetry between winner-loser pair and loser-winner, fixed group-specific slopes;
 # shrink toward pooled to avoid tiny specialist samples.
 allv=np.concatenate([np.array(v) for v in pair.values()])
 def fit(v):
  X=np.vstack([v,-v]);y=np.r_[np.ones(len(v),bool),np.zeros(len(v),bool)]
  return logistic(X,y,8)
 globalw=fit(allv);weights={}
 for g in range(17):
  v=np.array(pair.get(g,[]));n=len(v)
  weights[g]=(fit(v)*n+globalw*100)/(n+100) if n else globalw
 return weights
def validate_roles(x,w,archive_ids=None):
 counts=Counter()
 for r in rooms(x,archive_ids):
  a=r[r[:,DEP]==0]
  if len(a)!=1:continue
  g=int(a[0,G]);i=int(a[0,UID]);o=r[np.argmax(r[:,OV]),UID];p=r[np.argmax(role_features(r)@w[g]),UID]
  for k in (g,'all'):
   counts[k]+=1;counts[k,'ovr']+=int(o==i);counts[k,'fit']+=int(p==i)
 print('roles held-out primary top1',[(g,counts[g],round(counts[g,'ovr']/counts[g],3),round(counts[g,'fit']/counts[g],3)) for g in ['all',*range(17)] if counts[g]])
def usage_features(r,advanced):
 g=r[:,G];d=r[:,DEP];v=[np.ones(len(r)),d==0,d==1,d==2,d>=3]
 for j in range(17):
  b=g==j;v.extend([b,b*(d==0),b*(d==1),b*(d==2)])
 if advanced:
  x=r[:,F:];v.extend([(r[:,OV]-75)/10,(r[:,AGE]-26)/5,(x[:,A['PSTA']]-75)/20,(x[:,A['PINJ']]-75)/20,r[:,INJ],r[:,EXP]/8])
 return np.column_stack(v)
def ridge(X,z,penalty=10):
 return np.linalg.solve(X.T@X+np.eye(X.shape[1])*penalty,X.T@z)
def fit_usage(train,hold):
 a=train[train[:,TG]<32];b=hold[hold[:,TG]<32]
 for advanced in (False,True):
  X=usage_features(a,advanced);w=ridge(X,a[:,[GP,GS]])
  p=np.clip(usage_features(b,advanced)@w,0,17)
  print('usage advanced',advanced,'MAE GP/GS',np.mean(abs(p-b[:,[GP,GS]]),0).round(3).tolist(),'mean prediction',p.mean(0).round(3).tolist(),'actual',b[:,[GP,GS]].mean(0).round(3).tolist())
  if advanced:result=w
 return result
def fit_all():
 a=load('train');m=fit_retention(a);r=fit_roles(a)
 for arm in ('holdout','confirm'):
  b=load(arm);print('VALIDATION',arm);validate_retention(a,b,m);validate_roles(b,r);fit_usage(a,b)
 return m,r

def fit_rookie(train,feature_fn=features):
 r=train[(train[:,EXP]==0)&(train[:,GEN]==1)&(train[:,Y]>2026)]
 # Rookie status is modeled separately, because they haven't had an existing club contract.
 def fk(x):
  z=x.copy();z[:,TG]=1009;z[:,DEP]=9;z[:,TERM]=0;z[:,SHARE]=0;z[:,P_OV]=z[:,OV]
  return np.column_stack([feature_fn(z,False,False),np.minimum(z[:,DROUND],8)/8])
 X=fk(r);w=logistic(X,r[:,TG]<32,3)
 return fk,w
def contract_proxies(train):
 # Observational median normalized cap charge / duration for each OVR-band and position.
 # These numbers influence selection estimates only; not a salary or cap simulation.
 a=train[(train[:,TG]<32)&(train[:,TERM]>0)]
 d={}
 for g in range(17):
  for q in range(6):
   for age in (0,1,2):
    z=a[(a[:,G]==g)&(J.tier_np(a[:,OV])==q)&(np.minimum(2,a[:,EXP]//4)==age)]
    if len(z)<8:z=a[(a[:,G]==g)&(J.tier_np(a[:,OV])==q)]
    if len(z)<8:z=a[a[:,G]==g]
    d[g,q,age]=(int(np.median(z[:,TERM])),int(np.median(z[:,SHARE]))) if len(z) else (1,30)
 return d
def rank_rooms(rows,role,salary=True):
 r=rows.copy();r[:,DEP]=9
 club=np.flatnonzero(r[:,TG]<32);score=role_features(r)
 for tg,p in np.unique(r[club][:,[TG,POS]],axis=0):
  idx=club[(r[club,TG]==tg)&(r[club,POS]==p)];g=int(r[idx[0],G])
  i=idx[np.lexsort((-(score[idx]@role[g]),-r[idx,OV]))]
  r[i,DEP]=np.minimum(9,np.arange(len(i)))
 return r
def quotas(r):
 return Counter((int(x[TG]),int(x[POS])) for x in r if x[TG]<32)
def _mix64(x):
 # SplitMix64 finalizer; unsigned wraparound is intentional.
 with np.errstate(over='ignore'):
  x=np.asarray(x,dtype=np.uint64)+np.uint64(0x9E3779B97F4A7C15)
  x=(x^(x>>np.uint64(30)))*np.uint64(0xBF58476D1CE4E5B9)
  x=(x^(x>>np.uint64(27)))*np.uint64(0x94D049BB133111EB)
  return x^(x>>np.uint64(31))
def paired_uniform(paired_seed,uid,event,other=0):
 """Counter-based U(0,1) by seed, year/scenario step, player UID, event, optional slot.
 A seed integer or tuple (seed,year) is accepted. No mutable RNG state is consumed;
 identifiers must remain stable across scenarios. Event tags 1--4 reserved here.
 """
 seed=paired_seed if isinstance(paired_seed,tuple) else (paired_seed,)
 k=np.uint64(0)
 for i,v in enumerate(seed):
  k=_mix64(k^_mix64(np.uint64(int(v)&((1<<64)-1)))^np.uint64(i))
 # Domain separation: swapping player/event/slot cannot reuse a draw.
 z=_mix64(k^_mix64(np.asarray(uid,dtype=np.uint64)^np.uint64(0xC1BFAE872395)))
 z=_mix64(z^_mix64(np.uint64(event)^np.uint64(0x9ACEF9AA29FA)))
 z=_mix64(z^_mix64(np.asarray(other,dtype=np.uint64)^np.uint64(0xE1DEADBEEF)))
 return np.clip(((z>>np.uint64(11)).astype(float)+.5)/2**53,np.nextafter(0.,1.),np.nextafter(1.,0.))
def choose(roster,slots,models,rookie,contracts,rng,pool_limit,feature_fn=features,*,paired_seed=None,diagnostics=None,pool_by_position=None,probability_override=None,restore_fa=True):
 # Optional pool_by_position maps natural position to observed total club + signable FA count.
 # This conditional archive input replaces the global pool quota, not the club quota.
 # Insufficient total supply is exposed as a shortfall, not repaired by inventing players.
 # Probabilities fitted to the prior-year observed market. Full league position headcounts
 # and per-team slot counts are supplied by the archive, not inferred from salaries.
 # This stage changes WHO fills the slots, not how many the game permits.
 r=roster.copy()
 isnew=r[:,EXP]==0
 prior=r.copy();prior[~isnew,AGE]-=1;prior[~isnew,EXP]-=1;prior[(~isnew)&(prior[:,TG]<32),TERM]+=1;prior[~isnew,SHARE]=np.rint(prior[~isnew,SHARE]*1.06);x=feature_fn(prior,True,True);w,wa=models[True]
 pr=probability(x,w);av=probability(x,wa)
 rf,rw=rookie;pr[isnew]=probability(rf(r[isnew]),rw)
 av[isnew]=1
 if probability_override is not None:pr,av=probability_override(prior,r,pr,av)
 # Current roster may exit or join FA. Predict availability without conditioning on observed future identity.
 # Club-signing probability is unconditional; enforce P(club)<=P(available), then rank by conditional score.
 fitted_av=av.copy() if diagnostics is not None else None
 av=np.maximum(av,pr)
 uid=r[:,UID]
 paired=paired_seed is not None
 if paired and len(np.unique(uid))!=len(uid):raise ValueError('paired selection requires unique player UIDs')
 def order_by(ix,score,stable=False):
  return ix[np.lexsort((uid[ix],score)) if paired else np.argsort(score,kind='stable' if stable else None)]
 eligible=(paired_uniform(paired_seed,uid,1) if paired else rng.random(len(r)))<av
 drawn_eligible=eligible.copy() if diagnostics is not None else None
 # Ensure adequate pool per natural position under observed capacity. For a shortfall, bring back the
 # highest-availability predicted dropouts; do not fabricate a player or create a specialist.
 r[:,TG]=1009
 old=roster[:,TG]
 forced=0;cut=0;forced_pool=trimmed_pool=0
 forced_club_pos=Counter();restored_pos=Counter();trimmed_pos=Counter();pool_positions={}
 for p in range(21):
  need=sum(n for (t,pp),n in slots.items() if pp==p)
  if need==0:continue
  idx=np.flatnonzero((r[:,POS]==p)&eligible)
  if len(idx)<need:
   rest=np.flatnonzero((r[:,POS]==p)&~eligible)
   back=order_by(rest,-av[rest])[:need-len(idx)]
   eligible[back]=True;idx=np.r_[idx,back];forced+=len(back);forced_club_pos[p]+=len(back)
  if len(idx)<need:raise ValueError(f'position {p} has fewer available candidates than roster slots')
  # Gumbel perturbation of log-odds conditional on availability.
  q=np.clip(pr[idx]/np.maximum(av[idx],.001),.005,.995)
  noise=-np.log(-np.log(paired_uniform(paired_seed,uid[idx],2))) if paired else rng.gumbel(size=len(idx))
  priority=np.log(q/(1-q))+noise
  keep=order_by(idx,-priority)[:need]
  cut+=sum((old[idx]<32)&~np.isin(idx,keep))
  # Keep selected incumbents in their current room when possible, then fill open slots.
  rest=[];open_slots=[]
  for tg in range(32):
   count=slots.get((tg,p),0)
   oldteam=keep[old[keep]==tg]
   order=order_by(oldteam,-pr[oldteam],stable=True)
   r[order[:count],TG]=tg
   rest.extend(order[count:].tolist())
   open_slots.extend([(tg,i) for i in range(min(count,len(order)),count)] if paired else [tg]*max(0,count-len(order)))
  rest.extend(keep[old[keep]>=32].tolist())
  assert len(rest)==len(open_slots)
  # Highest remaining demand slots are unspecified; random assignment avoids artificial team stacking.
  if paired and rest:
   ix=np.asarray(rest,dtype=int)
   ix=order_by(ix,-paired_uniform(paired_seed,uid[ix],3))
   # Each opening has a stable team/slot identifier, independent of enumeration.
   # A recruit picks a keyed uniformly random unused opening; priority is also keyed.
   openings=np.array(open_slots,dtype=int);slot_ids=openings[:,0]*64+openings[:,1]
   for i in ix:
    pick=int(np.argmax(paired_uniform(paired_seed,uid[i],4,slot_ids)))
    r[i,TG]=openings[pick,0]
    openings=np.delete(openings,pick,axis=0);slot_ids=np.delete(slot_ids,pick)
  elif not paired:
   rng.shuffle(open_slots)
   for i,tg in zip(rest,open_slots):r[i,TG]=tg
 # Reconstruct rough observed market covariates; not a contract engine.
 for i,x in enumerate(r):
  if x[TG]>=32:r[i,TERM]=0;r[i,SHARE]=0;continue
  if old[i]==x[TG] and x[TERM]>0:continue
  q=int(J.tier_np(x[OV]));g=int(x[G]);age=min(2,int(x[EXP])//4)
  r[i,TERM],r[i,SHARE]=contracts[g,q,age]
 active=r[:,TG]<32;eligible|=active
 if pool_by_position is None:
  target=max(pool_limit,int(active.sum()));extra=target-int(eligible.sum())
  if extra>0:
   rest=np.flatnonzero(~eligible);rest=order_by(rest,-av[rest]);chosen=rest[:extra] if restore_fa else rest[:0];eligible[chosen]=True;forced_pool=len(chosen)
   restored_pos.update(map(int,r[chosen,POS]))
  elif extra<0:
   rest=np.flatnonzero(eligible&~active);rest=order_by(rest,av[rest]);chosen=rest[:-extra];eligible[chosen]=False;trimmed_pool=len(chosen)
   trimmed_pos.update(map(int,r[chosen,POS]))
  pool_shortfall=max(0,target-int(eligible.sum()))
 else:
  if any(p not in range(21) or int(n)!=n or n<0 for p,n in pool_by_position.items()):
   raise ValueError('pool_by_position must contain natural position IDs and nonnegative integer counts')
  pool_shortfall=0
  for p in range(21):
   m=r[:,POS]==p
   club=int((m&active).sum());target=max(int(pool_by_position.get(p,0)),club)
   extra=target-int((m&eligible).sum())
   if extra>0:
    rest=np.flatnonzero(m&~eligible);rest=order_by(rest,-av[rest]);chosen=rest[:extra] if restore_fa else rest[:0];eligible[chosen]=True
    restored_pos[p]=len(chosen);forced_pool+=len(chosen)
   elif extra<0:
    rest=np.flatnonzero(m&eligible&~active);rest=order_by(rest,av[rest]);chosen=rest[:-extra];eligible[chosen]=False
    trimmed_pos[p]=len(chosen);trimmed_pool+=len(chosen)
   available=int((m&eligible).sum());shortfall=max(0,target-available)
   pool_shortfall+=shortfall
   pool_positions[p]={'target':target,'candidates':int(m.sum()),'club':club,
    'selected_available':available,'selected_fa':available-club,'forced_club':forced_club_pos[p],
    'forced_pool':restored_pos[p],'trimmed_pool':trimmed_pos[p],'unfilled_pool':shortfall}
 if pool_by_position is None and diagnostics is not None:
  for p in range(21):
   m=r[:,POS]==p;club=int((m&active).sum());available=int((m&eligible).sum())
   pool_positions[p]={'target':None,'candidates':int(m.sum()),'club':club,
    'selected_available':available,'selected_fa':available-club,'forced_club':forced_club_pos[p],
    'forced_pool':restored_pos[p],'trimmed_pool':trimmed_pos[p],'unfilled_pool':None}
 if diagnostics is not None:
  oldclub=(old<32)&~isnew;oldfa=(old>=32)&~isnew
  def counts(m):
   return dict(n=int(m.sum()),expected_club=float(pr[m].sum()),expected_available=float(av[m].sum()),fitted_available=float(fitted_av[m].sum()),
    drawn_available=int((m&drawn_eligible).sum()),selected_club=int((m&active).sum()),
    selected_available=int((m&eligible).sum()),selected_fa=int((m&eligible&~active).sum()),exited=int((m&~eligible).sum()),
    prior_club=int((m&oldclub).sum()),prior_fa=int((m&oldfa).sum()),
    club_retained_same=int((m&oldclub&active&(old==r[:,TG])).sum()),
    club_to_other=int((m&oldclub&active&(old!=r[:,TG])).sum()),
    club_to_fa=int((m&oldclub&eligible&~active).sum()),club_exit=int((m&oldclub&~eligible).sum()),
    fa_to_club=int((m&oldfa&active).sum()),fa_to_fa=int((m&oldfa&eligible&~active).sum()),fa_exit=int((m&oldfa&~eligible).sum()),
    rookies=int((m&isnew).sum()),rookie_to_club=int((m&isnew&active).sum()),
    forced_from_dropout=int((m&eligible&~drawn_eligible).sum()),trimmed_from_available=int((m&drawn_eligible&~eligible).sum()))
  diagnostics.update(counts(np.ones(len(r),bool)))
  diagnostics['selected_fa_restored']=int((eligible&~active&~drawn_eligible).sum())
  diagnostics['selected_fa_unforced']=int((eligible&~active&drawn_eligible).sum())
  diagnostics.update(forced_club=forced,forced_pool=forced_pool,trimmed_pool=trimmed_pool,pool_shortfall=pool_shortfall,pool_positions=pool_positions,cut=int(cut),groups=[])
  ageband=np.digitize(r[:,AGE],[24,27,30,33])
  ovrband=np.digitize(r[:,OV],[60,70,80,85,90,95])
  cohort=np.where(isnew,0,np.where(oldclub,np.where(prior[:,TERM]<=1,1,2),3))
  roleband=np.minimum(3,prior[:,DEP])
  keys=np.column_stack((r[:,POS],ageband,ovrband,cohort,roleband))
  for key in np.unique(keys,axis=0):
   m=np.all(keys==key,axis=1)
   d=counts(m);d.update(pos=int(key[0]),age_band=int(key[1]),ovr_band=int(key[2]),cohort=int(key[3]),role=int(key[4]))
   diagnostics['groups'].append(d)
  diagnostics['group_labels']={'age_band':['<24','24-26','27-29','30-32','33+'],'ovr_band':['<60','60-69','70-79','80-84','85-89','90-94','95+'],'cohort':['rookie','expiring veteran club','under-contract veteran club','veteran FA'],'role':['starter','backup1','backup2','other']}
 result=r[eligible]
 if paired:result=result[np.argsort(result[:,UID],kind='stable')]
 return result,forced,cut
def dynamic(arm,train,models,roles,config,seed=0,draft=None,persistent=True,score_effect=None,source_override=None,context=None,feature_fn=features,donor_sampler=None):
 source=load(arm) if source_override is None else source_override
 if context is None:
  trainop,tr=J.load_data('train');idx=J.persistent_donor_map(tr) if persistent else J.donor_map(tr)
  rook=fit_rookie(train,feature_fn);contracts=contract_proxies(train)
 else:tr,idx,rook,contracts=context
 rng=np.random.default_rng(seed);latent=np.random.default_rng(seed+7919).random(65536)
 results=[];counts=[];r=source[source[:,Y]==2026].copy()
 # All initial real names/ratings, age, and base teams are unchanged. Retain only natural roster and signable FA.
 for yr in range(2026,2041):
  if yr>2026:
   z=source[(source[:,Y]==yr)&(source[:,EXP]==0)&(source[:,GEN]==1)].copy()
   assert not set(z[:,UID])&set(r[:,UID]),'duplicate generated identity'
   if draft is not None and len(z):
    z[:,F:]=np.clip(z[:,F:]+draft[z[:,G]],0,99)
    for i in np.flatnonzero(J.overall_np(z[:,POS],z[:,F:])>85):
     while J.ov_scalar(int(z[i,POS]),z[i,F:])>85:
      v=draft[z[i,G]]*J.W[z[i,POS]];j=int(np.argmax(v))
      if v[j]<=0 or z[i,F+j]<=0:break
      z[i,F+j]-=1
    z[:,OV]=J.overall_np(z[:,POS],z[:,F:]);z[:,P_OV]=z[:,OV]
   r=np.vstack([r,z])
   r,forced,cut=choose(r,quotas(source[source[:,Y]==yr]),models,rook,contracts,rng,int(np.sum(source[:,Y]==yr)),feature_fn)
  else:forced=cut=0
  if yr>2026:r=rank_rooms(r,roles)
  x=r[r[:,TG]<32].copy()
  meta=np.column_stack([x[:,Y],x[:,UID],x[:,POS],x[:,G],x[:,AGE],x[:,EXP],x[:,PH],np.minimum(4,x[:,DEP]),x[:,OV],x[:,GEN]])
  results.append((meta,x[:,F:].copy(),x[:,OV].copy()))
  counts.append((yr,len(x),len(r)-len(x),forced,cut))
  # Sample scores from equivalent groups, OVR, career phase and current re-ranked depth.
  if persistent:ds=(donor_sampler or J.draw_persistent)(meta,x[:,F:],tr,idx,rng,latent[(x[:,UID]*31)%65536])
  else:ds=J.draw(meta,x[:,F:],tr,idx,rng)
  wv=ds[:,14:23].copy()
  if score_effect is not None:wv=score_effect(x,ds,wv)
  a=J.run_regular(meta,x[:,F:],wv,config,x[:,OV])
  a=np.clip(a+ds[:,J.RES:J.RES+K],0,99)
  postoverall=J.overall_np(x[:,POS],a)
  # Apply annual retirement/selection after postseason and observed native aging, not game stats beyond that stage.
  q=J.tier_np(postoverall);age=np.minimum(17,np.maximum(x[:,AGE]+1-24,x[:,EXP]+1))
  a=(a*config[2][x[:,G],q,age])//100
  a=np.clip(a+ds[:,J.OFF:J.OFF+K],0,99)
  ix=np.flatnonzero(r[:,TG]<32);r[ix,F:]=a;r[ix,P_OV]=postoverall;r[ix,OV]=J.overall_np(x[:,POS],a)
  # Free agents receive the annual physical pass, no regular awards.
  ii=np.flatnonzero(r[:,TG]>=32)
  if len(ii):
   fa=r[ii];q=J.tier_np(fa[:,OV]);age=np.minimum(17,np.maximum(fa[:,AGE]+1-24,fa[:,EXP]+1))
   r[ii,F:]=(fa[:,F:]*config[2][fa[:,G],q,age])//100;r[ii,P_OV]=fa[:,OV];r[ii,OV]=J.overall_np(fa[:,POS],r[ii,F:])
  # Prepare next-year attributes. Selection covariates AGE/EXP are previous-season values
  # in training; choose sees new age and service, so retain explicit prior values for selection.
  r[:,Y]=yr+1;r[:,AGE]+=1;r[:,EXP]+=1
  for g in range(17):
   m=r[:,G]==g;ph=R.ph[g,];ef=np.maximum(r[m,AGE]-24,r[m,EXP])
   r[m,PH]=(ef>=ph['PCIY']).astype(int)+(ef>=ph['PCIY']+ph['PCPY']).astype(int)
  r[:,TERM]=np.maximum(0,r[:,TERM]-1);r[:,SHARE]=np.rint(r[:,SHARE]/1.06).astype(int)
  r[:,INJ]=0
 return results,counts
def feedback_test():
 a=load('train');models=fit_retention(a);roles=fit_roles(a)
 for arm in ('holdout','confirm'):
  base=J.arrays(J.cfg(J.RUNS[arm][1]));o,t=J.load_data(arm)
  J.print_metrics(arm+' actual',J.metrics(J.actual_results(o)))
  for seed in range(5):
   r,c=dynamic(arm,a,models,roles,base,seed)
   J.print_metrics(arm+' dynamic '+str(seed),J.metrics(r));print('slots and forced',c,flush=True)
 return models,roles


def score_observations(arm):
 o,tr=J.load_data(arm);full=load(arm)
 idx={(int(r[Y]),int(r[PID])):r for r in full if r[TG]<32}
 rows=[];scores=[];wv=[]
 for r in tr:
  x=idx.get((int(r[0]),int(r[1])))
  if x is None or x[POS]!=r[2]:continue
  n=sum(r[[16,19,22]]);missing=sum(r[[15,18,21]]);points=sum(r[[14,17,20]])
  if n<=0:continue
  rows.append(x);scores.append([points/max(1,n-missing),(n-missing)/n]);wv.append(r[14:23])
 return np.array(rows),np.array(scores),np.array(wv)
def score_features(r,advanced=True):
 o=r[:,OV];q=J.tier_np(o);d=r[:,DEP];g=r[:,G]
 v=[np.ones(len(r)),d==0,d==1,d==2,d>=3,r[:,PH]==0,r[:,PH]==2]
 for t in range(6):v.append(q==t)
 if advanced:
  x=r[:,F:];v.append((o-75)/10)
  v.extend((x[:,i]-65)/20 for i in range(K))
  v.extend([(r[:,AGE]-26)/5,r[:,EXP]/8,r[:,INJ]])
 return np.column_stack(v).astype(float)
def fit_score(train,checks):
 x,z,wv=train
 m={}
 for g in range(17):
  v=x[:,G]==g
  if not v.any():continue
  w0=ridge(score_features(x[v],False),z[v],10)
  w1=ridge(score_features(x[v],True),z[v],25)
  err=[]
  for cx,cz,cw in checks:
   u=cx[:,G]==g
   if not u.any():continue
   p0=score_features(cx[u],False)@w0;p1=score_features(cx[u],True)@w1
   p0[:,1]=np.clip(p0[:,1],0,1);p1[:,1]=np.clip(p1[:,1],0,1)
   err.append((np.mean(abs(p0-cz[u]),0),np.mean(abs(p1-cz[u]),0)))
  # Point- and participation-output components selected separately based on the prespecified first holdout.
  # Second archive remains a confirmation; do not select using its error.
  use=np.array(err[0][1])<np.array(err[0][0])
  n=int(v.sum()); print('score',g,'train n',n,'holdout baseline/traits',np.round(err[0],3).tolist(),'second',np.round(err[1],3).tolist(),'select',use.tolist(),flush=True)
  m[g]=(w0,w1,use)
 # Diagnostic cross-run errors for selected model (both rate and active-record share).
 for cx,cz,cw in checks:
  p=score_predict(cx,m);b=score_predict(cx,m,baseline=True)
  print('score aggregate baseline/selected MAE',np.mean(abs(b-cz),0).round(3).tolist(),np.mean(abs(p-cz),0).round(3).tolist())
 return m
def score_predict(r,models,baseline=False):
 p=np.zeros((len(r),2))
 for g in np.unique(r[:,G]):
  m=r[:,G]==g
  if int(g) not in models:continue
  w0,w1,use=models[int(g)];v=score_features(r[m],False)@w0
  if not baseline:
   p1=score_features(r[m],True)@w1
   for j in range(2):
    if use[j]:v[:,j]=p1[:,j]
  v[:,1]=np.clip(v[:,1],0,1);p[m]=v
 return p
def effect_function(model,train):
 # Donor rows share J's archive / PGID / year, never future heldout attributes.
 index={(int(r[Y]),int(r[PID])):r for r in train if r[TG]<32}
 def effect(x,ds,wv):
  donor=np.array([index[int(d[0]),int(d[1])] for d in ds])
  assert np.all(donor[:,G]==x[:,G])
  a=score_predict(x,model);b=score_predict(donor,model)
  diff=np.clip(a[:,0]-b[:,0],-8,8)
  part=np.clip(a[:,1]-b[:,1],-.25,.25)
  for j in range(3):
   n=wv[:,3*j+2];present=n-wv[:,3*j+1]
   # Rescale existing event sample using predicted active games, without pretending we know
   # which exact individual future game will be missed. Keep native PLSP for absent records.
   nnew=np.clip(np.rint(present+n*part),0,n).astype(int)
   rate=np.divide(wv[:,3*j],present,out=b[:,0].copy(),where=present>0)
   wv[:,3*j]=np.rint((rate+diff)*nnew).astype(int)
   wv[:,3*j+1]=n-nnew
  return wv
 return effect
def feedback_scores():
 train=load('train');models=fit_retention(train);roles=fit_roles(train)
 data=score_observations('train');checks=[score_observations(arm) for arm in ('holdout','confirm')]
 effect=effect_function(fit_score(data,checks),train)
 for arm in ('holdout','confirm'):
  base=J.arrays(J.cfg(J.RUNS[arm][1]));o,t=J.load_data(arm)
  J.print_metrics(arm+' actual',J.metrics(J.actual_results(o)))
  for seed in range(5):
   r,c=dynamic(arm,train,models,roles,base,seed,score_effect=effect)
   J.print_metrics(arm+' role retention and traits '+str(seed),J.metrics(r))
 return models,roles,effect


def feedback_arm(candidate,stock,offense,defense,gate):
 c=[x.copy() for x in candidate];T,B,Y=c
 off=(0,1,3,4,5,6,7,11)
 # Restore a fraction of ordinary offensive development on the rejected trial,
 # preserve its exceptional payouts and negative/durability events.
 for g in off:
  for q in (1,2,3):
   for l in (1,2):
    for f in R.DEV.values():
     i=A[f]
     if f in ('PSTA','PKRT'):continue
     if B[g,q,l,i]>=0 and stock[1][g,q,l,i]>=0:
      B[g,q,l,i]=int(np.floor(B[g,q,l,i]+offense*(stock[1][g,q,l,i]-B[g,q,l,i])+.5))
   # Keep the native threshold bands ordered. Only prime/young 82-89 eligibility is modified.
   if q==1:
    for ph in (0,1):
     T[g,q,ph,1:]=np.minimum(255,T[g,q,ph,1:]+gate)
 # The feedback model specifically exposes DE and OLB inflation. Do not penalize
 # DT/CB equivalently: their projected late supply is much closer to reference.
 for g in (8,10,12,13,14):
  factor=defense if g in (8,10) else (1+defense)/2
  for q in (0,1,2):
   for l in range(3):
    for f in R.DEV.values():
     i=A[f]
     if f not in ('PSTA','PKRT') and B[g,q,l,i]>0:
      B[g,q,l,i]=int(np.floor(B[g,q,l,i]*factor+.5))
 return c
def cost(r,ref):
 v=J.metrics(r);basic=J.loss(v)
 # Existing league targets are primary. The measured positional distributions are diagnostic guardrails.
 late=np.array([[sum((m[:,2]==p)&(o>=q)) for q in (90,95) for p in range(21)] for m,x,o in r[10:]]).mean(0)
 target=np.array([sum(a['POVR']>=q and a['PPOS']==p for a in ref) for q in (90,95) for p in range(21)])
 toll=np.maximum(1,target*.3)
 return float(basic+.25*np.sum(np.maximum(abs(late-target)-toll,0)/toll))
def sweep():
 train=load('train');models=fit_retention(train);roles=fit_roles(train);base=J.arrays(J.cfg(J.RUNS['holdout'][1]))
 p=np.load(E/'JointTalentCandidateParameters.npz');c=(p['thresholds'],p['awards'],p['aging']);d=p['draft']
 ref=list(J.snapshot(J.REF)[0].values());arms=[(0,1,0)]
 for off in (.25,.5,.75):
  for de in (.4,.6,.8):
   for gate in (0,3):arms.append((off,de,gate))
 scores=[]
 for arm in arms:
  conf=feedback_arm(c,base,*arm);z=[]
  for seed in (0,1):
   r,counts=dynamic('holdout',train,models,roles,conf,seed,draft=d);z.append(cost(r,ref))
  scores.append((float(np.mean(z)),arm));print('closed-loop arm',arm,round(float(np.mean(z)),2),flush=True)
 scores.sort()
 print('top',scores[:5])
 # First heldout run is candidate selection, second is independent confirmation.
 best=scores[0][1];print('selected',best,flush=True);conf=feedback_arm(c,base,*best)
 for arm in ('holdout','confirm'):
  for seed in range(5):
   r,counts=dynamic(arm,train,models,roles,conf,seed,draft=d);J.print_metrics('refined '+arm+' '+str(seed),J.metrics(r))
 print('native cell differences relative SIM016',*[int(np.sum(x!=y)) for x,y in zip(conf,base)])
 # Only store inspection parameters, do not build or deploy an unapproved candidate.
 np.savez_compressed(E/'JointFeedbackCandidateParameters.npz',thresholds=conf[0],awards=conf[1],aging=conf[2],draft=d)
 return conf,d
def replay_candidate():
 train=load('train');models=fit_retention(train);roles=fit_roles(train)
 p=np.load(E/'JointTalentCandidateParameters.npz');c=(p['thresholds'],p['awards'],p['aging']);d=p['draft']
 for arm in ('holdout','confirm'):
  for seed in range(5):
   r,counts=dynamic(arm,train,models,roles,c,seed,draft=d);J.print_metrics('SIM017 '+arm+' '+str(seed),J.metrics(r))


def slot_examples(data):
 rows=[];y=[]
 for yr in range(2026,2040):
  a=data[data[:,Y]==yr];b=data[data[:,Y]==yr+1];fa=a[a[:,TG]==1009];rook=b[(b[:,EXP]==0)&(b[:,GEN]==1)]
  # Next rookie market size is an input to this vintage forecast, not roster placement.
  # No future club player identities or future room headcounts enter features.
  for p in range(21):
   if p==2:continue
   room=a[a[:,POS]==p];market=fa[fa[:,POS]==p];entry=rook[rook[:,POS]==p]
   league=np.sum(room[:,TG]<32)/32
   for t in range(32):
    q=room[room[:,TG]==t]
    features=[1,yr==2026,len(q),league,len(market)/32,np.sum(market[:,OV]>=75)/32,len(entry)/32,np.sum(q[:,TERM]<=1),np.sum(q[:,AGE]>=30),np.sum(q[:,OV]>=80),np.sum(q[:,OV]<70)]
    features.extend(float(p==i) for i in range(21))
    features.extend(float(p==i)*len(q) for i in range(21))
    rows.append(features);y.append(np.sum((b[:,POS]==p)&(b[:,TG]==t)))
 return np.array(rows,float),np.array(y,float)
def slot_test():
 a,b=slot_examples(load('train'));w=ridge(a,b,5)
 for arm in ('holdout','confirm'):
  x,y=slot_examples(load(arm));p=np.maximum(0,x@w);old=x[:,2]
  # Expected room count; not an integer league-capacity allocator yet.
  print('room demand',arm,'room MAE previous/model',np.mean(abs(old-y)),np.mean(abs(p-y)), 'league totals prev/model/actual',np.round([old.sum()/14,p.sum()/14,y.sum()/14],1).tolist())


def validate():
 # Valid inputs all read from local immutable archives. Fitted models never see holdout labels.
 for arm in J.RUNS:
  x=load(arm)
  assert len({(int(r[Y]),int(r[UID])) for r in x})==len(x)
  for y in range(2027,2041):
   assert int(np.sum(x[:,Y]==y))==2048
  assert set(np.unique(x[:,TG]))<=set(range(32))|{1009}
  assert np.all((x[:,F:]>=0)&(x[:,F:]<=99))
 train=load('train');models=fit_retention(train);roles=fit_roles(train)
 for arm in ('holdout','confirm'):
  base=J.arrays(J.cfg(J.RUNS[arm][1]));r,c=dynamic(arm,train,models,roles,base,0)
  x=load(arm)
  for i,(m,a,o) in enumerate(r):
   year=2026+i
   actual=x[(x[:,Y]==year)&(x[:,TG]<32)]
   assert len(m)==len(actual)
   assert np.array_equal(np.bincount(m[:,2],minlength=21),np.bincount(actual[:,POS],minlength=21))
   assert len(set(m[:,UID]))==len(m)
   assert np.all((a>=0)&(a<=99))
   assert c[i][1]+c[i][2]==len(x[x[:,Y]==year])
  print('verified',arm,'capacity, positions, unique player ids, bounded ratings, all 15 years')

# Feedback revision: position/role/age-specific tier sampling and enhanced retention.
# These are forecast changes only. They do not change PLLO, PWRA, PYRA or the game.
FINE_FAMILIES=((0,1,2,3,4,5),(0,2,3,4,5),(0,2,3,4),(0,2,4),(0,6,3,4),(0,6,4),(0,6),(0,))
def refined_features(r,post=True,salary=True):
    x=features(r,post,salary)
    o=r[:,P_OV if post else OV];a=r[:,AGE];e=r[:,EXP];g=r[:,G];prim=r[:,DEP]==0
    extra=[o>=90,o>=95,np.maximum(0,a-27)/5,np.maximum(0,a-32)/5,np.maximum(0,e-8)/4]
    for j in range(17):
        b=g==j
        extra.extend([b*(o>=90),b*np.maximum(0,a-27)/5,b*np.maximum(0,a-32)/5,b*prim])
    return np.column_stack([x,*extra])

def fine_keys(meta,ov):
    # Native group + natural side; five-point OVR bands, actual rank through rank 3+,
    # career phase and three-year service bands. No inherited/generated adjustment.
    return np.column_stack((meta[:,3],meta[:,2],ov//5,meta[:,6],
                            np.minimum(3,meta[:,7]),np.minimum(4,meta[:,5]//3),J.tier_np(ov)))

def fine_donor_map(d):
    a=fine_keys(d,d[:,8]);v=defaultdict(list)
    for i,row in enumerate(a):
        for s in FINE_FAMILIES:v[(s,tuple(row[list(s)]))].append(i)
    rate=(d[:,14]+d[:,17]+d[:,20])/np.maximum(1,d[:,16]+d[:,19]+d[:,22])
    pools={k:np.array(z)[np.argsort(rate[z])] for k,z in v.items()}
    return pools,J.persistent_donor_map(d)[1]

def fine_draw(meta,x,d,idx,rng,latent):
    pools,rho=idx;a=fine_keys(meta,J.overall_np(meta[:,2],x));sel=np.empty(len(meta),int)
    unique,inv=np.unique(a,axis=0,return_inverse=True)
    for i,row in enumerate(unique):
        m=inv==i;g=int(row[0]);options=[(s,tuple(row[list(s)])) for s in FINE_FAMILIES]
        # Back off with at least 12 player-season rows.
        pool=next((pools[u] for u in options if len(pools.get(u,[]))>=12),pools[options[-1]])
        z=np.where(rng.random(m.sum())<np.sqrt(rho.get(g,.2)),latent[m],rng.random(m.sum()))
        sel[m]=pool[np.minimum(len(pool)-1,(z*len(pool)).astype(int))]
    return d[sel]

def prepare_forecast(profile='refined',train_arms=('train',)):
    """Prepare a fit from explicitly named archives. Never infer training from the evaluation arm.
    refined uses detailed donor cells and age/elite retention interactions.
    retention uses the coarse donor cells and enhanced retention only;
    baseline is the original coarse donor / original retention comparator.
    """
    if profile not in ('baseline','retention','refined'):raise ValueError(profile)
    if not train_arms or len(set(train_arms))!=len(train_arms):raise ValueError('training arms must be nonempty and distinct')
    train=np.concatenate([load(a) for a in train_arms])
    tr=np.concatenate([J.load_data(a)[1] for a in train_arms])
    feat=features if profile=='baseline' else refined_features
    models=fit_retention(train,feat)
    # Room IDs are scoped to the archive. Fit tie-break roles on one archive only;
    # never accidentally merge same-year/team/position rooms from two independent careers.
    roles=fit_roles(load(train_arms[0]))
    idx=fine_donor_map(tr) if profile=='refined' else J.persistent_donor_map(tr)
    ctx=(tr,idx,fit_rookie(train,feat),contract_proxies(train))
    return dict(train=train,models=models,roles=roles,context=ctx,feature_fn=feat,
                donor_sampler=fine_draw if profile=='refined' else None,profile=profile,training_arms=tuple(train_arms))

def forecast_profile(arm,config,seed=0,profile='refined',train_arms=('train',),draft=None,source_override=None,prepared=None):
    if arm in train_arms:raise ValueError('evaluation archive must not be a training archive')
    p=prepare_forecast(profile,train_arms) if prepared is None else prepared
    if p['profile']!=profile or p['training_arms']!=tuple(train_arms):raise ValueError('prepared model does not match requested profile/training')
    args={k:v for k,v in p.items() if k not in ('profile','training_arms')}
    return dynamic(arm,config=config,seed=seed,draft=draft,source_override=source_override,**args)

def revision_metrics(r):
    v=J.metrics(r)
    return np.r_[v[0][1:].ravel(),v[1],v[2],v[3]]
def revision_error(p,a):
    return np.r_[abs(p[:12].reshape(3,4)-a[:12].reshape(3,4)).mean(0),
                 abs(p[12:16]-a[12:16]).mean(),abs(p[16]-a[16]),
                 abs(p[17:]-a[17:]).mean()].round(2).tolist()

def replay_levels(meta,x,wv,config):
    # Mirrors J.run_regular while retaining reconstructed tiers. A replay is not a native award log.
    T,B,_=config;ov=meta[:,8].copy();levels=[]
    for j in range(3):
        q=J.tier_np(ov);t=T[meta[:,3],q,meta[:,6]]
        v=np.trunc((wv[:,3*j]+wv[:,3*j+1]*t[:,0])/wv[:,3*j+2]).astype(int)
        l=np.where(v>=t[:,3],0,np.where(v>=t[:,2],1,np.where(v>=t[:,1],2,np.where(v<t[:,0],4,3))))
        levels.append(l);x=np.clip(x+B[meta[:,3],q,l],0,99)
        ov=np.where(l==3,ov,J.overall_np(meta[:,2],x))
    return np.stack(levels,1),x

def tier_diagnostics(arm,profile,prepared,config,draws=8):
    _,a=J.load_data(arm);meta=a[:,:10];x=a[:,J.START:J.OBS];obs=a[:,J.OBS:J.RES]
    levels=a[:,-3:];ov=a[:,12];nextov=a[:,13];survivor=a[:,11]==1
    donors,idx,_,_=prepared['context']
    sample=prepared['donor_sampler'] or J.draw_persistent
    rng=np.random.default_rng(918);q=np.zeros((len(a),3,5));post=[];nxt=[]
    annual=obs*config[2][meta[:,3],J.tier_np(ov),np.minimum(17,np.maximum(meta[:,4]+1-24,meta[:,5]+1))]//100
    for _ in range(draws):
        ds=sample(meta,x,donors,idx,rng,rng.random(len(a)))
        l,p=replay_levels(meta,x,ds[:,14:23],config);q+=np.eye(5)[l]/draws
        post.append(J.overall_np(meta[:,2],np.clip(p+ds[:,J.RES:J.RES+K],0,99)))
        nxt.append(J.overall_np(meta[:,2],np.clip(annual+ds[:,J.OFF:J.OFF+K],0,99)))
    y=np.eye(5)[levels];gkeys=np.column_stack((meta[:,3],meta[:,8]//10,meta[:,7]==0));macro=[];hi=[]
    for z in np.unique(gkeys,axis=0):
        m=np.all(gkeys==z,axis=1)
        if m.sum()>=25:
            macro.append(np.mean(abs(q[m].mean((0,1))-y[m].mean((0,1))))*100)
            if z[1]>=9:hi.append(abs(q[m,:,0].mean()-y[m,:,0].mean())*100)
    post=np.mean(post,0);nxt=np.mean(nxt,0);older=survivor&(meta[:,4]>=28)&(ov>=85)
    return [round(float(v),4) for v in (np.mean(np.sum((q-y)**2,axis=2)),np.mean(macro),np.mean(hi),
        np.mean(abs(post-ov)),np.mean(abs(nxt[survivor]-nextov[survivor])),np.mean(abs(nxt[older]-nextov[older])))]

def validate_revision(arms=('holdout','confirm','sim018'),seeds=(2,3,4),train_arms=('train',)):
    if set(arms)&set(train_arms):raise ValueError('validation/training overlap')
    forecasts={}
    for profile in ('baseline','retention','refined'):
        prep=prepare_forecast(profile,train_arms)
        for arm in arms:
            cfg=J.arrays(J.cfg(J.RUNS[arm][1]));actual=revision_metrics(J.actual_results(J.load_data(arm)[0]))
            hold=load(arm);z=hold[hold[:,NSTATE]>=-1];X=prep['feature_fn'](z,True,True)
            p=probability(X,prep['models'][True][0]);a=z[:,NSTATE]==1
            elder=(z[:,TG]<32)&(z[:,P_OV]>=85)&(z[:,AGE]>=28)
            print('retention',arm,profile,evaluate(p,a),'elder85+',evaluate(p[elder],a[elder]),flush=True)
            print('tiers / rollover',arm,profile,tier_diagnostics(arm,profile,prep,cfg),flush=True)
            paths=[]
            for seed in seeds:
                r,c=forecast_profile(arm,cfg,seed,profile,train_arms,prepared=prep)
                for i,(m,x,o) in enumerate(r):
                    y=2026+i;actual_rows=hold[(hold[:,Y]==y)&(hold[:,TG]<32)]
                    assert np.array_equal(np.bincount(m[:,2],minlength=21),np.bincount(actual_rows[:,POS],minlength=21))
                    assert len(set(m[:,UID]))==len(m) and np.all((x>=0)&(x<=99))
                    assert c[i][1]+c[i][2]==int(np.sum(hold[:,Y]==y))
                paths.append(revision_metrics(r))
            prediction=np.mean(paths,0)
            forecasts[arm,profile]=prediction
            print('revision',arm,profile,'error',revision_error(prediction,actual),
                  'period',prediction[:12].reshape(3,4).round(1).tolist(),
                  'peak',round(prediction[16],1),round(actual[16],1),flush=True)
    # An equal-weight ensemble is a sensitivity estimate, not a single simulated career.
    for arm in arms:
        a=revision_metrics(J.actual_results(J.load_data(arm)[0]))
        p=(forecasts[arm,'retention']+forecasts[arm,'refined'])/2
        print('revision',arm,'ensemble','error',revision_error(p,a),'period',p[:12].reshape(3,4).round(1).tolist(),
              'peak',round(p[16],1),round(a[16],1),flush=True)

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('stage',choices=['extract','fit','dynamic','scores','candidate','sweep','slots','validate','revision']);p.add_argument('--arm',choices=J.RUNS);p.add_argument('--training',nargs='+',choices=J.RUNS,default=['train']);p.add_argument('--seeds',nargs='+',type=int,default=[2,3,4]);a=p.parse_args()
 if a.stage=='extract':extract(a.arm)
 elif a.stage=='fit':fit_all()
 elif a.stage=='dynamic':feedback_test()
 elif a.stage=='scores':feedback_scores()
 elif a.stage=='candidate':replay_candidate()
 elif a.stage=='sweep':sweep()
 elif a.stage=='slots':slot_test()
 elif a.stage=='revision':validate_revision((a.arm,) if a.arm else tuple(x for x in ('holdout','confirm','sim018') if x not in a.training),tuple(a.seeds),tuple(a.training))
 else:validate()


