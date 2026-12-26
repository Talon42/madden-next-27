# Offline Core14 comparison, audit v2.5.0 RAT/PRG. Fixed SIM018 supply, market model and donor stats.
from careers import *
# common.py changes cwd to Native Research; keep sibling helpers importable.
sys.path.insert(0,str(Path(__file__).resolve().parent))
balanced=['annual','liveOrder','quiet','strong','frozen','moderate']
balanced+=['blend','blend24','refresh','reset','resetPlus','dual']
# The full nominal career learning mass is preserved before age discount.
# Fraction transferred out of pro seasons 1-3, into pro seasons 4-7.
# Non-QB cumulative bonus threshold, proxy positions use half.
FINAL={
 'blendFinal00':(0.,3.3),
 'blendFinal15':(.15,3.3),
 'blendFinal30':(.30,3.3),
 'blendFinal45':(.45,3.3),
 'blendFinalReward':(0.,2.4),
 'blendFinal15R':(.15,2.4),
 'blendFinal30R':(.30,2.4),
 'blendFinal30R2':(.30,1.9),
 'blendFinalReward2':(0.,1.9),
 'blendFinalTail1':(0.,2.4),
 'blendFinalTail2':(0.,2.4),
 'blendFinalTail3':(0.,2.4),
 'blendFinalTail4':(0.,2.4),
 'blendFinalBreak':(0.,2.4),
 'blendFinalBreak2':(0.,1.9),


}

def rank(x):
 key=x[:,TG]*32+x[:,POS]
 order=np.lexsort((x[:,DEP],-x[:,OV],key))
 i=np.arange(len(x))
 x[order,DEP]=i-np.maximum.accumulate(np.where(np.r_[True,np.diff(key[order])!=0],i,0))
def step(case,x,d,r,ix,state,seed,t,maps,u):
 x=x.copy();p=x[:,POS];e=x[:,EXP];a=x[:,idx:];o=x[:,OV].copy();uid=x[:,UID];N=len(x)
 rng=np.random.default_rng([seed,t,99]);original=x[:,DEP].copy()
 timed=case not in ('annual','blendAnnual');bal=case in balanced or case.startswith('blend');mode=case
 if case.startswith('blend') and case!='blend':case='blend24'
 tau=np.select([p==1,(p==0)|((p>=5)&(p<=9))|(p>=19)],[2.,3.7],2.8)*.76
 f=(np.exp(-e/tau)-np.exp(-(e+1)/tau))*np.where(e==0,.65,np.where(e==1,1+.35*np.exp(1/tau),1))
 shift,bonus=FINAL.get(mode,(0.,3.3))
 early=1-np.exp(-3/tau)
 later=np.exp(-3/tau)-np.exp(-7/tau)
 f=f*np.where(e<3,1-shift,np.where(e<7,1+shift*early/later,1))
 # Alternative to moving the entire population's budget: modest late
 # learning opportunities with a stronger brake on young, high-OVR players.
 # All applies by career stage and ability, independent of origin/year.
 tail,brake={'blendFinalTail1':(.010,.15),'blendFinalTail2':(.020,.15),
             'blendFinalTail3':(.010,.30),'blendFinalTail4':(.020,.30)}.get(mode,(0.,0.))
 f=f+tail*((e>=3)&(e<7))
 # Limited chance for a previously unestablished player to develop after
 # year three; the evolving learning state qualifies, rather than a draft label.
 if mode in ('blendFinalBreak','blendFinalBreak2'):
  f=f+.035*((e>=3)&(e<7)&(o<85)&(state[uid]>.5))



 ii=np.arange(21);impact=(.45*J.W[:,AW]+.32*J.W[ii,tech]+.23*J.W[ii,second])/J.den
 factor=np.clip(-.75+2.2*state[uid]+rng.normal(size=N),-.12,4)
 scale=np.where(p==0,1.2,1.)
 if bal:
  scale*=np.select([p==16,p==14,p==0],[1.28,.60 if case in ('dual','reset','resetPlus','blend','blend24') else .79,1.],1.)
  factor=np.where(p==0,np.maximum(factor,.45 if case!='moderate' else .28),factor)
  # conditioning applies equally, including reserves
  adjust(a,17,sr(np.minimum(7 if case in ('dual','reset','resetPlus','blend','blend24') else 4,np.maximum(0,80-a[:,17])*(.28 if case in ('dual','reset','resetPlus','blend','blend24') else .17))*np.maximum(0,1-e/6),rng.random(N)))
 rate=(23.5 if case=='blend' else 24 if case in ('strong','blend24') else 23 if case=='resetPlus' else 22)*f*np.exp(-.13*np.maximum(0,x[:,AGE]-27))*np.clip(.39/impact,.35,1.6)[p]*factor*scale
 base=a.copy();sample=rng.random((3,N));last=np.zeros_like(a);log=np.zeros(5)
 def book(work):
  raw=rate*work
  raw=np.where(raw>0,raw*(1-brake*np.clip((o-80)/10,0,1)*(e<4)),raw)

  raw=np.where(raw>0,raw*(1-np.clip((o+.055*raw-50)/50,0,1)**14),raw)
  y=base.copy()
  for j,(att,b) in enumerate([(np.full(N,AW),.45),(tech[p],.32),(second[p],.23)]):
   amount=b*raw
   adjust(y,att,sr(amount*np.where(amount>0,np.minimum(1,(100-y[np.arange(N),att])/14),1),sample[j]))
  a[:]=np.clip(a+(y-base)-last,0,99);last[:]=y-base
  x[:,OV]=J.overall_np(p,a)
 work=np.full(N,.35)
 if timed:book(work);rank(x)
 week=x[:,[0,UID,POS,AGE,EXP,DEP,OV,11,TG,idx+AW,idx+2,idx+17]].astype(int)
 old=original;score=np.zeros(N);prev=np.zeros(N,int);rnd=rng.random(N)
 for j in range(4):
  log[j]=np.sum((old!=0)&(x[:,DEP]==0));old=x[:,DEP].copy()
  if timed and mode not in ('frozen','blendFrozen'):
   mp,st,size,flat=maps
   pool=mp[p,np.minimum(3,x[:,DEP]),x[:,OV],x[:,PH]]
   ix=flat[st[pool]+(u*size[pool]).astype(int)]
  c=np.minimum(1,r['c'][ix,j]/4)
  proxy=(p>=5)&(p<=18);c[proxy]*=.5;c[proxy&(x[:,DEP]!=0)]=0
  if j<3:work+=.15+.4*c/3
  if (timed and j<3) or (not timed and j==3):book(work)
  s=np.clip(r['s'][ix,j,1],-2,2)
  score+=c*s
  n=np.where(p==0,sr(np.clip(score/2,-2,2),rnd),0)
  if mode not in ('quiet','blendQuiet'):
   eligible=np.isin(p,[1,3,4,10,11,12,13,14,15,16,17,18])
   n+=eligible*(score>=np.where(proxy,bonus/2,bonus))
  if timed or j==3:
   att=np.where((p>=13)&(p<=18),AW,tech[p])
   adjust(a,att,n-prev);prev=n
   x[:,OV]=J.overall_np(p,a)
   if timed:rank(x)
 log[4]=np.sum((prev>0)&(p!=0))
 return a,week,log
def step_runtime(case,x,d,r,ix,seed,t,maps,u):
 from offline_runtime import SharedModel
 model=SharedModel(); x=x.copy();n=len(x);p=x[:,POS].copy()
 state,learning=model.start(x,t,seed)
 use_roles=case in ('runtimeRole','runtimeQuiet')
 feedback=case!='runtimeQuiet'
 zero=np.zeros(n);log=np.zeros(5);old=x[:,DEP].copy()
 skill_mode=int(case[12:]) if case.startswith('runtimePrime') else int(case=='runtimeSkills')
 model.book(x,state,t,0,seed,zero,zero,use_roles,feedback,skill_mode)
 x[:,OV]=J.overall_np(p,x[:,idx:]);rank(x)
 week=x[:,[0,UID,POS,AGE,EXP,DEP,OV,11,TG,idx+AW,idx+2,idx+17]].astype(np.int32)
 for j in range(4):
  log[j]=np.sum((old!=0)&(x[:,DEP]==0));old=x[:,DEP].copy()
  mp,st,size,flat=maps;pool=mp[p,np.minimum(3,x[:,DEP]),x[:,OV],x[:,PH]]
  ix=flat[st[pool]+(u*size[pool]).astype(int)]
  bonus=model.book(x,state,t,j+1,seed,r['c'][ix,j],r['s'][ix,j,1],use_roles,feedback,skill_mode)
  x[:,OV]=J.overall_np(p,x[:,idx:]);rank(x)
 log[4]=np.sum((bonus>0)&(p!=0))
 return x[:,idx:].copy(),week,log,learning


@lru_cache(None)
def modern_market_fit():
 from career_transition import FOLDER,LEG,RUNS,F as career
 f=np.load(FOLDER/'Replacement Engine/Evidence Data/modern-career-transitions.npz')
 assert list(f['runs'])==[z[2] for z in RUNS]
 model=career.fit_retention(f['trans'][:,:LEG],career.refined_features)
 _,role,rook,contracts=fit()
 return model,role,rook,contracts

def run(case,arm,seed,years,modern_market=False):
 models,role,rook,contracts=modern_market_fit() if modern_market else fit()
 d,r,map0,st,size,flat=donors(arm)
 base=source[source[:,0]==2026].copy();roster=base
 z=np.random.default_rng(seed+744).normal(size=(24000,2));out=[];forced=[];logs=[];initial=z[:,0].copy();state=initial.copy();seen=np.zeros(24000,bool)
 for t in range(years):
  yr=2026+t
  sel,draw,lr,ageR=[np.random.default_rng([seed,t,k]) for k in range(4)]
  force=0
  if t:
   supply=source[source[:,0]==(2026+t if t<=14 else 2033+(t-15)%8)]
   new=supply[(supply[:,EXP]==0)&(supply[:,11]==1)].copy()
   new[:,UID]+=6000*(0 if t<=14 else 1+(t-15)//8);new[:,0]=yr
   roster=np.vstack([roster,new])
   roster,force,_=F.choose(roster,F.quotas(supply),models,rook,contracts,sel,len(supply),F.refined_features)
   roster=F.rank_rooms(roster,role)
  assert len(np.unique(roster[:,UID]))==len(roster)
  club=roster[:,TG]<32;x=roster[club]
  assert np.all((x[:,idx:]>=0)&(x[:,idx:]<=99))
  snapshot=x[:,[0,UID,POS,AGE,EXP,DEP,OV,11,TG,idx+AW,idx+2,idx+17]].astype(np.int16)
  forced.append(force)

  pool=map0[x[:,POS],np.minimum(3,x[:,DEP]),x[:,OV],x[:,PH]]
  u=draw.random(24000)[x[:,UID]]
  if arm in ('linked','linked14'):
   draw0=np.random.default_rng([seed,945]).random(24000)[x[:,UID]]
   u=np.where(draw.random(24000)[x[:,UID]]<.5,draw0,u)
  ix=flat[st[pool]+(u*size[pool]).astype(int)]
  assert np.all(d[ix,2]==x[:,POS])
  uid=x[:,UID];fresh=~seen[uid];initial[uid[fresh]]=state[uid[fresh]];seen[uid]=True
  if case.startswith('runtime'):
   a,week,log,learning=step_runtime(case,x,d,r,ix,seed,t,(map0,st,size,flat),u)
   logs.append(log);state[uid]=learning;initial[uid[fresh]]=learning[fresh]
   if t:snapshot=week
  elif case=='parent':
   a=develop(x,d,r,ix,'Core14',lr,z,None);logs.append([0]*5)
  else:
   a,week,log=step(case,x,d,r,ix,state,seed,t,(map0,st,size,flat),u)
   logs.append(log)
   if t:snapshot=week
  out.append(np.column_stack([snapshot,initial[uid],state[uid]]))
  rho=.72 if case.startswith('blend') else .60 if case in ('refresh','reset','resetPlus') else .88
  state=rho*state+np.sqrt(1-rho**2)*np.random.default_rng([seed,t,95]).normal(size=24000)
  if t==years-1:break
  before=J.overall_np(x[:,POS],a)
  if case.startswith('runtime'):
   from offline_runtime import SharedModel
   model=SharedModel();x[:,idx:]=a;after=model.age(x,t,seed,nfl_age=(case in ('runtimeAge','runtimeSkills') or case.startswith('runtimePrime')),calibration=int(case[12:]) if case.startswith('runtimePrime') else 0)
  else:after=physical(a,x,before,'Core14',ageR,z)
  if case=='Native':after=np.clip(after+d[ix,J.OFF:J.OFF+J.K],0,99)
  if case in balanced or case.startswith('blend'):
   after[:,17]=np.maximum(0,a[:,17]-sr(.09*np.maximum(0,x[:,AGE]+1-30),lr.random(len(a))))
  roster[club,P_OV]=before;roster[club,idx:]=after
  fa=roster[~club];roster[~club,P_OV]=fa[:,OV]
  roster[~club,idx:]=model.age(fa,t,seed,nfl_age=(case in ('runtimeAge','runtimeSkills') or case.startswith('runtimePrime')),calibration=int(case[12:]) if case.startswith('runtimePrime') else 0) if case.startswith('runtime') else physical(fa[:,idx:].copy(),fa,fa[:,OV],'Core14',ageR,z)
  roster[:,OV]=J.overall_np(roster[:,POS],roster[:,idx:])
  roster[:,0]+=1;roster[:,EXP]+=1;roster[:,AGE]+=1
  for g0 in range(17):
   m=roster[:,G]==g0;phase=R.ph[g0,];ef=np.maximum(roster[m,AGE]-24,roster[m,EXP])
   roster[m,PH]=(ef>=phase['PCIY']).astype(int)+(ef>=phase['PCIY']+phase['PCPY']).astype(int)
  roster[:,TERM]=np.maximum(0,roster[:,TERM]-1);roster[:,SHARE]=np.rint(roster[:,SHARE]/1.06).astype(int);roster[:,INJ]=0
 res=np.vstack(out)
 prefix='refine-modern' if modern_market else 'refine'
 np.savez_compressed(TMP/f'{prefix}-{case}-{arm}-{seed}.npz',a=res,forced=forced,logs=logs)
 return res

def job(args):run(*args)

if __name__=='__main__':
 from concurrent.futures import ProcessPoolExecutor
 import argparse
 ap=argparse.ArgumentParser()
 ap.add_argument('--cases',nargs='+',default=list(FINAL))
 ap.add_argument('--seeds',nargs='+',type=int,default=[501,502])
 ap.add_argument('--arms',nargs='+',default=['train','sim018'])
 ap.add_argument('--modern-market',action='store_true')
 a=ap.parse_args()
 jobs=[(k,arm,s,30,a.modern_market)for s in a.seeds for arm in a.arms for k in a.cases]
 with ProcessPoolExecutor(6) as pool:
  for i,_ in enumerate(pool.map(job,jobs),1):
   print(f'{i}/{len(jobs)} {jobs[i-1]}',flush=True)
