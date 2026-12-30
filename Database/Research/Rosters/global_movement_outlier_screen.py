"""Follow-up: high-coverage estimates and thresholded outlier correction.
No roster writes. Reuses the locked exact source/identity/motion/native OVR
calculation from global_movement_screen.py without overwriting its outputs."""
from pathlib import Path
HERE=Path(__file__).resolve().parent;prior=HERE/'global_movement_screen.py'
prior_code=prior.read_text();exec(prior_code.split("SC={'strict_spd_only_unaged'")[0]);exec(prior_code[prior_code.index('def dist(x):'):prior_code.index("summary={'input_hashes'")])
OUT=HERE/'Build Output/Global Movement Outlier Screen';OUT.mkdir(parents=True,exist_ok=True)
priorout=HERE/'Build Output/Global Movement Screen/Global Movement Evidence.json';assert sha(priorout)=='8322387a32083028ee1cf2044ce85391f25fc293eef0bf24ce359c51863043c2'
stock=rows(I/'NFL.csv');stockclub=[r for r in stock if int(r['TGID'])!=1009];assert len(stockclub)==1728
stockattr=np.array([[int(r[x])for x in T]for r in stockclub]);n=len(base)
# Source now is already *current* Madden27; do not subtract elapsed age from
# it. Translate source ratings through measured age-adjusted chart anchors.
# Age adjustment remains prior study's illustrative uncertainty sensitivity.
train_target=np.clip(strict-loss,15,99)
source_est=np.full_like(raw,np.nan);source_cv=np.full_like(raw,np.nan);stock_est=np.full_like(raw,np.nan);local_n=np.zeros_like(base);range_supported=np.zeros_like(base,dtype=bool);meta={};fold=np.array([int(hashlib.sha256(str(k).encode()).hexdigest()[:8],16)%5 for k in keys]);recent=ages<=2
for j,t in enumerate(T):
 valid=np.isfinite(train_target[:,j]);x=src[:,j];y=train_target[:,j];m=x[valid];fit=pava_fit(m,y[valid]);source_est[:,j]=np.interp(x,*fit);local_n[:,j]=np.array([np.sum(abs(m-r)<=5)for r in x]);range_supported[:,j]=(x>=m.min())&(x<=m.max())
 # Out-of-fold by stable identity: predictions for measured comparators
 # never learn from that player's own measurement. Source-only estimates
 # train on all measured records. Temporal (fresh) holdout separately.
 for f0 in range(5):
  test=valid&(fold==f0);train=valid&~test;assert train.sum()>0
  source_cv[test,j]=np.interp(x[test],*pava_fit(x[train],y[train]))
 # Original stock global quantile curve for corroboration only. No position
 # adjustment or OVR target. Midrank tied values, club population, no aging.
 z=np.sort(x[club]);legacy=np.sort(stockattr[:,j]);rank=(np.searchsorted(z,x,'left')+np.searchsorted(z,x,'right'))/(2*len(z));stock_est[:,j]=np.quantile(legacy,np.clip(rank,0,1))
 # Current-age chart as comparison target, not a validation of actual current tracking.
 hold=valid&recent;old=valid&~recent;tem=None
 if min(hold.sum(),old.sum())>=20:
  pred=np.interp(x[hold],*pava_fit(x[old],y[old]));tem=dict(n=int(hold.sum()),train=int(old.sum()),source_MAE=float(np.mean(abs(pred-y[hold]))),stock_MAE=float(np.mean(abs(stock_est[hold,j]-y[hold]))),existing_MAE=float(np.mean(abs(base[hold,j]-y[hold]))))
 def err(pred,mask=valid):return dict(MAE=float(np.mean(abs(pred[mask]-y[mask]))),bias=float(np.mean(pred[mask]-y[mask])),P90_AE=float(np.quantile(abs(pred[mask]-y[mask]),.90)))
 meta[t]=dict(n_strict=int(valid.sum()),native_source_range=[int(m.min()),int(m.max())],within_measured_range=int(range_supported[:,j].sum()),local_support_8=int((local_n[:,j]>=8).sum()),local_support_12=int((local_n[:,j]>=12).sum()),out_of_fold_source=err(source_cv[:,j]),stock_global=err(stock_est[:,j]),existing=err(base[:,j]),recent_temporal=tem,monotone_knots=[fit[0].tolist(),fit[1].tolist()])

# A direct measurement is independent of the current M27 source estimate.
# For measured rows use out-of-fold modern estimate to avoid counting a
# player's own measurement twice. For missing measurements use frozen fit.
modern=np.where(np.isfinite(source_cv),source_cv,source_est)
direct_valid=np.isfinite(train_target);weak_valid=np.isfinite(guarded)&~direct_valid
timed=np.where(direct_valid,train_target,guarded)
# Direct dated estimate weight from prior confidence screen, not a positional
# convention. Only historical timed result receives age adjustment; no M27 age.
timed_w=np.where(np.isfinite(timed),guard_weight,0)
# For reliable direct single AGI drill the original quality already discounts.
# Estimate 100% of the roster even if not all estimates meet action evidence.
merged=np.where(np.isfinite(timed),timed_w*np.nan_to_num(timed,nan=0.)+(1-timed_w)*modern,.80*modern+.20*stock_est)
proposed=np.rint(merged).clip(0,99).astype(np.int32);delta=proposed-base;sd=modern-base;ld=stock_est-base;td=timed-base
usable=np.isfinite(merged);support=range_supported&(local_n>=8)
direction=lambda a,b:(np.sign(a)==np.sign(b))&(np.sign(a)!=0)
# Conservative consensus: modern and dated direct must independently agree
# at least 3 points from current, and strong opposing or >10-point disputed
# estimates require manual review. For mixed evidence require legacy curve
# corroboration and local modern support; for missing use legacy only as a
# broad check, not a target. Never force changes to achieve a rating band.
strong_conflict=(np.isfinite(timed)&(abs(timed-modern)>10)) | ((~np.isfinite(timed))&(abs(modern-stock_est)>10))
direct_ok=direct_valid&support&direction(td,sd)&direction(delta,td)&(abs(td)>=3)&(abs(sd)>=3)&~strong_conflict
weak_ok=weak_valid&support&direction(td,sd)&direction(sd,ld)&direction(delta,td)&(abs(td)>=3)&(abs(sd)>=3)&(abs(ld)>=3)&~strong_conflict
source_ok=~np.isfinite(timed)&support&direction(sd,ld)&direction(delta,sd)&(abs(sd)>=3)&(abs(ld)>=3)&~strong_conflict

def threshold(th,mode):
 if mode=='measured_only':eligible=direct_ok|weak_ok
 elif mode=='corroborated':eligible=direct_ok|weak_ok|source_ok
 elif mode=='source_weak_review':eligible=(direct_ok|weak_ok)|(source_ok&(abs(sd)>=th+2)&(abs(ld)>=th))
 elif mode=='unguarded':eligible=usable
 else:raise ValueError(mode)
 choose=eligible&(abs(delta)>=th);out=np.where(choose,proposed,base)
 assert not ((out!=base)&(abs(out-base)<th)).any();return out,choose

# Source-only gate precision on held-out measured rows. Source prior
# and global-stock corroboration independently predict chart discrepancy at
# >=5/7; report confirmed size/direction, not just MAE.
for j,t in enumerate(T):
 valid=direct_valid[:,j];pred=source_cv[:,j];sv=pred-base[:,j];lv=ld[:,j];est=(.8*pred+.2*stock_est[:,j])-base[:,j];actual=train_target[:,j]-base[:,j]
 for th in (5,7):
  mm=valid&support[:,j]&direction(sv,lv)&direction(est,sv)&(abs(sv)>=3)&(abs(lv)>=3)&(abs(pred-stock_est[:,j])<=10)&(abs(np.rint(base[:,j]+est)-base[:,j])>=th)
  hit=mm&direction(est,actual)&(abs(actual)>=th);wrong=mm&~direction(est,actual);meta[t][f'heldout_gate_{th}']=dict(n=int(mm.sum()),confirmed_at_threshold=int(hit.sum()),direction_wrong=int(wrong.sum()),confirmed_fraction=float(hit.sum()/mm.sum())if mm.sum()else None,mean_abs_true_delta=float(abs(actual[mm]).mean())if mm.sum()else None)

def maskstats(mask):
 return dict(n=int(mask.sum()),estimated_trait_cells=int(usable[mask].sum()),estimated_all3=int(usable[mask].all(1).sum()),direct_trait_cells=int(direct_valid[mask].sum()),mixed_trait_cells=int(weak_valid[mask].sum()),source_only_trait_cells=int((~np.isfinite(timed[mask])).sum()),range_local_supported_trait_cells=int(support[mask].sum()),range_local_supported_all3=int(support[mask].all(1).sum()),all3_credible_estimate_support=int((support[mask]|direct_valid[mask]).all(1).sum()),strong_conflict_cells=int(strong_conflict[mask].sum()),strong_conflict_players=int(strong_conflict[mask].any(1).sum()),support_per_trait={t:int(support[mask,j].sum())for j,t in enumerate(T)})

def detail(mask,ath,choose):
 changed=ath!=base;return dict(players=int(changed[mask].any(1).sum()),cells=int(changed[mask].sum()),trait_cells={t:int(changed[mask,j].sum())for j,t in enumerate(T)},by_evidence={'direct':int((changed&direct_valid)[mask].sum()),'mixed':int((changed&weak_valid)[mask].sum()),'source_only':int((changed&~np.isfinite(timed))[mask].sum())},multi_trait_players=int((changed[mask].sum(1)>1).sum()))

M={'status':'OFFLINE research only','parent_evidence_sha256':sha(priorout),'input_hashes':{str(p):sha(p) for p in [LIVE,STAGE,BRIDGE,I/'ids.csv',I/'PLAY.csv',I/'combine.csv',I/'drills.csv',I/'combine_pro_day.csv',I/'NFL.csv']},'method':dict(stock_population=len(stockclub),stock='global tied-midrank quantile mapping, corroboration only',modern='pooled monotone current Madden27->age-adjusted chart fit, oof for matched',age='only historical drill target adjusted; current Madden27 not age-adjusted',threshold='rounded proposed absolute difference >=5/7, no edits smaller, no rating/position quotas'), 'coverage':{'all':maskstats(np.ones(n,bool)),'club':maskstats(club),'position_players':maskstats(pp),'FA':maskstats(fa),'positions':{P[p]:maskstats((pos==p)&club)for p in sorted(set(pos))}},'mapping_holdout':meta,'opening':dict(stored=tails(stored,pp),native=tails(native,pp)),'scenarios':{}}
SC={};ovrs={};chooses={}
for th in (5,7):
 for mode in ('measured_only','corroborated','source_weak_review','unguarded'):
  name=f'{mode}_{th}';ath,choose=threshold(th,mode);ov=overall(ath);assert np.array_equal(bridge_overall(ath),ov);SC[name]=ath;ovrs[name]=ov;chooses[name]=choose
  M['scenarios'][name]=dict(threshold=th,mode=mode,club=stats(club,ath,ov),position_players=stats(pp,ath,ov),fa=stats(fa,ath,ov),change_count_all=detail(np.ones(n,bool),ath,choose),change_count_club=detail(club,ath,choose),change_count_position_players=detail(pp,ath,choose),positions={P[p]:dict(**stats((pos==p)&club,ath,ov),change_count=detail((pos==p)&club,ath,choose))for p in sorted(set(pos))},extreme_changes=[dict(PGID=keys[i],name=data[i]['name'],position=P[pos[i]],age=int(Q[i,4]),old=base[i].tolist(),new=ath[i].tolist(),modern=modern[i].tolist(),legacy=stock_est[i].tolist(),timed=[float(x)if np.isfinite(x)else None for x in timed[i]],native_old=int(native[i]),native_new=int(ov[i]),source_only=bool((choose[i]&~np.isfinite(timed[i])).any()))for i in sorted(np.flatnonzero(club),key=lambda i:-abs(int(ov[i]-native[i])))[:15]])
  print(name,detail(pp,ath,choose),diff((ov-native)[pp]),tails(ov,pp),flush=True)

example_names=['Derrick Henry','Xavier Worthy','Lamar Jackson','Josh Allen','Patrick Mahomes','Jahmyr Gibbs','Saquon Barkley','Tyreek Hill','Travis Kelce','Myles Garrett','Micah Parsons','Armand Membou','Dallas Turner','Jordan Davis','Penei Sewell','Jayden Daniels','Anthony Richardson','Darien Porter','Von Miller']
def num(x):return round(float(x),2)if np.isfinite(x)else None
M['examples']=[dict(PGID=keys[i],name=d['name'],age=int(Q[i,4]),old=base[i].tolist(),Madden27=src[i].tolist(),modern=list(map(num,modern[i])),legacy=list(map(num,stock_est[i])),historical_chart=list(map(num,raw[i])),timed_current=list(map(num,timed[i])),confidence_weights=list(map(num,timed_w[i])),proposed=proposed[i].tolist(),direct_ok=direct_ok[i].tolist(),weak_ok=weak_ok[i].tolist(),source_ok=source_ok[i].tolist(),strong_conflict=strong_conflict[i].tolist(),current_stored=int(stored[i]),native=int(native[i]),scenarios={name:{'traits':a0[i].tolist(),'ovr':int(ovrs[name][i])}for name,a0 in SC.items()})for i,d in enumerate(data)if d['name']in example_names]
bank=[]
for i,d in enumerate(data):
 r=dict(PGID=keys[i],name=d['name'],position=P[pos[i]],TGID=int(Q[i,2]),age=int(Q[i,4]),native_ovr=int(native[i]),stored_ovr=int(stored[i]))
 for j,t in enumerate(T):
  r.update({t+'_old':int(base[i,j]),t+'_source':int(src[i,j]),t+'_modern_estimate':num(modern[i,j]),t+'_stock_global':num(stock_est[i,j]),t+'_timed_current':num(timed[i,j]),t+'_combined_estimate':int(proposed[i,j]),t+'_evidence':'direct'if direct_valid[i,j]else 'mixed'if weak_valid[i,j]else 'source_only',t+'_support':bool(support[i,j]),t+'_strong_conflict':bool(strong_conflict[i,j]),t+'_direct_ok':bool(direct_ok[i,j]),t+'_weak_ok':bool(weak_ok[i,j]),t+'_source_ok':bool(source_ok[i,j])})
 for name,ath in SC.items():r.update({name+'_'+t:int(ath[i,j])for j,t in enumerate(T)});r[name+'_ovr']=int(ovrs[name][i])
 bank.append(r)
with (OUT/'Player Outlier Sensitivities.csv').open('w',encoding='utf-8',newline='')as ff:
 w=csv.DictWriter(ff,fieldnames=list(bank[0]));w.writeheader();w.writerows(bank)
p=OUT/'Outlier Evidence.json';p.write_text(json.dumps(M,indent=2),encoding='utf-8');print('FINAL',sha(p),'coverage',M['coverage']['all'],'holdout',meta,flush=True)
