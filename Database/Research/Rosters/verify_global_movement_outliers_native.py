"""Actual captured x86 70A750 parity for both high-coverage outlier screens.
All tests run in isolated virtual memory, no game process or installed writes."""
from pathlib import Path
import csv,json,hashlib,sys,os
D=Path(__file__).resolve().parent;ROOT=D.parents[2];NATIVE=ROOT/'Franchise/Player Progression/Native Research';OUT=D/'Build Output/Global Movement Outlier Screen';TEMPLATE=ROOT.parent/'MaddenNext27/data0/DB_TEMPLATES.dat'
sys.path.insert(0,str(ROOT/'Database/Tools'));from table_codec import read
sys.path.insert(0,str(NATIVE));os.chdir(NATIVE);exec((NATIVE/'verify_native.py').read_text().split('put(0xE44BEC, state, team)')[0])
active={int(r['PPOS']):r for r in read(TEMPLATE.read_bytes(),9,'PORC').rows}
for p,r in active.items():
 for i,k in enumerate(['PRDH','PRDL',*OVR]):assert fl(int(r[k]))==f(0xE42300+p*80+i*4),(p,k)
player={int(r['PGID']):r for r in read(TEMPLATE.read_bytes(),5,'PLAY').rows};results={};total=0;inputs={}
for ef,cf in [('Outlier Evidence.json','Player Outlier Sensitivities.csv'),('Fresh Calibration Evidence.json','Fresh Player Sensitivities.csv')]:
 e=json.loads((OUT/ef).read_text());assert hashlib.sha256(TEMPLATE.read_bytes()).hexdigest()==e['input_hashes'][str(TEMPLATE)];inputs[ef]=hashlib.sha256((OUT/ef).read_bytes()).hexdigest();inputs[cf]=hashlib.sha256((OUT/cf).read_bytes()).hexdigest()
 with (OUT/cf).open(encoding='utf-8',newline='')as ff:bank=list(csv.DictReader(ff))
 for n in (['baseline']if not results else [])+list(e['scenarios']):
  err=[];cnt=0
  for s in bank:
   r=player[int(s['PGID'])];traits={k:int(r[k])for k in OVR.values()}
   if n!='baseline':
    proposed={t:int(s[n+'_'+t])for t in ['PSPD','PACC','PAGI']};th=e['scenarios'][n]['threshold'];assert all(v==traits[t] or abs(v-traits[t])>=th for t,v in proposed.items());traits.update(proposed)
   put(row,*[traits[k]for k in OVR.values()]);actual=run(0x70A750,int(r['PPOS']),row,1);expected=int(s['native_ovr']if n=='baseline'else s[n+'_ovr']);cnt+=1;total+=1
   if actual!=expected:err.append(dict(PGID=s['PGID'],expected=expected,actual=actual))
  results[ef+'/'+n]=dict(cases=cnt,mismatches=err);print(ef,n,cnt,'mismatches',len(err),flush=True)
assert all(not v['mismatches']for v in results.values());p=OUT/'Native x86 Outlier Parity.json';p.write_text(json.dumps(dict(native_address='0x70A750',active_PORC_weight_pairs=21*19,inputs=inputs,total=total,result=results,all_thresholds_exact=True,game_process=False),indent=2));print('SEALED',hashlib.sha256(p.read_bytes()).hexdigest(),total,flush=True)
