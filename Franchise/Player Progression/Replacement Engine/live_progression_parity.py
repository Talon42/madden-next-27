"""Live progression persistence/parity gate, separate from career forecasting.
Examples: python -B live_progression_parity.py --archive 8 --cal 51
          python -B live_progression_parity.py --season <save> <ledger> 9 --cal 53
          python -B live_progression_parity.py --annual <before> <before-ledger> <after> 9 --cal 53
Native injury attr may change independently; no false ledger-claim for PINJ.
"""
import argparse,json,hashlib,sys
from pathlib import Path
import sys
sys.path.append(str(Path(__file__).resolve().parents[2]/'Simulator/Tools'))
import progression_wire as wire
import ctypes as C
import numpy as np
import feedback_league as L
import career_backtest as B
M=L.M;J=M.J
def path(v):
 p=Path(v).resolve();assert p.is_relative_to(M.ROOT) and p.is_file(),p;return p
def annual(before,ledger,after,y,cal):
 wire.parse(ledger.read_bytes(),wire.save_hash(before.read_bytes()));B.lib_for(cal);seed,_=L.ledger(ledger,y);old,_=M.snapshot(before);new,_=M.snapshot(after)
 pairs=[(z,new[k]) for k,z in old.items() if k in new and z['TGID'] in (*range(32),1009) and z['PPOS']!=2 and new[k]['PAGE']==z['PAGE']+1 and new[k]['PYRP']==z['PYRP']+1 and new[k]['PPOS']==z['PPOS']]
 a=np.asarray([[z['PGID'],z['POID'],z['TGID'],z['PPOS'],z['PAGE'],z['PYRP'],z['POVR'],0,0,*[z[f] for f in M.ATTR]] for z,v in pairs],np.int32)
 old=a[:,9:].copy();assert L.lib.RP_AgeCal(L.ptr(a),len(a),y,seed,1,cal)==0
 actual=np.asarray([[v[f] for f in M.ATTR] for z,v in pairs])
 calc=J.overall_np(a[:,3],np.column_stack([actual,[v['PTGH'] for z,v in pairs]]))
 return dict(kind='annual',cal=cal,players=len(a),cells=int(actual.size),changed=dict(zip(M.ATTR,(old!=a[:,9:]).sum(0).tolist())),mismatched=dict(zip(M.ATTR,(actual!=a[:,9:]).sum(0).tolist())),overall_mismatch=int(np.sum(calc!=[v['POVR'] for z,v in pairs])),before_sha=hashlib.sha256(before.read_bytes()).hexdigest(),after_sha=hashlib.sha256(after.read_bytes()).hexdigest())
def season(file,ledger,y,cal,before=None):
 wire.parse(ledger.read_bytes(),wire.save_hash(file.read_bytes()));B.lib_for(cal);pl,_=M.snapshot(file);seed,states=L.ledger(ledger,y);st={int(z['k']):z for z in states}
 q=[(z,st[L.key(z,y)]) for z in pl.values() if z['TGID']<32 and z['PPOS']!=2 and L.key(z,y) in st and z['PPOS']==st[L.key(z,y)]['pos']]
 a=np.asarray([[z['PGID'],z['POID'],z['TGID'],z['PPOS'],s['age'],s['exp'],s['ovr'],0,z['depth'],*s['base']] for z,s in q],np.int32)
 ss=np.asarray([s for z,s in q],dtype=L.D).copy();actual=np.asarray([[z[f] for f in M.ATTR] for z,s in q],np.int32);expect=np.clip(ss['base']+ss['last'],0,99)
 target=np.zeros(19,int)
 # A resumed historical save may already have a missing specialist award.
 # Compare the new actual writes to the carried baseline, not a retroactive fix.
 adjusted=expect.copy()
 if before is not None:
  wire.parse(before[1].read_bytes(),wire.save_hash(before[0].read_bytes()));prev,_=M.snapshot(before[0]);_,ps=L.ledger(before[1],y)
  prior={int(v['k']):v for v in ps}
  for i,(z,v) in enumerate(q):
   k=M.key(z);t=prior.get(int(v['k']))
   if k in prev and t is not None and prev[k]['PPOS']==z['PPOS']:
    offset=np.asarray([prev[k][f] for f in M.ATTR])-np.clip(t['base']+t['last'],0,99)
    adjusted[i]=np.clip(expect[i]+offset,0,99)
 for stage in range(5):
  mask=ss['stage']==stage
  if not mask.any():continue
  aa=np.ascontiguousarray(a[mask]);s2=np.ascontiguousarray(ss[mask]);s2['last']=0;s2['stage']=stage-1
  if 1<=stage<=3:s2['work']-=.15
  z=np.zeros(len(aa));b=np.zeros(len(aa),np.int32)
  assert L.lib.RP_Book(L.ptr(aa),L.ptr(s2),L.ptr(z),L.ptr(z),L.ptr(b),len(aa),stage,seed,0,1,cal)==0
  target+=(aa[:,9:]!=expect[mask]).sum(0)
 calc=J.overall_np(a[:,3],np.column_stack([actual,[z['PTGH'] for z,s in q]]));ov=np.array([z['POVR'] for z,s in q]);residual=calc!=ov
 valid_unchanged=residual&(~np.any(ss['last'],axis=1))&(ss['ovr']==ov)
 return dict(kind='season',cal=cal,players=len(a),cells=int(actual.size),awards=dict(zip(M.ATTR,(ss['last']!=0).sum(0).tolist())),model_ledger=dict(zip(M.ATTR,target.tolist())),save_ledger=dict(zip(M.ATTR,(actual!=expect).sum(0).tolist())),save_ledger_after_baseline=dict(zip(M.ATTR,(actual!=adjusted).sum(0).tolist())),overall_mismatch=int(residual.sum()),unchanged_start_ovr=int(valid_unchanged.sum()),file_sha=hashlib.sha256(file.read_bytes()).hexdigest())
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--cal',type=int,required=True);p.add_argument('--archive',type=int);p.add_argument('--season',nargs=3);p.add_argument('--annual',nargs=4);p.add_argument('--output');p.add_argument('--before-season',nargs=2);p.add_argument('--require-sync',action='store_true')
 args=p.parse_args();assert sum(x is not None for x in (args.archive,args.season,args.annual))==1
 if args.annual:
  b,l,a,y=args.annual;out=annual(path(b),path(l),path(a),int(y),args.cal)
 elif args.season:
  f,l,y=args.season;out=season(path(f),path(l),int(y),args.cal,tuple(path(v) for v in args.before_season) if args.before_season else None)
 else:
  root=M.ARCH/M.RUNS[args.archive][2];out=[]
  for y in range(2026,2041):
   for name in ('Reg','Post'):
    f=root/f'{name}{y}.fra';out.append(season(f,wire.archive_companion(f),y-2026,args.cal))
 print(json.dumps(out,indent=2))
 if args.output:
  o=Path(args.output).resolve();assert o.is_relative_to(M.ROOT);o.write_text(json.dumps(out,indent=2))
 if args.require_sync:
  for r in (out if isinstance(out,list) else [out]):
   if r['kind']=='annual':assert not any(r['mismatched'].values()) and not r['overall_mismatch'],r
   else:
    assert not any(r['model_ledger'].values()),r
    assert not any(v for k,v in r['save_ledger_after_baseline'].items() if k!='PINJ'),r
    assert r['overall_mismatch']==r['unchanged_start_ovr'],r
