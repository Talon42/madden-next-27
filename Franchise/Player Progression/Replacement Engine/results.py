from careers import *
bins=np.array([0,40,50,60,65,70,75,80,85,90,95,99,100])
bn='under40 b40_49 b50_59 b60_64 b65_69 b70_74 b75_79 b80_84 b85_89 b90_94 b95_98 b99'
periods={'Y1':(1,1),'Y2-5':(2,5),'Y6-10':(6,10),'Y11-15':(11,15),'Y16-25':(16,25),'Y26-30':(26,30)}
def observed():
 t=source[source[:,TG]<32]
 return t[:,[0,UID,POS,AGE,EXP,DEP,OV,11,TG,idx+AW,idx+2,idx+17]]
def files():
 yield 'Observed','SIM018',0,observed(),np.zeros(15)
 for f in sorted(TMP.glob('path-*.npz')):
  _,case,arm,s=f.stem.split('-');s=int(s)
  if s<100:continue
  if case not in finalists and case not in cases:continue
  v=np.load(f)
  yield case,({'train':'SIM014','sim018':'SIM018','linked':'linked018','linked14':'linked014','holdout':'SIM016','confirm':'SIM013'}[arm]),s,v['a'],v['forced']
def table(a):
 n=len(a);b=a[:,6];p=a[:,2];role=(a[:,5]>0).astype(int)
 code=(p*2+role)*12+np.searchsorted(bins[1:],b,side='right')
 hist=np.bincount(code,minlength=504).reshape(21,2,12)
 return hist
def crossing(old,new):
 _,i,j=np.intersect1d(old[:,1],new[:,1],assume_unique=True,return_indices=True)
 pre=old[i,6];post=new[j,6];pos0=old[i,2];pos1=new[j,2]
 base=(old[:,6]>=95);end=(new[:,6]>=95)
 def count(p):return np.bincount(p,minlength=21)
 stock=count(old[base,2]);final=count(new[end,2]);inc=count(pos1[(pre<95)&(post>=95)])
 fall=count(pos0[(pre>=95)&(post<95)]);leave=stock-count(pos0[pre>=95]);join=final-count(pos1[post>=95])
 assert stock.sum()+inc.sum()+join.sum()-fall.sum()-leave.sum()==final.sum()
 return np.stack([stock,count(old[~base,2]),inc,join,fall,leave,final],axis=1)
def cohorts(a,start,end):
 v=a[(a[:,7]==1)&(a[:,4]>=4)&(a[:,4]<=7)]
 for y in range(start,end+1):
  b=v[v[:,0]-v[:,4]==y]
  assert set(b[:,4])==set(range(4,8))
  yield [y,len(b),len(np.unique(b[:,1])),*[100*np.mean(b[:,6]>=k) for k in (80,85,90,95)]]
def yrline(b):
 return [len(b),b[:,6].mean(),*[1759*np.mean(b[:,6]>=k) for k in (90,95,99)],np.sum((b[:,2]==0)&(b[:,6]>=90)),np.sum(b[:,7]==0)]
def vals(x):return list(np.round(x,5))
def main():
 ag=defaultdict(list);stats=defaultdict(list);flux=defaultdict(list);mat=defaultdict(list);proles=defaultdict(list)
 annual=[];summary=[];groups=[];maturity=[];trans=[];changes=[];co=[];dis=[];roll=[];mar=[];diffs=[];yrpass=[]
 for case,arm,seed,a,force in files():
  key=[case,arm,seed];n=a[:,0].max()-2025
  ys=[a[a[:,0]==2026+y] for y in range(n)]
  lines=np.array([yrline(b) for b in ys])
  path=np.array([table(b) for b in ys])
  for y,(b,line) in enumerate(zip(ys,lines)):
   annual.append([*key,y+1,*vals(line),int(force[y]),*path[y].sum((0,1))])
  for tag,low,high in [('first',2027,2033),('extended',2042,2048)]:
   if tag=='extended' and n<30:continue
   v=np.array(list(cohorts(a,low,high)))
   for row in v:co.append([*key,tag,*vals(row)])
   z=v[:,3:].mean(0)
   ok=(z>=[44.6,22,8.2,.7])&(z<=[54.6,32,14.2,4.7])
   maturity.append([*key,tag,*vals(v[:,1:3].sum(0)),*vals(z),int(ok.all())])
   mat[case,arm,tag].append(np.r_[z,ok.all()])
  cross=np.array([crossing(ys[y-1],ys[y]) for y in range(1,n)])
  for tag,(low,high) in periods.items():
   if high>n:continue
   s0=slice(low-1,high);s=lines[s0];h=path[s0]
   ag[case,arm,tag].append(h.mean(0))
   b=a[(a[:,0]>=2025+low)&(a[:,0]<=2025+high)]
   gateok=((s[:,2:6]>=[96,29,1,4])&(s[:,2:6]<=[136,37,5,7])).all(1)
   stats[case,arm,tag].append(np.r_[s.mean(0),s[:,2].max(),s[:,3].max(),s[:,4].max(),gateok.mean(),force[s0].mean()])
   per=[]
   for c in (6,9,10,11):
    v=np.bincount(b[:,2],weights=b[:,c],minlength=21)
    j=b[b[:,5]==0];u=np.bincount(j[:,2],weights=j[:,c],minlength=21)
    per.extend([v,u])
   proles[case,arm,tag].append(np.array(per))
   if low==1:continue
   cr=cross[low-2:high-1].mean(0)
   flux[case,arm,tag].append(cr)
   # annual change of retained identities by starting stage
   pairs=[]
   for y in range(low-1,high):
    x,z=ys[y-1],ys[y]
    _,i,j=np.intersect1d(x[:,1],z[:,1],assume_unique=True,return_indices=True)
    pairs.append(np.stack([x[i,4],x[i,6],z[j,6]-x[i,6],x[i,5],x[i,3]],1))
   bb=np.vstack(pairs)
   for cat,m in [('rookie',bb[:,0]==0),('early',np.isin(bb[:,0],[1,2,3])),('prime',(bb[:,0]>=4)&(bb[:,0]<=7)),('old',bb[:,0]>=8),('elite',bb[:,1]>=90),('reserve',bb[:,3]>0)]:
    v=bb[m,2]
    if not len(v):continue
    diffs.append([*key,tag,cat,len(v),*vals([v.mean(),*np.percentile(v,[10,50,90,99]),np.max(v),100*np.mean(v>=10),100*np.mean(v<0)])])
 for key,hist in ag.items():
  case,arm,tag=key;n=periods[tag][1]-periods[tag][0]+1
  h=np.mean(hist,0);s=np.array(stats[key]);x=s.mean(0);r=np.mean(proles[key],0)/n
  summary.append([*key,len(s),*vals(x),*vals(s[:,2:6].min(0)),*vals(s[:,2:6].max(0)),*vals(h.sum((0,1))),*vals(100*h.sum((0,1))/h.sum())])
  for p in range(21):
   for role in range(3):
    v=h[p,role] if role<2 else h[p].sum(0);v0=r[::2,p];v1=r[1::2,p]
    t=[v1,v0-v1,v0][role]
    groups.append([*key,J.POS[p],['primary','other','all'][role],round(v.sum(),4),*(vals(t/v.sum()) if v.sum() else ['']*4),*vals(v),*vals(v[9:].sum().reshape(1))])
  if key in flux:
   f=np.mean(flux[key],0)
   for posname,u in zip(['ALL']+J.POS,[f.sum(0),*f]):
    def ratio(k,d):return round(100*k/d,4) if d>0 else ''
    trans.append([*key,posname,*vals(u),ratio(u[2],u[1]),ratio(u[4],u[0]),ratio(u[5],u[0]),ratio(u[4]+u[5],u[0])])
 for key,v in mat.items():mar.append([*key,len(v),*vals(np.mean(v,0))])
 prefix='case donors period ';single='case donors seed '
 write('periods',prefix+'paths club mean scaled90 scaled95 scaled99 qb90 inherited avgPeak90 avgPeak95 avgPeak99 annual_all_RAT_fraction forced_minimum min90 min95 min99 minQB max90 max95 max99 maxQB '+bn+' '+' '.join('pct_'+u for u in bn.split()),summary)
 write('position_bands',prefix+'position role club mean AWR SPD STA '+bn+' raw90plus',groups)
 write('transitions95',prefix+'position start95 startUnder95 rose arrived95 fell leftClub end95 pctRisingFromBelow pctFell pctLeft pctExitTotal',trans)
 write('maturity','case donors cohorts paths pct80 pct85 pct90 pct95 fraction_paths_all_PRG03',mar)
 write('maturity_paths',single+'cohorts playerSeasons distinctPlayers pct80 pct85 pct90 pct95 meets_all',maturity)
 write('cohorts',single+'cohorts entry playerSeasons distinctPlayers pct80 pct85 pct90 pct95',co)
 write('yearly',single+'year club mean scaled90 scaled95 scaled99 qb90 inherited forced_minimum '+bn,annual)
 write('development',single+'period stage retained_pairs meanDelta p10 median p90 p99 maxGain pctGain10plus pctDecline',diffs)
 print('paths',len(maturity),'periods',len(summary),'position',len(groups))
if __name__=='__main__':main()
