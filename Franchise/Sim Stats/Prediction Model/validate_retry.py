"""Independent pinned Trial54 retry check; no live files changed or training on retry."""
import hashlib,json,argparse
from pathlib import Path
import numpy as np
from extract import ARCH,REPO,OUT,RUNS,extract,opening,outcomes
from model import REPORT,AUDIT,predict,scores
def run(archive,through):
 root=ARCH/archive;j=REPO/'Franchise/Simulator/Run Data/Runs'/archive
 cfg=json.loads((j/'run.json').read_text());state=json.loads((j/'state.json').read_text());hs=state['checkpoint_hashes']
 assert cfg['runtime_pins']['MaddenMods.dll'].lower()=='44612671c3f3d47deb43e72a06ad4e5602e657f8db1d76bd7d21db46cbdaa204'
 train=extract(registry=[r for r in RUNS if 45<=r[1]<=53 and r[4]=='mature']);assert len(train)==3840
 assert all(r['cal']<=53 for r in train)
 test=[];pairs=[]
 for yr in range(2026,through+1):
  rf=root/f'Reg{yr}.fra';pf=root/f'Post{yr}.fra'
  for f in (rf,pf):assert hashlib.sha256(f.read_bytes()).hexdigest()==hs[f.stem]
  season,features=opening(rf);assert season==yr-2026
  pairs.append((season,pf));test.extend(dict(run='Trial54-Retry',season=yr,team=t,x=features[t]) for t in range(32))
 pred,ch=predict(train,test)
 # Persist predictions before reading any post-season statistics.
 frozen=OUT/f'Trial54-Retry-Predictions-through-{through}.json'
 from model import summarize
 frozen.write_text(json.dumps(dict(training=['SIM-024','SIM-025','SIM-026','SIM-027','SIM-028','SIM-029','SIM-030','SIM-031'],years={str(2026+i):summarize(pred[i*32:(i+1)*32]) for i in range(len(pairs))},pins={f.stem:hs[f.stem] for _,f in pairs}),indent=2))
 for i,(season,pf) in enumerate(pairs):
  y=outcomes(pf,season)
  for t in range(32):test[i*32+t]['y']=y[t]
 ids,a,p,b=scores(train,test,pred);n=len(a)
 result={k:dict(audit=AUDIT.get(k),actual_mean=float(a[:,i].mean()),forecast_mean=float(p[:,i].mean()),baseline_mean=float(b[:,i].mean()),model_mae=float(np.abs(a[:,i]-p[:,i]).mean()),baseline_mae=float(np.abs(a[:,i]-b[:,i]).mean())) for i,k in enumerate(REPORT)}
 record=dict(archive=archive,through=through,seasons=n,prediction_sha256=hashlib.sha256(frozen.read_bytes()).hexdigest(),metrics=result,records=[dict(year=id[1],actual=dict(zip(REPORT,aa)),model=dict(zip(REPORT,pp)),baseline=dict(zip(REPORT,bb))) for id,aa,pp,bb in zip(ids,a,p,b)])
 (OUT/f'Trial54-Retry-Validation-through-{through}.json').write_text(json.dumps(record,indent=2));print(f'Validated {n} frozen prospective seasons')
 for k,v in result.items():print(f"{k:18s} actual {v['actual_mean']:6.2f} pred {v['forecast_mean']:6.2f} MAE {v['model_mae']:5.3f} vs {v['baseline_mae']:5.3f}")
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--archive',default='Run-20261223-152400-Trial54-Retry');ap.add_argument('--through',type=int,required=True);a=ap.parse_args();run(a.archive,a.through)

