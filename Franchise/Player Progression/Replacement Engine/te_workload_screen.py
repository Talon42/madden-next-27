"""TE workload sensitivity screen using the installed replacement-engine C++ math.
Replays archived NPRT002 postseason ledgers, retaining outcomes and roster moves.
This is a paired counterfactual, not a feedback simulation. The compiled offline
library must match the run's calibration (43), checked against every baseline.
"""
from pathlib import Path
import sys
sys.path.append(str(Path(__file__).resolve().parents[2]/'Simulator/Tools'))
import progression_wire as wire
import argparse,os,sys,struct,ctypes as C,numpy as np
folder=Path(__file__).resolve().parent.parent
os.chdir(folder/'Native Research')
sys.path.insert(0,os.getcwd())
import joint_talent as J
ap=argparse.ArgumentParser(description=__doc__)
ap.add_argument('--run',type=Path,required=True,help='Absolute path to completed 2026-2040 Trial43 run')
args=ap.parse_args()
lib=C.CDLL(str(folder/'Build Output/ReplacementProgressionTrial/OfflineModel.dll'))
lib.RP_StateSize.restype=C.c_int;assert lib.RP_StateSize()==216
ptr=lambda a:C.c_void_p(a.ctypes.data)
lib.RP_Book.argtypes=[C.c_void_p]*5+[C.c_int,C.c_int,C.c_uint64,C.c_int,C.c_int,C.c_int];lib.RP_Book.restype=C.c_int
W=J.W[4,:19]/J.den[4]; intercept=-J.lo[4]*J.W[4].sum()/J.den[4]
ov=lambda a:np.clip(np.floor(a@W+intercept+.5),12,99).astype(int)
run=args.run.resolve()/'Progression'
cases={'control':(0,0,1.,80),'workload only':(.015,.05,1.,80),'high workload':(.035,.15,1.,80),'all +10%':(.015,.05,1.10,80),'all -20%':(.015,.05,.80,80),'all -30%':(.015,.05,.70,80),'78-88 -60%':(.015,.05,-.60,78),'78-88 -70%':(.015,.05,-.70,78),'78-88 -80%':(.015,.05,-.80,78)}
data={x:[] for x in cases}; carry={x:{} for x in cases}; mismatches=0;total=0
for y in range(2026,2041):
 b=wire.archive_companion(run.parent/f'Post{y}.fra').read_bytes(); w=wire.parse(b);assert w.version in (wire.V2,wire.V3);n=w.count;seed=w.seed
 rows=[(b[808+i*216:808+(i+1)*216], struct.unpack_from('<Q6i38i3di',b,808+i*216)) for i in range(n)]
 rows=[(raw,v) for raw,v in rows if v[2]==4]; v=np.array([x[1][7:26] for x in rows],int);old=np.array([x[1][26:45] for x in rows],int); actual=np.clip(v+old,0,99)
 for name,(work,score,gain,start) in cases.items():
  result=[]; bonuses=[]
  for i,(raw,z) in enumerate(rows):
   k,yr,p,age,ex,o,stage=z[:7]; c=carry[name].get(k,np.zeros(19,int)); base=np.clip(v[i]+c,0,99)
   st=bytearray(raw);delta=int(ov(base)-ov(v[i]));struct.pack_into('<i',st,24,int(np.clip(o+delta,12,99)));struct.pack_into('<i',st,28,stage-1)
   struct.pack_into('<19i',st,32,*base);struct.pack_into('<19i',st,108,*([0]*19))
   newwork=z[45] if stage==0 else min(1.2,z[45]+work*np.clip((z[45]-.8)/.35,0,1))
   if 1<=stage<=3:newwork-=.15
   struct.pack_into('<3d',st,184,newwork,z[46]+(score*np.clip((z[45]-.8)/.35,0,1) if stage>0 else 0),z[47]*((gain if gain>0 else 1+gain*np.clip((o+delta-start)/10,0,1)) if z[47]>0 else 1))
   a=np.array([[1,1,1,4,age,ex,int(np.clip(o+delta,12,99)),0,0,*base]],dtype=np.int32);state=np.frombuffer(st,np.uint8);zero=np.zeros(1,np.float64);bonus=np.zeros(1,np.int32)
   rc=lib.RP_Book(ptr(a),ptr(state),ptr(zero),ptr(zero),ptr(bonus),1,stage,seed,0,1,43); assert rc==0,(y,k,stage)
   result.append(a[0,9:].copy());bonuses.append(bonus[0])
  result=np.array(result)
  if name=='control': control=result.copy();mismatches+=np.sum(np.any(control!=actual,axis=1));total+=len(rows)
  now=np.clip(actual+result-control,0,99); carry[name]={z[1][0]:now[i]-actual[i] for i,z in enumerate(rows)}
  ratings=ov(now);data[name].append((len(ratings),ratings.mean(),sum(ratings>=80),sum(ratings>=85),sum(ratings>=90),sum(ratings>=95),sum(ratings==99),sum(bonuses),np.mean(now[:,4]),np.mean(now[:,5]),sum(ratings<60),sum((ratings>=60)&(ratings<65)),sum((ratings>=65)&(ratings<70)),sum((ratings>=70)&(ratings<75)),sum((ratings>=75)&(ratings<80)),sum((ratings>=80)&(ratings<85)),sum((ratings>=85)&(ratings<90)),sum((ratings>=90)&(ratings<95)),sum((ratings>=95)&(ratings<99))))
print('reconstruction mismatches',mismatches,total)
assert mismatches==0, 'Offline model does not match this run; do not interpret candidates.'
print('Columns: N, mean OVR, 80+, 85+, 90+, 95+, 99, performance awards, AWR, CTH, <60, 60-64, 65-69, 70-74, 75-79, 80-84, 85-89, 90-94, 95-98')
for name,d in data.items(): print(name,'early',np.mean(d[1:5],axis=0).round(2),'late',np.mean(d[10:],axis=0).round(2))
