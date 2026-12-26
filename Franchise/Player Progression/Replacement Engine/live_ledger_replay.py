"""SIM-019 archived-ledger counterfactuals (read-only, fixed roster and outcomes).
The NPRT002 state inputs and the runtimeSkills allocation are pinned to the
first completed replacement engine build; do not use on a different model
without updating the control and verifying exact reconstruction. This is a
screen, not a feedback forecast or a live simulation.
"""
import argparse,os,sys,struct
import numpy as np
from pathlib import Path
import sys
sys.path.append(str(Path(__file__).resolve().parents[2]/'Simulator/Tools'))
import progression_wire as wire
ap=argparse.ArgumentParser()
ap.add_argument('--run',required=True,type=Path,help='Completed 15-year run directory')
ap.add_argument('--cases',nargs='+',default=['control','global+20','target+20','efficient','balanced','negativeOnly','primeTarget','primeAll','primeStrong','primeTail','spread','balanceSpread'])
args=ap.parse_args()
run=args.run.resolve()/'Progression'
os.chdir(Path(__file__).resolve().parent.parent/'Native Research')
sys.path.insert(0,os.getcwd())
import joint_talent as J
mask=(1<<64)-1
def mix(x):
 x=(x+0x9e3779b97f4a7c15)&mask;x=((x^(x>>30))*0xbf58476d1ce4e5b9)&mask;x=((x^(x>>27))*0x94d049bb133111eb)&mask;return x^(x>>31)
def U(seed,k,yr,tag):return ((mix(mix(mix(seed^k)^yr)^tag)>>11)+.5)/9007199254740992
def sr(x,u):return (1 if x>=0 else -1)*int(abs(x)+u)
tech=[8,11,4,5,5,13,13,13,13,13,12,12,12,12,12,12,4,4,4,10,10]
second=[8,6,4,5,14,14,14,14,14,14,12,12,12,12,12,12,5,12,12,10,10]
def alloc(p):
 z={1:((4,.42),(11,.30),(6,.20),(5,.08)),3:((4,.40),(5,.45),(11,.10),(6,.05)),16:((4,.65),(12,.25),(5,.10)),17:((4,.70),(12,.23),(5,.07)),18:((4,.70),(12,.23),(5,.07))}
 return z.get(p,((4,.45),(tech[p],.32),(second[p],.23)))
eff={3:((4,.40),(5,.50),(11,.07),(6,.03)),4:((4,.35),(5,.40),(14,.25)),5:((4,.30),(13,.45),(14,.25)),10:((4,.30),(12,.70)),16:((4,.65),(12,.20),(5,.15)),17:((4,.75),(12,.18),(5,.07)),20:((4,.25),(10,.45),(9,.30))}
balance={3:((4,.50),(5,.35),(11,.10),(6,.05)),4:((4,.35),(5,.40),(14,.25)),16:((4,.55),(12,.25),(5,.20)),17:((4,.60),(12,.23),(5,.17)),18:((4,.60),(12,.23),(5,.17)),19:((4,.45),(10,.35),(9,.20)),20:((4,.25),(10,.45),(9,.30))}
ids=[3,4,5,10,16,17,20]
weights=J.W[:,:19]/J.den[:,None]; intercept=-J.lo*J.W.sum(1)/J.den
def ovr(p,a):return int(np.clip(np.floor(float(a@weights[p])+intercept[p]+.5),12,99))
def read(y,phase):
 save=run.parent/f'{phase}{2026+y}.fra';b=wire.archive_companion(save).read_bytes();w=wire.parse(b);assert w.version in (wire.V2,wire.V3);seed=w.seed;n=w.count;return seed,{v[0]:v for v in (struct.unpack_from('<Q6i38i3di',b,808+i*216) for i in range(n))}
def apply(v,seed,offset,mode):
 k,year,p,age,exp,o,stage=v[:7];orig=np.array(v[7:26],int);base=np.clip(orig+offset,0,99)
 rate=v[47];raw=rate*v[45]
 if mode=='global+20':raw*=1.2
 if mode=='target+20' and p in ids:raw*=1.2
 if mode=='spread':
  # strongest learning years receive more, and prime-stage low positive years do not inflate.
  if raw>0 and rate>1.5:raw*=1.25
  if raw<0:raw*=2.0
 if mode=='balanceSpread':
  if raw>0 and rate>1.5:raw*=1.25
  if raw<0:raw*=2.0
 if mode.startswith('prime'):
  if raw<0 and exp<=7:raw*=3.0 if mode!='primeStrong' else 5.0
  if raw>0 and 3<=exp<=7 and o>=80:
   if mode=='primeTarget' and p in ids:raw*=1.8
   elif mode=='primeAll':raw*=1.6
   elif mode=='primeStrong':raw*=2.0 if o>=85 else 1.4
   elif mode=='primeTail' and o>=85:raw*=2.5
 if mode=='negativeOnly' and raw<0 and exp<=7:raw*=4.0
 if mode.startswith('runtimePrime'):
  cal=int(mode[12:]);assert 19<=cal<=25
  o=o+ovr(p,base)-ovr(p,orig)
  need=p in (3,5,10,17,20);excess=p in (7,14,15,18,19)
  if raw<0 and exp<=7:raw*=5.5 if cal==22 else 3.5 if cal==25 else 4.5
  if raw>0:
   if exp<=2:raw*=1-.22*min(1,max(0,(o-76)/12))
   if 3<=exp<=8:
    high=3.5 if cal==21 else 4.2 if cal in (23,24) else 3.8 if cal==25 else 3.
    tail=1+(high-1)*min(1,max(0,(o-86)/5))
    if need:tail=max(tail,1.65 if cal==20 else 1.35)
    if p in (16,4):tail=min(tail,1.35)
    if excess or p==0:tail=min(tail,1.)
    if o>=95:tail=min(tail,1.8 if cal==23 else 2.3 if cal==24 else 1.7 if cal==25 else 1.15)
    raw*=tail
  o=v[5]

 # native rating is actual precheckpoint overall; apply only resulting change in reconstructed OVR, not a new baseline
 oldovr=o+ovr(p,base)-ovr(p,orig)
 if raw>0:raw*=1-min(1,max(0,(oldovr+.055*raw-50)/50))**14
 out=base.copy()
 sl=(eff.get(p,alloc(p)) if mode=='efficient' else balance.get(p,alloc(p)) if (mode in ('balanced','balanceSpread','negativeOnly') or mode.startswith('prime') or mode.startswith('runtimePrime')) else alloc(p))
 for j,(i,s) in enumerate(sl):
  amount=raw*s
  if amount>0:amount*=min(1,max(0,(100-out[i])/14))
  out[i]+=sr(amount,U(seed,k,year,30+j))
 out[4 if 13<=p<=18 else tech[p]]+=v[48]
 return np.clip(out,0,99)
modes=args.cases
if 'control' not in modes:ap.error('Include control to verify the archived ledger reconstruction.')
data={m:[] for m in modes};carry={m:{} for m in modes};zero=np.zeros(19,int);bad=0;total=0
for y in range(15):
 seed,reg=read(y,'Reg');seed2,post=read(y,'Post')
 assert seed==seed2
 for m in modes:
  prev=carry[m];nxt={};q=[];pidx=[]
  for k,v in reg.items():
   p=v[2];base=np.array(v[7:26]);last=np.array(v[26:45]);orig=np.clip(base+last,0,99)
   off=prev.get(k,zero);candidate=apply(v,seed,off,m);actual=apply(v,seed,zero,'control')
   # Compare candidate against exact reconstructed control; preserve observed independent changes.
   now=np.clip(orig+candidate-actual,0,99)
   q.append(ovr(p,now));pidx.append(p)
   if m=='control':bad+=int(not np.array_equal(actual,orig));total+=1
  for k,v in post.items():
   p=v[2];base=np.array(v[7:26]);last=np.array(v[26:45]);orig=np.clip(base+last,0,99)
   candidate=apply(v,seed,prev.get(k,zero),m);actual=apply(v,seed,zero,'control')
   nxt[k]=np.clip(orig+candidate-actual,0,99)-orig
   if m=='control':bad+=int(not np.array_equal(actual,orig));total+=1
  # a player absent from this year may return; keep its prior counterfactual offset.
  carry[m]={**prev,**nxt}
  data[m].append((np.array(q),np.array(pidx)))
 print('replayed',y,flush=True)
print('control absolute reconstruction mismatches',bad,total)
if bad:raise RuntimeError('Archive differs from pinned runtimeSkills control; do not interpret candidates.')
for m,vs in data.items():
 print(m)
 for l,h in [(1,5),(5,10),(10,15)]:
  q=np.concatenate([a for a,b in vs[l:h]]);p=np.concatenate([b for a,b in vs[l:h]])
  scale=1759/len(q)
  print(l+1,h,'sd',round(np.std(q),3),'75-79%',round(100*np.mean((q>=75)&(q<=79)),2),'90/95/99',*[round(scale*np.sum(q>=i),2) for i in [90,95,99]],'pos90',*[round(np.sum((q>=90)&(p==i))/(h-l),2) for i in ids])
 print('peak',round(max(1759*np.mean(q>=90) for q,p in vs),2))

