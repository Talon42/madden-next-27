import pandas as pd,numpy as np,json
from reader import *
def out(a,n):a.to_csv(n+'.csv',index=False,float_format='%.6f')
def read(n):return pd.read_csv(n+'.csv')
A=read('installed').copy()
O=read('opening')
C=read('career').query('TGID<32').copy()
C['position']=C.PPOS.map(dict(enumerate(P)))
V=M/'Gameplay/Research Inputs/Salary Curve'
N=pd.read_csv(V/'NativeBandAllocations.csv')
mid=json.loads((V/'VetMidReplay.json').read_text())['rates']
H=read('anchors').set_index(['PDRP','SRRI'])
assert read('anchors').drop(columns='SFAT').equals(read('mirror'))
floor=read('minimum').SMID.values/1e6
groups=[0,1,2,3,4,5,6,7,6,5,8,8,9,10,11,10,12,13,14,15,16]
cap=301.2
nfl=dict(zip('QB RB WR TE OL IDL EDGE LB S CB K P'.split(),[8.29,3.86,9,4.47,15.71,8.45,10.37,5.76,5.43,7.99,.85,.66]))
cross='QB RB RB WR TE OL OL OL OL OL EDGE EDGE IDL LB LB LB CB S S K P'.split()
# cumulative 99 95 90 85 80 75 70 65 60
knots=np.array([
[0,2,5,14,26,36,51,67,80],
[0,2,6,17,39,66,94,112,120],
[0,0,1,3,6,10,13,15,16],
[1,4,13,33,72,111,149,178,187],
[0,1,5,13,32,51,74,91,97],
[0,2,6,14,27,36,48,59,65],
[0,1,4,11,24,35,46,55,60],
[0,1,4,11,25,37,50,61,66],
[0,1,4,11,24,37,51,62,67],
[0,1,4,12,24,34,45,55,60],
[1,2,6,14,29,45,62,76,82],
[0,2,6,14,28,43,57,68,73],
[0,3,10,25,51,87,125,151,162],
[0,1,4,10,20,32,47,58,63],
[0,1,5,13,26,39,52,61,66],
[0,1,4,10,20,33,48,60,65],
[1,3,11,30,67,103,139,163,172],
[0,1,4,12,26,41,62,78,85],
[0,1,4,11,25,39,58,71,77],
[0,2,6,13,22,29,32,32,32],
[0,1,4,10,20,27,31,32,32]])
# raise starter depth where preliminary shares undershoot, without adding elite slots
knots[[4,5,6,7,8,9,17,18],3:6]+=[4,5,4]
knots[16,3:6]+=[6,10,8]
knots[[13,15],3:6]-=[2,3,2]
edges=[99,95,90,85,80,75,70,65,60,0]
labels=['99','95–98','90–94','85–89','80–84','75–79','70–74','65–69','60–64','<60']
def spread(k,n):
 return np.concatenate([np.floor(hi-(np.arange(m)+.5)*(hi-lo)/max(1,m)) for m,hi,lo in zip(np.diff([0,*k,n]),[100,*edges],[*edges[:-1],53])]).astype(int)
A['position']=A.PPOS.map(dict(enumerate(P)))
A['population']=np.where(A.TGID==1009,'FA','active')
A=A.sort_values(['population','PPOS','recalc','POVR','PGID'],ascending=[1,1,0,0,1])
A['rank_position']=A.groupby(['population','position']).cumcount()+1
A['AAV_M']=A.PTSA/100/A.PCON.where(A.population=='active')
A['confidence']='low: OVR proxy'
A.loc[A.PYRP==0,'confidence']='low: rookie'
T=A.query('population=="active"').copy()
F=A.query('population=="FA"').copy()
T['central']=np.concatenate([spread(k,sum(T.PPOS==i)) for i,k in enumerate(knots)])
F['central']=np.concatenate([spread(np.rint(np.array([0,0,0,0,.01,.06,.22,.54,.84])*sum(F.PPOS==i)).astype(int),sum(F.PPOS==i)) for i in range(21)])
T['low']=T.central-1
T['high']=(T.central+1).clip(upper=99)
for key,count in [('low',4),('high',7)]:
 q=T.PPOS==0
 T.loc[q,key]=spread([0,2,count,14,26,36,51,67,80],87)
F['low']=F.central-1;F['high']=F.central+1
B=pd.concat([T,F])
B['range_min']=(B.central-np.where(B.PYRP==0,5,3)).clip(lower=0)
B['range_max']=(B.central+np.where(B.PYRP==0,5,3)).clip(upper=99)
out(B['PGID PFNA PLNA population TGID position PYRP POVR recalc rank_position central range_min range_max PCON PCYL PTSA PSBO AAV_M confidence'.split()],'players')
# 224 draft entrants sampled by observed position frequency
rook=read('camp').query('year>2026 and PYRP==0 and PDRO<=7').copy()
rook['position']=rook.PPOS.map(dict(enumerate(P)))
def apportion(x,n):
 a=x*n/x.sum();b=np.floor(a).astype(int);b.loc[(a-b).nlargest(n-b.sum()).index]+=1;return b
D=[]
for i,n in apportion(rook.PPOS.value_counts().sort_index(),224).items():
 a=rook[rook.PPOS==i].POVR
 for v in np.rint(a.quantile((np.arange(n)+.5)/n)).astype(int):D.append([P[i],v,v-2,v+2])
D=pd.DataFrame(D,columns=['position','central','low','high'])
out(rook.groupby(['position','PDRO']).POVR.agg(['size','mean','median','min','max']).reset_index(),'draft')
def hist(a,c):
 h=pd.crosstab(a.position,a[c]).reindex(index=P,columns=range(100),fill_value=0)
 h.loc['ALL']=h.sum()
 return h
parts=[]
for pop,a,b in [('active',T,T),('FA',F,F),('rookie_active_subset',T[T.PYRP==0],T[T.PYRP==0]),('draft_reference',D,rook.query('year==2055'))]:
 h=hist(a,'central');l=hist(a,'low');u=hist(a,'high');r=hist(b,'recalc' if 'recalc' in b else 'POVR');s0=hist(b,'POVR')
 for kind in ['integer','band','cumulative']:
  for j,v in enumerate(range(100) if kind=='integer' else edges):
   z=v+1 if kind=='integer' else (100 if kind=='cumulative' or j==0 else edges[j-1])
   x=pd.DataFrame({k:m.iloc[:,v:z].sum(axis=1) for k,m in zip(['target','low_case','high_case','actual','stored'],[h,l,u,r,s0])})
   x['target_pct']=100*x.target/h.sum(axis=1);x['actual_pct']=100*x.actual/r.sum(axis=1)
   x['difference']=x.target-x.actual
   tol=np.ceil(np.sqrt(x.target)*.65).clip(lower=1).astype(int)
   x['minimum']=(x.target-tol).clip(lower=0);x['maximum']=np.minimum(h.sum(axis=1),x.target+tol)
   if pop=='active' and kind=='cumulative' and v==90:x.loc['QB',['minimum','maximum']]=[4,7]
   if pop=='active' and kind=='cumulative' and v==90:x.loc['ALL',['minimum','maximum']]=[96,136]
   if kind=='cumulative' and v==0:x['minimum']=x.target
   parts.append(x.rename_axis('position').reset_index().assign(population=pop,kind=kind,Overall=v if kind=='integer' else labels[j] if kind=='band' else str(v)+'+'))
dist=pd.concat(parts)
out(dist,'ratings')
band=dist.query('population=="active" and kind=="band"')
print(band.query('position=="ALL"')[['Overall','target','actual','stored']])
print(dist.query('population=="active" and kind=="cumulative" and Overall=="90+" and position=="ALL"'))
stress=[];prices=[];sums=[];clubs=[];pos=[];qs=[]
X=T.merge(O,left_on='PGID',right_on='POID',suffixes=('','_save'),validate='1:1')
assert (X.PLNA==X.PLNA_save).all()
team=X.TGID.values-1
idx=X.PPOS.values
yrs=X.PCYL_save.values
off=X.PCON_save.values-yrs
sched=np.array([X['PSA'+str(i)]+X['PSB'+str(i)] for i in range(7)])/100
print('schedule residual',abs(sched[off,np.arange(len(X))]-X.PCSA/100).max())
def byclub(a):return np.bincount(team,weights=a,minlength=32)
for curve in ['installed','VetMid']:
 raw=np.zeros((21,100));bon=raw.copy()
 for i,g in enumerate(groups):
  h=H.loc[g].sort_index()
  anchors=(h.SIDO+h.SBID).values/1e6
  if curve=='VetMid':
   n=N[N.PDRP==g].set_index('ovr')
   anchors[5:8]=np.array([n.loc[80,'old_native_ask'],mid[g]['new_ask_90'],n.loc[99,'old_native_ask']])*cap/338428256
  x=np.minimum(7,np.maximum(0,(np.arange(100)-30)/10));x[-1]=7
  raw[i]=np.interp(x,range(10),anchors)
  bon[i]=np.interp(x,range(10),h.SBID.values/1e6)
 for scenario in ['POVR','recalc','low','central','high','elite_only','QB4','QB5','QB6','QB7','QB8','QB9','QB10','QB11','QB12','QB13']:
  v=X[scenario if scenario in X else 'central'].values.copy()
  if scenario=='elite_only':v=np.where(X.recalc>=90,v,X.recalc)
  if scenario.startswith('QB'):
   q=int(scenario[2:]);v[idx==0]=spread([0,2,q,14,26,36,51,67,80],87)
  pay=np.maximum(1.3,np.round(raw[idx,v],2))
  if scenario.startswith('QB'):
   qs.append([curve,q,pay[idx==0].sum(),100*pay[idx==0].sum()/cap/32,byclub(pay).max(),sum(byclub(pay)>cap*.95)])
   continue
  if scenario!='elite_only':
   for i,p in enumerate(P):
    for j,num in enumerate(np.bincount(v[idx==i],minlength=100)):
     a=max(1.30,np.round(raw[i,j],2))
     prices.append([curve,scenario,p,j,a,100*a/cap,num,num*a,bon[i,j],a*1.1,a*.9])
  term=np.select([v>=90,v>=80,v>=70],[4,3,2],1)
  for y in range(30):
   c=cap*1.06**y
   age=(y-yrs)%term
   vintage=c/1.06**age
   renew=np.maximum(floor[np.minimum(18,X.PYRP.values+y-age)],np.round(raw[idx,v],2))
   hit=renew*vintage/cap*(1+.08*(age-(term-1)/2))
   inherited=sched[np.minimum(6,off+y),np.arange(len(X))]
   if y==0:inherited=X.PCSA.values/100
   hit=np.where(y<yrs,inherited,hit)
   for i,p in enumerate(P):
    f=idx==i
    pos.append([curve,scenario,y+2026,p,cross[i],sum(f),sum(f&(v>=90)),sum(f&(v==99)),pay[f].sum(),hit[f].sum(),100*hit[f].sum()/32/c])
   z=byclub(hit);room=c-z
   # Seven recurring draft slots replace seven lowest paid roles per team
   cheap=pd.Series(hit).groupby(team).rank(method="first")<=7
   rookie_cost=O.query("TGID<32 and PYRP==0").PCSA.mean()/100*7*c/cap if y==0 else rookie_cost*1.06
   loaded=z-byclub(hit*cheap.values)+rookie_cost+c*.05
   stress.append([curve,scenario,2026+y,rookie_cost,100*loaded.mean()/c,sum(loaded>c),np.median(c-loaded)])
   pressure=byclub(hit*1.1)
   due=(y==yrs)
   sums.append([curve,scenario,y+2026,c,pay.sum()*c/cap,hit.sum(),100*z.mean()/c,*np.percentile(z/c*100,[10,90]),*np.percentile(room,[10,50,90]),sum(room<0),sum(room<.05*c),sum(pressure>c),sum(due),sum(due&(v>=85)),sum((room[team]<0)&due&(v>=85)),sum(v>=90),sum(v==99)])
   for i in range(32):clubs.append([curve,scenario,2026+y,i+1,z[i],100*z[i]/c,room[i],sum((team==i)&(v>=90)),sum((team==i)&due)])
def table(rows,n,cols):
 a=pd.DataFrame(rows,columns=cols.split());out(a,n);return a
sal=table(prices,'salary','curve scenario position Overall expected_AAV_M cap_pct target_population payroll_M annual_bonus_input_M plus10_M first_hit_3yr_10pct_slope_M')
tot=table(sums,'economy','curve scenario year cap_M new_market_M staggered_M use_pct use_p10 use_p90 room_p10_M median_room_M room_p90_M over_cap under5pct over_plus10 first_renewals first_renewals85 exposed85 premium90 top99')
cl=table(clubs,'teams_model','curve scenario year TGID hit_M use_pct room_M elite first_renewals')
ps=table(pos,'positions','curve scenario year position group n premium90 top99 market_M staggered_M cap_pct')
qb=table(qs,'qb_sweep','curve n90 QB_market_M cap_pct worst_team_M below5pct')
print(tot.query('year in [2026,2027,2030,2055] and scenario in ["central","recalc"]').round(2).to_string(index=False))
print(qb.iloc[[0,1,3,9,10,11,13,19]])
def bands(a):
 return pd.cut(a,[-1,59,64,69,74,79,84,89,94,98,99],labels=labels[::-1])
C['Overall']=bands(C.POVR)
Z=C.groupby(['year','position','Overall'],observed=True).size().rename('observed').reset_index()
Z=pd.concat([Z,Z.groupby(['year','Overall'],observed=True)['observed'].sum().reset_index().assign(position='ALL')])
Y=band.merge(pd.DataFrame({'year':range(2026,2056)}),how='cross').merge(Z,how='left').fillna({'observed':0})
Y['observed_pct']=100*Y.observed/Y.groupby(['year','position'])['observed'].transform('sum')
Y['observed_n']=Y.groupby(['year','position'])['observed'].transform('sum')
Y['scaled_target']=Y.target_pct*Y.observed_n/100
Y['scaled_min']=np.floor(Y.minimum*Y.observed_n/Y.groupby(['year','position']).target.transform('sum'))
Y['scaled_max']=np.ceil(Y.maximum*Y.observed_n/Y.groupby(['year','position']).target.transform('sum'))
out(Y.drop(columns=['actual','stored','actual_pct','difference']),'sustainability')
L=C[['year','PGID','PFNA','PLNA','PAGE','POVR','position','PYRP']].copy()
K=L.copy();K.year-=1;K.PAGE-=1
J=L.query('year<2055').merge(K,on=['PGID','PFNA','PLNA','year','PAGE'],how='left',suffixes=('','_next'),validate='1:1')
J['delta']=J.POVR_next-J.POVR;J['exit']=J.delta.isna()
out(J.groupby(['position','PAGE']).agg(n=('exit','size'),exit_rate=('exit','mean'),mean_change=('delta','mean'),median_change=('delta','median')).reset_index(),'age')
print(J.groupby(pd.cut(J.PAGE,[0,23,26,29,32,35,60]),observed=True)[['delta','exit']].mean())
dr=C.assign(elite=C.POVR>=90,qb90=(C.POVR>=90)&(C.PPOS==0),special90=(C.POVR>=90)&(C.PPOS>=19),generated90=(C.POVR>=90)&(C.PYRP<C.year-2026),maxed=C.POVR==99).groupby('year').agg(n=('POVR','size'),mean=('POVR','mean'),elite=('elite','sum'),qb90=('qb90','sum'),special90=('special90','sum'),generated90=('generated90','sum'),maxed=('maxed','sum')).reset_index()
out(dr,'drift');print(dr.iloc[[0,4,9,14,19,24,29]])
print(tot.query('year==2055')[['curve','scenario','use_pct','use_p90','premium90']])
print(tot.query('year==2026')[['curve','scenario','new_market_M']])
print(X.groupby('position').central.agg(['size','mean']))
print(T.central.mean(),sum(T.central>=80),sum(T.central>=85))
print(cl.query('scenario=="central" and curve=="VetMid" and year==2055').sort_values('elite').iloc[[0,-1]])
table(stress,'reserve','curve scenario year seven_rookie_M loaded_pct teams_over median_remaining_M')
U=C.merge(read('depth'),on=['year','PGID'],validate='1:1')
U['slot']=U.slot.fillna(-1)
out(U.groupby(['position','slot','injury_row']).POVR.agg(['size','mean','median']).reset_index(),'usage')
print(U.groupby(U.slot.eq(0)).POVR.agg(['size','mean']))
print(U.groupby('injury_row').POVR.agg(['size','mean']))
Q=pd.read_csv(R/'Working Data/QBRerateTrial/QB-Ratings.csv')
print(Q.shape)
out(Q,'qb_evidence')
ref=pd.read_csv(R/'Working Data/M27/distribution_trials.csv')
out(ref[ref.Field=='POVR'],'reference')
sta=[]
for curve in ['installed','VetMid']:
 for y in range(30):
  a=sal.query('scenario=="central" and position=="QB" and Overall==99 and curve==@curve').iloc[0]
  for mult in [1,1.1]:
   for term0 in [4,5,7]:
    f=1.06**y;apy=a.expected_AAV_M*f*mult;b=a.annual_bonus_input_M*f*mult
    base=apy*(1+.04*(term0-1))-b
    sta.append([curve,y+2026,mult,term0,apy,apy*term0,b*term0,base,base+b,apy*term0>2147.483647,apy*term0>2621.43,base>655.35,b>327.67,b*term0>1310.71,base+b>1310.71])
table(sta,'limits','curve year multiplier term APY_M total_M bonus_M peak_base_M peak_hit_M signed32 PTSA PSA PSB PSBO PCSA')
comp=pd.DataFrame({'NFL':nfl})
for cv in ['installed','VetMid']:
 for sc in ['central','recalc']:
  comp[cv+' '+sc]=ps.query('year==2055 and curve==@cv and scenario==@sc').groupby('group').cap_pct.sum()
comp['opening']=ps.query('year==2026 and curve=="installed" and scenario=="central"').groupby('group').cap_pct.sum()
out(comp.rename_axis('group').reset_index(),'shares')
print(comp.round(2))
for curve in ['installed','VetMid']:
 for scenario in ['central','low','high','recalc','POVR']:
  a=sal.query('curve==@curve and scenario==@scenario')
  assert sum(a.target_population)==1759
  assert abs(sum(a.payroll_M)-tot.query('year==2026 and curve==@curve and scenario==@scenario').new_market_M.iloc[0])<.01
assert len(Y)==6600 and len(C)==sum(dr.n)
