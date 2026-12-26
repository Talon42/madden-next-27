"""Read-only frozen Trial71 phase-state diagnostics. No model fitting changes."""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[k]='1'
import argparse,collections as C,concurrent.futures as cf,ctypes as CT,json,math,time,traceback
from pathlib import Path
import numpy as np
from types import SimpleNamespace
import trial71_frozen_replay as R
N=R.N;S,V,M,L,F=R.S,R.V,R.M,R.L,R.F
D=R.T/'CB Forecast Diagnosis'
ATTR=list(M.J.ATTR);WANTED=['PSPD','PAGI','PACC','PJMP','PAWR','PTAK','PCTH']
STATE={}
def wear(seed,id,poid,y,age,exp,pos):
    k=L.key({'PGID':int(id),'POID':int(poid),'PAGE':int(age),'PYRP':int(exp)},y)
    first=max(0,y-int(exp))
    def u(tag):
        x=L.mix(int(seed)^k);x=L.mix(x^first);x=L.mix(x^tag);return ((x>>11)+.5)/9007199254740992.
    z=math.sqrt(-2*math.log(u(50)))*math.cos(6.283185307179586*u(51))
    orig=max(.45,min(1.6,1+.22*z))
    adjusted=pos in (1,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18)
    return max(.35,min(1.65,orig*(.75 if orig<.80 else 1.04))) if adjusted else orig
def snap(x):
    return {'ov':int(x[F.OV]),'age':int(x[F.AGE]),'exp':int(x[F.EXP]),'pos':int(x[F.POS]),'team':int(x[F.TG]),'depth':int(x[F.DEP]),'attrs':[int(x[F.F+ATTR.index(t)]) for t in WANTED]}
def ledger_rec(s):
    return {} if s is None else {k:(int(s[k]) if k in ('stage','ovr') else float(s[k])) for k in ('rate','work','score','stage','ovr')}
def native():
    out=[]
    for run in ('Run-20261223-224500-Trial71-Fresh','Run-20261223-234500-Trial71-Replicate'):
        root=M.ARCH/run;state=json.loads((M.REPO/'Franchise/Simulator/Run Data/Runs'/run/'state.json').read_text());regs=[];posts=[];regst=[];postst=[];gp=[]
        for y in range(15):
            yr=2026+y
            for tag,holder,slist in [('Reg',regs,regst),('Post',posts,postst)]:
                p=root/f'{tag}{yr}.fra';assert V.sha(p)==state['checkpoint_hashes'][p.stem]
                x,d=M.snapshot(p);seed,ss=L.ledger(root/'Progression'/f'{p.name}.progression',y)
                holder.append(x);slist.append({int(s['k']):s for s in ss})
                if tag=='Post':gp.append({z['PGID']:(z['sgmp'],z['sgms']) for z in d['PSNG'] if z['SEYR']==y})
        V.verify_candidate(SimpleNamespace(candidate_library=R.BRIDGE,candidate_cal=71,candidate_sha=R.SHA),71)
        for y in range(14):
            q=[(k,z) for k,z in posts[y].items() if z['TGID']<32 and z['PPOS']!=2]
            ar=np.array([[z['PGID'],z['POID'],z['TGID'],z['PPOS'],z['PAGE'],z['PYRP'],z['POVR'],0,z['depth'],*[z[t] for t in M.ATTR]] for k,z in q],np.int32)
            ag=ar.copy();assert L.lib.RP_AgeCal(L.ptr(ag),len(ag),y,seed,1,71)==0
            aged=M.J.overall_np(ar[:,3],np.column_stack([ag[:,9:], [z['PTGH'] for k,z in q]]))
            def ns(z):return {'ov':z['POVR'],'age':z['PAGE'],'exp':z['PYRP'],'pos':z['PPOS'],'team':z['TGID'],'depth':z['depth'],'attrs':[z[t] for t in WANTED]}
            for i,(k,z) in enumerate(q):
                n=regs[y+1].get(k);old=regs[y].get(k)
                if n and (n['PAGE']!=z['PAGE']+1 or n['PYRP']!=z['PYRP']+1):n=None
                pk=L.key(z,y);s=postst[y].get(pk);ns0=regst[y+1].get(L.key(n,y+1)) if n else None
                agd={'ov':int(aged[i]),'attrs':[int(ag[i,9+M.ATTR.index(t)]) for t in WANTED]}
                # Actual next preseason base only when matching native club ledger.
                base=None if ns0 is None or ns0['pos']!=n['PPOS'] else int(ns0['ovr'])
                gp0,gs0=gp[y].get(z['PGID'],(0,0))
                out.append({'run':run,'year':2026+y,'identity':int(z['PGID']),'post':ns(z),'reg':ns(old) if old else None,'annual':agd,'next':ns(n) if n else None,'next_base_ov':base,'wear':wear(seed,z['PGID'],z['POID'],y,z['PAGE'],z['PYRP'],z['PPOS']),'ledger':ledger_rec(s),'gp':gp0,'gs':gs0})
    return out
def initialize():
    V.check_pins();cut=V.register_hold()
    V.verify_candidate(SimpleNamespace(candidate_library=R.BRIDGE,candidate_cal=71,candidate_sha=R.SHA),71)
    j=json.loads(R.BANK.read_text())
    STATE.update(cut=cut,market=V.FM.fit(V.CACHE,cut),bank={x['path']:x for x in j['records'] if x['arm']==71})
def case(i):
    cut=STATE['cut'];s=V.seeds(S.BANK_SEED,'screen',i);old=STATE['bank'][i]
    supply,shape,choice,_=V.make_prospective(cut-1,s,'screen',cut,30)
    assert s==old['seeds'] and supply[2]==old['classes'] and [list(x) for x in choice]==old['market_shapes']
    supply=(supply[0][supply[0][:,F.Y]<=2040],supply[1],supply[2][:14]);seed=s['progression'];poids=supply[1]
    post=[];reg=[];pools=[];selected=[];ledgers=[]
    step,choose=L.step,F.choose;book=L.lib.RP_Book
    def observe_step(*a,**kw):
        ls={}
        def wrapped_book(ar,st,work,score,bonus,n,stage,*args):
            v=book(ar,st,work,score,bonus,n,stage,*args)
            z=np.ctypeslib.as_array(CT.cast(ar,CT.POINTER(CT.c_int32)),shape=(int(n)*28,)).reshape(-1,28)
            ss=np.ctypeslib.as_array(CT.cast(st,CT.POINTER(CT.c_ubyte)),shape=(int(n)*216,)).view(L.D)
            for r,t in zip(z,ss):ls[(int(r[0]),int(r[1]))]=ledger_rec(t)
            return v
        L.lib.RP_Book=wrapped_book
        try:x,y=step(*a,**kw)
        finally:L.lib.RP_Book=book
        reg.append(x.copy());post.append(y.copy());ledgers.append(ls);return x,y
    def observe_choose(*a,**kw):
        pools.append(a[0].copy());r=choose(*a,**kw);selected.append(r[0].copy());return r
    L.step=observe_step;F.choose=observe_choose;diag=[];wd=[]
    try:a=L.simulate(-1,i+1,71,False,archive_limit=cut,age_weight=1.,market_seed=s['market'],workload_seed=s['workload'],progression_seed=seed,diagnostics=diag,workload_mode='calibrated_joint',draft_supply=supply,draft_pool_mode='absolute',persist_technical_age=True,seasons=15,market_schedule=shape[:15],workload_diagnostics=wd,market_override=STATE['market'],restore_fa=True)
    finally:L.step=step;F.choose=choose
    audit=N.normalize(N.summarize(a,diag));assert audit['15']==old['audit']['15'] and audit['annual']==old['audit']['annual'][:15]
    rows=[]
    for y in range(14):
        rg={int(x[F.UID]):x for x in reg[y]};ng={int(x[F.UID]):x for x in reg[y+1]};ag={int(x[F.UID]):x for x in pools[y]};sel={int(x[F.UID]):x for x in selected[y]}
        for z in post[y]:
            uid=int(z[F.UID]);pid=int(z[F.PID]);poid=int(poids[uid]);n=ng.get(uid);ns=sel.get(uid);annual=ag[uid]
            rows.append({'path':i,'year':2026+y,'identity':uid,'post':snap(z),'reg':snap(rg[uid]),'annual':snap(annual),'next':snap(n if n is not None else ns) if n is not None or ns is not None else None,'next_base_ov':int(ns[F.OV]) if ns is not None else None,'wear':wear(seed,pid,poid,y,z[F.AGE],z[F.EXP],z[F.POS]),'ledger':ledgers[y].get((pid,poid),{}),'gp':int(z[F.GP]),'gs':int(z[F.GS])})
    print('PATH',i,len(rows),flush=True)
    return rows
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--mode',choices=('native','model'),required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--workers',type=int,default=6);a=p.parse_args();o=a.output.resolve();assert o.is_relative_to(M.ROOT) and not o.exists() and o.parent.exists()
    if a.mode=='native':
        rows=native();o.write_text(json.dumps(rows,separators=(',',':'),default=int));print('Native transitions',len(rows))
    else:
        with cf.ProcessPoolExecutor(max_workers=a.workers,initializer=initialize) as e:
            jobs={e.submit(case,i):i for i in range(12)}
            failures=[]
            for f in cf.as_completed(jobs):
                i=jobs[f]
                try:r=f.result();S.atomic(o.with_name(o.stem+f'-{i:02d}.json'),r)
                except Exception as ex:failures.append({'path':i,'error':repr(ex),'trace':traceback.format_exc()});print(failures[-1],flush=True)
            S.atomic(o,{'scope':'Exact original frozen first15 model states; all previous audit outputs verified','failures':failures,'paths':12-len(failures)})
        assert not failures
if __name__=='__main__':main()
