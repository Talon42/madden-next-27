"""Alternative fresh-cohort-only source translation; tests whether age-
adjusting all old drills when learning the current M27 scale creates bias.
No permanent changes. Uses parent outlier screen's native and source inputs."""
from pathlib import Path
HERE=Path(__file__).resolve().parent;parent=HERE/'global_movement_outlier_screen.py';exec(parent.read_text().split('# A direct measurement is independent')[0])
assert sha(OUT/'Outlier Evidence.json')=='96a04e8cd1b7deeae3c78d7da54981a567fb7035e9e584468d05f82e04c7a803'
fresh_est=np.full_like(raw,np.nan);fresh_support=np.zeros_like(base,bool);fresh_cv={};fresh_n=np.zeros_like(base)
for j,t in enumerate(T):
 x=src[:,j];y=train_target[:,j];valid=np.isfinite(y);young=valid&recent;assert young.sum()>=20
 fresh_est[:,j]=np.interp(x,*pava_fit(x[young],y[young]));m=x[young];fresh_n[:,j]=np.array([np.sum(abs(m-r)<=5)for r in x]);fresh_support[:,j]=(x>=m.min())&(x<=m.max())&(fresh_n[:,j]>=8)
 for f0 in range(5):
  test=young&(fold==f0);train=young&~test;fresh_est[test,j]=np.interp(x[test],*pava_fit(x[train],y[train]))
 def err(v,mask):return dict(n=int(mask.sum()),mae=float(np.mean(abs(v[mask]-y[mask]))),bias=float(np.mean(v[mask]-y[mask])))
 fresh_cv[t]=dict(young_training=int(young.sum()),scope='<=2 elapsed years; OOF for these training identities, older chart comparison independent',young_oof=err(fresh_est[:,j],young),young_existing=err(base[:,j],young),older_test=err(fresh_est[:,j],valid&~recent)if (valid&~recent).any() else None,range_supported=int(fresh_support[:,j].sum()))
 # Keep source prediction at all ages from current M27; if fresh fit has no
 # local support use the larger all-age mapping as a review-only estimate.
modern=np.where(fresh_support,fresh_est,np.where(np.isfinite(source_cv),source_cv,source_est));support=fresh_support|(range_supported&(local_n>=8));direct=np.isfinite(train_target);weak=np.isfinite(guarded)&~direct;timed=np.where(direct,train_target,guarded);w=np.where(np.isfinite(timed),guard_weight,0);merged=np.where(np.isfinite(timed),w*np.nan_to_num(timed,nan=0.)+(1-w)*modern,.8*modern+.2*stock_est);proposed=np.rint(merged).clip(0,99).astype(np.int32);d=proposed-base;sd=modern-base;ld=stock_est-base;td=timed-base
direction=lambda a,b:(np.sign(a)==np.sign(b))&(np.sign(a)!=0)
conflict=(np.isfinite(timed)&(abs(timed-modern)>10))|(~np.isfinite(timed)&(abs(modern-stock_est)>10))
direct_ok=direct&support&direction(td,sd)&direction(d,td)&(abs(td)>=3)&(abs(sd)>=3)&~conflict
weak_ok=weak&support&direction(td,sd)&direction(sd,ld)&direction(d,td)&(abs(td)>=3)&(abs(sd)>=3)&(abs(ld)>=3)&~conflict
source_ok=~np.isfinite(timed)&fresh_support&direction(sd,ld)&direction(d,sd)&(abs(sd)>=3)&(abs(ld)>=3)&~conflict
for j,t in enumerate(T):
 young=direct[:,j]&recent;sv=fresh_est[:,j]-base[:,j];lv=ld[:,j];est=np.rint(.8*fresh_est[:,j]+.2*stock_est[:,j])-base[:,j];actual=train_target[:,j]-base[:,j]
 for th in (5,7):
  mm=young&fresh_support[:,j]&direction(sv,lv)&direction(est,sv)&(abs(sv)>=3)&(abs(lv)>=3)&(abs(fresh_est[:,j]-stock_est[:,j])<=10)&(abs(est)>=th);good=mm&direction(est,actual)&(abs(actual)>=th);wrong=mm&~direction(est,actual)
  fresh_cv[t][f'young_oof_gate_{th}']=dict(n=int(mm.sum()),confirmed=int(good.sum()),wrong_direction=int(wrong.sum()),precision=float(good.sum()/mm.sum())if mm.sum()else None)

# Limit source-only auto-correction to recent ACC when the same young OOF
# gate actually confirms substantial discrepancy >=80% of the time with >=20
# observations. SPD/AGI still modeled for every player and explicitly review-only.
SC={};ovrs={};result={}
for th in (5,7):
 selective=np.zeros_like(source_ok);eligible=[]
 for j,t in enumerate(T):
  cv0=fresh_cv[t][f'young_oof_gate_{th}'];ok=cv0['n']>=20 and (cv0['precision'] or 0)>=.80
  if ok:selective[:,j]=source_ok[:,j]&recent;eligible.append(t)
 for mode,gate in [('measured',direct_ok|weak_ok),('selective_recent_source',direct_ok|weak_ok|selective),('all_corroborated',direct_ok|weak_ok|source_ok),('direct_strict_only',direct_ok)]:
  change=gate&(abs(d)>=th);ath=np.where(change,proposed,base);assert np.all((ath==base)|(abs(ath-base)>=th));name=f'{mode}_{th}';SC[name]=ath;ov=overall(ath);ovrs[name]=ov;assert np.array_equal(bridge_overall(ath),ov)
  def cnt(mask):return dict(players=int(change[mask].any(1).sum()),cells=int(change[mask].sum()),per_trait={t:int(change[mask,j].sum())for j,t in enumerate(T)},direct=int((change&direct)[mask].sum()),mixed=int((change&weak)[mask].sum()),source_only=int((change&~np.isfinite(timed))[mask].sum()))
  result[name]=dict(threshold=th,source_only_auto_traits=eligible if mode=='selective_recent_source'else [],pp=stats(pp,ath,ov),club=stats(club,ath,ov),fa=stats(fa,ath,ov),pp_counts=cnt(pp),all_counts=cnt(np.ones(n,bool)),positions={P[p]:dict(**stats((pos==p)&club,ath,ov),counts=cnt((pos==p)&club))for p in sorted(set(pos))},extremes=[dict(PGID=keys[i],name=data[i]['name'],position=P[pos[i]],old=base[i].tolist(),new=ath[i].tolist(),native_old=int(native[i]),native_new=int(ov[i]),source_only=bool((change[i]&~np.isfinite(timed[i])).any()))for i in sorted(np.flatnonzero(club),key=lambda i:-abs(int(ov[i]-native[i])))[:12]])
  print(name,'eligible',eligible,cnt(pp),diff((ov-native)[pp]),tails(ov,pp),flush=True)
print('FRESH CV',fresh_cv,flush=True)
names={'Derrick Henry','Xavier Worthy','Lamar Jackson','Josh Allen','Patrick Mahomes','Jahmyr Gibbs','Saquon Barkley','Tyreek Hill','Myles Garrett','Micah Parsons','Armand Membou','Dallas Turner','Jordan Davis','Penei Sewell','Darien Porter','Von Miller','Jayden Daniels'}
num=lambda x:float(x)if np.isfinite(x)else None
examples=[dict(name=r['name'],PGID=keys[i],raw_source=src[i].tolist(),current=base[i].tolist(),modern_est=list(map(num,modern[i])),legacy_est=stock_est[i].tolist(),timed_est=list(map(num,timed[i])),merged=proposed[i].tolist(),native=int(native[i]),scenarios={name:dict(traits=a0[i].tolist(),ovr=int(ovrs[name][i]))for name,a0 in SC.items()})for i,r in enumerate(data)if r['name']in names]
M=dict(parent_outlier_sha256=sha(OUT/'Outlier Evidence.json'),input_hashes={str(p):sha(p)for p in [LIVE,STAGE,BRIDGE,I/'ids.csv',I/'PLAY.csv',I/'combine.csv',I/'drills.csv',I/'combine_pro_day.csv',I/'NFL.csv']},method='Fresh <=2 yr direct chart translation of current Madden27; OOF recent; older chart ages already adjusted. fallback all-age modern only estimate, never age-adjust source. source-only auto gate recent only, >=80% heldout threshold confirmation and n>=20.',coverage=dict(estimated_all3=bool(np.isfinite(merged).all()),fresh_supported_all3=int(fresh_support.all(1).sum()),combined_support_all3=int(support.all(1).sum())),fresh_holdout=fresh_cv,scenarios=result,examples=examples)
p=OUT/'Fresh Calibration Evidence.json';p.write_text(json.dumps(M,indent=2),encoding='utf-8');bank=[]
for i,k in enumerate(keys):
 r=dict(PGID=k,name=data[i]['name'],position=P[pos[i]],TGID=int(Q[i,2]),native_ovr=int(native[i]),stored_ovr=int(stored[i]))
 for name,v in SC.items():r.update({name+'_'+t:int(v[i,j])for j,t in enumerate(T)});r[name+'_ovr']=int(ovrs[name][i])
 bank.append(r)
with (OUT/'Fresh Player Sensitivities.csv').open('w',encoding='utf-8',newline='')as f:w0=csv.DictWriter(f,fieldnames=list(bank[0]));w0.writeheader();w0.writerows(bank)
print('FINAL FRESH',sha(p),flush=True)
