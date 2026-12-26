from common import *
from joint_feedback import AGE,EXP,OV,POS,G,UID,TG,PH,DEP,TERM,SHARE,P_OV,INJ
from functools import lru_cache
from collections import defaultdict
AW=J.A['PAWR'];idx=F.F
tech=np.array([8,11,4,5,5,13,13,13,13,13,12,12,12,12,12,12,4,4,4,10,10])
second=np.array([8,6,4,5,14,14,14,14,14,14,12,12,12,12,12,12,5,12,12,10,10])
T,B,Y=cfg=J.arrays(J.cfg(J.RUNS['sim018'][1]))
gate=np.zeros((17,3),int)
for v in json.load(open(J.E/'FixedPositionalCutoffs.json'))['groups']:gate[v['group']]=v['cutoffs']
source=F.load('sim018')
# P, G, signal index, practice type, taper
cases={'Native':None,'Guard':None,'AgeOnly':(0,0,0,0,'sym'),'Awareness':(2,0,0,0,'sym'),'Technique':(2,0,0,1,'sym')}
for j in range(2):
 n='B'+str(j+1)
 for key,P,G0,sk,h in [('games',0,3,0,'sym'),('awr',2,3,0,'sym'),('skill',2,3,1,'sym'),('openLoss',2,3,1,'up'),('none',2,3,1,'none'),('steep',2,3,1,'steep')]:
  cases[n+'_'+key]=(P,G0,j,sk,h)
# learning budget, between-player variation, evidence strength, physical decline, timing, evidence scope
custom={'LearnNative':(18,.65,1,0,0,'select'),'Learn':(18,.65,1,1,0,'select'),'LearnNoGame':(18,.65,0,1,0,'select')}
for j in [0,1]:
 for sk in [0,1]:
  cases[f'B{j+1}_heavy{sk}']=(6,3,j,sk,'sym')
for L in (14,17,20):
 for spread in (.9,1.3,1.7):
  for decay in (1.,1.35):
   custom[f'R{L}_{int(10*spread)}_{int(decay*100)}']=(L,spread,1,decay,0,'select',1)
for L in (14,16,18):
 for sp in (1.5,1.9):
  for factor in (.72,1.):
   for dec in (1.,1.3):
    custom[f'F{L}_{int(10*sp)}_{int(100*factor)}_{int(dec*100)}']=(L,sp,1,dec,0,'select',factor,True)
for L in [16,19,22]:
 for sp in (1.8,2.4):
  for pace in (.66,.86):
   for shift in (-.45,.05):
    custom[f'S{L}_{int(10*sp)}_{int(100*pace)}_{int(shift*100)}'.replace('-','m')]=(L,sp,1,1.15,0,'def',pace,True,shift)
for L in (19,22,25):
 for sp in (2.,2.4):
  for pace in (.72,.92):
   for dec in (1.,1.28):
    custom[f'D{L}_{int(sp*10)}_{int(pace*100)}_{int(dec*100)}']=(L,sp,1,dec,0,'test',pace,True,-.45,True)
for L in (20,22,24):
 for shift in (-.6,-.9):
  for pace in (.72,.86):
   for dec in (1.,1.2):
    custom[f'C{L}_{int(-shift*10)}_{int(pace*100)}_{int(dec*100)}']=(L,2.2,1,dec,0,'test',pace,True,shift,True,20)
custom['Curve']=(22,2.2,1,1.15,0,'test',.8,True,-.75,True,20)
custom['CurveSlow']=(21,2.2,1,1.15,0,'test',.8,True,-.75,True,20)
custom['CurveWide']=(24,2.2,1,1.2,0,'test',.86,True,-.9,True,20)
custom['CurveOldAge']=(22,2.2,1,0,0,'test',.8,True,-.75,True,20)
custom['CurveNoGame']=(22,2.2,0,1.15,0,'test',.8,True,-.75,True,20)
custom['CurveQB']=(22,2.2,1,1.15,0,'select',.8,True,-.75,True,20)
custom['CurveSimple']=(22,2.2,1,1.15,0,'select',.8,True,-.75,True,20)
for L in (22,23.5):
 for dec in (1.,1.15):
  for tilt in (0,.055):
   for pace in (.66,.76):
    custom[f'M{int(L*10)}_{round(dec*100)}_{int(1000*tilt)}_{int(pace*100)}']=(L,2.2,1,dec,0,'select',pace,True,-.75,True,20,tilt)
custom['Balanced']=custom['M220_115_55_76']
custom['Core']=custom['Balanced']
custom['CoreQuiet']=(22,2.2,0,1.15,0,'select',.76,True,-.75,True,20,.055)
custom['CoreAging']=(22,2.2,1,0,0,'select',.76,True,-.75,True,20,.055)
custom['CoreNoTaper']=(22,2.2,1,1.15,0,'select',.76,True,-.75,True,20,.055)
custom['CoreLight']=(21,2.2,1,1.15,0,'select',.76,True,-.75,True,20,.055)
custom['CoreEven']=(22,2.2,1,1.15,0,'select',.76,True,-.75,True,20,.055)
custom['Core14']=(22,2.2,1,1.15,0,'select',.76,True,-.75,True,14,.055)
custom['Core14Plus']=(22.5,2.2,1,1.15,0,'select',.76,True,-.75,True,14,.055)
custom['Core14Quiet']=(22,2.2,0,1.15,0,'select',.76,True,-.75,True,14,.055)
custom['Core14LB']=(22,2.2,1,1.15,0,'test',.76,True,-.75,True,14,.055)
finalists=['GuardPre']+[k for k in custom if k.startswith(('Curve','Core','Balanced'))]+['Native','Guard','B1_skill','B2_skill']
@lru_cache(None)
def fit():
 train=F.load('train')
 return F.fit_retention(train,F.refined_features),F.fit_roles(train),F.fit_rookie(train,F.refined_features),F.contract_proxies(train)
@lru_cache(None)
def donors(arm):
 linked=arm in ('linked','linked14')
 if linked:arm='sim018' if arm=='linked' else 'train'
 d=J.load_data(arm)[1]
 r=dict(np.load(TMP/(arm+'-rates.npz')))
 # Exact position and natural role first, with adjacent OVR values if needed.
 score=np.sum(r['s'][:,:3,:].mean(2)*r['c'][:,:3],axis=1)/np.maximum(.001,r['c'][:,:3].sum(1))
 table={};mapping=np.zeros((21,4,100,3),int);allrows=[]
 for p in np.unique(d[:,2]):
  for dep in range(4):
   ok=np.where((d[:,2]==p)&(np.minimum(3,d[:,7])==dep))[0]
   if len(ok)<10:ok=np.where(d[:,2]==p)[0]
   for rating in range(12,100):
    for phase in range(3):
     dist=abs(d[ok,8]-rating)+3*(phase!=d[ok,6])
     pool=ok[dist<=max(3,np.partition(dist,9)[9])]
     key=pool.tobytes()
     if key not in table:
      table[key]=len(allrows);allrows.append(pool[np.argsort(score[pool])] if linked else pool)
     mapping[p,dep,rating,phase]=table[key]
 sizes=np.array(list(map(len,allrows)))
 return d,r,mapping,np.cumsum(sizes)-sizes,sizes,np.concatenate(allrows)
def sr(v,u):return (np.sign(v)*np.floor(abs(v)+u)).astype(int)
def adjust(x,a,n):
 j=np.arange(len(n));x[j,a]=np.clip(x[j,a]+n,0,99)
def develop(x,d,r,ix,case,rng,z,special):
 p=x[:,POS];g=x[:,G];age=x[:,AGE];e=x[:,EXP];o=x[:,OV].copy();a=x[:,idx:].copy();N=len(x)
 wv=d[ix,14:23]
 if case=='Native':
  m=np.column_stack([x[:,0],x[:,UID],p,g,age,e,x[:,PH],x[:,DEP],o,x[:,11]])
  return np.clip(J.run_regular(m,a,wv,cfg,o)+d[ix,J.RES:J.RES+J.K],0,99)
 wt=r['c'][ix];c=np.minimum(1,wt/4);c[(p>=5)&(p<=18)]*=.5
 proxy=(p>=5)&(p<=18)
 # known season-start status approximated by rank, use presence only for declared starter proxies
 c[proxy&(x[:,DEP]!=0)]=0
 if case in ('Guard','GuardPre'):
  for j in ([0,0,1,2,3] if case=='GuardPre' else range(4)):
   q=J.tier_np(o);t=gate[g].copy();t[:,2]=np.ceil(t[:,2]*np.where(o>=90,1.25,1));t+=(x[:,PH]==2)[:,None]
   l=T[g,q,x[:,PH],0];score=np.trunc((wv[:,3*j]+l*wv[:,3*j+1])/wv[:,3*j+2]) if j<3 else r['pp'][ix,j]
   lv=(score[:,None]>=t).sum(1);band=np.searchsorted([76,82,90],o,side='right')
   n=np.array([[0,1,2,3],[0,0,1,2],[0,0,0,2],[0,0,0,1]])[band,lv]
   qual=r['q'][ix,j]
   n=np.where((score<l)&(qual<0)&~((p>=10)&(p<=18)),-1,np.where(qual>0,n,0))
   n[c[:,j]<(0.5 if j<3 else .125)]=0
   if j==3:n=np.where(abs(qual)>=1,np.sign(n),0)
   n[p>=19]=np.sign(n[p>=19])
   adjust(a,tech[p],n-(n>=2));adjust(a,np.where((p>=16)&(p<=18),12,AW),(n>=2).astype(int))
   o=J.overall_np(p,a)
  return a
 if case in custom:
  L,spread,E,decay,offset,scope=custom[case][:6]
  # Integrated years of learning. Same fractions for every cohort, no overall bands.
  tau=np.select([p==1,(p==0)|((p>=5)&(p<=9))|(p>=19)],[2.,3.7],2.8)
  if len(custom[case])>7:tau*=custom[case][6]
  final=len(custom[case])>9
  rate=L*(np.exp(-e/tau)-np.exp(-(e+1)/tau))*np.exp(-.13*np.maximum(0,age-27))
  if len(custom[case])>11:
   rate*=np.where(e==0,.65,np.where(e==1,1+.35*np.exp(1/tau),1))
  if len(custom[case])>6:
   iw=np.arange(21)
   impact=(.45*J.W[:,AW]+.32*J.W[iw,tech]+.23*J.W[iw,second])/J.den
   rate*=np.clip(.39/impact,.35,1.6)[p]
   if len(custom[case])>8:
    rate*=np.clip(custom[case][8]+spread*z[x[:,UID],0]+(1 if len(custom[case])>10 else .65)*rng.normal(size=N),-.12,4)
   else:rate*=np.clip(.78+spread*z[x[:,UID],0]+.38*rng.normal(size=N),-.35,4)
  else:
   rate*=np.clip(1+spread*z[x[:,UID],0]+.38*rng.normal(size=N),-.45,3)
   rate*=np.where(p>=19,.47,1)
  rate*=.8+.4*c[:,:3].sum(1)/3
  if len(custom[case])>7:
   if not final:rate*=np.select([p==0,(p>=16)&(p<=18),(p>=13)&(p<=15),p>=19,p==1],[1.24,1.21,.84,.8,.9],1.)
  if len(custom[case])==9:
   rate*=np.where(p==0,.9,1.)
  if final:
   if case!="CurveSimple" and not case.startswith("Core"):rate*=np.select([(p==0)|((p>=16)&(p<=18)),((p>=13)&(p<=15))|(p>=19)],[1.16,.84],1.)
   # gradually reduce marginal positive learning as estimated effectiveness approaches saturation
   if len(custom[case])>10:
    if case!="CurveSimple" and not case.startswith("Core"):rate*=np.where(p==0,.94,1.)
    if len(custom[case])>11:
     rate*=np.where((p==0) & (case!="CoreEven"),1.2 if case.startswith("Core") else 1.11,1.)
     if case!="CoreNoTaper":rate=np.where(rate>0,rate*(1-np.clip((o+custom[case][11]*rate-50)/50,0,1)**custom[case][10]),rate)
    else:rate=np.where(rate>0,rate*(1-np.clip((o-50)/50,0,1)**custom[case][10]),rate)
   else:rate=np.where(rate>0,rate*(1-np.clip((o+.14*rate-50)/50,0,1)**9),rate)
  # Weight awareness and position techniques. Taper by the attribute being learned.
  for attr,mix in [(np.full(N,AW),.45),(tech[p],.32),(second[p],.23)]:
   old=a[np.arange(N),attr];amount=rate*mix
   adjust(a,attr,sr(amount*np.where(amount>0,np.minimum(1,(100-old)/14),1),rng.random(N)))
  if E:
   # conservative one season update. Signed QB. Nonnegative defender evidence only when explicitly requested.
   valid=(p==0)
   if scope=='all':valid|=(p<=4)
   if scope=='test':valid|=((p>=13)&(p<=15))|(p==17)|(p==18)
   if scope=='def':valid|=((p>=10)&(p<=18))
   signal=np.clip(r['s'][ix,:,1],-2,2)
   n=E*(c*signal).sum(1)/2
   n=np.where(p>=10,np.maximum(n-.35,0),n)
   adjust(a,np.where((p>=13)&final,AW,tech[p]),sr(np.clip(n,-2,2)*valid,rng.random(N)))
  return a
 P,G0,j,sk,h=cases[case]
 L=np.maximum(0,1-np.maximum(e,age-24)/np.select([p==1,(p==0)|((p>=5)&(p<=9))|(p>=19)],[3,6],4))
 u=rng.choice([0,1,2],size=N,p=[.25,.5,.25])
 n=sr(P*L*np.clip((100-o)/10,.5,1)*u,rng.random(N))
 # technique test moves full practice budget to a position-specific technique. DB tackle, OL alternates
 target=np.where((p>=16)&(p<=18),12,np.where(((p>=5)&(p<=9))&(e%2==1),14,tech[p]))
 if sk:n=np.where(p>=19,sr(n/3,rng.random(N)),n)
 else:rng.random(N)
 adjust(a,target if sk else AW,n)
 for t in range(4):
  o=J.overall_np(p,a)
  s=np.clip(r['s'][ix,t,j]-r['beta'][ix,t,j]*(o-d[ix,8]),-2,2)
  scale=np.clip((100-o)/10,.5,1)
  if h=='up':scale=np.where(s<0,1,scale)
  if h=='none':scale=1
  if h=='steep':scale=np.where(s<0,1,np.clip((100-o)/12,0,1))
  n=sr(G0/3*c[:,t]*s*scale*np.where(p>=19,1/3,1),rng.random(N))
  # signed proxy updates are diagnostic, not recommended without attributable negative evidence
  aw=np.sign(n)*((abs(n)+(t==1))//2)
  adjust(a,AW,aw);adjust(a,r['skill'][ix,t] if j else tech[p],n-aw)
 return a
def physical(a,x,o,case,rng,z):
 if case not in custom or not custom[case][3]:
  return np.clip(a*Y[x[:,G],J.tier_np(o),np.minimum(17,np.maximum(x[:,AGE]+1-24,x[:,EXP]+1))]//100,0,99)
 p=x[:,POS];age=x[:,AGE]+1
 speed=np.select([p==1,((p>=5)&(p<=9))|(p==0)|(p>=19)],[25,29],27)
 decay,offset=custom[case][3:5]
 wear=np.clip(1+.22*z[x[:,UID],1],.45,1.6)
 for attr,start,m in [([1,2,3,15],speed,.32),([0],30,.22),([7],32,.27),([9],34,.32),([17,18],28,.17)]:
  loss=decay*wear*np.minimum(4,m*np.maximum(0,age-start-offset))
  a[:,attr]=np.maximum(0,a[:,attr]-sr(loss[:,None],rng.random((len(p),len(attr)))))
 return a
def run(case,arm,seed,years):
 models,role,rook,contracts=fit()
 d,r,map0,st,size,flat=donors(arm)
 base=source[source[:,0]==2026].copy();roster=base
 z=np.random.default_rng(seed+744).normal(size=(24000,2));out=[];forced=[]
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
  out.append(x[:,[0,UID,POS,AGE,EXP,DEP,OV,11,TG,idx+AW,idx+2,idx+17]].astype(np.int16))
  forced.append(force)
  if t==years-1:break
  pool=map0[x[:,POS],np.minimum(3,x[:,DEP]),x[:,OV],x[:,PH]]
  u=draw.random(24000)[x[:,UID]]
  if arm in ('linked','linked14'):
   draw0=np.random.default_rng([seed,945]).random(24000)[x[:,UID]]
   u=np.where(draw.random(24000)[x[:,UID]]<.5,draw0,u)
  ix=flat[st[pool]+(u*size[pool]).astype(int)]
  assert np.all(d[ix,2]==x[:,POS])
  a=develop(x,d,r,ix,case,lr,z,None)
  before=J.overall_np(x[:,POS],a)
  after=physical(a,x,before,case,ageR,z)
  if case=='Native':after=np.clip(after+d[ix,J.OFF:J.OFF+J.K],0,99)
  roster[club,P_OV]=before;roster[club,idx:]=after
  fa=roster[~club];roster[~club,P_OV]=fa[:,OV]
  roster[~club,idx:]=physical(fa[:,idx:].copy(),fa,fa[:,OV],case,ageR,z)
  roster[:,OV]=J.overall_np(roster[:,POS],roster[:,idx:])
  roster[:,0]+=1;roster[:,EXP]+=1;roster[:,AGE]+=1
  for g0 in range(17):
   m=roster[:,G]==g0;phase=R.ph[g0,];ef=np.maximum(roster[m,AGE]-24,roster[m,EXP])
   roster[m,PH]=(ef>=phase['PCIY']).astype(int)+(ef>=phase['PCIY']+phase['PCPY']).astype(int)
  roster[:,TERM]=np.maximum(0,roster[:,TERM]-1);roster[:,SHARE]=np.rint(roster[:,SHARE]/1.06).astype(int);roster[:,INJ]=0
 res=np.vstack(out)
 np.savez_compressed(TMP/f'path-{case}-{arm}-{seed}.npz',a=res,forced=forced)
 return res
def task(arg):
 case,arm,seed,years=arg
 a=run(*arg)
 y=a[:,0]-2026;v=a[:,6];q=np.array([[1759*np.mean(v[y==k]>=j) for j in (90,95,99)] for k in range(years)])
 return (case,arm,seed,np.round(np.r_[q[:,0].max(),q[1:5].mean(0),q[10:15].mean(0),q[-5:].mean(0)],1).tolist())
def batch(keys,seeds,years,envs=('train','sim018')):
 from concurrent.futures import ProcessPoolExecutor
 tasks=[(k,arm,seed,years) for arm in envs for seed in seeds for k in keys]
 with ProcessPoolExecutor(6) as pool:
  for val in pool.map(task,tasks):print(*val,flush=True)
if __name__=='__main__':
 if sys.argv[1]=='pilot':batch([*cases,*custom],[41],15)
 if sys.argv[1]=='M':batch([k for k in custom if k.startswith('M')],[41,42,43,44],30,['sim018'])
 if sys.argv[1]=='more':batch([k for k in cases if k not in finalists],range(101,109),15)
 if sys.argv[1]=='sensitivity':batch(['Core14','Core','B1_skill','B2_skill','Native'],range(201,207),30,['linked14','linked'])
 if sys.argv[1]=='last':batch(['Core14','Core14Plus','Core14Quiet','Core14LB','GuardPre'],range(101,109),30)
 if sys.argv[1]=='core':batch([k for k in finalists if k.startswith(('Core','Balanced'))],range(101,109),30)
 if sys.argv[1]=='confirm':batch(finalists,range(101,109),30)
 if sys.argv[1]=='C':batch([k for k in custom if k.startswith('C')],[41,42],30,['sim018'])
 if sys.argv[1]=='D':batch([k for k in custom if k.startswith('D')],[41,42],30,['sim018'])
 if sys.argv[1]=='skew':batch([k for k in custom if k.startswith('S')],[41,42],30,['sim018'])
 if sys.argv[1]=='fine':batch([k for k in custom if k.startswith('F')],[41,42],30,['sim018'])
 if sys.argv[1]=='trial':batch([k for k in custom if k.startswith('R')],[41,42],15,['sim018'])
 if sys.argv[1]=='base':batch(list(cases),[42,43,44,45,46,47],15)
