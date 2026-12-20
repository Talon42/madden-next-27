from extract import *
import re
def writer(name,header):
 w=csv.writer(open('Evidence Data/'+name+'.csv','w',newline='',encoding='utf8'))
 w.writerow(header.split())
 return w.writerow
inv=writer('inventory','run file sha256 SEYR SSYE SEST SEWT SEWN MCSA MPSA PLAY PSNGids clubs FA inactive prospects estimateMismatchClub')
delta=writer('deltas','run endYear event POID name PGID nextID fromTeam toTeam pos nextPos age exp origin starts injured morale stored estimate dStored dEstimate dPTEN dPMOR changed '+' '.join(A))
flows=writer('flows','run year pool previous retained leaving entering retainedPointChange pointsLost pointsAdded current')
dist=writer('distribution','run year pool position metric n mean p10 p25 median p75 p90 elite '+' '.join('b'+str(i) for i in range(0,100,5)))
co=writer('cohorts','run entry position elapsed entryN remaining meanEntry survivorEntry currentStored currentEstimate')
flags=writer('identity','run file PGID oldPOID newPOID oldName newName')
groups=defaultdict(list)
def key(r):return tuple(r[k] for k in ('POID','PFNA','PLNA','PHGT','PCOL'))
def pool(r):return 'club' if r['TGID']<32 else 'FA' if r['TGID']==1009 else 'other'
def mean(l):return round(sum(l)/len(l),3) if l else ''
def quant(l):return [l[round((len(l)-1)*q)] for q in (.1,.25,.5,.75,.9)]
def summarize(run,y,kind,rows):
 for pos in ['All']+POSITIONS:
  sub=[r for r in rows if pos=='All' or POSITIONS[r['PPOS']]==pos]
  if not sub:continue
  for field in ['POVR','est']:
   l=sorted(r[field] for r in sub)
   c=Counter(x//5 for x in l)
   dist([run,y,kind,pos,field,len(l),mean(l),*quant(l),sum(x>=90 for x in l),*[c[i] for i in range(20)]])
def process(run,data):
 prev={};last={};classes={};origin={}
 for i,p in sorted(data,key=lambda pair:(pair[0][3],pair[0][6]%200,pair[0][8])):
  y=i[3]+2026; phase=re.match('[A-Za-z]+',i[1])[0]
  assert str(y) in i[1]
  clubs=[r for r in p if pool(r)=='club']
  c=Counter(r['TGID'] for r in p)
  inv(i+[len(clubs),c[1009],c[1014],c[1015],sum(r['POVR']!=r['est'] for r in clubs)])
  cur={key(r):r for r in p if pool(r)!='other'}
  assert len(cur)==len(clubs)+c[1009]
  ids={r['PGID']:k for k,r in cur.items()}
  for g,k in ids.items():
   if g in last and last[g]!=k:flags([run,i[1],g,last[g][0],k[0],' '.join(last[g][1:3]),' '.join(k[1:3])])
  last.update(ids)
  for k,r in cur.items():
   if k not in prev:origin[k]='opening' if not prev else 'rookie' if not r['PYRP'] else 'unknown'
   if k not in prev:continue
   a=prev[k]
   assert all(0<=r[t]-a[t]<=1 for t in ['PAGE','PYRP']), (i,k)
   event=before+'-'+phase
   pos=POSITIONS[a['PPOS']]
   d=[r[t]-a[t] for t in A]
   n=sum(bool(x) for x in d)
   v=r['POVR']-a['POVR'];e=r['est']-a['est']
   s=r['starts'] if phase=='Post' else a['starts']
   delta([run,y,event,k[0],' '.join(k[1:3]),a['PGID'],r['PGID'],a['TGID'],r['TGID'],pos,POSITIONS[r['PPOS']],a['PAGE'],a['PYRP'],origin[k],s,a['inj'],a['PMOR'],a['POVR'],a['est'],v,e,r['PTEN']-a['PTEN'],r['PMOR']-a['PMOR'],n,*d])
   if a['PPOS']!=r['PPOS']:continue
   for dim,val in [('all','all'),('position',pos),('age',a['PAGE']),('exp',a['PYRP']),('tier',a['POVR']//10*10),('starts',s if phase=='Post' else 'NA'),('origin',origin[k]),('pool',pool(a)),('season',y),('posAge',pos+str(a['PAGE'])),('posExp',pos+str(a['PYRP']))]:
    groups[run,event,dim,val].append((n,v,e))
  if phase in ('Reg','Post'):
   for kind in (['club','FA'] if phase=='Reg' else ['starts9']):
    sub={k:r for k,r in cur.items() if pool(r)==kind or kind=='starts9' and pool(r)!='FA' and r['starts']>=9}
    summarize(run,y,kind,sub.values())
    old=annual.get(kind,{})
    if old:
     common=old.keys()&sub.keys()
     flows([run,y,kind,len(old),len(common),len(old)-len(common),len(sub)-len(common),sum(sub[k]['POVR']-old[k]['POVR'] for k in common),sum(old[k]['POVR'] for k in old.keys()-common),sum(sub[k]['POVR'] for k in sub.keys()-common),len(sub)])
    annual[kind]=sub
   if phase=='Reg':
    rook={k:r for k,r in cur.items() if r['PYRP']==0 and pool(r)=='club'}
    classes[y]=rook
    for start,base in classes.items():
     if y-start>8:continue
     for pos in ['All']+POSITIONS:
      b={k:r for k,r in base.items() if pos=='All' or POSITIONS[r['PPOS']]==pos}
      live=[k for k in b if k in cur and cur[k]['PYRP']==y-start and pool(cur[k])=='club']
      co([run,start,pos,y-start,len(b),len(live),mean([r['POVR'] for r in b.values()]),mean([b[k]['POVR'] for k in live]),mean([cur[k]['POVR'] for k in live]),mean([cur[k]['est'] for k in live])])
  prev=cur;before=phase
with gzip.open('Evidence Data/cache.gz') as f:
 for run,count in [('base',159),('wide',155)]:
  annual={}
  process(run,[pickle.load(f) for _ in range(count)])
summary=writer('rates','run event dimension value n raw multi storedOnly gain loss mean p10 p25 median p75 p90 estimateMean')
for k,l in groups.items():
 v=sorted(x[1] for x in l)
 summary([*k,len(l),sum(x[0]>0 for x in l),sum(x[0]>1 for x in l),sum(x[0]==0 and x[1]!=0 for x in l),sum(t>0 for t in v),sum(t<0 for t in v),mean(v),*quant(v),mean([x[2] for x in l])])
