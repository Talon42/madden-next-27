"""Technical aging persistence check using matched Post to next pre-preseason ledger.
Run python -B technical_age_backtest.py --hold 8. No game saves written.
"""
import argparse,hashlib,json
import ctypes as C
import numpy as np
import feedback_league as L
M=L.M;J=L.J
def check(hold):
 cal=M.RUNS[hold][1];assert cal in (50,51)
 bridge=M.lib51 if cal==51 else M.lib50
 root=M.ARCH/M.RUNS[hold][2]
 seed,_=L.ledger(root/'Progression/Reg2026.fra.progression',0)
 hashes=json.loads((M.REPO/'Franchise/Simulator/Run Data/Runs'/root.name/'state.json').read_text())['checkpoint_hashes']
 stats={}
 for y in range(2026,2040):
  post_path=root/f'Post{y}.fra';reg_path=root/f'Reg{y+1}.fra'
  for p in (post_path,reg_path):assert hashlib.sha256(p.read_bytes()).hexdigest()==hashes[p.stem]
  post,_=M.snapshot(post_path);nxt,_=M.snapshot(reg_path)
  got,state=L.ledger(root/'Progression'/f'Reg{y+1}.fra.progression',y-2025);assert got==seed
  st={int(z['k']):z for z in state}
  q=[(z,nxt[k],st[L.key(nxt[k],y-2025)]) for k,z in post.items() if k in nxt and nxt[k]['TGID']<32 and z['PAGE']+1==nxt[k]['PAGE'] and z['PYRP']+1==nxt[k]['PYRP'] and L.key(nxt[k],y-2025) in st and z['PPOS']==nxt[k]['PPOS'] and z['PPOS']!=2]
  a=np.asarray([[z['PGID'],z['POID'],z['TGID'],z['PPOS'],z['PAGE'],z['PYRP'],z['POVR'],0,0,*[z[f] for f in M.ATTR]] for z,_,_ in q],np.int32)
  old=a[:,9:].copy()
  assert bridge.RP_AgeCal(C.c_void_p(a.ctypes.data),len(a),y-2026,seed,1,cal)==0
  actual=np.asarray([s['base'] for _,_,s in q],np.int32)
  for group,poss,attrs in [('QB',[0],['PTHA','PTHP']),('WR',[3],['PCTH']),('DE',[10,11],['PTAK']),('LB',[13,14,15],['PTAK']),('DB',[16,17,18],['PTAK']),('OL',[5,6,7,8,9],['PPBK','PRBK'])]:
   for name in attrs:
    j=J.A[name];mask=np.isin(a[:,3],poss)&(a[:,4]>=29)&(a[:,9+j]<old[:,j])
    s=stats.setdefault(group+':'+name,np.zeros(6,dtype=int));s+=np.asarray([mask.sum(),(old[:,j]-a[:,9+j])[mask].sum(),(old[:,j]-actual[:,j])[mask].sum(),(actual[:,j][mask]==old[:,j][mask]).sum(),(actual[:,j][mask]==a[:,9+j][mask]).sum(),(actual[:,j][mask]<old[:,j][mask]).sum()])
 return dict(run=root.name,calibration=cal,scope="consecutive matched Post to next Reg ledger base, age >=29 before rollover, rostered next year; only predicted loss cases",columns=["predicted_loss_cases","predicted_points_lost","actual_points_lost","unchanged","exact_match","actual_decline_cases"],results={k:v.tolist() for k,v in stats.items()})
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--hold',type=int,nargs='+',default=[7,8]);p.add_argument('--output',type=str)
 args=p.parse_args();out=[check(h) for h in args.hold];print(json.dumps(out,indent=2))
 if args.output:
  from pathlib import Path
  o=Path(args.output).resolve();assert o.is_relative_to(M.ROOT);o.write_text(json.dumps(out,indent=2))
