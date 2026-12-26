"""Joint talent calibration. Run from Franchise/Player Progression/Native Research.
Read-only saves, output only explicitly named research artifacts. No game install.
"""
from pathlib import Path
from collections import Counter, defaultdict
from hashlib import sha256
import json, math, argparse, sys
import numpy as np
import replay as R
F=Path('F:/Madden 05')
E=Path('Evidence Data')
ARCH=F/'FranchiseSim'
REF=ARCH/'Run-20261220-170913-27279'/'Reg2026.fra'
RUNS={'train':('Run-20261221-192709-8765','OlRoutineGateTrial.db'),
      'holdout':('Run-20261221-222232-10367','OlRoutineAwardTrial.db')}
PIN={'OlRoutineGateTrial.db':'5f7ce0a54be4d63da4306e4ddf6ad3d9448f4b132cccad7981c7fb95882a6397',
     'OlRoutineAwardTrial.db':'e07aa0c913d67c96ef9c3c52fd6876946a848ef0711a209dcf1ec6426562dec4'}
RUNS['confirm']=('Run-20261221-183853-32076','OlbCbProgressionTrial.db')
PIN['OlbCbProgressionTrial.db']='3e8216dea8ba00c7ba547533fb76a54d65c76fa04c45c41573b0f2e2ccc2e11e'
RUNS['sim018']=('Run-20261221-233336-24291','Joint18RosterAwareTrial.db')
PIN['Joint18RosterAwareTrial.db']='e8786bc0d2028edf79129328e8c6a6ec0bf15d7cfe6824729809a674f996217f'
GAME=F/'MaddenNext27/data0'
PORC=R.idx('PORC','PPOS',R.template(9,GAME))
R.porc=PORC
R.ph=R.idx('PRCP','PDRP',R.template(9,GAME))
ATTR=list(dict.fromkeys([*R.OVR.values(),*R.AGE.values(),*R.DEV.values(),'PTGH']))
POS=R.POS
A={f:i for i,f in enumerate(ATTR)}
OVR_BINS=[0,40,50,55,60,65,70,75,80,85,90,95,99,100]
STAGES=[0,1,4,8,12,40]
def identity(r):return tuple(r[k] for k in ('PGID','POID','PFNA','PLNA','PHGT','PCOL'))
def stage(v):return min(4,np.searchsorted(STAGES,v,side='right')-1)
def cfg(name):
 b=(E/name).read_bytes()
 assert sha256(b).hexdigest()==PIN[name]
 return ({k:v for k,v in R.idx('PLLO','PDRP PRGR PCPH',b).items()},
         {k:{f:R.signed(v[c],5) for c,f in R.DEV.items()} for k,v in R.idx('PWRA','PDRP PLEV PRGR',b).items()},
         R.idx('PYRA','PDRP PRGR PYRP',b),
         [{k:R.signed(v['PSTP'],6) for k,v in R.idx(t,'PSIT PPRD PSTT',b).items()} for t in R.PT])
def snapshot(path,all_players=False):
 b=path.read_bytes()
 players=R.rows('PLAY',b)
 depth={(r['TGID'],r['PPOS'],r['PGID']):r['ddep'] for r in R.rows('DCHT',b)}
 z={}
 for r in players:
  if not all_players and r['TGID']>=32:continue
  r['depth']=depth.get((r['TGID'],r['PPOS'],r['PGID']),99)
  z[identity(r)]=r
 return z,b
def profile(rows):
 x=list(rows); d={'n':len(x)}
 if not x:return d
 for f in ['POVR',*ATTR]:
  v=np.array([r[f] for r in x]);d[f]={'mean':round(float(v.mean()),3),'p10/p50/p90':np.quantile(v,[.1,.5,.9]).round(2).tolist(),
     'bins':np.histogram(v,OVR_BINS)[0].tolist()}
 d['age']=np.quantile([r['PAGE'] for r in x],[.1,.5,.9]).round(2).tolist()
 return d
def reference():
 r,_=snapshot(REF); assert len(r)==1760
 groups={}
 for pos in range(21):
  for st in range(5):
   for role in ('all','primary','other'):
    z=[x for x in r.values() if x['PPOS']==pos and stage(x['PYRP'])==st and (role=='all' or (x['depth']==0)==(role=='primary'))]
    groups[f'{POS[pos]}:{STAGES[st]}-{STAGES[st+1]-1}:{role}']=profile(z)
 out={'source':str(REF),'sha256':sha256(REF.read_bytes()).hexdigest(),'reference_n':len(r),'audit':'2.5.0','stages':STAGES,'bins':OVR_BINS,'roles':'natural DCHT rank 0 and all others; not snap-certified','league':profile(r.values()),'by_position_stage_role':groups}
 (E/'JointTalentReference.json').write_text(json.dumps(out,indent=1),encoding='ascii')
 print('STEP 1',len(groups),'position/stage/role cells; nonempty',sum(x['n']>0 for x in groups.values()))
 for st in range(5):
  z=[x for x in r.values() if stage(x['PYRP'])==st]; print('reference',STAGES[st],len(z),round(np.mean([x['POVR'] for x in z]),2),[sum(x['POVR']>=t for x in z) for t in [80,85,90,95]])
 assert sum(g['n'] for k,g in groups.items() if k.endswith(':all'))==len(r)
 return r
def raw_array(r):return np.array([r[f] for f in ATTR],dtype=np.int16)
def ov_scalar(pos,x):
 return R.overall(pos,{f:int(x[i]) for i,f in enumerate(ATTR)})
def regular(x,g,windows,config):
 pl,pw,_,_=config; z=x.copy();levels=[]
 for scores in windows:
  q=R.tier(z['POVR']);t=pl[g,q,z['PCPH']]
  val=R.div(sum(t['PLSP'] if v is None else v for v in scores),len(scores))
  l=next((l for l,k in enumerate(('PL3P','PL2P','PL1P')) if val>=t[k]),4 if val<t['PLSP'] else 3)
  levels.append(l)
  if l!=3:
   for f,v in pw[g,l,q].items():z[f]=R.clip(z[f]+v)
   z['POVR']=R.overall(z['PPOS'],z)
 return z,levels
def extract(arm):
 run,db=RUNS[arm]; config=cfg(db);R.pt=config[3]
 data=[]; opens=[]; init=set()
 for y in range(2026,2041):
  pre,b=snapshot(ARCH/run/f'Reg{y}.fra');post,p=snapshot(ARCH/run/f'Post{y}.fra')
  if y==2026:init=set(snapshot(ARCH/run/f'Reg{y}.fra',True)[0])
  nxt=snapshot(ARCH/run/f'Reg{y+1}.fra')[0] if y<2040 else {}
  def ix(t):return {(r['TGID'],r['SEWN'],r.get('PGID')):r for r in R.rows(t,p) if r['SEWT']==25 and r['SEYR']==y-2026}
  tabs={t:ix(t) for t in ('BOFF','BOLN','BDEF','BKIC','BKPR','BTES')}
  teams={r['TGID']:r for r in R.rows('TEAM',p) if r['TGID']<32}
  sched=R.rows('SCHD',p);playoff={r[k] for r in sched if r['SEWT'] in (50,75,100,125) and r['GSTA'] in (2,3,4) for k in ('GHTG','GATG')}
  games=defaultdict(list)
  for r in sched:
   if r['SEWT']==25 and r['GSTA'] in (2,3,4):
    for h,a,hs,as_ in [('GHTG','GATG','GHSC','GASC'),('GATG','GHTG','GASC','GHSC')]:
     games[r[h]].append((r['SEWN'],r[a],r[hs],r[as_]))
  match=0
  for k,x in pre.items():
   z=post.get(k);n=nxt.get(k);pos=x['PPOS'];g=R.GROUP[pos];tg=x['TGID'];pid=x['PGID']
   meta=[y,pid,pos,g,x['PAGE'],x['PYRP'],x['PCPH'],min(x['depth'],4),x['POVR'],int(k not in init)]
   opens.append([*meta,*raw_array(x).tolist()])
   if not z or z['PPOS']!=pos or z['TGID']!=tg or z['PYRP']!=x['PYRP']:continue
   table=tabs['BOFF' if g<=4 else 'BOLN' if g<=7 else 'BDEF' if g<=14 else 'BKIC']
   parts=[[],[],[]]
   for wk,opp,ours,theirs in sorted(games[tg]):
    w=0 if wk<5 else 1 if wk<11 else 2
    v=table.get((tg,wk,pid))
    if v is None:parts[w].append(None);continue
    v={**v,**(tabs['BKPR'].get((tg,wk,pid)) or dict(grkt=0,grpt=0,grpy=0,grky=0))}
    for f,bits in [('gaya',12),('guya',11),('gcya',11),('grpy',11),('grky',11),('gpya',11)]:
     if f in v:v[f]=R.signed(v[f],bits)
    own=g<=7 or g>=15
    try:parts[w].append(R.points(g,w+1,R.situation(g,teams[opp]),v,tabs['BTES'][tg if own else opp,wk,None],ours if own else theirs))
    except (KeyError,AssertionError):break
   else:
    if not all(parts):continue
    pred,levels=regular(x,g,parts,config)
    observed=raw_array(z)
    resid=observed-raw_array(pred)
    # actual postseason and any unmodeled source effects; retain as a separate residual.
    new=n is not None and n['PPOS']==pos and n['PYRP']==x['PYRP']+1
    after=raw_array(n) if new else np.zeros(len(ATTR),dtype=np.int16)
    yearly=R.annual(pos,z['POVR'],z['PAGE'],z['PYRP'],z) if new else z
    off=after-raw_array(yearly) if new else np.zeros(len(ATTR),dtype=np.int16)
    # use installed table for exact annual predictor, not stock
    if new:
     row=config[2][g,R.tier(z['POVR']),min(17,max(n['PAGE']-24,n['PYRP']))]
     yearly=raw_array(z).copy()
     for f,t in R.AGE.items():yearly[A[t]]=R.clip(int(z[t])*row[f]//100)
     off=after-yearly
    # each window stores present-point sum, missing games, total; allows native PLSP to depend on current rating tier.
    wv=[i for win in parts for i in (sum(v for v in win if v is not None),sum(v is None for v in win),len(win))]
    data.append([*meta,int(tg in playoff),int(new),z['POVR'],n['POVR'] if new else -1,*wv,*raw_array(x).tolist(),*observed.tolist(),*resid.tolist(),*off.tolist(),*levels])
    match+=1
  print(arm,y,len(pre),match,flush=True)
 out=np.array(data,dtype=np.int16); op=np.array(opens,dtype=np.int16)
 np.savez_compressed(E/f'JointTalent-{arm}.npz',transition=out,opening=op,attrs=np.array(ATTR),run=np.array(run),pin=np.array(PIN[db]))
 print('STEP 2 INPUT',arm,out.shape,op.shape,flush=True)

# Array model: calibrated on independent recorded histories, then evaluated with holdout roster events.
K=len(ATTR); START=23; OBS=START+K; RES=OBS+K; OFF=RES+K
WEIGHTS=np.array([[R.fl(PORC[p,][col]) if col in PORC[p,] else 0 for col in R.OVR] for p in range(21)])
W=np.zeros((21,K))
for j,f in enumerate(R.OVR.values()):W[:,A[f]]=WEIGHTS[:,j]
lo=np.array([R.fl(PORC[p,]['PRDL']) for p in range(21)])
hi=np.array([R.fl(PORC[p,]['PRDH']) for p in range(21)])
den=(hi-lo)*W.sum(1)*R.f(0x80E998)
def overall_np(p,x):return np.clip(np.floor(((x*W[p]).sum(1)-lo[p]*W[p].sum(1))/den[p]+.5),12,99).astype(np.int16)
def tier_np(o):return 5-np.searchsorted([60,70,76,82,90],o,side='right')
def arrays(config):
 pl,pw,py,_=config
 T=np.zeros((17,6,3,4),dtype=np.int16)
 B=np.zeros((17,6,5,K),dtype=np.int16)
 Y=np.full((17,6,18,K),100,dtype=np.int16)
 for (g,q,c),t in pl.items():T[g,q,c]=[t[k] for k in ('PLSP','PL1P','PL2P','PL3P')]
 for (g,l,q),t in pw.items():
  if l!=3:
   for f,v in t.items():B[g,q,l,A[f]]=v
 for (g,q,y),t in py.items():
  for f,a in R.AGE.items():Y[g,q,y,A[a]]=t[f]
 return T,B,Y
def load_data(arm):
 d=np.load(E/f'JointTalent-{arm}.npz');assert list(d['attrs'])==ATTR
 assert str(d['run'])==RUNS[arm][0] and str(d['pin'])==PIN[RUNS[arm][1]],'stale progression cache'
 return d['opening'],d['transition']
def mods(base,scale=1.,older=0,bygroup=None,top=1.):
 T,B,Y=[v.copy() for v in base]
 # Only positive rating awards, not score weights, cutoffs, negative awards or durability.
 # Restrict to current 76-89 players; 90+ awards remain viable unless specifically varied.
 ignored={A['PSTA'],A['PKRT']}
 for g in range(17):
  s=scale if bygroup is None else bygroup[g]
  for q in (1,2):
   for l in range(3):
    rate=s if q==1 else (1+s)/2
    if l==0:rate=(1+rate)/2
    for a in range(K):
     if a not in ignored and B[g,q,l,a]>0:B[g,q,l,a]=int(np.floor(B[g,q,l,a]*rate+.5))
  for l in range(3):
   for a in range(K):
    if a not in ignored and B[g,0,l,a]>0:B[g,0,l,a]=int(np.floor(B[g,0,l,a]*top+.5))
  if older and g<15:
   # Native annual physical declines only, prime-age veterans retain stock levels.
   for q in (0,1):
    for agex in range(8,18):
     for a in [A[f] for f in ('PSPD','PAGI','PACC','PSTR','PTHP','PJMP')]:
      if W[np.array(R.GROUP)==g,a].max()>0:
       Y[g,q,agex,a]=max(80,Y[g,q,agex,a]-older)
 return T,B,Y
def run_regular(meta,x,wv,config,ov=None):
 T,B,_=config
 g=meta[:,3];p=meta[:,2];phase=meta[:,6];ov=overall_np(p,x) if ov is None else ov.copy()
 for j in range(3):
  q=tier_np(ov);t=T[g,q,phase]
  value=np.trunc((wv[:,3*j]+wv[:,3*j+1]*t[:,0])/wv[:,3*j+2]).astype(int)
  level=np.where(value>=t[:,3],0,np.where(value>=t[:,2],1,np.where(value>=t[:,1],2,np.where(value<t[:,0],4,3))))
  x=np.clip(x+B[g,q,level],0,99);ov=np.where(level==3,ov,overall_np(p,x))
 return x
def donor_map(d):
 idx=defaultdict(list)
 for i,r in enumerate(d):
  g,q,c,d0=int(r[3]),int(tier_np(r[8])),int(r[6]),int(r[7]==0)
  for k in [(g,q,c,d0),(g,q,d0),(g,q),(g,d0),(g,)]:idx[k].append(i)
 return {k:np.array(v) for k,v in idx.items()}
def draw(meta,x,d,idx,rng):
 q=tier_np(overall_np(meta[:,2],x));sel=np.empty(len(meta),int)
 keys=np.column_stack((meta[:,3],q,meta[:,6],meta[:,7]==0))
 for k in np.unique(keys,axis=0):
  g,t,c,d0=(int(v) for v in k);mask=np.all(keys==k,axis=1)
  # Minimum support and broad fallback for very rare tiers.
  options=[(g,t,c,d0),(g,t,d0),(g,t),(g,d0),(g,)]
  pool=next((idx[u] for u in options if len(idx.get(u,[]))>=8),None)
  if pool is None:pool=idx[(g,)]
  sel[mask]=rng.choice(pool,int(mask.sum()))
 return d[sel]
def forecast(op,tr,config,seed=0,donors=None,donoridx=None,draft=None,baseline=None):
 rng=np.random.default_rng(seed);carry={};results=[];persistent=np.random.default_rng(seed+7919).random(65536)
 for y in range(2026,2041):
  o=op[op[:,0]==y];meta=o[:,:10].copy();x=o[:,10:].copy()
  for i,r in enumerate(meta):
   pid=int(r[1]);old=carry.get(pid)
   if old is not None and int(r[2])==old[0] and int(r[5])==old[1]+1 and int(r[4])==old[2]+1:x[i]=old[3]
   elif draft is not None and y>2026 and r[9] and r[5]==0:
    x[i]=np.clip(x[i]+draft[r[3]],0,99)
    # Native generator acceptance cap. The translation model cannot simulate redraws; cap by rolling back the last shift.
    if ov_scalar(int(r[2]),x[i])>85:
     while ov_scalar(int(r[2]),x[i])>85 and np.any(x[i]>o[i,10:]):
      j=int(np.argmax((x[i]-o[i,10:])*W[int(r[2])]))
      if x[i,j]<=o[i,10+j]:break
      x[i,j]-=1
  ov=np.where(np.all(x==o[:,10:],axis=1),meta[:,8],overall_np(meta[:,2],x));results.append((meta.copy(),x.copy(),ov.copy()))
  d=tr[tr[:,0]==y];lookup={int(r[1]):r for r in d}
  valid=np.array([i for i,r in enumerate(meta) if int(r[1]) in lookup])
  m=meta[valid];a=x[valid];actual=np.array([lookup[int(r[1])] for r in m])
  ds=actual if donors is None else (draw_persistent(m,a,donors,donoridx,rng,persistent[(m[:,1].astype(int)*31+(m[:,4]-m[:,5]).astype(int))%65536]) if isinstance(donoridx,tuple) else draw(m,a,donors,donoridx,rng))
  pred=run_regular(m,a,ds[:,14:23],config,ov[valid])
  res=ds[:,RES:RES+K].copy()
  # Postseason/camp residual remains recorded, not fabricated as a native award log.
  pred=np.clip(pred+res,0,99)
  q=tier_np(overall_np(m[:,2],pred));age=np.minimum(17,np.maximum(m[:,4]+1-24,m[:,5]+1))
  pred=(pred*config[2][m[:,3],q,age])//100
  pred=np.clip(pred+ds[:,OFF:OFF+K],0,99)
  carry={int(r[1]):(int(r[2]),int(r[5]),int(r[4]),t) for r,t,n in zip(m,pred,actual[:,11]) if n}
 return results
def actual_results(op):
 return [(o[:,:10],o[:,10:],o[:,8]) for y in range(2026,2041) for o in [op[op[:,0]==y]]]
def metrics(result):
 counts=np.array([[sum(o>=t)*1759/len(o) for t in (90,95,99)]+[sum((m[:,2]==0)&(o>=90))] for m,x,o in result])
 out=np.array([counts[0],counts[1:5].mean(0),counts[5:10].mean(0),counts[10:15].mean(0)])
 cohort=defaultdict(list)
 for m,x,o in result:
  for year in range(2027,2034):
   b=(m[:,9]==1)&(m[:,5]>=4)&(m[:,5]<=7)&(m[:,0]-m[:,5]==year)
   if b.any():cohort[year].extend(o[b].tolist())
 mat=np.array([[100*np.mean(np.array(v)>=t) for t in (80,85,90,95)] for v in cohort.values()]).mean(0)
 # Raw positional late elite counts and level mean, compared with reference separately.
 pos=np.array([[sum((m[:,2]==p)&(o>=90)) for p in range(21)] for m,x,o in result]).mean(0)
 late=np.array([[sum((m[:,2]==p)&(o>=90)) for p in range(21)] for m,x,o in result[10:]]).mean(0)
 return out,mat,counts[:,0].max(),late
def print_metrics(label,metric):
 a,b,c,d=metric
 print(label,'period',np.round(a,1).tolist(),'mature',np.round(b,1).tolist(),'peak',round(c,1),'late90 pos',np.round(d,1).tolist(),flush=True)
def loss(z):
 a,mat,peak,late=z
 lo=np.array([96,29,1,4]);hi=np.array([136,37,5,7]);scale=np.array([40,8,4,3])
 # All periods, not a final-year-only or pooled average.
 err=np.maximum(lo-a[1:],0)+np.maximum(a[1:]-hi,0)
 mlo=np.array([44.6,22,8.2,.7]);mhi=np.array([54.6,32,14.2,4.7])
 em=np.maximum(mlo-mat,0)+np.maximum(mat-mhi,0)
 return float((err/scale).sum()+2*(em/(mhi-mlo)).sum()+max(0,peak-136)/40)
def model():
 trainop,train=load_data('train');op,tr=load_data('holdout')
 base=arrays(cfg(RUNS['holdout'][1]));trainbase=arrays(cfg(RUNS['train'][1]));idx=donor_map(train)
 print_metrics('actual train',metrics(actual_results(trainop)))
 print_metrics('actual HOLDOUT',metrics(actual_results(op)))
 print_metrics('paired actual-input control',metrics(forecast(op,tr,base)))
 for seed in range(5):
  print_metrics('held-out donor model '+str(seed),metrics(forecast(op,tr,base,seed,train,idx)))
 # Candidate screening after holdout. Native payout/annual controls only.
 scores=[]
 for scale in (1.,.75,.5,.25,0.):
  for age in (0,1,2):
   for top in (1.,.75):
    c=mods(base,scale,age,top=top)
    v=metrics(forecast(op,tr,c));w=metrics(forecast(trainop,train,mods(trainbase,scale,age,top=top)))
    score=(loss(v)+loss(w))/2
    scores.append((score,scale,age,top,v,w))
 for score,s,a,t,v,w in sorted(scores,key=lambda z:z[0])[:10]:
  print('SCREEN',round(score,2),s,a,t,flush=True);print_metrics(' holdout archive',v);print_metrics(' train archive',w)
 best=sorted(scores,key=lambda z:z[0])[0]
 print('best progression-only',best[:4],flush=True)
 return best


# Joint search: define diagnostic career-stage and positional targets using the immutable reference.
# These are scoring preferences for candidate comparison, not new acceptance tolerances.
def reference_group():
 r,_=snapshot(REF)
 return {g:[v for v in r.values() if R.GROUP[v['PPOS']]==g] for g in range(17)}
def draft_offsets(op,ref):
 # Native PDRP groups share recipe rows. Compare retained Week1 rookies only.
 shifts=np.zeros((17,K),dtype=np.int16)
 ath=('PSTR','PAGI','PSPD','PACC','PJMP')
 for g,z in ref.items():
  a=[r for r in z if r['PYRP']==0]
  b=op[(op[:,0]>2026)&(op[:,3]==g)&(op[:,5]==0)&(op[:,9]==1)]
  if len(a)<4 or not len(b):continue
  mask=np.any(W[np.array(R.GROUP)==g]>0,axis=0)
  for f in ath:mask[A[f]]=g not in (15,16)
  # Preserve existing injury settings. They have a separate audit failure.
  for f in ('PINJ','PSTA','PTGH','PKRT'):mask[A[f]]=False
  # Exact shift of the available native ranges, not a replacement of the variance or correlation.
  target=np.mean([raw_array(r) for r in a],axis=0)
  diff=(target-b[:,10:].mean(0))*len(a)/(len(a)+4)
  shifts[g]=np.where(mask,np.clip(np.rint(diff),-12,12),0).astype(np.int16)
 return shifts
def group_config(base,g,s,a,t,gate):
 conf=mods(base,s,a,top=t)
 for i in (0,1,2):
  # Keep exceptional threshold potentially reachable; nudge low/middle/top together.
  conf[0][g,1,:,i+1]=np.minimum(255,conf[0][g,1,:,i+1]+int(gate*(1+i*.25)))
 return conf
def group_cost(res,rr,g):
 target=np.array([r['POVR'] for r in rr])
 targetprime=np.array([r['POVR'] for r in rr if 4<=r['PYRP']<=7])
 targetrook=np.array([r['POVR'] for r in rr if r['PYRP']==0])
 def count(o):return np.array([np.sum(o>=t) for t in (90,95,99)])
 goals=count(target).astype(float)
 # Use same count center and reference shape, not hard position quotas.
 # QB center is explicitly audit RAT-05; global gates are separately scored afterward.
 tol=np.maximum([1.0,.65,.35],goals*np.array([.25,.35,.5]))
 actual=np.array([count(o) for m,x,o in res])
 means=np.array([actual[1:5].mean(0),actual[5:10].mean(0),actual[10:15].mean(0)])
 dist=np.maximum(abs(means-goals)-tol,0)/tol
 score=(dist*np.array([1.0,1.3,.6])).sum()
 score+=max(0,actual[:,0].max()-goals[0]-tol[0]*1.5)/(tol[0]*1.5)
 bands=np.array([np.histogram(o,OVR_BINS)[0]/len(o) for m,x,o in res])
 targetbands=np.histogram(target,OVR_BINS)[0]/len(target)
 score+=np.sum(abs(bands[10:].mean(0)-targetbands))*4
 # Mature stage quality versus each room, not uniform league-wide shares.
 mat=[o[(m[:,9]==1)&(m[:,5]>=4)&(m[:,5]<=7)&(m[:,0]-m[:,5]>=2027)&(m[:,0]-m[:,5]<=2033)] for m,x,o in res]
 mat=np.concatenate(mat)
 if len(mat) and len(targetprime):
  score+=4*np.sum(abs(np.array([np.mean(mat>=q)-np.mean(targetprime>=q) for q in (80,85,90,95)])))
 if len(targetrook):
  rook=np.concatenate([o[(m[:,9]==1)&(m[:,5]==0)] for m,x,o in res[1:]])
  if len(rook):score+=abs(rook.mean()-targetrook.mean())/3
 return score
def screen_joint():
 trainop,train=load_data('train');hop,htr=load_data('holdout')
 bases=[arrays(cfg(RUNS[a][1])) for a in ['train','holdout']]
 ref=reference_group()
 offsets=draft_offsets(np.concatenate([trainop,hop]),ref)
 print('STEP 4 retained-rookie native trait target shifts',[(g,{f:int(offsets[g,A[f]]) for f in ATTR if offsets[g,A[f]]}) for g in range(17)],flush=True)
 # Small, explicit per-group arm set; all retain existing score weights and negative packages.
 arms=[(1,0,1,0),(.75,0,1,0),(.5,0,1,0),(.25,0,1,0),(.1,0,1,0),(.5,1,1,0),(.5,2,1,0),(.75,1,1,0),(.75,2,1,0),(.25,1,1,0),(.25,2,1,0),(.5,1,1.5,0),(.75,1,1.5,0),(.25,1,1.5,0),(.5,2,1.5,0),(.5,0,1.5,3),(.25,0,1.5,6),(.75,1,1.5,6),(.75,0,1,8),(1,1,1,8),(1,2,1.5,8),(1,0,1,8),(1,0,1,16),(1.25,0,1,0),(1.5,0,1,0),(1.25,0,1.5,0),(1.5,0,1.5,0)]
 choices={}
 for g in range(17):
  if not ref[g]:continue
  train_g=(trainop[trainop[:,3]==g],train[train[:,3]==g]);hold_g=(hop[hop[:,3]==g],htr[htr[:,3]==g])
  if not len(train_g[0]) or not len(hold_g[0]):continue
  best=[]
  for s,a,t,gate in arms:
   for df in (.75,1.0,1.25):
    draft=np.rint(offsets*df).astype(np.int16)
    vals=[]
    for base,d in zip(bases,(train_g,hold_g)):
     r=forecast(*d,group_config(base,g,s,a,t,gate),draft=draft)
     vals.append(group_cost(r,ref[g],g))
    best.append((sum(vals)/2,s,a,t,gate,df,vals))
  best.sort()
  choices[g]=best[:3]
  print(g,'best',best[:3],flush=True)
 # Use best per-position proposals and compare global audit, both runs and independent check.
 return choices,offsets
def compose(base,choices,offsets,rank=0):
 out=[z.copy() for z in base];d=np.zeros_like(offsets)
 for g,opts in choices.items():
  _,s,a,t,gate,df,_=opts[min(rank,len(opts)-1)]
  c=group_config(base,g,s,a,t,gate)
  for i in range(3):out[i][g]=c[i][g]
  d[g]=np.rint(offsets[g]*df).astype(np.int16)
 return out,d
def joint():
 choices,offsets=screen_joint()
 payload={'choices':{str(g):v for g,v in choices.items()},'offsets':offsets.tolist()}
 (E/'JointTalentScreen.json').write_text(json.dumps(payload,indent=1),encoding='ascii')
 for arm in ('train','holdout','confirm'):
  op,tr=load_data(arm);base=arrays(cfg(RUNS[arm][1]));c,d=compose(base,choices,offsets)
  print_metrics(arm+' control',metrics(actual_results(op)))
  print_metrics(arm+' combined',metrics(forecast(op,tr,c,draft=d)))
  print('combined loss',arm,loss(metrics(forecast(op,tr,c,draft=d))),flush=True)
 return choices,offsets


def build_candidate(choices=None,offsets=None,output=None,parameters=None):
 import csv
 from io import StringIO
 root=Path('../../..').resolve()
 sys.path.insert(0,str(root/'Database/Tools'))
 from table_codec import export_csv,import_csv
 from db_reader import directory
 source=(E/RUNS['holdout'][1]).read_bytes()
 assert sha256(source).hexdigest()==PIN[RUNS['holdout'][1]]
 base=arrays(cfg(RUNS['holdout'][1]));c,d=compose(base,choices,offsets) if parameters is None else parameters
 slot='PSTR PAGI PSPD PACC PAWR PCTH PCAR PTHP PTHA PKPR PKAC PBTK PTAK PPBK PRBK PINJ PSTA PTGH PJMP PKRT'.split()
 final=source;changes={}
 for tag in ('PLLO','PWRA','PYRA','SPAD'):
  text=export_csv(final,None,tag);reader=csv.DictReader(StringIO(text));rows=list(reader)
  for r in rows:
   g=int(r['PDRP'])
   if tag=='PLLO':
    q,ph=int(r['PRGR']),int(r['PCPH'])
    for i,f in enumerate(('PLSP','PL1P','PL2P','PL3P')):r[f]=int(c[0][g,q,ph,i])
   elif tag=='PWRA':
    q,l=int(r['PRGR']),int(r['PLEV'])
    if l!=3:
     for k,f in R.DEV.items():r[k]=int(c[1][g,q,l,A[f]])%32
   elif tag=='PYRA':
    q,y=int(r['PRGR']),int(r['PYRP'])
    for k,f in R.AGE.items():r[k]=int(c[2][g,q,y,A[f]])
   else:
    j=int(r['SPAI'])-30
    if 0<=j<20:
     shift=int(d[g,A[slot[j]]])
     if shift:
      lo,hi=int(r['SPAM']),int(r['SPAA'])
      r['SPAM'],r['SPAA']=max(0,min(99,lo+shift)),max(0,min(99,hi+shift))
  out=StringIO(newline='');w=csv.DictWriter(out,fieldnames=reader.fieldnames,lineterminator='\r\n');w.writeheader();w.writerows(rows)
  final,ch=import_csv(final,None,tag,out.getvalue());changes[tag]=len(ch)
 assert directory(source)==directory(final) and len(final)==len(source)
 for tag,s,e in directory(source)[1]:
  if tag not in changes:assert source[s+4:e+4]==final[s+4:e+4],tag
 # Readback ensures actual values agree with model, including signed packages.
 verify={k: R.rows(k,final) for k in changes}
 assert all(0<=r['PLSP']<r['PL1P']<=r['PL2P']<=r['PL3P']<=255 for r in verify['PLLO'])
 for r in verify['PWRA']:
  g,q,l=r['PDRP'],r['PRGR'],r['PLEV']
  if l!=3:
   assert all(R.signed(r[f],5)==int(c[1][g,q,l,A[a]]) for f,a in R.DEV.items())
 for r in verify['PYRA']:
  assert all(r[f]==int(c[2][r['PDRP'],r['PRGR'],r['PYRP'],A[a]]) for f,a in R.AGE.items())
 for r in verify['SPAD']:
  if 30<=r['SPAI']<=49:assert 0<=r['SPAM']<=r['SPAA']<=99
 # native raw-range sensitivity, independent weighted draws on verified independent rating slots.
 def draws(db,g,uniform):
  tab=defaultdict(list)
  for r in R.rows('SPAD',db):
   if r['PDRP']==g and 30<=r['SPAI']<=49:tab[r['SPAI']].append(r)
  x=np.zeros((len(uniform),K),dtype=np.int16)
  for k,rr in tab.items():
   rr.sort(key=lambda v:v['SAOR']);lo=np.array([v['SPAM'] for v in rr]);hi=np.array([v['SPAA'] for v in rr])
   cut=np.cumsum([v['SPAP'] for v in rr])
   i=np.minimum(len(rr)-1,np.searchsorted(cut,uniform[:,2*(k-30)]*10000+1))
   x[:,A[slot[k-30]]]=lo[i]+np.floor(uniform[:,2*(k-30)+1]*(hi[i]-lo[i]+1)).astype(int)
  p=R.GROUP.index(g);o=overall_np(np.full(len(x),p),x);return o
 print('candidate fields',changes,'sha',sha256(final).hexdigest())
 rng=np.random.default_rng(123)
 for g in range(17):
  if g==2:continue
  u=rng.random((10000,40));a,b=draws(source,g,u),draws(final,g,u)
  def stats(o):
   q=o[(o>=40)&(o<=85)]
   return [round(len(q)/len(o)*100,1),round(float(q.mean()),2),round(float(np.mean(q>=80))*100,2)]
  print('SPAD raw draw group',g,stats(a),stats(b),'retained shift',int(np.sum(d[g])))
 if output:
  p=Path(output)
  if p.exists():raise ValueError('refusing to overwrite candidate')
  assert p.resolve().is_relative_to(E.resolve()),'candidate stays in ignored evidence folder'
  p.write_bytes(final)
  assert p.read_bytes()==final
 return final


def shape(base,arm):
 # Shared rules within a native position group, no inherited/generated discriminator.
 s,a,t,gate,df,style=arm
 z=mods(base,s,a,top=t)
 if style:
  T,B,Y=z;T[:]=base[0];B[:]=base[1]
  for g in range(17):
   # Reduce ordinary positive awards; reserve exceptional awards. Do not touch durability or negative awards.
   for q in (1,2):
    for l in range(3):
     factor=(t if l==0 else s) if q==1 else (1 if l==0 else (1+s)/2)
     for f in R.DEV.values():
      if f not in ('PSTA','PKRT') and B[g,q,l,A[f]]>0:
       B[g,q,l,A[f]]=min(15,int(np.floor(B[g,q,l,A[f]]*factor+.5)))
   # Make elite maintenance selective. Exceptional 90+ package may remain better than low/mid.
   for l in (1,2):
    for f in R.DEV.values():
     if f not in ('PSTA','PKRT') and B[g,0,l,A[f]]>0:
      B[g,0,l,A[f]]=int(np.floor(B[g,0,l,A[f]]*s+.5))
   if style==2:
    for f in R.DEV.values():
     if f not in ('PSTA','PKRT') and B[g,0,0,A[f]]>0:
      B[g,0,0,A[f]]=min(15,int(np.floor(B[g,0,0,A[f]]*t+.5)))
  # Raise thresholds only as an existing table lever; preserve loss cutoff and order.
 if gate:
  for g in range(17):
   for j in range(1,4):z[0][g,1,:,j]=np.minimum(255,z[0][g,1,:,j]+int(gate*(1+(j-1)*.25)))
 return z
def fit_joint():
 trainop,train=load_data('train');hop,htr=load_data('holdout')
 bases=[arrays(cfg(RUNS[a][1])) for a in ['train','holdout']]
 ref=reference_group()
 offset=draft_offsets(np.concatenate([trainop,hop]),ref)
 # Limit non-OVR athletic edits to speed, agility, acceleration, strength. Jump is retained where
 # meaningful to OVR (raw modern jumping baseline is not proof of NFL playing contribution elsewhere).
 for g in range(17):
  if not np.any(W[np.array(R.GROUP)==g,A['PJMP']]>0):offset[g,A['PJMP']]=0
 arms=[(1,0,1,0,1,0)]
 for style in (1,2):
  for s in (.1,.4,.7,1.0):
   for t in (.75,1.25,1.75):
    for age in (0,1):
     arms.append((s,age,t,0,1.0,style))
 arms += [(s,a,t,gate,df,0) for s,a,t,gate,df in [(1,0,1,8,1),(.75,0,1,0,1),(.5,0,1.5,0,1.25),(.25,1,1,0,1.25),(.5,1,1.5,0,1.25),(.75,1,1.5,6,1.25),(1.5,0,1.5,0,1.25),(.75,0,1,8,.75),(1,1,1,8,1.25),(1,0,1,16,.75),(.25,2,1,0,1.25),(.5,0,1.5,0,.75),(1.25,0,1.5,0,.75)]]
 # include existing group choices as a heterogeneous arm.
 old=json.loads((E/'JointTalentScreen.json').read_text());choices={int(g):v for g,v in old['choices'].items()}
 archives=[(trainop,train),(hop,htr)]
 records=[]
 for ii,arm in enumerate(arms):
  vals=[]
  for base,d in zip(bases,archives):
   r=forecast(*d,shape(base,arm),draft=np.clip(np.rint(offset*arm[4]),-12,12).astype(np.int16))
   vals.append(r)
  records.append(vals)
  if ii%10==0:print('refine arm',ii,'of',len(arms),flush=True)
 # Exact group-local decomposition under fixed records; use cached predictions rather than rerunning for each coordinate.
 groups=[g for g in range(17) if ref[g]]
 opt={g:[] for g in groups}
 for i,rr in enumerate(records):
  for g in groups:
   v=[[(m[m[:,3]==g],x[m[:,3]==g],o[m[:,3]==g]) for m,x,o in r] for r in rr]
   l=sum(group_cost(r,ref[g],g) for r in v)/2
   opt[g].append((float(l),i,v))
 # Include first search proposals as an independent option for each group.
 for g in groups:
  for ii,ch in enumerate(choices[g]):
   _,s,a,t,gate,df,_=ch;arm=(s,a,t,gate,df,0)
   v=[]
   for base,d in zip(bases,archives):
    op,tr=d;v.append(forecast(op[op[:,3]==g],tr[tr[:,3]==g],group_config(base,g,s,a,t,gate),draft=np.clip(np.rint(offset*df),-12,12).astype(np.int16)))
   i=len(arms);arms.append(arm)
   opt[g].append((sum(group_cost(r,ref[g],g) for r in v)/2,i,v))
 # Summarize all group metrics as additive arrays for speedy league objective.
 totals=[np.array([len(m) for m,x,o in actual_results(op)]) for op,tr in archives]
 def summary(r):
  cnt=np.array([[sum(o>=t) for t in (90,95,99)]+[sum((m[:,2]==0)&(o>=90))] for m,x,o in r])
  mature=np.zeros((7,5))
  for m,x,o in r:
   for yr in range(2027,2034):
    q=(m[:,9]==1)&(m[:,5]>=4)&(m[:,5]<=7)&(m[:,0]-m[:,5]==yr)
    mature[yr-2027]+=np.array([sum(q)]+[sum(q&(o>=t)) for t in (80,85,90,95)])
  b=np.array([np.histogram(o,OVR_BINS)[0] for m,x,o in r])
  return cnt,mature,b
 for g,v in opt.items():
  opt[g]=[(l,i,[summary(r) for r in vv]) for l,i,vv in v]
 refall=np.array([r['POVR'] for v in ref.values() for r in v])
 rb=np.histogram(refall,OVR_BINS)[0]/len(refall)
 def objective(sel):
  lossall=0
  for j in range(2):
   cnt=sum(opt[g][sel[g]][2][j][0] for g in groups);mat=sum(opt[g][sel[g]][2][j][1] for g in groups);bins=sum(opt[g][sel[g]][2][j][2] for g in groups)
   sc=cnt.astype(float);sc[:,:3]*=1759/totals[j][:,None]
   a=np.array([sc[0],sc[1:5].mean(0),sc[5:10].mean(0),sc[10:].mean(0)])
   mt=(100*mat[:,1:]/mat[:,0,None]).mean(0)
   # Existing audit bands plus rating distribution drift; emphasize late elite scarcity as equally important as peaks.
   lossall+=loss((a,mt,sc[:,0].max(),None))
   lb=bins[10:].sum(0)/totals[j][10:].sum()
   lossall+=5*np.sum(abs(lb-rb))
   # Explicitly penalize falling far outside 95+ target in mature league, which the first room screen did.
   lossall+=max(0,29-a[-1,1])/4
  return lossall/2+.06*sum(opt[g][sel[g]][0] for g in groups)
 bestsel=None;best=1e9
 for init in range(3):
  if init==0:sel={g:min(range(len(opt[g])),key=lambda i:opt[g][i][0]) for g in groups}
  else:sel={g:min(range(len(opt[g])),key=lambda i:opt[g][i][0]+np.random.default_rng(39+g+init).random(len(opt[g]))[i]*3) for g in groups}
  for sweep in range(5):
   prev=objective(sel)
   for g in groups:
    prev_idx=sel[g];win=objective(sel);w=prev_idx
    for k in range(len(opt[g])):
     sel[g]=k;s=objective(sel)
     if s<win:win=s;w=k
    sel[g]=w
   if objective(sel)>=prev-1e-8:break
  v=objective(sel)
  if v<best:best=v;bestsel=sel.copy()
 print('global objective',best,'selected',[(g,arms[opt[g][bestsel[g]][1]]) for g in groups],flush=True)
 selected={g:arms[opt[g][bestsel[g]][1]] for g in groups}
 def calibrated(b):
  c=[z.copy() for z in b];d=np.zeros_like(offset)
  for g,arm in selected.items():
   u=shape(b,arm)
   for i in range(3):c[i][g]=u[i][g]
   d[g]=np.clip(np.rint(offset[g]*arm[4]),-12,12)
  return c,d
 # Independent third archived path, not part of parameter selection.
 for arm in ('train','holdout','confirm'):
  op,tr=load_data(arm);base=arrays(cfg(RUNS[arm][1]));c,d=calibrated(base)
  print_metrics(arm+' refined',metrics(forecast(op,tr,c,draft=d)))
 (E/'JointTalentRefined.json').write_text(json.dumps({'selected':selected,'offsets':offset.tolist()},indent=1),encoding='ascii')
 return selected,offset


def persistent_donor_map(d):
 idx=donor_map(d)
 rate=(d[:,14]+d[:,17]+d[:,20])/np.maximum(1,d[:,16]+d[:,19]+d[:,22])
 # Estimate serial correlation from one training run after conditioning on OVR, age-phase and role.
 vals=np.zeros(len(d));keys=np.column_stack((d[:,3],tier_np(d[:,8]),d[:,6],d[:,7]==0))
 for k in np.unique(keys,axis=0):
  m=np.all(keys==k,axis=1);s=rate[m];vals[m]=(s-s.mean())/max(1,s.std())
 prev={};pairs=defaultdict(list)
 for i,z in enumerate(d):
  k=(int(z[1]),int(z[2]));v=prev.get(k)
  if v is not None and z[0]==d[v,0]+1 and z[4]==d[v,4]+1 and z[5]==d[v,5]+1:pairs[int(z[3])].append((vals[v],vals[i]))
  prev[k]=i
 rho={g:max(0,min(.8,float(np.corrcoef(np.array(v).T)[0,1]))) for g,v in pairs.items()}
 sortedidx={k:v[np.argsort(rate[v])] for k,v in idx.items()}
 return sortedidx,rho
def draw_persistent(meta,x,d,idx,rng,latent):
 pools,rho=idx
 q=tier_np(overall_np(meta[:,2],x));sel=np.empty(len(meta),int)
 keys=np.column_stack((meta[:,3],q,meta[:,6],meta[:,7]==0))
 for k in np.unique(keys,axis=0):
  g,t,c,d0=(int(v) for v in k);mask=np.all(keys==k,axis=1)
  options=[(g,t,c,d0),(g,t,d0),(g,t),(g,d0),(g,)]
  pool=next((pools[u] for u in options if len(pools.get(u,[]))>=8),None)
  if pool is None:pool=pools[(g,)]
  # p^2 is the observed lag-one residual correlation; repeated draw gives persistent performance rank.
  z=np.where(rng.random(int(mask.sum()))<np.sqrt(rho.get(g,.2)),latent[mask],rng.random(int(mask.sum())))
  sel[mask]=pool[np.minimum(len(pool)-1,(z*len(pool)).astype(int))]
 return d[sel]


def advanced_shape(base,arm):
 # q2 (76-81) and q3 (70-75) ordinary development is the main 80+ surplus;
 # rare upper-tail awards remain; adjust prime/decline thresholds and elite maintenance independently.
 s,t,e,early,late,df,age=arm
 T,B,Y=mods(base,1.,age)
 for g in range(17):
  for q in (1,2,3):
   for l in range(3):
    factor=t if l==0 and q<=1 else (1. if l==0 else s if q<=2 else (1+s)/2)
    for f in R.DEV.values():
     if f not in ('PSTA','PKRT') and B[g,q,l,A[f]]>0:
      B[g,q,l,A[f]]=min(15,int(np.floor(B[g,q,l,A[f]]*factor+.5)))
  for l in range(3):
   fac=e if l==0 else s
   for f in R.DEV.values():
    if f not in ('PSTA','PKRT') and B[g,0,l,A[f]]>0:
     B[g,0,l,A[f]]=min(15,int(np.floor(B[g,0,l,A[f]]*fac+.5)))
  # For 82-89/90+, separate early/prime from late-career high performers,
  # preserving increasing positive thresholds and all native loss thresholds.
  for q in (0,1):
   for ph in (0,1,2):
    shift=early if ph<2 else late
    for j in (1,2,3):T[g,q,ph,j]=np.clip(T[g,q,ph,j]+shift,T[g,q,ph,0]+1,255)
 return T,B,Y
def advanced():
 trainop,train=load_data('train');hop,htr=load_data('holdout')
 bases=[arrays(cfg(RUNS[a][1])) for a in ['train','holdout']]
 ref=reference_group();old=json.loads((E/'JointTalentRefined.json').read_text())
 offset=np.array(old['offsets'],dtype=np.int16)
 selected={int(g):tuple(a) for g,a in old['selected'].items()}
 archives=[(trainop,train),(hop,htr)]
 # Explicit small family of new arms; hold draft recipe close to entry targets.
 arms=[(s,t,e,eg,lg,df,age) for s in (.1,.4,.7) for t,e in [(1.25,1.5),(1.75,2),(2.25,2.5)] for eg,lg,df,age in [(0,-3,1,0),(3,-5,1,0),(6,-5,.8,0),(3,-3,1,1)]]
 groups=[g for g in range(17) if ref[g]]
 opt={g:[] for g in groups}
 def add(g,arm,v):
  local=sum(group_cost(r,ref[g],g) for r in v)/2
  def summary(r):
   cnt=np.array([[sum(o>=t) for t in (90,95,99)]+[sum((m[:,2]==0)&(o>=90))] for m,x,o in r])
   mat=np.zeros((7,5))
   for m,x,o in r:
    for yr in range(2027,2034):
     q=(m[:,9]==1)&(m[:,5]>=4)&(m[:,5]<=7)&(m[:,0]-m[:,5]==yr)
     mat[yr-2027]+=np.array([sum(q)]+[sum(q&(o>=t)) for t in (80,85,90,95)])
   b=np.array([np.histogram(o,OVR_BINS)[0] for m,x,o in r])
   return cnt,mat,b
  opt[g].append((float(local),arm,[summary(r) for r in v]))
 for i,arm in enumerate(arms):
  v=[forecast(*d,advanced_shape(base,arm),draft=np.clip(np.rint(offset*arm[5]),-12,12).astype(np.int16)) for base,d in zip(bases,archives)]
  for g in groups:add(g,('advanced',arm),[[(m[m[:,3]==g],x[m[:,3]==g],o[m[:,3]==g]) for m,x,o in r] for r in v])
  if i%9==0:print('advanced arm',i,'of',len(arms),flush=True)
 # Retain preceding selection and several near neighbors, not just new levers.
 for g in groups:
  orig=selected[g]
  for a in [orig,(1,0,1,0,1,0),(.4,0,1.75,0,1,2),(.4,0,1.75,3,.8,2),(.7,0,1.25,0,.8,2)]:
   v=[]
   for b,d in zip(bases,archives):
    o,t=d;v.append(forecast(o[o[:,3]==g],t[t[:,3]==g],shape(b,a),draft=np.clip(np.rint(offset*a[4]),-12,12).astype(np.int16)))
   add(g,('refined',a),v)
 totals=[np.array([len(m) for m,x,o in actual_results(op)]) for op,tr in archives]
 rb=np.histogram(np.array([r['POVR'] for z in ref.values() for r in z]),OVR_BINS)[0]/1760
 def objective(sel):
  cost=0
  for j in range(2):
   cnt=sum(opt[g][sel[g]][2][j][0] for g in groups);mat=sum(opt[g][sel[g]][2][j][1] for g in groups);bins=sum(opt[g][sel[g]][2][j][2] for g in groups)
   sc=cnt.astype(float);sc[:,:3]*=1759/totals[j][:,None]
   a=np.array([sc[0],sc[1:5].mean(0),sc[5:10].mean(0),sc[10:].mean(0)])
   mt=(100*mat[:,1:]/mat[:,0,None]).mean(0)
   cost+=loss((a,mt,sc[:,0].max(),None))
   lb=bins[10:].sum(0)/totals[j][10:].sum()
   cost+=5*np.sum(abs(lb-rb))+max(0,29-a[-1,1])/4
  return cost/2+.07*sum(opt[g][sel[g]][0] for g in groups)
 best=1e9;bestsel=None
 for init in range(3):
  if init==0:sel={g:len(opt[g])-5 for g in groups}
  else:sel={g:min(range(len(opt[g])),key=lambda i:opt[g][i][0]+np.random.default_rng(39+g+init).random(len(opt[g]))[i]*2) for g in groups}
  for sweep in range(6):
   before=objective(sel)
   for g in groups:
    win=objective(sel);w=sel[g]
    for i in range(len(opt[g])):
     sel[g]=i;v=objective(sel)
     if v<win:win=v;w=i
    sel[g]=w
   if objective(sel)>=before-1e-8:break
  if objective(sel)<best:best=objective(sel);bestsel=sel.copy()
 chosen={g:opt[g][bestsel[g]][1] for g in groups};print('advanced global objective',best,'selected',chosen,flush=True)
 def calibrated(base):
  c=[z.copy() for z in base];d=np.zeros_like(offset)
  for g,(style,a) in chosen.items():
   u=advanced_shape(base,a) if style=='advanced' else shape(base,a)
   for i in range(3):c[i][g]=u[i][g]
   d[g]=np.clip(np.rint(offset[g]*(a[5] if style=='advanced' else a[4])),-12,12)
  return c,d
 for arm in ('train','holdout','confirm'):
  op,tr=load_data(arm);base=arrays(cfg(RUNS[arm][1]));c,d=calibrated(base)
  r=forecast(op,tr,c,draft=d);print_metrics(arm+' advanced',metrics(r))
  print('entry',arm, [(int(g),round(float(np.mean(np.concatenate([o[(m[:,3]==g)&(m[:,5]==0)&(m[:,9]==1)] for m,x,o in r[1:]]))),2)) for g in groups],flush=True)
 # Persist exact proposed native arrays, no game patch.
 c,d=calibrated(bases[1])
 np.savez_compressed(E/'JointTalentCandidateParameters.npz',thresholds=c[0],awards=c[1],aging=c[2],draft=d)
 (E/'JointTalentAdvanced.json').write_text(json.dumps({'selected':chosen,'offsets':offset.tolist()},indent=1),encoding='ascii')
 return c,d


def validate():
 # Exact native control round-trip (including recorded residuals, NOT independent prediction).
 for arm in ('train','holdout','confirm'):
  o,t=load_data(arm);base=arrays(cfg(RUNS[arm][1]))
  p=forecast(o,t,base);actual=actual_results(o)
  assert all(np.array_equal(x[2],y[2]) and np.array_equal(x[1],y[1]) for x,y in zip(p,actual)),arm
  print('verified paired reconstruction',arm,len(o))
 # Native vector OVR vs known scalar replay over all supported positions and random fixtures.
 rng=np.random.default_rng(84);x=rng.integers(0,100,size=(420,K));p=np.repeat(np.arange(21),20)
 assert np.array_equal(overall_np(p,x),np.array([ov_scalar(i,z) for i,z in zip(p,x)]))
 print('verified native OVR vectorization 420 fixtures')
 # Validate reconstructed model input boundaries.
 for arm in RUNS:
  o,t=load_data(arm)
  assert t.shape[1]==OFF+K+3 and np.all(t[:,[16,19,22]]>0)
  assert np.all(np.unique(o[:,0])==np.arange(2026,2041))
  assert set(np.unique(o[:,2]))<=set(range(21))
  assert np.all((o[:,10:]>=0)&(o[:,10:]<=99))
  assert len({(int(x[0]),int(x[1])) for x in o})==len(o)
 print('validated all cached layouts and unique player/year keys')
def build_selected(output=None):
 p=np.load(E/'JointTalentCandidateParameters.npz')
 return build_candidate(parameters=((p['thresholds'],p['awards'],p['aging']),p['draft']),output=output)

if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('stage',choices=['reference','extract','model','joint','refine','advanced','validate','build']);parser.add_argument('--arm',choices=RUNS);parser.add_argument('--output');args=parser.parse_args()
 if args.stage=='reference':reference()
 elif args.stage=='extract':extract(args.arm)
 elif args.stage=='model':model()
 elif args.stage=='joint':joint()
 elif args.stage=='refine':fit_joint()
 elif args.stage=='advanced':advanced()
 elif args.stage=='validate':validate()
 else:build_selected(args.output)
