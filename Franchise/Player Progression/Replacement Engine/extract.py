from common import *
def extract(arm):
 d,a=data(arm)
 # per-game quality components, effective loads, actual opportunities, context, FG bins and PP
 z=np.zeros((len(d),4,7,17),np.float32)
 R.pt=J.cfg(J.RUNS[arm][1])[3]
 for y in range(2026,2041):
  path=J.ARCH/J.RUNS[arm][0]
  p=(path/f'Post{y}.fra').read_bytes()
  b=(path/f'Reg{y}.fra').read_bytes()
  teams={r['TGID']:r for r in R.rows('TEAM',b)}
  end={r['TGID']:r for r in R.rows('TEAM',p)}
  def ix(t):return {(r['TGID'],r['SEWN'],r.get('PGID')):r for r in R.rows(t,p) if r['SEWT'] in (25,50,75,100,125) and r['SEYR']==y-2026}
  tabs={t:ix(t) for t in ('BOFF','BOLN','BDEF','BKIC','BKPR','BTES')}
  games=F.defaultdict(list)
  for r in R.rows('SCHD',p):
   if r['SEWT'] in (25,50,75,100,125) and r['GSTA'] in (2,3,4):
    for h,v,hs,vs in [('GHTG','GATG','GHSC','GASC'),('GATG','GHTG','GASC','GHSC')]:
     games[r[h]].append((r['SEWN'],r[v],r[hs],r[vs]))
  for i in np.where(d[:,0]==y)[0]:
   pid,g,t=d[i,1],d[i,3],a[i,5]
   table=tabs['BOFF' if g<=4 else 'BOLN' if g<=7 else 'BDEF' if g<=14 else 'BKIC']
   n=[0]*4
   for wk,op,ours,theirs in sorted(games[t]):
    w=0 if wk<5 else 1 if wk<11 else 2 if wk<18 else 3
    if w==3 and n[w]:continue
    u=z[i,w,n[w]];n[w]+=1
    v=table.get((t,wk,pid))
    if v is None:continue
    v={**v,**(tabs['BKPR'].get((t,wk,pid)) or dict(grkt=0,grpt=0,grpy=0,grky=0))}
    for key,bits in [('gaya',12),('guya',11),('gcya',11),('grpy',11),('grky',11),('gpya',11),('gpny',12)]:
     if key in v:v[key]=R.signed(v[key],bits)
    own=g<=7 or g>=15
    tm=tabs['BTES'][t if own else op,wk,None]
    pp=R.points(g,w+1,R.situation(g,end[op]),v,tm,ours if own else theirs)
    u[0:2]=1,pp
    u[7]=teams[op]['TRDE' if own else 'TROF']
    u[8]=teams[t]['TROL' if g<2 else 'TRQB' if g<=7 else 'TRDB' if g<=11 else 'TRDL']
    pa=max(1,tm['tspa']);ru=max(1,tm['tsra'])
    if g==0:
     m=v['gaat'];den=max(m,1);u[2:7]=min(1,m/25),m,v['gacm']/den,v['gaya']/den,-v['gain']/den
    elif g==1:
     m=v['guat'];u[2:6]=min(1,m/12),m,v['guya']/max(m,1),-v['gufu']/max(1,m+v['gcca'])
    elif g in (3,4):
     m=v['gcca']+v['gcdr'];u[2:6]=min(1,m/4),m,v['gcya']/max(1,v['gcca']),-v['gcdr']/max(1,m)
    elif g<=7:u[2:5]=min(1,pa/25),pa,-v['gosa']/pa
    elif g<=14:
     u[2:6]=min(1,(pa+ru)/30),pa+ru,(v['glsk'] if g<=10 else v['gdpd'])/pa,v['gdtl']/ru if g!=12 else 0
    elif g==15:
     m=v['gkfa'];u[2:5]=min(1,m/2),m,v['gkfm']/max(1,m)
     u[9:13]=[v['gka'+k] for k in 'acde'];u[13:17]=[v['gkm'+k] for k in 'acde']
    else:
     m=v['gpat'];u[2:5]=min(1,m/4),m,v['gpny']/max(1,m)
   assert n[:3]==list(d[i,[16,19,22]])
 sums=z[:,:3,:,1].sum(2)
 assert np.all(sums==d[:,[14,17,20]]),np.sum(sums!=d[:,[14,17,20]])
 np.save(TMP/(arm+'.npy'),z)
 print(arm,len(d),int(z[:,:3,:,0].sum()),int(z[:,3,:,0].sum()),flush=True)
if __name__=='__main__':
 from concurrent.futures import ProcessPoolExecutor
 with ProcessPoolExecutor(4) as pool:list(pool.map(extract,arms))
