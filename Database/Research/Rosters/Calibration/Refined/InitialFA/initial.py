from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from converter import *
config=json.loads((HERE/'model.json').read_text())
def adjusted(raw,evidence=None,version='RL5',settings=None):
 c=config if settings is None else config|settings
 base,_=convert(raw,version)
 q=raw.rename(columns={v:k for k,v in cfg['schemas'][version]['map'].items()}).reset_index(drop=True)
 pos=q.PPOS.replace('',0).astype(int)
 age=pd.to_numeric(q.PAGE,errors='raise')
 exp=pd.to_numeric(q.PYRP.replace('',0),errors='raise')
 source_fa=pd.to_numeric(q.TGID,errors='raise')==c['fa_code']
 # Opening affiliation is independent of the historical source affiliation.
 # If the caller did not reassign the roster, the two are identical.
 opening_team=pd.to_numeric(q['opening_TGID'] if 'opening_TGID' in q else q.TGID,errors='raise')
 if not ((opening_team>=0)&(opening_team%1==0)).all():raise ValueError('Invalid opening affiliation')
 fa=opening_team==c['fa_code']
 if not (age.between(18,60)&exp.between(0,40)).all():raise ValueError('Invalid career inputs')
 e=pd.DataFrame(index=q.index) if evidence is None else evidence.reset_index(drop=True)
 if len(e)!=len(q):raise ValueError('Evidence must be aligned')
 def field(k,default,upper=1):
  if k not in e:return np.full(len(q),default)
  v=pd.to_numeric(e[k],errors='raise').fillna(default).values
  if not np.all((v>=0)&(v<=upper)):raise ValueError(k)
  return v
 sigmoid=lambda x:1/(1+np.exp(-x))
 midpoint=pos.map(dict(enumerate(P))).map(c['midpoint'])
 stage=sigmoid((age-midpoint)/c['age_width'])*sigmoid((exp-c['experience_mid'])/c['experience_width'])
 gap=field('gap',0,52)
 inactivity=1-np.exp(-gap/c['inactivity_scale'])
 usage=field('usage',0)
 protection=1-c['role_protection']*np.minimum(usage/c['role_share'],1)
 credit=np.maximum(0,pd.to_numeric(q.POVR)-base.converted_POVR)+field('documented_drop',0,99)
 risk=c['decline_scale']*stage*inactivity*protection*(1+c['performance_weight']*(.5-field('performance',.5)))
 loss=fa*risk*np.exp(-c['embedded_credit']*credit/np.maximum(.01,risk))
 y=base[['converted_'+k for k in BASE]].set_axis(BASE,axis=1).copy()
 for i,p in enumerate(P):
  ix=(pos==i)&(loss>0)
  if not ix.any():continue
  if i>=19:v=dict(PKPR=1.28,PKAC=1.47,PAWR=.218) if i==19 else dict(PKPR=1.5,PKAC=1.33,PAWR=.218)
  else:v={k:t/10 for k,t in WEIGHTS[ALIASES.get(p,p)][1].items()}
  fields=[k for k in v if policy.rule(p,k)]
  coef=np.array([v[k] for k in fields])
  cost,bound=np.array([policy.rule(p,k) for k in fields]).T
  if p in ['LE','RE']:bound=np.minimum(bound,cfg['model']['endLimit'])
  x=y.loc[ix,fields].values.astype(float)
  room=x-np.maximum(0,base.loc[ix,['prior_'+k for k in fields]].values-bound)
  l=np.zeros(len(x));r=l+500
  for _ in range(45):
   u=(l+r)/2
   shift=np.minimum(room,u[:,None]*coef/cost)
   low=shift@coef+cfg['model']['penalty']*u<loss[ix].values
   l=np.where(low,u,l);r=np.where(low,r,u)
  y.loc[ix,fields]=np.rint(x-shift).astype(int)
 out=estimate(y,pos)
 assert (out<=base.converted_POVR).all() and (out[~fa]==base.converted_POVR[~fa]).all()
 return pd.concat([base,y.add_prefix('initial_')],axis=1).assign(source_FA=source_fa,opening_FA=fa,age=age,experience=exp,stage=stage,credit=credit,requested=loss,initial_POVR=out,change=out-base.converted_POVR)
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser()
 p.add_argument('input');p.add_argument('output');p.add_argument('--schema',default='RL5')
 args=p.parse_args()
 q=pd.read_csv(args.input,keep_default_na=False)
 ev=q.reindex(columns=['gap','usage','performance','documented_drop']).replace('',np.nan)
 pd.concat([q,adjusted(q,ev,args.schema)],axis=1).to_csv(args.output,index=False,mode='x')
