"""Fresh temporal holdout: 2024–25 train vs 2026 rookies. Explicitly
withhold ACC temporal claims when earlier sample only two rows."""
from pathlib import Path
HERE=Path(__file__).resolve().parent;exec((HERE/'global_movement_outlier_screen.py').read_text().split('# A direct measurement is independent')[0]);years=2026-ages;result={}
for j,t in enumerate(T):
 valid=np.isfinite(train_target[:,j]);train=valid&(years>=2024)&(years<=2025);test=valid&(years==2026);r=dict(train=int(train.sum()),heldout=int(test.sum()),period='2024–25 fit, 2026 only holdout')
 if train.sum()>=20 and test.sum()>=20:
  truth=train_target[test,j];pred=np.interp(src[test,j],*pava_fit(src[train,j],train_target[train,j]));old=base[test,j];legacy=stock_est[test,j]
  def err(v):return dict(mae=float(np.mean(abs(v-truth))),bias=float(np.mean(v-truth)),p90_ae=float(np.quantile(abs(v-truth),.9)))
  r.update(source=err(pred),existing=err(old),stock_global=err(legacy))
 else:r['status']='insufficient independent earlier cohort; no temporal claim'
 result[t]=r
p=OUT/'Fresh Temporal Holdout.json';p.write_text(json.dumps(dict(method='strict, age-adjusted chart target; true temporal holdout, M27 current source already current, no position or OVR normalization',result=result),indent=2));print(json.dumps(result,indent=2),'sha',sha(p))
