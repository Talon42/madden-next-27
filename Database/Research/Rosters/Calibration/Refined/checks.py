from converter import *
import os
os.chdir(D)
p=pd.read_csv('players.csv').copy()
u=pd.read_csv('matched.csv')
v=pd.read_csv('traits.csv')
m=pd.read_csv(C/'movement_players.csv').set_index('PGID').loc[p.PGID].reset_index()
p['reserve']=p.role.ne('first')&p.population.eq('active')
p['tier']=p.M27//5
p['exp']=pd.cut(p.PYRP,[-1,1,4,99])
p['group']=np.where(p.reserve,'reserve',p.population)
a=p[p.group!='active'].groupby(['position','tier','exp','group'],observed=True)[['Previous','Proposed','M27']].mean().unstack().dropna()
print(len(a))
for f in ['Previous','Proposed','M27']:print(f,(a[f].reserve-a[f].FA).mean())
a.to_csv('paired.csv')
for f in ['PSPD','PACC','PAGI']:
 p[f+'_above']=p['converted_'+f]>p.position.map(dict(zip(P,old.groupby('PPOS')[f].max())))
flags=p.filter(regex='_above$').any(axis=1)
p.loc[flags,['PGID','Name','position','population',*[k for k in p if k.endswith('_above')]]].merge(m[['PGID','forty','split10','split_source','shuttle','cone']],on='PGID').to_csv('athletes.csv',index=False)
print(flags.sum())
print(pd.read_csv('physical.csv').query('position in ["LE","RE","DT"] and drill=="forty"'))
