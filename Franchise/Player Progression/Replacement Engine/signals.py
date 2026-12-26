from common import *
ds=[];fs=[];zs=[];ids=[]
for i,arm in enumerate(arms):
 d,a=data(arm);ds.append(d);fs.append(a);ids.extend([i]*len(d))
 zs.append(np.load(TMP/(arm+'.npy')))
D=np.concatenate(ds);A=np.concatenate(fs);Z=np.concatenate(zs);del zs
I=np.array(ids);year=D[:,0];pos=D[:,2];g=D[:,3];dep=D[:,7];ov=D[:,8]
train=(I<3)&(year<2036);test=year>=2036
k=(g==15)&train
att=Z[k,:3,:,9:13].sum((0,1,2));made=Z[k,:3,:,13:17].sum((0,1,2));fg=made/att
Z[g==15,:,:,4]-=(Z[g==15,:,:,9:13]@fg)/np.maximum(1,Z[g==15,:,:,3])
load=Z[:,:,:,2].astype(float);w=load.sum(2)
games=Z[:,:,:,0].sum(2)
op=Z[:,:,:,3].sum(2)
sched=np.column_stack([D[:,[16,19,22]],np.ones(len(D))])
ppsum=Z[:,:,:,1].sum(2)
T,B,Y=J.arrays(J.cfg(J.RUNS['sim018'][1]))
plsp=T[g,J.tier_np(ov),D[:,6],0,None]
pp=np.trunc((ppsum+(sched-games)*plsp)/sched)
ctx=(load[:,:,:,None]*Z[:,:,:,7:9]).sum(2)/np.maximum(1e-6,w[:,:,None])
# Fixed position scales from games. Pool capped per-game evidence, not event totals.
quality=np.zeros_like(pp);primary=np.zeros_like(pp,int)
skills={'QB':'PTHA','HB':'PBTK','WR':'PCTH','TE':'PCTH','K':'PKAC','P':'PKAC'}
for p in np.unique(pos):
 m=pos==p;t=m&train
 q=Z[t,:3,:,4:7].reshape(-1,3);wt=load[t,:3].ravel()
 mean=wt@q/wt.sum();sd=np.sqrt(wt@((q-mean)**2)/wt.sum());keep=sd>1e-6
 score=np.clip((Z[m,:,:,4:7][:,:,:,keep]-mean[keep])/sd[keep],-2,2)
 chan=(load[m,:,:,None]*score).sum(2)/np.maximum(.0001,w[m,:,None])
 quality[m]=chan.mean(2)
 primary[m]=J.A[skills.get(J.POS[p],'PPBK' if p<10 else 'PAWR')]
 if p==1:primary[m]=np.where(abs(chan[:,:,1])>abs(chan[:,:,0]),J.A['PCAR'],J.A['PBTK'])
 if 10<=p<=18 and p!=16:primary[m]=np.where(abs(chan[:,:,1])>abs(chan[:,:,0]),J.A['PTAK'],J.A['PAWR'])
def model(x,y,t,lam=8):
 x=x.astype(float);mu=x[t].mean(0);sd=x[t].std(0);x=(x-mu)/np.where(sd<1e-6,1,sd)
 m=y[t].mean(0);b=np.linalg.solve(x[t].T@x[t]+lam*np.eye(x.shape[1]),x[t].T@(y[t]-m))
 return m+x@b,b,sd
def controls(i,win=-1):
 y=D[i,4]-26;r=ov[i]-80;e=dep[i]
 def avg(z):return z[i,:3].mean(1) if isinstance(win,int) else z[i,win]
 l=avg(w);a=avg(op);v=avg(games/sched)
 return np.column_stack([r,r**2,y,y**2,D[i,5],e==0,e==1,e==2,l,l**2,a,a**2,v,r*l,avg(sched)])
signals=np.zeros((*pp.shape,2));slope=np.zeros_like(signals)
for p in np.unique(pos):
 i,h=np.where((pos==p)[:,None]&(w>0))
 t=train[i]&(h<3);x=controls(i,h)
 for j,y in enumerate([pp[i,h],quality[i,h]]):
  X=x if j==0 else np.column_stack([x,ctx[i,h]])
  pred,b,sd=model(X,y,t)
  scale=(y-pred)[t].std()
  signals[i,h,j]=(y-pred)/scale
  slope[i,h,j]=np.maximum(0,b[0]/sd[0]+2*(ov[i]-80)*b[1]/sd[1]+w[i,h]*b[13]/sd[13])/scale
# save aligned arrays for career experiments
for i,arm in enumerate(arms):
 m=I==i
 np.savez_compressed(TMP/(arm+'-rates.npz'),s=signals[m],c=w[m],q=quality[m],skill=primary[m],pp=pp[m],beta=slope[m],gp=A[m,15],gs=A[m,16])
print('FG baseline',fg,flush=True)
# Same target cases for control-only, B1, B2 and joint. Outcomes are PP and rate quality.
rng=np.random.default_rng(2718)
rows=[];details=[];counts=[];samples=[]
def evaluate(tag,i,k,h,l,support,extra=False):
 annual=isinstance(h,int)
 def avg(x,idx,wk):
  if not annual:return x[idx,wk]
  return (x[idx,:3]*w[idx,:3]).sum(1)/np.maximum(.001,w[idx,:3].sum(1))
 for p in np.unique(pos):
  mask=(pos[i]==p)&support
  u=i[mask];v=k[mask];a=h if annual else h[mask];b=l if annual else l[mask]
  tr=train[u]&train[v];te=test[u]&test[v]
  if tr.sum()<45 or te.sum()<20:continue
  X=controls(u,a)
  if not annual:X=np.column_stack([X,a])
  if extra:X=np.column_stack([X,avg(ctx[:,:,0],u,a),avg(ctx[:,:,1],u,a),A[u,15:17],D[u,J.START:J.OBS]])
  if tag=='year_future_controls':
   X=np.column_stack([X,controls(v,b),avg(ctx[:,:,0],v,b),avg(ctx[:,:,1],v,b),A[v,15:17],D[v,J.START:J.OBS]])
  r1=avg(signals[:,:,0],u,a);r2=avg(signals[:,:,1],u,a)
  targ=np.column_stack([pp[v,:3].mean(1) if annual else pp[v,b],avg(quality,v,b)])
  errs=[];co=[]
  for add in [[],[r1],[r2],[r1,r2]]:
   pred,coef,_=model(np.column_stack([X,*add]),targ,tr)
   errs.append((targ[te]-pred[te])**2)
   if len(add)==1:co.append(coef[-1]/targ[tr].std(0))
  err=np.stack(errs,axis=1)
  block=I[v[te]]*100+year[v[te]]-2026;unique=np.unique(block)
  chunks=np.array([err[block==b0].sum(axis=0) for b0 in unique])
  bs=chunks[rng.integers(len(unique),size=(1000,len(unique)))].sum(axis=1)
  def gain(ar):return 100*(1-ar/ar[...,0:1,:])
  gain0=gain(err.sum(0));sim=gain(err[I[v[te]]==3].sum(0));gbs=gain(bs)
  for j,target in enumerate(('PP','Efficiency')):
   data0=gain0[:,j];diff=gbs[:,2,j]-gbs[:,1,j]
   lo,hi=np.percentile(diff,[2.5,97.5]);addlo,addhi=np.percentile(gbs[:,3,j]-gbs[:,1,j],[2.5,97.5])
   val=[*data0[1:],data0[2]-data0[1],lo,hi,data0[3]-data0[1],addlo,addhi,*sim[1:3,j],co[0][j],co[1][j],np.sqrt(err[:,0,j].mean())]
   rows.append([tag,J.POS[p],target,tr.sum(),te.sum(),len(unique),*np.round(val,5)])
   for block0,c0 in zip(unique,chunks):
    details.append([tag,J.POS[p],target,[13,14,16,18][block0//100],2026+block0%100,sum(block==block0),*np.round(c0[:,j],7)])
  samples.append([tag,J.POS[p],te.sum(),len(set(zip(I[u[te]],A[u[te],1]))),int(sum((A[u[te],5]!=A[v[te],5]))),round(np.corrcoef(r1[te],avg(signals[:,:,0],v,b)[te])[0,1],4),round(np.corrcoef(r2[te],avg(signals[:,:,1],v,b)[te])[0,1],4)])
i,h=np.where((w[:,:2]>=2)&(w[:,1:3]>=2))
evaluate('window',i,i,h,h+1,np.ones(len(i),bool))
evaluate('window_starter',i,i,h,h+1,(dep[i]==0)&(A[i,16]>=12),True)
look={(I[i],year[i],A[i,1],pos[i]):i for i in range(len(D))}
i,k=np.array([(j,look[key]) for j in range(len(D)) if (key:=(I[j],year[j]+1,A[j,1],pos[j])) in look]).T
good=(w[i,:3].sum(1)>=6)&(w[k,:3].sum(1)>=6)
evaluate('year',i,k,-1,-1,good)
evaluate('year_context',i,k,-1,-1,good,True)
evaluate('year_future_controls',i,k,-1,-1,good,True)
evaluate('year_starter',i,k,-1,-1,good&(A[i,16]>=12)&(A[k,16]>=12),True)
evaluate('year_newteam',i,k,-1,-1,good&(A[i,5]!=A[k,5]))
# Test for team-shared PP and quality signals across natural positions, using first depth players.
shared=[]
for label,low,high in [('OL',5,9),('front',10,15),('secondary',16,18)]:
 for sig in range(2):
  # current season peer residual vs own, then future own residual, for consecutive primary seasons
  from collections import defaultdict
  pe=defaultdict(list);vals=[]
  for z0 in np.where(test&(pos>=low)&(pos<=high)&(dep==0)&(w[:,:3].sum(1)>=6))[0]:
   pe[(I[z0],year[z0],A[z0,5])].append(z0)
  sig0=np.sum(signals[:,:3,sig]*w[:,:3],axis=1)/np.maximum(.01,w[:,:3].sum(1))
  for u,v in zip(i[good&test[i]],k[good&test[i]]):
   if not(low<=pos[u]<=high and dep[u]==0 and dep[v]==0):continue
   peers=[b for b in pe[(I[u],year[u],A[u,5])] if b!=u]
   if not peers:continue
   vals.append([sig0[u],np.mean(sig0[peers]),sig0[v],A[u,5]==A[v,5]])
  m=np.array(vals)
  for nm,t in [('same',m[m[:,3]==1]),('moved',m[m[:,3]==0])]:
   if len(t)<5:continue
   corr=np.corrcoef(t[:,:3].T)
   shared.append([label,['PP','efficiency'][sig],nm,len(t),*np.round([corr[0,1],corr[0,2],corr[1,2],np.corrcoef(t[:,0]-t[:,1],t[:,2])[0,1]],4)])
write('team_check','unit signal team_status pairs self_vs_peers self_vs_future peers_vs_future self_minus_peers_vs_future',shared)
for p in np.unique(pos):
 ix=(pos==p)&test
 counts.append([J.POS[p],ix.sum(),(w[ix,:3]>=2).sum(),(w[ix,:3].sum(1)>=6).sum(),sum(good&(pos[i]==p)&test[i]&test[k]),round(w[ix,:3].sum(1).mean(),2)])
write('prediction','sample position target fit_n test_n blocks B1_pct B2_pct both_pct B2_minus_B1 lo hi add_B2 lo_add hi_add SIM018_B1 SIM018_B2 slope1 slope2 base_RMSE',rows)
write('prediction_blocks','sample position target archive year n SSE_control SSE_B1 SSE_B2 SSE_both',details)
write('repeatability','sample position pairs players team_changes residual_PP_r residual_efficiency_r',samples)
write('coverage','position test_player_seasons windows_2plus seasons_6plus year_pairs mean_full_games',counts)
