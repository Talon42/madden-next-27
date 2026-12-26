from results import *
def check():
 rows=[]
 for arm in arms:
  d,x=data(arm);cf=J.arrays(J.cfg(J.RUNS[arm][1]))
  m=d[:,:10]
  z=J.run_regular(m,d[:,J.START:J.OBS],d[:,14:23],cf,d[:,8])
  for p in [-1,*np.unique(d[:,2])]:
   sel=(d[:,2]==p) if p>=0 else np.ones(len(d),bool)
   np0=sel&(d[:,10]==0)
   pre=np.all(z==d[:,J.OBS:J.RES],axis=1)
   off=np0&(d[:,11]>0)
   after=d[:,J.OBS:J.RES]*cf[2][d[:,3],J.tier_np(d[:,12]),np.minimum(17,np.maximum(d[:,4]-23,d[:,5]+1))]//100
   po=J.overall_np(d[:,2],after)
   rows.append([arm,'ALL' if p<0 else J.POS[p],sel.sum(),np0.sum(),pre[np0].sum(),round(pre[np0].mean(),5),off.sum(),round((po[off]==d[off,13]).mean(),5)])
 write('parent_check','archive position observations nonplayoff exact_post_traits exact_fraction matched_rollover exact_OVR_rollover_fraction',rows)
 # Period checks for official RAT-07 review, at the actual period level. Rare-band watch left as separate diagnostic.
 ref=np.array([0,0,25,87,302,337,323,363,210,83,25,5])*100/1760
 rr=[]
 for r in csv.DictReader(open(OUT/'periods.csv')):
  for k,t in enumerate(bn.split()):
   rate=float(r['pct_'+t]);shift=rate-ref[k];flag=2<=k<=8 and abs(shift)>max(2,.15*ref[k])
   rare=0<ref[k]<5 and rate>=1.5*ref[k] and shift*17.6>=10
   rr.append([r['case'],r['donors'],r['period'],t,round(ref[k],5),rate,round(shift,5),int(flag),int(rare)])
 write('band_review','case donors period band opener_share_pct share_pct change_pp review rare_single_period',rr)
 # Reconcile all published paths with band totals, player counts and signed flows.
 for r in csv.DictReader(open(OUT/'yearly.csv')):
  assert sum(int(r[b]) for b in bn.split())==int(float(r['club']))
 for r in csv.DictReader(open(OUT/'transitions95.csv')):
  if r['position']=='ALL':
   start,rose,arrived,fell,left,end=[float(r[k]) for k in 'start95 rose arrived95 fell leftClub end95'.split()]
   assert abs(start+rose+arrived-fell-left-end)<.0001
 for r in csv.DictReader(open(OUT/'position_bands.csv')):
  assert abs(sum(float(r[b]) for b in bn.split())-float(r['club']))<.001
 print('band and flow checks OK')
 life=[]
 for name,arm,seed,a,force in files():
  if name not in ('Observed','Native','Core14','Core14Quiet','B1_skill','B2_skill','Guard'):continue
  for tag,lo,hi in [('first',2027,2033),('extended',2042,2048)]:
   if a[:,0].max()<hi+7:continue
   ix=(a[:,0]-a[:,4]>=lo)&(a[:,0]-a[:,4]<=hi)&(a[:,7]==1)
   z=a[ix];rook=z[z[:,4]==0]
   for p in [-1,*np.unique(z[:,2])]:
    ids=rook[:,1] if p<0 else rook[rook[:,2]==p,1]
    if len(ids)==0:continue
    b=z[np.isin(z[:,1],ids)]
    for e in (1,4,7):
     sub=b[b[:,4]==e]
     k=b[b[:,4]<=e]
     life.append([name,arm,seed,tag,'ALL' if p<0 else J.POS[p],e,len(ids),len(sub),sum(sub[:,5]==0),*[len(np.unique(k[k[:,6]>=t,1]))for t in (80,85,90,95)]])
 write('rostered_followup','case donors seed cohorts position service rookie_club_players still_or_again_rostered primary ever80 ever85 ever90 ever95',life)
 # All exploratory paths, including unsuccessful trials. Separate from the paired comparison tables.
 hist=[]
 for fp in sorted(TMP.glob('path-*.npz')):
  _,name,arm,s=fp.stem.split('-')
  if int(s)>=100:continue
  a=np.load(fp)['a']; n=a[:,0].max()-2025
  m=np.array(list(cohorts(a,2027,2033)))[:,3:].mean(0)
  yr=np.array([yrline(a[a[:,0]==y]) for y in range(2026,2026+n)])
  for tag,(l,h) in periods.items():
   if h>n:continue
   b=a[(a[:,0]>=2025+l)&(a[:,0]<=2025+h)]
   hist.append([name,arm,s,tag,*vals(yr[l-1:h].mean(0)),*vals(m),*vals(table(b).sum((0,1))/(h-l+1)),str(custom.get(name,cases.get(name)))])
 write('exploratory','case donors seed period club mean scaled90 scaled95 scaled99 qb90 inherited mature80 mature85 mature90 mature95 '+bn+' config',hist)
if __name__=='__main__':check()
