"""Stage 1: exact pinned Trial71 CB annual-role retention diagnosis on two native runs.
Read-only. No candidate build or installed game changes.
"""
import argparse,collections as Co,ctypes as C,json,hashlib,math
from pathlib import Path
import numpy as np
import career_flows as F
import elite_maintenance as EM
import build_prospective_arms as B
M=F.M;L=F.L;J=F.J
PARENT=B.OUT/'Trial71'
OUT=B.OUT/'Trial72'/'CB Annual Diagnosis'
RUNS={'SIM-035':'Run-20261223-224500-Trial71-Fresh','SIM-036':'Run-20261223-234500-Trial71-Replicate'}
PARENT_DLL='76ac2a7927a9e67c66dd3ab26fdc5d4336419586ffe6b45db1f4cfaa0aef7630'
RUNTIME='d4b97573c8be106bab42edee5abd12d014c10b5aabac2e5f91fb989b4a2d95fa'
RECEIPT='a68e3122c12635293110910f7dd8a7b3da181d6d984302bf117c277f3eecec75'
def binding_lib():
    # Existing isolated verifier: never rebuild/mutate shared prior evidence.
    p=F.OUT/'Elite Maintenance/EliteMaintenance.dll'
    x=C.CDLL(str(p));x.EM_Check.argtypes=[C.c_void_p,C.c_size_t,C.c_uint64];x.EM_Check.restype=C.c_uint64;x.EM_Mix.argtypes=[C.c_uint64];x.EM_Mix.restype=C.c_uint64
    return x
def pins(run,lib):
    name=RUNS[run];folder=M.ARCH/name;journal=M.REPO/'Franchise/Simulator/Run Data/Runs'/name
    state=json.loads((journal/'state.json').read_text());manifest=json.loads((journal/'run.json').read_text())
    assert state['step']=='complete' and manifest['runtime_pins']['MaddenMods.dll']==RUNTIME and manifest['runtime_pins']['madden05-build.json']==RECEIPT
    ymap={}
    for y in range(15):
        for phase in ('Reg','Post'):
            stem=f'{phase}{2026+y}';p=folder/(stem+'.fra');comp=folder/'Progression'/(stem+'.fra.progression')
            result=EM.validate_pair(lib,p,comp);assert result['save_sha']==state['checkpoint_hashes'][stem]
            ymap[stem]=result
    return folder,ymap
def U(seed,key,yr,tag):
    z=L.mix(seed^key);z=L.mix(z^(yr&0xffffffff));z=L.mix(z^tag)
    return ((z>>11)+.5)/2**53
def Z(seed,key,yr,tag):return math.sqrt(-2*math.log(U(seed,key,yr,tag)))*math.cos(6.283185307179586*U(seed,key,yr,tag+1))
def wear(seed,p,y):
    key=L.key(p,y);age=p['PAGE']+1;exp=p['PYRP']+1
    old=min(1.6,max(.45,1+.22*Z(seed,key,max(0,y+1-exp),50)));w=min(1.65,max(.35,old*(.75 if old<.8 else 1.04)))
    slope=.46+(.13 if age>=30 else 0)+(.30+.0875 if age>=29 else 0)
    loss=1.15*w*min(4,slope*max(0,age-27));return w,slope,loss
def ovr(p,traits):
    return int(J.overall_np(np.array([p['PPOS']]),np.column_stack([np.asarray(traits).reshape(1,19),np.array([p['PTGH']])]))[0])
def bucket(p):
    return '95+' if p['POVR']>=95 else '90-94' if p['POVR']>=90 else '85-89' if p['POVR']>=85 else '<85'
def groupage(a):
    return '<26' if a<26 else '26-28' if a<=28 else '29-31' if a<=31 else '32+'
def analyze(run,parent,folder):
    details=[]
    for y in range(14):
        post,_=F.snapshot(folder/f'Post{2026+y}.fra',y);nxt,_=F.snapshot(folder/f'Reg{2027+y}.fra',y+1)
        seed,_=L.ledger(folder/'Progression'/f'Post{2026+y}.fra.progression',y)
        ns,st=L.ledger(folder/'Progression'/f'Reg{2027+y}.fra.progression',y+1);assert seed==ns
        nxtstates={int(s['k']):s for s in st}
        q=[(k,p) for k,p in post.items() if F.status(p)=='club' and p['PPOS']==16 and p['POVR']>=85]
        if not q:continue
        arr=np.array([EM.base_record(p) for k,p in q],np.int32);aged=B.age(parent,arr,y,seed,71)
        for i,(k,p) in enumerate(q):
            z=nxt.get(k);same=F.status(z)=='club' and z['PPOS']==16
            state=nxtstates.get(L.key(z,y+1)) if z is not None and z['PPOS']==16 else None
            src=arr[i,9:];a=aged[i,9:];ageov=ovr(p,a);w,slope,loss=wear(seed,p,y)
            r=dict(run=run,year=2026+y,career_id=hashlib.sha256(repr((run,k)).encode()).hexdigest()[:24],age=p['PAGE'],service=p['PYRP'],age_group=groupage(p['PAGE']),post_ovr=p['POVR'],band=bucket(p),post_team=p['TGID'],next_status=F.status(z),next_position=F.group(z) if z is not None else '',sameclub=int(same),next_ovr=z['POVR'] if same else -1,compiled_annual_ovr=ageov,compiled_annual_delta=ageov-p['POVR'],wear=w,mobility_slope=slope,per_mobility_trait_loss=loss,next_ledger=int(state is not None))
            for j,attr in enumerate(M.ATTR):r['post_'+attr]=int(src[j]);r['annual_'+attr]=int(a[j]);r['annual_delta_'+attr]=int(a[j]-src[j])
            if state is not None and same:
                r['next_season_start_ovr']=int(state['ovr']);r['next_start_minus_compiled']=int(state['ovr'])-ageov;r['preseason_ovr']=z['POVR']-int(state['ovr'])
                # Native Start stores its post-conditioning trait baseline. Apply exact
                # compiled Start to annual traits using next-age/service and actual team/depth.
                rr=np.array([EM.base_record(z)],np.int32);rr[0,6]=ageov;rr[0,9:]=a
                after,start,_=B.start(parent,rr,y+1,seed)
                for j,attr in enumerate(M.ATTR):
                    r['next_start_'+attr]=int(state['base'][j]);r['compared_start_diff_'+attr]=int(state['base'][j]-start['base'][0,j]);r['preseason_delta_'+attr]=int(z[attr]-state['base'][j])
            details.append(r)
        print(run,2026+y,len(q),'CB 85+ annual comparisons',flush=True)
    return details
def summarize(rows):
    result=[]
    for run in RUNS:
        for age in ('<26','26-28','29-31','32+'):
            for band in ('85-89','90-94','95+'):
                q=[r for r in rows if r['run']==run and r['year']>=2035 and r['age_group']==age and r['band']==band]
                if not q:continue
                g=[r for r in q if r['sameclub'] and r['next_ledger']]
                d=dict(run=run,age=age,band=band,n=len(q),careers=len({r['career_id'] for r in q}),retained_club=sum(r['sameclub'] for r in q),next90=sum(r['next_ovr']>=90 for r in q),next95=sum(r['next_ovr']>=95 for r in q),compiled90=sum(r['compiled_annual_ovr']>=90 for r in q),next_start90=sum(r.get('next_season_start_ovr',-1)>=90 for r in q),post_mean=float(np.mean([r['post_ovr'] for r in q])),compiled_annual_mean_delta=float(np.mean([r['compiled_annual_delta'] for r in q])),mean_wear=float(np.mean([r['wear'] for r in q])),mean_mobility_loss=float(np.mean([r['per_mobility_trait_loss'] for r in q])),matched_start=len(g))
                for a in M.ATTR:
                    d['annual_'+a]=float(np.mean([r['annual_delta_'+a] for r in q]))
                    d['start_diff_'+a]=sum(r['compared_start_diff_'+a]!=0 for r in g)
                if g:d['mean_start_minus_compiled']=float(np.mean([r['next_start_minus_compiled'] for r in g]));d['mean_preseason']=float(np.mean([r['preseason_ovr'] for r in g]))
                result.append(d)
    return result
def main():
    assert F.sha(PARENT/'OfflineModel.dll')==PARENT_DLL;parent=B.loadlib(PARENT/'OfflineModel.dll');bind=binding_lib()
    OUT.mkdir(parents=True,exist_ok=True);rows=[];checks={}
    for run in RUNS:
        folder,p=pins(run,bind);checks[run]=p;rows+=analyze(run,parent,folder)
    F.csvout(OUT/'AnnualTransitions.csv',rows);summary=summarize(rows);F.csvout(OUT/'LateSummary.csv',summary);F.jsonout(OUT/'Integrity.json',dict(archives=checks,offline_sha256=PARENT_DLL,runtime_sha256=RUNTIME,scope='read-only exact paired native archives'))
    print(json.dumps([r for r in summary if r['age']=='26-28' and r['band']=='90-94'],indent=2),flush=True)
if __name__=='__main__':main()
