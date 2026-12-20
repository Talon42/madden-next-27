import pandas as pd, numpy as np, sys
d=pd.read_csv('Rosters/Working Data/TraitOutcomeStudy/player_seasons.csv')
keys=['run','year','TGID']
olpos=['LT','LG','C','RG','RT']
attrs=['POVR','PPBK','PRBK','PSTR','PAWR','PSPD','PACC','PAGI','PSTA','PINJ','PTGH']
ol=d[d.position.isin(olpos)&(d.depth==0)&~d.opening_injury].copy()
units=ol.groupby(keys).filter(lambda x: len(x)==5 and set(x.position)==set(olpos))
if '--proxy' in sys.argv:
 units=d[d.position.isin(olpos)&~d.opening_injury].sort_values(['depth','POVR'],ascending=[True,False]).drop_duplicates(keys+['position']).groupby(keys).filter(lambda x: len(x)==5 and set(x.position)==set(olpos))
g=units.groupby(keys)
m=g[attrs].mean().add_prefix('mean_').join(g[attrs].min().add_prefix('min_')).join(g[attrs].std().add_prefix('sd_')).join(g['event_games'].mean().rename('OL_event_weeks'))
m=m.join(g[['gopa','gosa']].sum()).join(g[['TROL','opp_def','opp_off']].mean())
q=d[(d.position=='QB')&(d.depth==0)&~d.opening_injury].set_index(keys)
h=d[(d.position=='HB')&(d.depth==0)&~d.opening_injury].set_index(keys)
m=m.join(q[['POVR','PAWR','PTHA','PACC','PSPD','event_games','gaat']].add_prefix('QB_')).join(h[['POVR','PAWR','PACC','PAGI','PSPD','PBTK','PCAR','guat','event_games']].add_prefix('HB_'))
team=d.groupby(keys)[['gcca','gacm','guat','guya','gaat','gasa']].sum().add_prefix('team_')
hb=d.query('position=="HB"').groupby(keys)[['guat','guya']].sum().add_prefix('HBs_')
m=m.join(team).join(hb)
m['coverage']=m.team_gcca/m.team_gacm
m=m.query('team_gaat>=200 and HBs_guat>=150 and .95<=coverage<=1.05 and QB_gaat>=200 and HB_guat>=80').dropna()
m['HB_ypc']=m.HBs_guya/m.HBs_guat
m['team_ypc']=m.team_guya/m.team_guat
m['sack_rate']=100*m.team_gasa/(m.team_gaat+m.team_gasa)
m['HB_share']=m.HB_guat/m.HBs_guat
m['qb_share']=m.QB_gaat/m.team_gaat
m=m.reset_index()
print('N',len(m), 'both',m.groupby('run').size().to_dict(),'OL avg',m.mean_POVR.mean(),'QB mean share',m.qb_share.mean(),'HB mean share',m.HB_share.mean())
def analyze(q,outcome,controls):
    pred=[f'{t}_{a}' for t in ['mean','min','sd'] for a in attrs]+['TROL','QB_PAWR','HB_PACC','HB_PAGI','HB_PSPD','HB_PBTK']
    cs=list(dict.fromkeys(controls))
    cols=list(dict.fromkeys(pred+cs+[outcome])); rank=q.groupby(['run','year'])[cols].rank(pct=True)-.5
    C=np.column_stack((np.ones(len(q)),rank[cs].to_numpy()))
    resid=lambda x:x-C@np.linalg.lstsq(C,x,rcond=None)[0]
    A=resid(rank[pred].to_numpy());B=resid(rank[outcome].to_numpy())
    return pd.Series({k:np.corrcoef(A[:,i],B)[0,1] for i,k in enumerate(pred) if k not in cs})
controls={'HB_ypc':['HB_PACC','HB_PAGI','HB_PSPD','HB_PBTK','HB_PAWR','opp_def','HB_share'], 'team_ypc':['HB_PACC','HB_PAGI','HB_PSPD','HB_PBTK','HB_PAWR','opp_def','HB_share','QB_PACC'], 'sack_rate':['QB_PAWR','QB_PTHA','QB_PACC','opp_def','qb_share']}
res=[]
for out,cs in controls.items():
 print('\n',out)
 rs=[]
 for name,q in [('all',m),('r1',m[m.run==m.run.unique()[0]]),('r2',m[m.run==m.run.unique()[1]]),('early',m[m.year<=2035]),('late',m[m.year>=2040]),('high_share',m[(m.HB_share>=.55)&(m.qb_share>=.75)])]:
  s=analyze(q,out,cs).rename(name);rs.append(s)
  for k,v in s.items():res.append(dict(outcome=out,subset=name,n=len(q),feature=k,adjusted_rank_r=v))
 rr=pd.concat(rs,axis=1);print(rr.round(3).to_string())
# Quartiles within each run-season for group ratings. Unadjusted; compare to adjusted rank estimates above.
for feat in ('mean_POVR','mean_PPBK','mean_PRBK','mean_PSTR','min_PPBK','min_PRBK'):
 m['quartile']=np.minimum(4,np.ceil(m.groupby(['run','year'])[feat].rank(pct=True)*4)).astype(int)
 print('quartiles',feat,m.groupby('quartile')[[feat,'HB_ypc','team_ypc','sack_rate']].mean().round(3).to_string())
