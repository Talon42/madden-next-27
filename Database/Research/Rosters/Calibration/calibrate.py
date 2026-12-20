from pathlib import Path
import hashlib,json,os,sys
ROOT=Path(__file__).resolve().parent
os.chdir(ROOT)
os.environ['MPLCONFIGDIR']=str(ROOT.parent/'Distribution/Research Environment')
os.environ['OPENBLAS_NUM_THREADS']='1'
sys.path.insert(0,str(ROOT.parent/'Distribution/Research Environment/lib'))
if not __debug__: raise RuntimeError("Validation required")
import numpy as np,pandas as pd
from derived import overall,POSITIONS as P,ALIASES,WEIGHTS
from ratings import BASE,translate,DIRECT,ACCURACY
for file,digest in json.loads(Path('hashes.json').read_text()).items():
 if not file.startswith('../'):
  assert hashlib.sha256(Path(file).read_bytes()).hexdigest()==digest,file
def read(n):return pd.read_csv('inputs/'+n+'.csv',keep_default_na=False)
def out(a,n):a.to_csv(n+'.csv',index=False,float_format='%.6f',lineterminator='\n')
a=read('installed').sort_values('PGID').reset_index(drop=True)
w=a[['PGID']].merge(read('ids'),validate='1:1')
src=w.merge(read('PLAY').rename(columns={'PGID':'SourcePGID'}),on='SourcePGID',validate='1:1')
assert len(a)==len(src)==2381 and (src.PGID==a.PGID).all()
assert all(f.startswith(g) and l.startswith(m) for f,g,l,m in zip(src.PFNA,a.PFNA,src.PLNA,a.PLNA))
required=DIRECT+['PBKT','POVR',*ACCURACY]
missing=src[required].eq('')
if missing.any().any():
 raise ValueError("Missing source fields, stop for review: "+str([(int(w.SourcePGID.iloc[i]),required[j]) for i,j in zip(*np.where(missing))]))
orig=pd.DataFrame([translate(x) for x in src.to_dict('records')])[BASE]
assert orig.notna().all().all()
verify=orig.assign(SourcePGID=w.SourcePGID).merge(read('ratings05'),on='SourcePGID',validate='1:1')
assert len(verify)==2232 and all((verify[k+'_x']==verify[k+'_y']).all() for k in BASE)
tar=read('ratings')
active=a.TGID!=1009
def targets(pos,pop):
 g=tar[(tar.kind=='integer')&(tar.population==pop)&(tar.position==pos)]
 return np.repeat(g.Overall.astype(int),g.target)
def linear(pos):
 if pos in ['K','P']:
  h,b,c=(-177,1.28,1.47) if pos=='K' else (-183,1.5,1.33)
  return h,dict(PAWR=.218,PKPR=b,PKAC=c)
 h,weights=WEIGHTS[ALIASES.get(pos,pos)]
 return h-5*sum(weights.values()),{k:v/10 for k,v in weights.items()}
fixed='PSPD PSTR PACC PAGI PJMP PTHP PKPR'.split()

def estimate(df):
 return np.array([overall(i,r) for i,r in zip(a.PPOS,df.to_dict('records'))])
def percentile(x):
 return (pd.Series(x).rank().to_numpy()-.5)/len(x)
def quantile(t,q):
 return np.interp(q,(np.arange(len(t))+.5)/len(t),t)
import motion
old,modern_pool=motion.reference(read)
ath_params=motion.learn(old,modern_pool,P)
ath=motion.apply(orig,a.PPOS,P,ath_params)
import policy
pre,prior_info=policy.prior(ath,a.PPOS,P,old,modern_pool)
def solve(fidelity=2,modern=.6,method='fit',protect=1,fa=.85,movement=1,cap_scale=1,correct=True):
 baseline=ath if movement==1 else motion.apply(orig,a.PPOS,P,ath_params,movement)
 if correct:baseline=pre if movement==1 else policy.prior(baseline,a.PPOS,P,old,modern_pool)[0]
 result=baseline.copy()
 goals=np.zeros(len(a));parameters=[]
 for i,pos in enumerate(P):
  h,v=linear(pos)
  fields=[k for k in v if k not in fixed and policy.rule(pos,k)]
  coef=np.array([v[k] for k in fields])
  weights=[];bounds=[]
  for k in fields:
   cost,limit=policy.rule(pos,k)
   limit=int(np.rint(limit*cap_scale))
   if k in ['PTHA','PKAC','PCTH','PTAK','PCAR','PRBK','PPBK']:cost*=protect
   weights.append(cost);bounds.append(limit)
  weights=np.array(weights);bounds=np.array(bounds)
  for pop,mask in [('active',active),('FA',~active)]:
   ix=mask&(a.PPOS==i)
   x=baseline.loc[ix,fields].values.astype(float)
   raw=h+baseline.loc[ix,list(v)].values@list(v.values())
   t=targets(pos,pop)
   assert len(t)==len(x)
   rank=modern*percentile(src.loc[ix,'POVR'].values)+(1-modern)*percentile(raw)
   goal=quantile(t,percentile(rank))
   if pop=='FA':
    # carry the club relationship across status boundaries
    alpha=fa/(1+np.exp((src.loc[ix,"POVR"].values.astype(float)-78)/3))
    goal=alpha*goal+(1-alpha)*(raw+shift)
   else:shift=t.mean()-raw.mean()
   goals[ix]=goal
   delta=goal-raw if method=='fit' else np.full(len(x),shift)
   lo=np.maximum(-bounds,-x);hi=np.minimum(bounds,99-x)
   def fit(d,penalty):
    left=np.full(len(d),-500.);right=-left
    for _ in range(45):
     mu=(left+right)/2
     z=np.clip(mu[:,None]*coef/weights,lo,hi)
     below=z@coef+penalty*mu<d
     left=np.where(below,mu,left);right=np.where(below,right,mu)
    return z
   z=fit(delta,.012/fidelity)
   result.loc[ix,fields]=np.rint(x+z).astype(int)
   for k,c,cost,bound in zip(fields,coef,weights,bounds):
    parameters.append([pos,pop,k,c,cost,bound,shift])
 return result,goals,pd.DataFrame(parameters,columns='position population field coefficient cost bound mean_shift'.split())
