from results import *
from collections import defaultdict
summary=defaultdict(list);rows=[];bands=[]
for file in sorted(TMP.glob('refine-*.npz')):
 _,name,arm,s=file.stem.split('-')
 data=np.load(file);a=data['a'];logs=data['logs'];y=a[:,0]-2025
 if name=="parent":a[:,12]=np.random.default_rng(int(s)+744).normal(size=(24000,2))[a[:,1].astype(int),0]
 m=np.array(list(cohorts(a,2027,2033)))[:,3:].mean(0)
 def at(e):
  b=a[(a[:,4]==e)&(a[:,7]==1)&(a[:,0]-a[:,4]<=2048)]
  return b[np.argsort(b[:,1])]
 b=at(0);q=at(3);v=at(7)
 _,i,j=np.intersect1d(b[:,1],v[:,1],return_indices=True)
 low=b[i,12]<-.674;hi=b[i,12]>.674
 _,u,w=np.intersect1d(q[:,1],v[:,1],return_indices=True)
 late=(v[w,6]-q[u,6]>=3)&(q[u,6]<80)
 stats=[100*np.mean(v[j[low],6]-b[i[low],6]>=4),100*np.mean(v[j[hi],6]-b[i[hi],6]<=1),100*np.mean(late),*logs[:-1].mean(0)]
 for tag,(l,h) in periods.items():
  z=a[(y>=l)&(y<=h)];n=h-l+1
  def elite(p):return np.sum((z[:,2]==p)&(z[:,6]>=90))/n
  qb=z[(z[:,2]==0)&(z[:,5]==0)]
  line=np.array([yrline(z[z[:,0]==yr]) for yr in np.unique(z[:,0])]).mean(0)
  vals0=[*line[2:6],elite(16),elite(14),np.median(qb[:,6]),np.mean(qb[:,6]),z[:,11].mean(),z[z[:,2]==3,11].mean(),*m,*stats]
  rows.append([name,arm,s,tag,*vals(vals0)])
  summary[name,tag].append(vals0)
  for p in np.unique(z[:,2]):
   room=z[z[:,2]==p];bands.append([name,arm,s,tag,J.POS[int(p)],room[:,11].mean(),*np.histogram(room[:,6],bins)[0]/n])
header='scaled90 scaled95 scaled99 QB90 CB90 MLB90 QBmedian QBmean STA WRsta m80 m85 m90 m95 lowGain4 highFlat lateGain3 pre w5 w11 w18 bonus'
write('refinement_paths','case arm seed period '+header,rows)
write('refinement_bands','case arm seed period pos STA '+bn,bands)
res=[]
for k,v in summary.items():
 x=vals(np.mean(v,0));res.append([*k,*x])
 if k[1]=='Y11-15':print(k[0],*np.round(x,2))
write('refinements','case period '+header,res)
