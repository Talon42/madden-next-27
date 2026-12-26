"""Read-only chronological empirical population-transition benchmark.

Expected-mass Markov model by natural position, age, experience, OVR band and
club/signable-FA status. No compiled levers or roster quotas. Use as an
independent forecasting baseline, never to predict a previously unseen patch.
"""
import argparse, bisect, collections as C, json
from pathlib import Path
import numpy as np
import prospective_validation as V
M,F,L=V.M,V.F,V.L
EDGES=np.array([hi for _,hi in L.AUDIT_BANDS][:-1])
N=len(L.AUDIT_BANDS)
POS=np.array([i for i in range(21) if i!=2])

def agebin(a):return bisect.bisect_right([22,25,28,31,34,37,40],a)
def expbin(e):return bisect.bisect_right([1,3,5,8,12],e)
def ovbin(o):return bisect.bisect_right(EDGES,o)
def keys(p,a,e,b,c):return ((b,c),(p,b,c),(p,agebin(a),b,c),(p,agebin(a),expbin(e),b,c))
def state(z):return (z['PPOS'],z['PAGE'],z['PYRP'],ovbin(z['POVR']),int(z['TGID']<32))
def pop(pl):return C.Counter(state(z) for z in pl.values() if z['PPOS']!=2 and (z['TGID']<32 or z['TGID']==1009))

class Kernel:
 def __init__(self,x,weights):
    self.counts=[C.defaultdict(lambda:np.zeros(2*N+1,float)) for _ in range(4)]
    for row in x:
        w=weights.get(int(row[M.RUN]),0)
        if not w:continue
        p,a,e=int(row[F.POS]),int(row[F.AGE]),int(row[F.EXP])
        q=int(row[F.NSTATE]);b=ovbin(row[F.OV]);c=int(row[F.TG]<32)
        out=2*N if q<0 else q*N+ovbin(row[M.NOV])
        for ct,k in zip(self.counts,keys(p,a,e,b,c)):ct[k][out]+=w
    self.cache={}
 def prob(self,p,a,e,b,c):
    ks=keys(p,a,e,b,c)
    if ks[-1] in self.cache:return self.cache[ks[-1]]
    prob=np.zeros(2*N+1);prob[c*N+b]=1.
    for count,k in zip(self.counts,ks):
        v=count.get(k)
        if v is not None:prob=(v+32*prob)/(v.sum()+32)
    self.cache[ks[-1]]=prob
    return prob
 def step(self,stock):
    nxt=C.defaultdict(float);flows=np.zeros((21,2,3))
    for (p,a,e,b,c),n in stock.items():
        pr=self.prob(p,a,e,b,c)*n
        flows[p,c]=flows[p,c]+[pr[:N].sum(),pr[N:2*N].sum(),pr[-1]]
        for j,v in enumerate(pr[:-1]):
            if v>1e-10:nxt[p,a+1,e+1,j%N,j//N]+=v
    return nxt,flows

def summarize(stock):
    x=np.zeros((21,N,2));age=np.zeros(21)
    for (p,a,e,b,c),n in stock.items():
        x[p,b,c]+=n
        if c:age[p]+=n*a
    c=x[:19,:,1].sum()
    elite=[1695*x[:19,j:,1].sum()/c for j in (9,10,11)]+[x[0,9:,1].sum()]
    groups=[x[list(ids),9:,1].sum() if name=='QB' else n*x[list(ids),9:,1].sum()/max(1,x[list(ids),:,1].sum()) for name,ids,n in L.AUDIT_GROUPS]
    return {'elite':elite,'positions':groups,'bands':(100*x[:19,:,1].sum(0)/c).tolist(),'club_by_position':x[:,:,1].sum(1).tolist(),'FA_by_position':x[:,:,0].sum(1).tolist(),'club_age_by_position':(age/np.maximum(1,x[:,:,1].sum(1))).tolist()}

def observed(index):
    root=M.ARCH/M.RUNS[index][2];opening=None;actual=[];entrants=[];flows=[];prev={}
    for y in range(2026,2041):
        pl,_=M.snapshot(root/f'Reg{y}.fra')
        valid={k:z for k,z in pl.items() if z['PPOS']!=2 and (z['TGID']<32 or z['TGID']==1009)}
        current=pop(valid)
        if opening is None:opening=current
        actual.append(summarize(current))
        if y>2026:
            # All newly observed available identities, not just club rookies;
            # same actual realized-supply conditional across benchmark paths.
            added={k:z for k,z in valid.items() if k not in prev}
            entrants.append(pop(added))
            f=np.zeros((21,2,3))
            for k,z in prev.items():
                f[z['PPOS'],int(z['TGID']<32),int(valid[k]['TGID']<32) if k in valid else 2]+=1
            flows.append(f.tolist())
        prev=valid
    return opening,actual,entrants,flows

def project(k,opening,entrants):
    cur=opening;results=[summarize(cur)];flows=[]
    for added in entrants:
        cur,flow=k.step(cur)
        for key,n in added.items():cur[key]+=n
        results.append(summarize(cur));flows.append(flow.tolist())
    return results,flows

def score(actual,pred):
    result={}
    for name,tol in [('elite',[20,4,2,1.5]),('positions',[(hi-lo)/2 for name,(lo,hi,c) in V.POS_TARGETS.items()]),('bands',[2]*N),('club_by_position',[1]*21),('FA_by_position',[1]*21),('club_age_by_position',[1]*21)]:
        # Year 1 is an exact opener, not a forecast.
        a=np.array([r[name] for r in actual])[1:]
        p=np.array([[r[name] for r in path] for path in pred])[:,1:]
        er=(p.mean(0)-a)/tol
        lo,hi=np.quantile(p,[.05,.95],axis=0);s=hi-lo+20*np.maximum(0,lo-a)+20*np.maximum(0,a-hi)
        result[name]={'normalized_MAE':float(abs(er).mean()),'normalized_signed_bias':float(er.mean()),
          'per_item_MAE':abs(er).mean(0).tolist(),'per_item_signed_bias':er.mean(0).tolist(),
          'conditional_90_interval_coverage':float(((a>=lo)&(a<=hi)).mean()),'normalized_interval_score':float(np.mean(s/tol))}
    return result

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);p.add_argument('--paths',type=int,default=12);p.add_argument('--holds',nargs='+',type=int,default=[9,10,11,12]);p.add_argument('--career-holdout',type=Path);p.add_argument('--matched-career-supply',action='store_true');args=p.parse_args()
 assert args.output.resolve().is_relative_to(M.ROOT) and not args.output.exists()
 prov=V.check_pins();cutoff=V.register_hold()
 with np.load(V.CACHE) as f:x=f['trans']
 result={'scope':'Chronological observed-entry supply, predicts stocks and flows; no forced quotas. An observed FA-return counts arrival if absent at prior snapshot; no inference of retirement. Block bootstrap across prior archived franchises estimates parameter variation only, not intrinsic stochastic outcomes. Held-out arrivals are conditional not prospective. Different supply conditioning from career model: comparison provisional.',
 'provenance':prov,'holdouts':[]}
 for h in args.holds:
    assert 0<h<=cutoff
    train=x[x[:,M.RUN]<h];opening,actual,entries,flows=observed(h);pred=[];pflows=[]
    if args.matched_career_supply:
        src=L.load_source(h)[0]
        def stock(rows):return C.Counter((int(z[F.POS]),int(z[F.AGE]),int(z[F.EXP]),ovbin(z[F.OV]),int(z[F.TG]<32)) for z in rows)
        opening=stock(src[src[:,F.Y]==2026]);entries=[stock(src[(src[:,F.Y]==y)&(src[:,F.EXP]==0)&(src[:,F.GEN]==1)]) for y in range(2027,2041)]
        result['scope']='Matched career raw entry supply and opening initial state, same chronological fit cutoff and target. Benchmark treats raw preseason entrant ratings as states, no preseason award or market-slot quotas. Parameter intervals only, not exact equivalence of state/process model.'
    for i in range(args.paths):
        rng=np.random.default_rng(np.random.SeedSequence([20261223,h,i]));w=C.Counter(rng.choice(h,h,replace=True)) if i else {j:1 for j in range(h)}
        k=Kernel(train,w);a,f=project(k,opening,entries);pred.append(a);pflows.append(f)
    fm=np.array(pflows).mean(0)-np.array(flows)
    report={'hold':M.RUNS[h][2],'training':h,'paths':args.paths,'actual':actual,'annual_predictions':pred,'score':score(actual,pred),
      'flow_MAE_count_by_position_club_FA_exit':abs(fm).mean(0).tolist()}
    if h==cutoff and args.career_holdout:
        r=json.loads(args.career_holdout.read_text());career=[z['audit']['annual'] for z in r['records']]
        if career:
            report['career_scope']='Career raw entry inputs matched, but preseason/market process differs; rating outcomes only' if args.matched_career_supply else 'Career engine annual elite/position/bands only; not flow comparison; realized supply inputs differ.'
            report['career_comparison']={k:v for k,v in score_available(actual,career).items()}
    result['holdouts'].append(report)
    args.output.write_text(json.dumps(result,indent=1,allow_nan=False))
    print(M.RUNS[h][2],{k:round(v['normalized_MAE'],3) for k,v in report['score'].items()},flush=True)
def score_available(actual,pred):
    # Only equivalently named rating outputs; age and stock flow targets not
    # interchangeable and cannot establish preference for a production model.
    cols={'elite':[20,4,2,1.5],'positions':[(hi-lo)/2 for name,(lo,hi,c) in V.POS_TARGETS.items()],'bands':[2]*N}
    out={}
    for k,t in cols.items():
        a=np.array([r[k] for r in actual])[1:];p=np.array([[r[k] for r in path] for path in pred])[:,1:];e=(p.mean(0)-a)/t
        lo,hi=np.quantile(p,[.05,.95],axis=0); interval=hi-lo+20*np.maximum(0,lo-a)+20*np.maximum(0,a-hi)
        out[k]={'normalized_MAE':float(abs(e).mean()),'normalized_signed_bias':float(e.mean()),'per_item_MAE':abs(e).mean(0).tolist(),'conditional_90_interval_coverage':float(((a>=lo)&(a<=hi)).mean()),'normalized_interval_score':float(np.mean(interval/t))}
    return out
if __name__=='__main__':main()
