from calibrate import *
if not __debug__: raise RuntimeError("Run without -O so validation stays enabled")
def corr(x,y):
 x=pd.Series(np.asarray(x)).rank().to_numpy()
 y=pd.Series(np.asarray(y)).rank().to_numpy()
 return np.corrcoef(x,y)[0,1] if np.ptp(x) and np.ptp(y) else np.nan
def tab(rows,cols,n):
 df=pd.DataFrame(rows,columns=cols.split());out(df,n);return df
def ranks(x):
 return pd.Series(x).groupby([a.PPOS,active]).rank(ascending=False)
y,goal,params=solve()
out(params,'parameters')
states={'M27':src.POVR.to_numpy(),'Direct':estimate(orig),'Current':estimate(a[BASE]),'Proposed':estimate(y)}
s=states['Proposed']
assert np.array_equal(a.recalc,states['Current'])
assert ath[fixed].equals(y[fixed]) and y.min().min()>=0 and y.max().max()<=99
assert (a.PHGT==src.PHGT).all() and (a.PWGT==src.PWGT.replace('','0').astype(int)).all()
assert all(ath[k].equals(y[k]) for k in set(BASE)-set(params.field))
stock=read('NFL')
res=estimate(a[BASE])-a.POVR
sr=np.array([overall(r['PPOS'],r)-r['POVR'] for r in stock.to_dict('records')])
print('Stock',len(sr),sum(sr==0),abs(sr).mean(),max(abs(sr)),'current',sum(res==0),abs(res).mean(),abs(res).max())
cases={'preferred':{},'offset':dict(method='offset'),'physical_lock':dict(movement=0),'movement75':dict(movement=.75),'movement110':dict(movement=1.1),'half_fidelity':dict(fidelity=1),'more_fidelity':dict(fidelity=3),'modern40':dict(modern=.4),'modern80':dict(modern=.8),'skill150':dict(protect=1.5),'skill75':dict(protect=.75),'FA50':dict(fa=.5),'tight':dict(cap_scale=.75),'wide':dict(cap_scale=1.25),'no_prior':dict(correct=False)}
sensitivity=[];trial={}
for n,k in cases.items():
 yy,_,_=solve(**k);ss=estimate(yy);trial[n]=ss
 for pop,mask in [('active',active),('FA',~active)]:
  z=ss[mask];diff=(yy-y)[mask].abs().to_numpy()
  gap=np.concatenate([np.sort(ss[mask&(a.PPOS==i)])-targets(pos,pop) for i,pos in enumerate(P)])
  sensitivity.append([n,pop,*[sum(z>=t) for t in [99,95,90,85,80]],sum(ss[mask&(a.PPOS==0)]>=90),abs(gap).mean(),abs(z-s[mask]).mean(),sum(z!=s[mask]),sum(abs(z-s[mask])>=3),np.sum(diff>0),diff.mean(),np.abs((yy-orig)[mask].values).mean(),np.sum((yy[fixed]!=orig[fixed])[mask].values)])
sen=tab(sensitivity,'case population n99 n95 n90 n85 n80 qb90 quantile_MAE mean_OVR_change_vs_preferred players_changed changed3 cells_changed mean_cell_change mean_abs_from_direct physical_cells_changed','sensitivity')
print(sen[sen.population=='active'].round(3).to_string(index=False))
pl=w.assign(population=np.where(active,'active','FA'),position=a.PPOS.map(dict(enumerate(P))),source_position=src.PPOS.replace('',0).astype(int),TGID=a.TGID,source_TGID=src.TGID,PHGT=a.PHGT,pounds=a.PWGT+160,current_stored=a.POVR,goal=goal,residual=s-goal)
for n,v in states.items():
 pl[n]=v;pl[n+'_rank']=ranks(v)
 if n!='Proposed':pl['change_from_'+n]=s-v
pl['rank_change']=pl.M27_rank-pl.Proposed_rank
pl['scenario_span']=np.ptp(np.array([trial[n] for n in cases if n not in ['offset','physical_lock']]),axis=0)
pl['Athletic_OVR']=estimate(ath)
pl['Corrected_OVR']=estimate(pre)
pl['max_edit']=abs(y-orig).max(axis=1)
pl['profile_rho']=[corr(x,b) for x,b in zip(orig.values,y.values)]
pl['position_changed']=pl.source_position!=a.PPOS
pl['physical_review']=(a.PWGT==0)|(orig.PSPD<40)|((a.PPOS==0)&(orig.PTHP<70))|((a.PPOS>=19)&(orig.PKPR<70))
pl['worst_trait_rank_loss']=0.
pl['worst_trait']=''
for f in params.field.unique():
 q=(ranks(orig[f])-ranks(y[f])).abs()/ranks(orig[f]).groupby([a.PPOS,active]).transform('size')
 j=q>pl.worst_trait_rank_loss
 pl.loc[j,'worst_trait']=f
 pl.loc[j,'worst_trait_rank_loss']=q[j]
pl['flags']=''
for name,mask in [('gap',abs(pl.residual)>4),('large_edit',pl.max_edit>=20),('position',pl.position_changed),('mass_or_physical',pl.physical_review),('rank',abs(pl.rank_change)>=15),('trait_rank',pl.worst_trait_rank_loss>=.3),('sensitive',pl.scenario_span>=5),('profile',pl.profile_rho<.9)]:
 pl.loc[mask,'flags']+=name+' '
 print(name,sum(mask&active),sum(mask&~active))
pl['flags']=pl['flags'].str.strip()
out(pl[pl['flags']!=''],'outliers')
out(pd.concat([pl,src[DIRECT+['PBKT',*ACCURACY,'PTHA','PIMP']].add_prefix('raw_'),orig.add_prefix('direct_'),ath.add_prefix('athletic_'),pre.add_prefix('corrected_'),(y-pre).add_prefix('fit_'),a[BASE].add_prefix('current_'),y.add_prefix('proposed_'),(y-orig).add_prefix('delta_'),(y-a[BASE]).add_prefix('vs_current_')],axis=1),'players')
out(pd.DataFrame(trial).assign(PGID=w.PGID),'alternatives')
# Metadata retained verbatim. This table is analytical, never a DB import.
meta=a.drop(columns=BASE+['recalc','POVR','PIMP'])
out(meta,'metadata')
assert meta.PGID.is_unique
attrs=[];dist=[];validation=[];quant=[]
for pop,mask in [('active',active),('FA',~active)]:
 for i,pos in enumerate(P+['ALL']):
  ix=mask if pos=='ALL' else mask&(a.PPOS==i)
  tt=targets(pos,pop);n=len(tt)
  assert sum(ix)==n
  series={k:v[ix] for k,v in states.items()}
  for name,v in {**series,'Target':tt}.items():
   for q in range(101):quant.append([pop,pos,name,q,np.percentile(v,q)])
  q=tar[(tar.population==pop)&(tar.position==pos)]
  records=[]
  for row in q.itertuples():
   g=row.Overall
   lo=0 if g.startswith('<') else int(g.rstrip('+').split('–')[0])
   hi=60 if g.startswith('<') else 100 if g.endswith('+') else int(g.split('–')[-1])+1
   counts=[np.count_nonzero((v>=lo)&(v<hi)) for v in series.values()]
   ok=row.minimum<=counts[-1]<=row.maximum
   dist.append([pop,pos,row.kind,g,n,row.minimum,row.target,row.maximum,100*row.target/n,*counts,*[100*c/n for c in counts],*[c-row.target for c in counts],ok])
   if not ok:records.append(row.kind)
  validation.append([pop,pos,n,*[sum(s[ix]>=v) for v in [99,95,90]],sum(tt>=90),*[records.count(k) for k in ['integer','band','cumulative']],abs(np.sort(s[ix])-tt).mean(),abs(s[ix]-goal[ix]).max(),corr(src.POVR[ix],s[ix]),sum(abs(res[ix])==0),abs(res[ix]).mean(),pl.profile_rho[ix].median(),sum(pl.max_edit[ix]>=20)])
  for field in BASE+['POVR']:
   values=series if field=='POVR' else {'M27':orig[field][ix].values,'Direct':orig[field][ix].values,'Current':a[field][ix].values,'Proposed':y[field][ix].values}
   base=values['Direct']
   for name,x in values.items():
    # PTHA here is the mapped composite. Components are exported separately.
    attrs.append([pop,pos,field,name,n,x.mean(),x.std(),*np.percentile(x,[0,10,25,50,75,90,100]),len(np.unique(x)),sum(x==99),sum(x%5==0),abs(x-base).mean(),corr(x,base),x.std()/base.std() if base.std() else np.nan,sum(x!=base)])
out(pd.DataFrame(dist,columns='population position kind OVR N minimum target maximum target_pct'.split()+list(states)+[k+'_pct' for k in states]+[k+'_minus_target' for k in states]+['pass']),'distribution')
tab(quant,'population position state percentile OVR','quantiles')
attr=tab(attrs,'population position field state n mean sd min p10 p25 p50 p75 p90 max distinct n99 multiples5 MAE_vs_direct rank_rho_vs_direct sd_ratio changed','attributes')
val=tab(validation,'population position n n99 n95 n90 target90 integer_misses band_misses cumulative_misses quantile_MAE max_goal_gap source_rho stored_exact stored_MAE profile_median edits20','validation')
print(val.iloc[[10,11,21,43]].round(3).to_string(index=False))
# Evaluation only. No evidence field is loaded until fitting finishes.
check=pl.merge(read('diagnostic')[['PGID','score','rank','weight','seasons']],on='PGID',validate='1:1').merge(read('qb_evidence')[['pgid','nfl_week15_2026','nfl_full_2025']],left_on='PGID',right_on='pgid',how='left')
out(check[check.score.ne('')|check.position.eq('QB')],'evidence')
ev=[]
for key in ['rank','nfl_full_2025','nfl_week15_2026']:
 for pos in ['QB','HB','WR','TE']:
  ref=pd.to_numeric(check[key],errors='coerce')
  ix=ref.notna()&check.position.eq(pos)&check.population.eq('active')
  if ix.sum()>2:ev.append([key,pos,ix.sum(),*[corr(check[k+'_rank'][ix],ref[ix]) for k in states]])
print(tab(ev,'reference position n M27 Direct Current Proposed','crosscheck').round(3))
print('names',pl[active&(s==99)].Name.tolist())
print('population states',[(k,round(v[active].mean(),2),sum(v[active]>=90),sum(v[active]>=95),sum(v[active]==99)) for k,v in states.items()])
print('worst',attr.query('population=="active" and position!="ALL" and state=="Proposed" and changed>0').nsmallest(4,'rank_rho_vs_direct')[['position','field','rank_rho_vs_direct','sd_ratio']])
# Feasibility certificate from monotone formula bounds.
bottom=pre.copy();top=pre.copy()
for row in params[params.population=='active'].itertuples():
 z=a.PPOS==P.index(row.position)
 bottom.loc[z,row.field]=(pre.loc[z,row.field]-row.bound).clip(lower=0)
 top.loc[z,row.field]=(pre.loc[z,row.field]+row.bound).clip(upper=99)
pl['reachable_min']=estimate(bottom);pl['reachable_max']=estimate(top)
pl['outside_bounds']=(goal<pl.reachable_min-.5)|(goal>pl.reachable_max+.5)
out(pd.concat([pl[["PGID","Name","population","position"]],src[['PIMP']].add_prefix("source_"),a[['PIMP']].add_prefix("current_")],axis=1),"importance_reference")
out(pl[['PGID','Name','population','position','goal','reachable_min','reachable_max','outside_bounds','Proposed','residual']],'feasibility')
print('infeasible',pl[pl.outside_bounds].groupby(['population','position']).size().to_dict())
rawstats=[];pairs=[]
for pop,mask in [('active',active),('FA',~active)]:
 for i,pos in enumerate(P+['ALL']):
  ix=mask if pos=='ALL' else mask&(a.PPOS==i)
  for k in [*DIRECT,'PBKT',*ACCURACY,'PTHA','POVR']:
   x=pd.to_numeric(src.loc[ix,k],errors='coerce')
   rawstats.append([pop,pos,k,x.count(),x.isna().sum(),x.mean(),x.std(ddof=0),*x.quantile([0,.1,.5,.9,1])])
  if pos=='ALL':continue
  for k in BASE+['POVR']:
   x=orig[k][ix].values if k!='POVR' else src.POVR[ix].values
   z=y[k][ix].values if k!='POVR' else s[ix]
   order=x[:,None]>x
   rev=np.sum(order&(z[:,None]<z))
   ties=np.sum(order&(z[:,None]==z))
   pairs.append([pop,pos,k,order.sum(),rev,ties,100*rev/max(1,order.sum())])
tab(rawstats,'population position source_field n missing mean sd min p10 median p90 max','raw_attributes')
pair=tab(pairs,'population position field ordered_pairs reversed tied_after percent_reversed','reversals')
print(pair.query('population=="active" and field=="POVR"')[['ordered_pairs','reversed','tied_after']].sum())
print(pair.query('population=="active"').nlargest(4,'percent_reversed'))
print('sd',attr.query('population=="active" and position!="ALL" and state=="Proposed" and changed>0 and field!="POVR"').nsmallest(4,'sd_ratio')[['position','field','sd_ratio']])
# Enforce reconciliation of every global row and unchanged measurement fields.
for pop in ['active','FA']:
 for kind in ['integer','band','cumulative']:
  q=pd.read_csv('distribution.csv')
  q=q[(q.population==pop)&(q.kind==kind)]
  for col in ['target',*states]:
   assert (q[q.position=='ALL'].set_index('OVR')[col].sort_index()==q[q.position!='ALL'].groupby('OVR')[col].sum().sort_index()).all()
assert sum(s[active]>=90) in range(96,137) and 4<=sum(s[active&(a.PPOS==0)]>=90)<=7
assert (pl.reachable_min<=s).all() and (pl.reachable_max>=s).all()
assert all((ath[f]==y[f]).all() for f in fixed)
# Counts compatible with continuous intervals, isolated one cell at a time.
gaps=[]
for pop,mask in [('active',active),('FA',~active)]:
 for i,pos in enumerate(P+['ALL']):
  ix=mask if pos=='ALL' else mask&(a.PPOS==i)
  lb=pl.reachable_min[ix].values;ub=pl.reachable_max[ix].values
  for rec in tar[(tar.population==pop)&(tar.position==pos)].itertuples():
   g=rec.Overall
   lo=0 if g.startswith('<') else int(g.rstrip('+').split('–')[0])
   hi=60 if g.startswith('<') else 100 if g.endswith('+') else int(g.split('–')[-1])+1
   mn=sum((lb>=lo)&(ub<hi));mx=sum((ub>=lo)&(lb<hi))
   actual=sum((s[ix]>=lo)&(s[ix]<hi))
   assert mn<=actual<=mx
   if not rec.minimum<=actual<=rec.maximum:
    gaps.append([pop,pos,rec.kind,g,actual,rec.target,rec.minimum,rec.maximum,mn,mx,mn>rec.maximum or mx<rec.minimum])
tab(gaps,'population position kind OVR proposed target minimum maximum forced_count possible_count impossible_within_bounds','misses')
for r in params.query('population=="active"').itertuples():
 mask=a.PPOS==P.index(r.position)
 assert (y.loc[mask,r.field]-pre.loc[mask,r.field]).abs().max()<=r.bound
assert all(y[k].equals(orig[k]) for k in ['PSTR','PJMP','PKPR','PTHP','PINJ','PSTA','PTGH','PKRT'])
from athletics_report import report
report(y,states)
import audit_fields
audit_fields.generate(y,states,pl)
import atlas,xml.etree.ElementTree as ET
atlas.build()
pages=list(Path('charts').glob('*.svg'))
assert len(pages)==44
for path in pages: ET.parse(path)
files=[*Path('.').glob('*.csv'),Path('Atlas.html'),Path('Athletics.html'),Path('Audit.html'),*pages]
digests={p.as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(files)}
Path('outputs.json').write_text(json.dumps(digests,indent=2))
print('Validated',len(files),'outputs',hashlib.sha256(Path('outputs.json').read_bytes()).hexdigest())
