from converter import *
import os
os.chdir(D)
def save(x,n):x.to_csv(n+'.csv',index=False,float_format='%.6f')
def table(x,n,col):
 d=pd.DataFrame(x,columns=col.split());save(d,n);return d
w,q=source()
z,params=convert(q);save(params,'movement')
prev=pd.read_csv(C/'players.csv').set_index('PGID').loc[w.PGID].copy().reset_index()
assert np.array_equal(w.SourcePGID,prev.SourcePGID)
A=w.TGID!=1009
pos=w.PPOS.map(dict(enumerate(P)))
def cols(d,k):return d[[k+'_'+f for f in BASE]].set_axis(BASE,axis=1)
b=cols(z,'direct');y=cols(z,'converted')
assert np.array_equal(b,cols(prev,'direct'))
states=dict(M27=q.POVR,Direct=estimate(b,w.PPOS),Current=prev.Current,Previous=prev.Proposed,Proposed=z.converted_POVR)
cases={'fixedRanks':dict(iterations=0),'noTail':dict(tail=0),'noBridge':dict(bridge=False),'standardMovement':dict(front=0,endLimit=15,tail=0),'rankOnly':dict(absolute=0),'absolute20':dict(absolute=.20),'highPenalty':dict(penalty=.018),'lowPenalty':dict(penalty=.002),'wideDiagnostic':dict(limits=1.2),'endProtect':dict(front=.25,endLimit=10),'modern80':dict(modern=.8)}
for key,opts in cases.items():states[key]=convert(q,**opts)[0].converted_POVR
scores=pd.DataFrame(states)
role=pd.read_csv(C/'movement_players.csv').set_index('PGID').loc[w.PGID].source_role.reset_index(drop=True)
ranks=scores.groupby([pos,A]).rank(ascending=False)
pl=pd.concat([w.assign(population=np.where(A,'active','FA'),position=pos,role=role),q[DIRECT+['PBKT',*ACCURACY]].add_prefix('raw_'),prev.filter(regex='^(current_|proposed_)').rename(columns=lambda k:k.replace('proposed_','previous_')),z,scores,ranks.add_suffix('_rank')],axis=1)
pl['rank_change']=ranks.M27-ranks.Proposed
pl['largest_skill_shift']=(y-cols(z,'athletic')).abs().max(axis=1)
pl['profile']=b.rank(axis=1).corrwith(y.rank(axis=1),axis=1)
pl['residual']=scores.Proposed-z.reference
pl['outside']=(z.reference<z.minimum-.5)|(z.reference>z.maximum+.5)
save(pl,'players')
save(pl[pl.outside|(pl.rank_change.abs()>15)|(pl.largest_skill_shift>=14)|(pl.profile<.9)],'exceptions')
t=read('ratings')
dist=[];stats=[];att=[];pay=[];ev=[]
sal=pd.read_csv(C.parent/'Distribution/salary.csv').query('scenario=="central"')
e=pd.read_csv(C/'evidence.csv').set_index('PGID').reindex(w.PGID).reset_index()
def rho(v,u):
 v=np.asarray(v);u=np.asarray(u)
 return np.corrcoef(rank(v),rank(u))[0,1] if len(v)>3 and np.ptp(v) and np.ptp(u) else np.nan
for pop,mask in [('active',A),('FA',~A)]:
 for p in P+['ALL']:
  ix=mask if p=='ALL' else mask&(pos==p)
  tt=t[(t.population==pop)&(t.position==p)]
  a=tt[tt.kind=='integer']
  ref=np.repeat(a.Overall.astype(int),a.target)
  assert len(ref)==ix.sum()
  counts={}
  for n in scores:
   x=scores[n][ix].values;counts[n]=np.bincount(x,minlength=100)
   stats.append([pop,p,n,len(x),x.mean(),x.std(),*np.percentile(x,[10,25,50,75,90,95,99]),abs(np.sort(x)-ref).mean(),rho(x,q.POVR[ix]),sum(x<60),sum(x<65),sum((x>=65)&(x<75)),*[sum(x>=l) for l in [75,80,85,90,95,99]],sum(x!=scores.Proposed[ix])])
   if pop=='active' and p!='ALL':
    for curve in sal.curve.unique():
     price=sal[(sal.curve==curve)&(sal.position==p)].sort_values('Overall').expected_AAV_M.values
     pay.append([p,n,curve,price[x].sum(),price[x].sum()/32/301.2*100])
    for field in ['rank','nfl_full_2025','nfl_week15_2026']:
     ok=ix&e[field].notna()
     if ok.sum()>5:ev.append([p,n,field,ok.sum(),rho(ranks[n][ok],e[field][ok])])
  for row in tt.itertuples():
   g=row.Overall
   l=0 if g.startswith('<') else int(g.rstrip('+').split(chr(8211))[0])
   h=60 if g.startswith('<') else 100 if g.endswith('+') else int(g.split(chr(8211))[-1])+1
   vs=[c[l:h].sum() for c in counts.values()]
   dist.append([pop,p,row.kind,g,len(ref),row.minimum,row.target,row.maximum,row.target_pct,*vs,*[100*v/len(ref) for v in vs],*[v-row.target for v in vs],row.minimum<=vs[4]<=row.maximum])
  for f in BASE:
   u=b[f][ix].values;v=y[f][ix].values
   higher=u[:,None]>u
   att.append([pop,p,f,u.mean(),v.mean(),np.mean(abs(v-u)),np.max(abs(v-u)),np.std(v)/np.std(u) if np.ptp(u) else None,rho(u,v),np.sum(higher&(v[:,None]<v)),higher.sum(),len(set(v)),(v==99).sum()])
df=pd.DataFrame(dist,columns='population position kind OVR n minimum target maximum target_pct'.split()+list(scores)+[n+'_pct' for n in scores]+[n+'_delta' for n in scores]+['pass'])
save(df,'distribution')
table(att,'traits','population position field original refined mae max_change sd_ratio rho reversed pairs distinct n99')
st=table(stats,'summary','population position model n mean sd p10 p25 p50 p75 p90 p95 p99 W1 rho below60 below65 mid n75 n80 n85 n90 n95 n99 changed')
table(ev,'performance','position model reference n rho')
pay=table(pay,'market','position model curve replacement_M cap_pct')
print(st.query('position=="ALL" and (population=="active" or model in ["Previous","Proposed"])')[['population','model','W1','below60','below65','mid','n75','n90','n95','n99']].round(2).to_string(index=False))
print(pay.groupby(['model','curve']).cap_pct.sum().unstack().loc[['Previous','Proposed']])
sn=pd.read_csv(C.parent/'Distribution/snap_2025.csv').query('game_type=="REG"').copy()
sn['load']=sn[['offense_pct','defense_pct']].max(axis=1)/17
s=sn.groupby(['player','pfr_player_id']).load.sum().reset_index()
s=s[~s.player.duplicated(False)].set_index('player').load
pl['usage']=pl.Name.map(s)
pl.loc[pl.Name.duplicated(False),'usage']=np.nan
pl['group']=np.select([~A,role=='first',pl.usage>=.25,w.PYRP<=1,role=='reserve'],['FA','first','rotation','development','backup'],default='unlisted')
pl['undrafted']=w.PDRO>7
pl['tier']=pd.cut(pl.M27,[0,59,64,69,74,79,84,89,99])
for name,keys in [('roles',['position','group']),('matched',['position','tier','population']),('league_roles',['group'])]:
 out=pl.groupby(keys,observed=True).agg(n=('Name','size'),experience=('PYRP','mean'),undrafted=('undrafted','mean'),usage_n=('usage','count'),usage=('usage','mean'),source=('M27','mean'),previous=('Previous','mean'),refined=('Proposed','mean'),floor=('minimum','mean'),outside=('outside','sum')).reset_index()
 save(out,name)
import charts
charts.build()

# Identity joins for evaluation only.
m=pd.read_csv(C/'movement_players.csv').set_index('PGID').loc[w.PGID].reset_index(drop=True)
audit=[];depth=[];performance=[]
for p in P:
 ix=A&(pos==p);stock=old[old.PPOS==P.index(p)]
 for f,col in [('PSPD','forty'),('PACC','split10'),('PAGI','cone'),('PAGI','shuttle'),('PJMP','vertical'),('PSTR','bench')]:
  j=ix&m[col].notna()
  audit.append([p,f,col,j.sum(),stock[f].median(),b[f][ix].median(),y[f][ix].median(),stock[f].max(),sum(y[f][ix]>stock[f].max()),rho(b[f][j],m[col][j]),rho(y[f][j],m[col][j])])
 for f in ['PAWR','PTAK','PCTH','PRBK','PSPD','PACC','PAGI']:
  j=ix&(z.reference<65)
  depth.append([p,f,ix.sum(),sum(stock.POVR<65),sum(j),sum(z.minimum[ix]<65),sum(scores.Previous[ix]<65),sum(scores.Proposed[ix]<65),b[f][ix].median()-stock[f].median(),stock.loc[stock.POVR<75,f].mean(),b[f][j].mean(),y[f][j].mean(),(y[f]-b[f])[ix].mean()])
 for field in ['rank','nfl_full_2025','nfl_week15_2026']:
  j=ix&e[field].notna()
  if j.sum()<6:continue
  for n in ['M27','Current','Previous','Proposed']:
   err=(rank(ranks[n][j])-rank(e[field][j]))*100
   for player,gap in zip(w.Name[j],err):performance.append([p,field,n,player,gap])
table(performance,'rank_errors','position reference model player percentile_gap')
table(depth,'depth','position trait club_n stock_below65 low_reference possible_below65 previous_below65 refined_below65 raw_stock_median_gap stock_under75_mean low_raw low_final mean_adjustment')
table(audit,'physical','position trait drill n stock_median source_median refined_median stock_max above_max raw_rho refined_rho')
assert np.array_equal(z.converted_POVR,estimate(y,w.PPOS))
assert all((y[k]==b[k]).all() for k in ['PSTR','PJMP','PTHP','PKPR','PSTA','PINJ','PTGH','PKRT'])
for population in ['active','FA']:
 g=df[df.population==population]
 assert (g[g.position=='ALL'].set_index(['kind','OVR']).Proposed.sort_index()==g[g.position!='ALL'].groupby(['kind','OVR']).Proposed.sum()).all()
