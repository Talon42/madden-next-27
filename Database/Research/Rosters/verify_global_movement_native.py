"""Replay captured x86 native 70A750 for actual 2,381 opener identities,
baseline and every candidate in Player Sensitivities.csv; no game process.
The same isolated Unicorn runner as Native Research/verify_native.py is used.
"""
from pathlib import Path
import csv,json,hashlib,sys,os
D=Path(__file__).resolve().parent;ROOT=D.parents[2];NATIVE=ROOT/'Franchise/Player Progression/Native Research';OUT=D/'Build Output/Global Movement Screen';TEMPLATE=ROOT.parent/'MaddenNext27/data0/DB_TEMPLATES.dat'
sys.path.insert(0,str(ROOT/'Database/Tools'));from table_codec import read
sys.path.insert(0,str(NATIVE));os.chdir(NATIVE)
code=(NATIVE/'verify_native.py').read_text();exec(code.split('put(0xE44BEC, state, team)')[0])
# Use active PORC raw floats; compare only the fields actually fetched by
# native. Capture/cache contents must agree before emulating any player.
active={int(r['PPOS']):r for r in read(TEMPLATE.read_bytes(),9,'PORC').rows}
for p,r in active.items():
 for i,k in enumerate(['PRDH','PRDL',*OVR]):assert fl(int(r[k]))==f(0xE42300+p*80+i*4),(p,k)
e=json.loads((OUT/'Global Movement Evidence.json').read_text());assert hashlib.sha256(TEMPLATE.read_bytes()).hexdigest()==e['input_hashes'][str(TEMPLATE)]
player={int(r['PGID']):r for r in read(TEMPLATE.read_bytes(),5,'PLAY').rows};results={};total=0
with (OUT/'Player Sensitivities.csv').open(encoding='utf-8',newline='')as ff:bank=list(csv.DictReader(ff))
for n in ['baseline',*e['scenarios']]:
 cnt=0;err=[]
 for s in bank:
  r=player[int(s['PGID'])];traits={k:int(r[k])for k in OVR.values()}
  if n!='baseline':traits.update({t:int(s[n+'_'+t])for t in ['PSPD','PACC','PAGI']})
  put(row,*[traits[k]for k in OVR.values()]);actual=run(0x70A750,int(r['PPOS']),row,1);expected=int(s['native_ovr']if n=='baseline'else s[n+'_ovr']);cnt+=1;total+=1
  if actual!=expected:err.append(dict(PGID=s['PGID'],expected=expected,actual=actual))
 results[n]={'cases':cnt,'mismatches':err};print(n,cnt,'mismatches',len(err),flush=True)
assert all(not r['mismatches']for r in results.values())
p=OUT/'Native x86 Formula Parity.json';p.write_text(json.dumps(dict(native_address='0x70A750',active_PORC_weight_pairs=21*19,pins=e['input_hashes'],result=results,total=total,game_process=False),indent=2));print('SEALED',hashlib.sha256(p.read_bytes()).hexdigest(),total,flush=True)
