import pandas as pd,numpy as np
from reader import *
def save(a,n):a.to_csv(n+'.csv',index=False,float_format='%.6f')
sn=pd.concat([pd.read_csv(f'snap_{y}.csv') for y in range(2023,2026)]).query("game_type=='REG'").copy()
sn=sn[~sn.position.isin(["P","K","LS"])].copy()
sn.position=sn.position.replace(dict(FS='S',SS='S',HB='RB',NT='DT'))
sn['load']=sn[['offense_pct','defense_pct']].max(axis=1)
z=sn.groupby(['season','pfr_player_id']).agg(role=('position',lambda x:x.mode().iloc[0]),usage=('load','sum'),games=('game_id','size')).reset_index()
z.usage/=17
z['tier']=pd.cut(z.usage,[-1,.25,.60,2],right=False,labels=['depth','rotation','established'])
u=pd.crosstab([z.season,z.role],z.tier).reset_index()
save(u,'nfl_usage')
print(u.groupby('role').mean().round(1).to_string())
st=pd.concat([pd.read_csv(f'stats_{y}.csv') for y in range(2023,2026)])
ref=[]
for p,vol,meas,minimum in [('QB','attempts','passing_epa',200),('RB','carries','rushing_epa',100),('WR','targets','receiving_epa',50),('TE','targets','receiving_epa',40)]:
 x=st[(st.position==p)&(st[vol]>=minimum)].copy()
 x['volume']=x[vol];x['rate']=x[meas]/(x.volume+(x.sacks_suffered if p=='QB' else 0))
 def pct(r):
  g=r.groupby(x.season)
  return (g.rank()-.5)/g.transform('count')
 x['percentile']=pct(x.rate)
 if p=='QB':x['percentile']=.6*x.percentile+.4*pct(x.passing_cpoe)
 x['weight']=x.season.map({2023:.2,2024:.3,2025:.5})*np.minimum(1,x.volume/(2*minimum))
 x['effect']=x.weight*(x.percentile-.5)
 ref.append(x['player_id player_display_name position season volume rate percentile weight effect'.split()])
x=pd.concat(ref);save(x,'nfl_seasons')
z=x.groupby(['player_id','position']).agg(name=('player_display_name','last'),seasons=('season','size'),weight=('weight','sum'),effect=('effect','sum')).reset_index()
z['score']=.5+z.effect/(z.weight+.25)
z['rank']=z.groupby('position').score.rank(ascending=False)
save(z.sort_values(['position','rank']),'nfl_ranks')
print(z.query('position=="QB"').nlargest(7,'score')[['name','score','seasons']])
a=pd.read_csv('players.csv')
a['name']=a.PFNA+' '+a.PLNA
z.position=z.position.replace({'RB':'HB'})
keys=['name','position']
b=a.merge(z[~z.duplicated(keys,False)],on=keys,how='left')
b.loc[b.duplicated(keys,False),['score','rank','player_id']]=np.nan
b.loc[b.score.notna(),'confidence']='limited: exact name + role proxy'
b.loc[b.score.notna()&(b.seasons>=2),'confidence']='moderate: multi-season proxy'
b['evidence_range_min']=np.nan;b['evidence_range_max']=np.nan
for role in ['QB','HB','WR','TE']:
 r=b[(b.position==role)&(b.population=='active')].central.to_numpy()
 for j,row in b[(b.position==role)&b.score.notna()].iterrows():
  radius=2 if row.weight>=.75 else 5
  slots=np.arange(len(r))
  b.loc[j,'evidence_range_min']=max(0,np.interp(row['rank']-1+radius,slots,r)-1)
  b.loc[j,'evidence_range_max']=min(99,np.interp(row['rank']-1-radius,slots,r)+1)
save(b,'diagnostic')
print(b.confidence.value_counts())
assets=[G/'data0/DB_TEAMS.dat',G/'data0/DB_TEMPLATES.dat',G/'Gameplay.dll',G/'Saves/Saved/SimTest.fra',M/'Database/Build Data/Staged/receipt.json',M/'Database/TEMPLATES.SAYR.csv',R/'Working Data/M27/ROSTER-Official',R/'Working Data/Stock/NFL.csv',R/'derived.py',*Path.cwd().glob('snap_*.csv'),*Path.cwd().glob('stats_*.csv'),*(M/'Gameplay/Research Inputs/Salary Curve').glob('*MidReplay.json'),M/'Gameplay/Research Inputs/Salary Curve/NativeBandAllocations.csv']
save(pd.DataFrame([(str(p),hashlib.sha256(p.read_bytes()).hexdigest()) for p in assets],columns=['source','sha256']),'sources')
db=assets[0].read_bytes()
f=pd.DataFrame([r for i in [*range(32),228] for r in records(member(db,i),'PLAY')])
e=pd.concat([pd.read_csv(z) for z in (M/'Database').glob('TEAMS.*.PLAY.csv')])
for q in (f,e):
 c=pd.read_csv('installed.csv').merge(q,on='PGID',validate='1:1')
 print(len(c),sum(c.POVR_x!=c.POVR_y),sum(c.PAWR_x!=c.PAWR_y))
