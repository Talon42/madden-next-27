import numpy as np,pandas as pd
d=pd.read_csv('Rosters/Working Data/TraitOutcomeStudy/player_seasons.csv')
keys=['run','year','TGID']
# Eligible team seasons require near-complete observations for passing and receiving, no injuries at opening for individual sensitivity.
t=d.groupby(keys)[['gcca','gacm','guat']].sum()
t['coverage']=t.gcca/t.gacm.replace(0,np.nan)
print('team coverage',len(t),t.coverage.quantile([0,.01,.05,.5,.95,.99,1]).to_dict())
t=t.query('gacm>=100 and .95<=coverage<=1.05 and guat>=150')
d=d.merge(t.reset_index()[keys+['gcca','guat']].rename(columns={'gcca':'team_rec','guat':'team_rush'}),on=keys)
d['rec_share']=d.gcca/d.team_rec
d['rush_share']=d.guat/d.team_rush
for what in ['gcca','guat']:
 s=d.groupby(keys+['position'])[what].sum().unstack(fill_value=0)
 print(what,'role shares %', (s.div(s.sum(axis=1),axis=0)*100).mean().round(2).to_dict())
print('teams',len(t))
for pos,metric in [('WR','gcca'),('TE','gcca'),('HB','gcca'),('HB','guat'),('FB','gcca')]:
 x=d.query('position==@pos and depth<99').copy()
 x['share']=x[metric]/x.groupby(keys)[metric].transform('sum').replace(0,np.nan)
 x['team_share']=x[metric]/x['team_rec' if metric=='gcca' else 'team_rush']
 x['ovr_rank']=x.groupby(keys).POVR.rank(method='min',ascending=False).astype(int)
 print('\n',pos,metric,'N',len(x),'groups',x.groupby(keys).ngroups)
 print(x.groupby('depth')[['team_share','share',metric,'POVR','event_games']].agg({'team_share':'mean','share':'mean',metric:'mean','POVR':'mean','event_games':'mean'}).head(5).round(3).to_string())
 lead=[]
 for _,q in x.groupby(keys):
  if len(q)<2 or q[metric].max()==0:continue
  top=q[q.POVR==q.POVR.max()]; first=q[q.depth==q.depth.min()]; winners=q[q[metric]==q[metric].max()]
  if len(top)!=1 or len(first)!=1 or len(winners)!=1:continue
  a,b,c=top.PGID.iloc[0],first.PGID.iloc[0],winners.PGID.iloc[0]
  lead.append([a==c,b==c,a==b,first.event_games.iloc[0],top.event_games.iloc[0]])
 z=pd.DataFrame(lead,columns=['ovr_win','depth_win','agree','depth_events','ovr_events'])
 print('leaders',len(z),z[['ovr_win','depth_win','agree']].mean().round(3).to_dict())
 print('discordant',len(z[~z.agree]),z[~z.agree][['ovr_win','depth_win']].mean().round(3).to_dict())
 q=x[(x.depth<3)&~x.opening_injury&(x.event_games>=12)].copy()
 # In same depth, season/position roles, evaluate trait variation; use rank residuals controlling  event_games (stat-event weeks, not snaps), season depth, team and opponent.
 group=['run','year','depth']
 cols=['team_share','POVR','PCTH','PAWR','PSPD','PACC','PCAR','PAGI','PSTR','TROF','TRDE','opp_def','event_games']
 rank=q.groupby(group)[cols].rank(pct=True)-.5
 C=np.column_stack((np.ones(len(q)),rank[['TROF','TRDE','opp_def','event_games']].to_numpy()))
 resid=lambda x:x-C@np.linalg.lstsq(C,x,rcond=None)[0]
 A=resid(rank[['POVR','PCTH','PAWR','PSPD','PACC','PCAR','PAGI','PSTR']].to_numpy());B=resid(rank.team_share.to_numpy())
 print('within-depth adjusted associations n',len(q), dict(zip(['POVR','PCTH','PAWR','PSPD','PACC','PCAR','PAGI','PSTR'],np.round([np.corrcoef(A[:,i],B)[0,1] for i in range(A.shape[1])],3))))
