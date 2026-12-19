from initial import *
import os
os.chdir(HERE)
w,q=source()
w['position']=w.PPOS.map(dict(enumerate(P)))
def save(d,n):d.to_csv(n+'.csv',index=False,float_format='%.6f')
def snaps(path,weeks):
 d=pd.read_csv(path).query('game_type=="REG" and week<=@weeks').copy()
 d['use']=d[['offense_pct','defense_pct']].max(axis=1)
 d.loc[d.position.isin(['K','P']),'use']=1
 return d.groupby(['player','pfr_player_id']).agg(last=('week','max'),usage=('use','sum'),games=('week','size')).reset_index()
root=C.parent/'Distribution'
a=snaps(root/'snap_2024.csv',18);b=snaps(root/'snap_2025.csv',18);d=snaps('snaps.csv',config['current_week'])
def evidence(earlier,latest,weeks,year):
 ids=pd.concat([earlier,latest])[['player','pfr_player_id']].drop_duplicates()
 ids=ids[~ids.player.duplicated(False)].set_index('player').pfr_player_id
 key=w.Name.map(ids).mask(w.Name.duplicated(False))
 e=pd.DataFrame({'pfr_id':key})
 for f in ['last','usage','games']:
  e[f]=key.map(latest.groupby('pfr_player_id')[f].agg('max'))
 e['gap']=np.maximum(weeks-e['last'].fillna(0),config['missed_weight']*(weeks-1-e.games.fillna(0))).where(key.notna())
 e['usage']=(e.usage.fillna(0)/(weeks if weeks<18 else 17)).clip(upper=1).where(key.notna())
 stats=pd.read_csv('stats.csv' if year==2026 else root/'stats_2025.csv')
 e['performance']=np.nan
 for role,vol,metric,minimum in [('QB','attempts','passing_epa',200),('HB','carries','rushing_epa',100),('WR','targets','receiving_epa',50),('TE','targets','receiving_epa',40)]:
  position='RB' if role=='HB' else role
  sub=stats[(stats.position==position)&(stats[vol]>=minimum)].copy()
  sub['pct']=(sub[metric]/sub[vol]).rank(pct=True)
  ix=w.position.eq(role)&key.notna()
  e.loc[ix,'performance']=w.Name[ix].map(sub[~sub.player_display_name.duplicated(False)].set_index('player_display_name').pct)
 return e
early=evidence(a,b,18,2025);latest=evidence(b,d,config['current_week'],2026)
r=adjusted(q,latest)
pre=adjusted(q,early)
assert np.array_equal(r.converted_POVR,pd.read_csv('../players.csv').Proposed)
z=pd.concat([w,latest,r],axis=1)
z['opening_only']=pre.initial_POVR
z['age_group']=pd.cut(z.age,[0,24,27,30,33,60],labels=['18-24','25-27','28-30','31-33','34+'])
for k,settings in [('low',{'decline_scale':6}),('high',{'decline_scale':12}),('no_performance',{'performance_weight':0})]:
 z[k]=adjusted(q,latest,settings=settings).initial_POVR
save(z,'players');save(early,'preseason_evidence')
rows=[]
for name,ix in [('source',r.source_FA),('destination',w.TGID==1009),('signed_from_source',r.source_FA&(w.TGID!=1009)),('clubs',w.TGID!=1009)]:
 for group in ['position','age_group','all']:
  for val,t in (z[ix].groupby(group,observed=True) if group!='all' else [('ALL',z[ix])]):
   for k in ['converted_POVR','opening_only','initial_POVR','low','high','no_performance']:
    x=t[k]
    rows.append([name,group,val,k,len(t),t.gap.count(),t.performance.count(),sum(x!=t.converted_POVR),x.mean(),sum(x<60),*[sum(x>=v) for v in [65,70,75,80,85,90]],x.max()])
table=pd.DataFrame(rows,columns='pool group cohort model n linked performance changed mean below60 n65 n70 n75 n80 n85 n90 max'.split())
save(table,'distribution')
print(table.query('group=="all" and pool in ["source","destination"]').round(2).to_string(index=False))
print(z[r.source_FA].nlargest(8,'converted_POVR')[['Name','usage','gap','converted_POVR','opening_only','initial_POVR']].to_string(index=False))
print(table.query('pool=="source" and group=="age_group" and model=="initial_POVR"').to_string(index=False))

# Independent opening-year availability check
f=z[r.source_FA].copy()
f['prior_link']=early.pfr_id.notna()
f['appeared']=f.games.fillna(0)>0
f['regular']=f.usage.fillna(0)>=.5
for k in ['converted_POVR','opening_only','initial_POVR']:
 g=f[f.prior_link].copy()
 g['tier']=pd.cut(g[k],[0,64,69,74,79,84,99])
 save(g.groupby('tier',observed=True).agg(n=('Name','size'),appeared=('appeared','sum'),regular=('regular','sum'),mean_usage=('usage','mean')).reset_index(),'availability_'+k)
assert adjusted(q).change.eq(0).all()
assert (r.initial_POVR>=r.minimum).all()
assert (r.loc[~r.source_FA,'change']==0).all()
assert r.equals(adjusted(q,latest))
assert all(r['initial_'+k].equals(r['converted_'+k]) for k in ['PSPD','PACC','PAGI','PJMP','PSTR','PTHP','PKPR'])
print('tests passed',f.appeared.sum(),f.regular.sum())
save(pd.concat([w,early,pre],axis=1),'opening_players')
