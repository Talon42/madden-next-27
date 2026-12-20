from pathlib import Path
import sys,json,hashlib
D=Path(__file__).resolve().parent
C=D.parent
sys.path[:0]=[str(C),str(C.parent/'Distribution/Research Environment/lib'),str(C.parents[3]/'Rosters')]
import pandas as pd,numpy as np
from derived import POSITIONS as P,WEIGHTS,ALIASES,overall
from ratings import BASE,DIRECT,ACCURACY,translate
import motion,policy
from importance import opening_values
cfg=json.loads((D/'config.json').read_text())
def read(n):return pd.read_csv(C/'inputs'/f'{n}.csv',keep_default_na=False)
old=read('NFL').query('TGID!=1009')
target=read('ratings').query('kind=="integer" and population in ["active","FA"]')
def reference(p):
 t=target[target.position==p].groupby('Overall').target.sum().reindex(map(str,range(100)))
 return np.repeat(np.arange(100),t.values)
def rank(x):return (pd.Series(np.asarray(x)).rank().values-.5)/len(x)
def estimate(y,pos):return np.array([overall(i,r) for i,r in zip(pos,y.to_dict('records'))])
def convert(raw,version='RL5',*,injury_inputs=None,**changes):
 if version not in cfg['schemas']:raise ValueError('Unsupported version')
 if any(k.startswith(('converted_','proposed_','direct_')) for k in raw):raise ValueError('Original input only')
 spec=cfg['schemas'][version]
 q=raw.rename(columns={v:k for k,v in spec['map'].items()}).reset_index(drop=True)
 if not q.columns.is_unique or q.empty:raise ValueError('Empty or ambiguous input')
 if spec['blankQB']:q['PPOS']=q.PPOS.replace('',0)
 cols=DIRECT+['PBKT','POVR','PPOS']+(list(ACCURACY) if spec['split'] else ['PTHA'])
 for k in cols:
  if k not in q:raise ValueError('Missing '+k)
  x=pd.to_numeric(q[k],errors='coerce')
  if not (x.between(0,20 if k=='PPOS' else 99)&(x%1==0)).all():raise ValueError('Invalid '+k)
  q[k]=x.astype(int)
 if not spec['split']:
  for k in ACCURACY:q[k]=q.PTHA
 b=pd.DataFrame([translate(r) for r in q.to_dict('records')])[BASE]
 pos=q.PPOS
 settings=cfg['model']|changes
 rooms=sorted(pos.unique())
 # Learn only from supplied eligible rows. Sparse rooms use a reduced correction.
 rows=[]
 for i in rooms:
  u=q[pos==i].assign(PPOS=0);o=old[old.PPOS==i].assign(PPOS=0)
  rows.append(motion.learn(o,u,[P[i]]))
 params=pd.concat(rows,ignore_index=True)
 params['shift']*=1+settings['front']*params.position.isin(['LE','RE','DT'])
 ath=motion.apply(b,pos,P,params,settings['movement'])
 params['tail_gap']=0.
 for j,row in params.iterrows():
  if row.position not in ['LE','RE','DT']:continue
  i=P.index(row.position);ix=pos==i;k=row.field
  if ix.sum()<20:continue
  base=ath.loc[ix,k];gap=max(0,base.quantile(.1)-old.loc[old.PPOS==i,k].quantile(.1))
  params.loc[j,'tail_gap']=gap
  ath.loc[ix,k]=np.rint(base-settings['tail']*min(6,gap)/(1+np.exp((base-base.median())/4))).clip(0,99).astype(int)
 pre,_=policy.prior(ath,pos,P,old,q)
 pre.loc[pos.map(pos.value_counts())<8]=ath[pos.map(pos.value_counts())<8]
 if settings['bridge']:
  for p,k in [('WR','PBTK'),('HB','PPBK')]:
   ix=pos==P.index(p)
   if ix.sum()<8:continue
   med=b.loc[ix,k].median();gap=med-old.loc[old.PPOS==P.index(p),k].median()
   x=b.loc[ix,k]
   pre.loc[ix,k]=np.rint(x-np.clip((gap-5)*.35,0,7)*np.exp(-.5*((x-med)/20)**2)).clip(0,99).astype(int)
 y=pre.copy();goal=np.zeros(len(q));lb=y.copy();ub=y.copy()
 for i in rooms:
  p=P[i];ix=pos==i
  if i>=19:h,v=(-177,dict(PKPR=1.28,PKAC=1.47,PAWR=.218)) if i==19 else (-183,dict(PKPR=1.5,PKAC=1.33,PAWR=.218))
  else:
   h,w=WEIGHTS[ALIASES.get(p,p)];h-=5*sum(w.values());v={k:z/10 for k,z in w.items()}
  rawscore=h+pre.loc[ix,list(v)].values@list(v.values())
  m=q.POVR[ix].values
  t=reference(p);mix=settings['modern']-settings['depth']/(1+np.exp((m.astype(float)-70)/3))
  quant=np.interp(rank(mix*rank(m)+(1-mix)*rank(rawscore)),(np.arange(len(t))+.5)/len(t),t)
  absolute=m+1
  alpha=max(settings['absolute'],8/(8+len(m)))
  g=(1-alpha)*quant+alpha*absolute
  goal[ix]=g
  fields=[k for k in v if policy.rule(p,k)]
  c=np.array([v[k] for k in fields])
  cost,cap=np.array([policy.rule(p,k) for k in fields]).T
  if p in ['LE','RE']:cap=np.minimum(cap,settings['endLimit'])
  cap=np.rint(cap*settings['limits'])
  x=pre.loc[ix,fields].values.astype(float)
  lo=np.maximum(-cap,-x);hi=np.minimum(cap,99-x)
  lb.loc[ix,fields]=(x+lo).astype(int);ub.loc[ix,fields]=(x+hi).astype(int)
  anchor=g.copy()
  for step in range(settings['iterations']+1):
   if step:
    achieved=rawscore+z@c
    flexible=np.interp(rank(achieved),(np.arange(len(t))+.5)/len(t),t)
    g=anchor+settings['reassign']*(1-alpha)*(flexible-quant)
   left=np.full(len(x),-500.);right=-left
   for _ in range(45):
    mu=(left+right)/2
    z=np.clip(mu[:,None]*c/cost,lo,hi)
    low=z@c+settings['penalty']*mu<g-rawscore
    left=np.where(low,mu,left);right=np.where(low,right,mu)
  goal[ix]=g
  y.loc[ix,fields]=np.rint(x+z).astype(int)
 result=pd.concat([b.add_prefix('direct_'),ath.add_prefix('athletic_'),pre.add_prefix('prior_'),y.add_prefix('converted_')],axis=1)
 result=result.assign(reference=goal,minimum=estimate(lb,pos),maximum=estimate(ub,pos),converted_POVR=estimate(y,pos))
 # Attr/OVR-only studies never have the final Madden 05 affiliation. A
 # production input with destination context computes PIMP by default.
 if 'TargetTGID' in q:
  values=opening_values((whole(r.TargetTGID,'TargetTGID'), int(r.PPOS), int(r.converted_POVR),
                         whole(getattr(r,'ExistingPIMP',''),'ExistingPIMP',optional=True),
                         bool(whole(getattr(r,'GeneratedRookie',0),'GeneratedRookie',limit=1)))
                        for r in q.assign(converted_POVR=result.converted_POVR).itertuples())
  result['converted_PIMP']=pd.array(values,dtype='Int64')
 if injury_inputs is not None:
  from injury_upload_context import context
  from injury_calibration import calibrate
  history,nfl,depth,year=injury_inputs
  roster=context(q.to_dict('records'),result.to_dict('records'),depth,nfl,year)
  injuries=calibrate(roster,history)
  result['converted_PINJ']=[p['proposed_PINJ'] for p in injuries]
  result['injury_starter_basis']=[p['starter_basis'] for p in injuries]
  result['injury_identity_basis']=[p['identity_basis'] for p in injuries]
  for field in ('confidence','fallback','prior_only_PINJ','evidence_adjustment','measured_games'):
   result['injury_'+field]=[p[field] for p in injuries]
 return result,params

def whole(value,name,optional=False,limit=None):
 if optional and (pd.isna(value) or value==''):return None
 try:
  converted=int(value)
  if float(value)!=converted or converted<0 or (limit is not None and converted>limit):raise ValueError(name)
 except (TypeError,ValueError,OverflowError):
  raise ValueError(f'Invalid {name}: {value!r}') from None
 return converted
def source():
 h=json.loads((C/'hashes.json').read_text())
 for k in ['PLAY','ids','installed','NFL','ratings']:
  f='inputs/'+k+'.csv'
  assert hashlib.sha256((C/f).read_bytes()).hexdigest()==h[f]
 w=read('installed')[['PGID','PPOS','TGID','PYRP','PDRO']].merge(read('ids'),validate='1:1')
 raw=w[['SourcePGID']].merge(read('PLAY').rename(columns={'PGID':'SourcePGID'}),on='SourcePGID',validate='1:1')
 assert len(raw)==len(w)
 raw['original_position']=raw.PPOS;raw.PPOS=w.PPOS
 return w,raw
if __name__=='__main__':
 import argparse
 parser=argparse.ArgumentParser()
 parser.add_argument('input',type=Path);parser.add_argument('output',type=Path)
 parser.add_argument('--schema',default='RL5')
 parser.add_argument('--opening-year',type=int,default=2026)
 parser.add_argument('--depth-chart',type=Path,help='Use this roster’s DCHT CSV, default sibling DCHT.csv')
 parser.add_argument('--no-injury-history',action='store_true',help='Direct-source PINJ research/control export only')
 args=parser.parse_args()
 q=pd.read_csv(args.input,keep_default_na=False,dtype={'GSIS_ID':str})
 injury=None
 if not args.no_injury_history:
  from injury_calibration import load_evidence
  from injury_upload_context import NFL_PLAYERS, csv_rows
  depth_path=args.depth_chart or args.input.with_name('DCHT.csv')
  depth=csv_rows(depth_path) if args.depth_chart or depth_path.is_file() else []
  if not 2026<=args.opening_year<=2100:
   parser.error('INJ reference uses a 2026-or-later opening year')
  history,_,_=load_evidence()
  nfl=csv_rows(NFL_PLAYERS)
  injury=(history,nfl,depth,args.opening_year)
 result,_=convert(q,args.schema,injury_inputs=injury)
 if 'converted_PIMP' in result and result.converted_PIMP.isna().any():
  raise SystemExit(f'Unresolved unsigned PIMP on {result.converted_PIMP.isna().sum()} rows; supply ExistingPIMP. No output written.')
 pd.concat([q,result],axis=1).to_csv(args.output,index=False,mode='x')
