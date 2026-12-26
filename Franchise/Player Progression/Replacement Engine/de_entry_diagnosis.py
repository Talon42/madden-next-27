"""Read-only DE entry and skill maturation diagnosis, same five-season eligibility.
Run after career_flows.py. Existing observed rosters; entry physical tail perturbation is
an accounting sensitivity, not a draft-generator change or simulated career outcome.
"""
import argparse,csv,collections as Co,hashlib,json
from pathlib import Path
import numpy as np
import career_flows as F
M=F.M; J=F.J
SRC=F.OUT/'Trials-53-54-55-65'
OUT=F.OUT/'Elite Maintenance'/'DE Entry Diagnosis'
ATTR=['PSTR','PAGI','PSPD','PACC','PAWR','PTAK']
PHYS=['PSTR','PAGI','PSPD','PACC']
def ident(cal,k):return hashlib.sha256(repr((cal,k)).encode()).hexdigest()[:24]
def values(z):return np.array([int(z[a]) for a in J.ATTR])
def strength(z):return sum(int(z[a])*w for a,w in zip(PHYS,(1,.5,1,1)))/3.5
def row_group(z):
    return 'young_90' if z['PAGE']<29 and z['POVR']>=90 else 'young_85-89' if z['PAGE']<29 and z['POVR']>=85 else 'other'
def summaryrows(cal,kind,z):
    if not z:return None
    arr=np.array([[int(r[a]) for a in ATTR] for r in z]); ov=np.array([int(r.get('POVR',r.get('entry_ovr'))) for r in z])
    return dict(trial=cal,cohort=kind,n=len(z),mean_ovr=round(ov.mean(),4),mean_age=np.mean([int(r.get('PAGE',r.get('entry_age'))) for r in z]),physical_mean=np.mean([strength(r) for r in z]),
        **{a+'_mean':round(float(arr[:,i].mean()),4) for i,a in enumerate(ATTR)},**{a+'_p90':round(float(np.quantile(arr[:,i],.9)),4) for i,a in enumerate(ATTR)},**{a+'_at95':int((arr[:,i]>=95).sum()) for i,a in enumerate(ATTR)})
def main():
    p=argparse.ArgumentParser();p.add_argument('--trials',type=int,nargs='+',choices=F.RUNS,default=list(F.RUNS));a=p.parse_args()
    entries=list(csv.DictReader(open(SRC/'entry_quality.csv',encoding='utf-8')))
    first=list(csv.DictReader(open(SRC/'first_elite.csv',encoding='utf-8')))
    out=[];mature=[];scores=[];weights=[]
    for pos in (0,10,11):
        weights.extend(dict(position=M.P[pos],trait=a,weight=float(w),ovr_per_point=float(w/J.den[pos])) for a,w in zip(J.ATTR,J.W[pos]))
    for cal in a.trials:
        e={r['career_id']:r for r in entries if int(r['trial'])==cal and r['position']=='DE' and int(r['entry_year'])<=2035}
        ev={r['career_id']:r for r in first if int(r['trial'])==cal and r['position']=='DE' and r['threshold']=='90' and r['event']=='observed' and int(r['years_observed'])<=5 and int(r['first_age'])<29 and r['elite_position']=='DE' and r['career_id'] in e}
        for kind,ids in [('eligible_early_elite',ev),('eligible_other',set(e)-set(ev)),('eligible_all',e)]:
            q=summaryrows(cal,kind,[e[k] for k in ids]);out.append(q)
        folder=M.ARCH/F.RUNS[cal];journal=M.REPO/'Franchise/Simulator/Run Data/Runs'/F.RUNS[cal]
        pins=json.loads((journal/'state.json').read_text())['checkpoint_hashes']
        h={}; opening=[]; final=[]
        for y in range(15):
            file=folder/f'Reg{2026+y}.fra';assert F.sha(file)==pins[file.stem]
            d,_=F.snapshot(file,y)
            for k,z in d.items():
                if F.group(z)!='DE' or F.status(z)!='club':continue
                i=ident(cal,k);h.setdefault(i,[]).append((y,z))
                if y==0:opening.append(z)
                if y>=10:final.append((i,y,z))
        for stage,source in [('base',opening),('late_generated',[z for i,y,z in final if i in e])]:
            for group in ('young_90','young_85-89'):
                q=summaryrows(cal,stage+'_'+group,[z for z in source if row_group(z)==group])
                if q:out.append(q)
        # Fixed entry-to-first observed trait differences; decompose without claiming causal skill growth.
        for i,r in ev.items():
            z=next((z for y,z in h.get(i,[]) if y+2026==int(r['first_year'])),None)
            if z is None:raise ValueError((cal,i,r))
            e0=e[i];p0=M.P.index(e0['natural_position']);p1=z['PPOS']
            delta=values(z)-values(e0);raw=(J.W[p1]/J.den[p1])*delta
            mature.append(dict(trial=cal,career_id=i,entry_ovr=int(e0['entry_ovr']),first_ovr=z['POVR'],first_age=z['PAGE'],first_pro=z['PYRP'],ovr_gain=z['POVR']-int(e0['entry_ovr']),
                physical_ovr_points=float(raw[[J.ATTR.index(v) for v in PHYS]].sum()),awareness_ovr_points=float(raw[J.ATTR.index('PAWR')]),tackle_ovr_points=float(raw[J.ATTR.index('PTAK')]),**{k:int(delta[J.ATTR.index(k)]) for k in ATTR},**{'entry_'+k:int(e0[k]) for k in ATTR},**{'first_'+k:z[k] for k in ATTR}))
        # Screen only entrants in observed high physical tail; preserve all others.
        p90=float(np.quantile([strength(r) for r in e.values()],.90))
        for cut in (0,2,4):
            counts=Co.Counter();er=Co.Counter()
            for i,r in e.items():
                elite=False;late=[]
                for y,z in h.get(i,[]):
                    x=values(z).copy();t=x.copy()
                    if strength(r)>=p90:
                        for attr in ('PSPD','PACC'):t[J.ATTR.index(attr)]=max(0,t[J.ATTR.index(attr)]-cut)
                    pp=np.array([z['PPOS']])
                    base=int(J.overall_np(pp,x[None,:])[0]);cf=int(J.overall_np(pp,t[None,:])[0])
                    ov=int(np.clip(z['POVR']+cf-base,12,99))
                    if y+2026-int(r['entry_year'])<=5 and z['PAGE']<29 and ov>=90:elite=True
                    if y>=10 and z['PAGE']<29:
                        counts['late_young_total']+=1;counts['late_young_90']+=ov>=90;counts['late_young_95']+=ov>=95
                er['early_elite']+=elite
                er['affected_entrants']+=strength(r)>=p90
            scores.append(dict(trial=cal,cut_each_spd_acc=cut,entry_physical_p90=p90,eligible=len(e),**er,**counts))
        print('Trial',cal,'early elite',len(ev),'entry quality and maturation matched',flush=True)
    o=OUT/('Trials-'+'-'.join(map(str,a.trials)));o.mkdir(parents=True,exist_ok=True)
    F.csvout(o/'cohort_traits.csv',out);F.csvout(o/'maturation.csv',mature);F.csvout(o/'entry_tail_screen.csv',scores);F.csvout(o/'ovr_weights.csv',weights)
    print('Outputs:',o,flush=True)
if __name__=='__main__':main()
