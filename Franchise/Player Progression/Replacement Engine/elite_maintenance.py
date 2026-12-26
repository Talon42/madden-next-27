"""Read-only elite maintenance review; replay registered historical bridges and isolated
compiled aging levers. Run python -B elite_maintenance.py [--trials 55 65].
No prospective market effects, no calibration edits or installed game writes.
"""
import argparse,ctypes as C, collections as Co,hashlib,json,struct,subprocess,os
from pathlib import Path
import sys
sys.path.append(str(Path(__file__).resolve().parents[2]/'Simulator/Tools'))
import progression_wire as wire
import numpy as np
import career_flows as F
import live_progression_parity as P
M=F.M; L=F.L; J=F.J; B=F.B
HERE=Path(__file__).resolve().parent
OUT=F.OUT/'Elite Maintenance'
BUILD=M.FOLDER/'Build Output/ReplacementProgressionTrial/Trial65'
HASH_SEED=1469598103934665603
TARGET=('QB','DE')
ARMS=('positive_half','positive_off','positive_performance_off','all_performance_off','age_moderate','age_strong','moderate_combo','signed_DE_symmetric','signed_DE_strong','DE_TAK_taper_moderate','DE_TAK_taper_strong')
def gen_bridge():
    OUT.mkdir(parents=True,exist_ok=True)
    header=BUILD/'ReplacementModel.h'; fit=M.FOLDER/'Source/ReplacementFit.inc'
    assert F.sha(header)=='06519e4ccdb5a97414ca15797af6a1d08a8ee49494aed05737f948de6375aa81'
    assert F.sha(fit)=='5e20b2452f71223ba210d3e1552463df67e6483573d521a3eed66d42572663e1'
    # Compile candidate header copied from the pinned Trial65 source; canonical header is immutable.
    text=header.read_text(encoding='utf-8')
    needle='if(amount>0)amount*=std::clamp((100-target[t])/14.,0.,1.);'
    assert text.count(needle)==1
    new=needle+'\n        if(calibration>=66 && (p.pos==10||p.pos==11) && t==12 && amount>0.) amount*=1.-(calibration==66?.45:.75)*std::clamp((s.base[t]-74)/14.,0.,1.);'
    (OUT/'DEMaintenanceCandidate.h').write_text(text.replace(needle,new),encoding='utf-8')
    vs=Path(os.environ['ProgramFiles(x86)'])/'Microsoft Visual Studio/Installer/vswhere.exe'
    loc=subprocess.check_output([str(vs),'-latest','-products','*','-requires','Microsoft.VisualStudio.Component.VC.Tools.x86.x64','-property','installationPath'],text=True).strip()
    vc=Path(loc)/'VC/Auxiliary/Build/vcvars64.bat';src=HERE/'elite_maintenance_bridge.cpp'
    runner=OUT/'compile.cmd';dll=OUT/'EliteMaintenance.dll'
    runner.write_text('@echo off\ncall "'+str(vc)+'" || exit /b 1\ncl /nologo /std:c++17 /W4 /WX /O2 /MT /EHsc /LD /I"'+str(OUT)+'" /I"'+str(fit.parent)+'" "'+str(src)+'" /link /OUT:EliteMaintenance.dll\nexit /b %errorlevel%\n',encoding='ascii')
    env=dict(os.environ,TEMP=str(OUT),TMP=str(OUT))
    r=subprocess.run([str(runner)],cwd=OUT,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,check=False)
    (OUT/'compile.log').write_text(r.stdout,encoding='utf-8')
    if r.returncode!=0:raise RuntimeError(r.stdout)
    lib=C.CDLL(str(dll))
    lib.EM_Check.argtypes=[C.c_void_p,C.c_size_t,C.c_uint64];lib.EM_Check.restype=C.c_uint64
    lib.EM_Mix.argtypes=[C.c_uint64];lib.EM_Mix.restype=C.c_uint64
    lib.EM_Age.argtypes=[C.c_void_p,C.c_int,C.c_int,C.c_uint64,C.c_int];lib.EM_Age.restype=C.c_int
    lib.EM_DEPenalty.argtypes=[C.c_void_p,C.c_int,C.c_int,C.c_void_p];lib.EM_DEPenalty.restype=C.c_int
    lib.EM_Book.argtypes=[C.c_void_p,C.c_void_p,C.c_int,C.c_int,C.c_uint64,C.c_int];lib.EM_Book.restype=C.c_int
    return lib
def check(lib,data,h=HASH_SEED):
    return lib.EM_Check(data,len(data),h)
def validate_pair(lib,save,comp):
    comp=wire.resolve_requested_companion(comp,save);a=save.read_bytes();b=comp.read_bytes()
    assert len(a)>0 and len(a)<=100*1024*1024
    assert len(b)>=816
    magic,h,seed,year,aged,stage,n=struct.unpack_from('<8sQQiiiI',b)
    assert magic in (wire.V2,wire.V3) and seed and n<=4096 and -1<=year<30 and -1<=stage<=4 and -1<=aged<=year
    assert year>=0 or (n==0 and stage==-1)
    w=wire.parse(b,lib.EM_Mix(check(lib,a)^len(a)),hash_fn=lambda raw:check(lib,raw))
    assert w.count==n
    assert h==lib.EM_Mix(check(lib,a)^len(a)),save
    x=np.frombuffer(b,dtype=L.D,count=n,offset=808)
    assert (x['year']==year).all() and len(set(x['k']))==n and (x['pos']>=0).all() and (x['pos']<=20).all() and (x['stage']>=0).all() and (x['stage']<=stage).all()
    assert np.isfinite(x['work']).all() and (x['work']>=0).all() and (x['work']<=1.201).all() and np.isfinite(x['score']).all() and np.isfinite(x['rate']).all()
    assert ((x['base']>=0)&(x['base']<=99)).all() and ((x['last']>=-99)&(x['last']<=99)).all()
    return dict(save=save.name,year=year,stage=stage,aged=aged,state_count=n,save_sha=hashlib.sha256(a).hexdigest(),companion_sha=hashlib.sha256(b).hexdigest(),binding=True,checksum=True)
def bucket(v):
    return '95+' if v>=95 else '90-94' if v>=90 else '85-89' if v>=85 else '<85'
def base_record(z):
    return [z['PGID'],z['POID'],z['TGID'],z['PPOS'],z['PAGE'],z['PYRP'],z['POVR'],0,z['depth'],*[z[f] for f in M.ATTR]]
def native_age(a,y,seed,cal):
    B.lib_for(cal);r=a.copy();assert L.lib.RP_AgeCal(L.ptr(r),len(r),y,seed,1,cal)==0;return r
def apply_age(lib,a,y,seed,arm):
    r=a.copy();assert lib.EM_Age(L.ptr(r),len(r),y,seed,arm)==0;return r
def append_d(COUNTS,k,z):
    COUNTS[k].update(z)
def shift(base,traits,tgh,base_ovr,delta):
    old=J.overall_np(base[:,3],np.column_stack([traits,tgh])); new=J.overall_np(base[:,3],np.column_stack([np.clip(traits+delta,0,99),tgh]))
    return np.clip(base_ovr+new-old,12,99)
def candidate_book(lib,a,ss,seed,arm):
    out=a.copy()
    for stage in range(5):
        mask=ss['stage']==stage
        if not mask.any():continue
        aa=np.ascontiguousarray(a[mask]);s2=np.ascontiguousarray(ss[mask]);s2['last']=0;s2['stage']=stage-1
        if 1<=stage<=3:s2['work']-=.15
        assert lib.EM_Book(L.ptr(aa),L.ptr(s2),len(aa),stage,seed,arm)==0
        out[mask]=aa
    return out[:,9:].copy()
def run(cal,lib):
    folder,reg,post,meta=F.load(cal)
    bindings=[]
    for x in meta['pins']:
        stem=x['stem']; b=validate_pair(lib,folder/(stem+'.fra'),folder/'Progression'/(stem+'.fra.progression'))
        assert b['save_sha']==x['save'] and b['companion_sha']==x['ledger']
        bindings.append(dict(trial=cal,**b))
    out=Co.defaultdict(Co.Counter); details=[]; diagnostics=[]
    for y in range(14):
        start=reg[y][0]; end=post[y][0]; nxt=reg[y+1][0]
        file=folder/'Progression'/f'Post{2026+y}.fra.progression'
        seed,states=L.ledger(file,y); ssmap={int(s['k']):s for s in states}
        # The treatment screen is the next Week1 outcome anchored to actual retained records.
        # All starting club rows enter denominator, but only matching club survivor rows receive direct trait edits.
        q=[]; index={}
        for k,z in start.items():
            if F.status(z)!='club' or F.group(z) not in TARGET or z['POVR']<80:continue
            p=end.get(k); v=nxt.get(k)
            if F.status(p)=='club' and F.status(v)=='club' and F.group(z)==F.group(p)==F.group(v) and p['PPOS']==v['PPOS'] and L.key(p,y) in ssmap and ssmap[L.key(p,y)]['pos']==p['PPOS']:
                index[k]=len(q);q.append((k,z,p,v,ssmap[L.key(p,y)]))
        if not q:continue
        raw=np.array([base_record(p) for k,z,p,v,s in q],np.int32); nt=np.array([base_record(v) for k,z,p,v,s in q],np.int32)
        tgh=np.array([v['PTGH'] for k,z,p,v,s in q]);ptgh=np.array([p['PTGH'] for k,z,p,v,s in q])
        st=np.asarray([s for k,z,p,v,s in q],dtype=L.D).copy()
        a=np.asarray([[p['PGID'],p['POID'],p['TGID'],p['PPOS'],s['age'],s['exp'],s['ovr'],0,p['depth'],*s['base']] for k,z,p,v,s in q],np.int32)
        baseline=F.reconstruct(a,st,seed,cal)
        assert np.array_equal(baseline,np.clip(st['base']+st['last'],0,99)),(cal,y)
        # Old archived natural aging control; separate candidate changes relative to pinned C++ Trial65.
        ag=native_age(raw,y,seed,cal)
        mod0=apply_age(lib,raw,y,seed,0)
        expected65=native_age(raw,y,seed,65)
        assert np.array_equal(mod0[:,9:],expected65[:,9:])
        age_delta={arm:apply_age(lib,raw,y,seed,i)[:,9:]-mod0[:,9:] for arm,i in [('age_moderate',1),('age_strong',2)]}
        # Preserve negative QB performance residual; cap positive score only.
        ps=st.copy();ps['score']=np.minimum(ps['score'],0)
        cases={'positive_half':F.reconstruct(a,st,seed,cal,positive_scale=.5),'positive_off':F.reconstruct(a,st,seed,cal,positive_scale=0),
            'positive_performance_off':F.reconstruct(a,ps,seed,cal),'all_performance_off':F.reconstruct(a,st,seed,cal,feedback=0)}
        pred={}
        for arm,c in cases.items():
            treated=raw.copy();treated[:,9:]=np.clip(raw[:,9:]+c-baseline,0,99)
            postovr=shift(raw,raw[:,9:],ptgh,raw[:,6],treated[:,9:]-raw[:,9:]);treated[:,6]=postovr
            aged=native_age(treated,y,seed,cal)
            pred[arm]=shift(nt,nt[:,9:],tgh,nt[:,6],aged[:,9:]-ag[:,9:])
        for arm,j in [('signed_DE_symmetric',1),('signed_DE_strong',2)]:
            penalty=np.zeros(len(st),np.int32);assert lib.EM_DEPenalty(L.ptr(st),len(st),j,L.ptr(penalty))==0
            treated=raw.copy();treated[:,21]=np.clip(treated[:,21]-penalty,0,99)
            treated[:,6]=shift(raw,raw[:,9:],ptgh,raw[:,6],treated[:,9:]-raw[:,9:])
            aged=native_age(treated,y,seed,cal)
            pred[arm]=shift(nt,nt[:,9:],tgh,nt[:,6],aged[:,9:]-ag[:,9:])
        # Candidate practice-only TAK taper. Anchored to exact pinned Trial65 result;
        # do not treat earlier calibration differences as candidate effects.
        c0=candidate_book(lib,a,st,seed,65);p0=F.reconstruct(a,st,seed,65)
        assert np.array_equal(c0,p0)
        for arm,j in [('DE_TAK_taper_moderate',66),('DE_TAK_taper_strong',67)]:
            c=candidate_book(lib,a,st,seed,j)
            treated=raw.copy();treated[:,9:]=np.clip(raw[:,9:]+c-c0,0,99)
            assert np.all((treated[:,9:]-raw[:,9:])[raw[:,3]==0]==0)
            treated[:,6]=shift(raw,raw[:,9:],ptgh,raw[:,6],treated[:,9:]-raw[:,9:])
            aged=native_age(treated,y,seed,cal)
            pred[arm]=shift(nt,nt[:,9:],tgh,nt[:,6],aged[:,9:]-ag[:,9:])
        for arm,d in age_delta.items():
            pred[arm]=shift(nt,nt[:,9:],tgh,nt[:,6],d)
        c=cases['positive_performance_off'];treated=raw.copy();treated[:,9:]=np.clip(raw[:,9:]+c-baseline,0,99);treated[:,6]=shift(raw,raw[:,9:],ptgh,raw[:,6],treated[:,9:]-raw[:,9:])
        delta=apply_age(lib,treated,y,seed,1)[:,9:]-mod0[:,9:]
        pred['moderate_combo']=shift(nt,nt[:,9:],tgh,nt[:,6],delta)
        post_age=shift(raw,raw[:,9:],ptgh,raw[:,6],ag[:,9:]-raw[:,9:])
        for k,z in start.items():
            if F.status(z)!='club' or F.group(z) not in TARGET or z['POVR']<80:continue
            p=end.get(k);v=nxt.get(k);g=F.group(z); band=bucket(z['POVR'])
            age='<29' if z['PAGE']<29 else '29-31' if z['PAGE']<32 else '32+'
            service=F.service(z['PYRP'])
            same=F.status(v)=='club' and F.group(v)==g
            obs=v['POVR'] if same else -1
            postovr=p['POVR'] if F.status(p)=='club' and F.group(p)==g else -1
            i=index.get(k)
            r=dict(n=1,club_same=int(same),post_observed=int(postovr>=0),post_ge90=int(postovr>=90),post_ge95=int(postovr>=95),actual_ge90=int(obs>=90),actual_ge95=int(obs>=95),same_90_94=int(90<=obs<95),missing_next=int(v is None),next_FA=int(F.status(v)=='FA'),position_change=int(F.status(v)=='club' and not same),counterfactual_eligible=int(i is not None))
            if postovr>=0:r['observed_inseason_delta']=postovr-z['POVR']
            if i is not None:
                r['observed_next_minus_post']=obs-postovr;r['compiled_age_delta']=int(post_age[i])-postovr
                r['post_start_awareness']=int(raw[i,13]);r['post_start_technical']=int(raw[i,17] if g=='QB' else raw[i,21])
                r['performance_negative']=int(st['bonus'][i]<0);r['performance_positive']=int(st['bonus'][i]>0)
            for arm in ARMS:
                cf=obs if i is None else int(pred[arm][i])
                r[arm+'_ge90']=int(cf>=90);r[arm+'_ge95']=int(cf>=95)
                r[arm+'_same_90_94']=int(90<=cf<95)
                r[arm+'_down90']=int(obs>=90 and cf<90);r[arm+'_up90']=int(obs<90 and cf>=90)
                r[arm+'_down95']=int(obs>=95 and cf<95);r[arm+'_up95']=int(obs<95 and cf>=95)
                r[arm+'_point_delta']=cf-obs
            details.append(dict(trial=cal,year=2026+y,career_id=hashlib.sha256(repr((cal,k)).encode()).hexdigest()[:24],position=g,age=z['PAGE'],pro=z['PYRP'],start_ovr=z['POVR'],post_ovr=postovr,next_ovr=obs,**r))
            for agekey in (age,'all'):
                for sv in (service,'all'):
                    append_d(out,(cal,2026+y,g,band,agekey,sv),r)
        print(f'Trial{cal} completed {2026+y}: {len(q)} fixed-state matching QB/DE rows',flush=True)
    rows=[dict(trial=k[0],year=k[1],position=k[2],start_band=k[3],age_band=k[4],service_band=k[5],**v) for k,v in sorted(out.items())]
    return rows,details,bindings
def summarize(rows):
    out=[]
    for cal in sorted({r['trial'] for r in rows}):
        for g in TARGET:
            for band in ('85-89','90-94','95+'):
                for age in ('<29','29-31','32+','all'):
                    q=[r for r in rows if r['trial']==cal and r['position']==g and r['start_band']==band and r['age_band']==age and r['service_band']=='all' and r['year']>=2035]
                    d=Co.Counter()
                    for r in q:d.update({k:v for k,v in r.items() if isinstance(v,int) and k not in ('trial','year')})
                    if d['n']:out.append(dict(trial=cal,position=g,band=band,age=age,**d))
    return out
def report(s,bindings,annual):
    out=['# QB/DE elite maintenance: controlled sensitivity','', 'Scope: Trial53/54/55/65 archives; late transitions starting 2035â€“39. This does not install a change or predict market response. Every companion passed exact runtime FNV checksum and save binding; native SHA checkpoints also verified.','',
        '| Trial | Position | Start OVR | Start age | n | Stayed 90+ | Stayed 95+ | Age-only mean OVR delta | Positive half extra exits | Positive bonus off extra exits | Moderate age extra exits | Strong age extra exits |','|---:|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r in s:
        if r['trial'] not in (55,65) or r['band']=='85-89' or r['age']=='all':continue
        n=r['n'];m=r['counterfactual_eligible'];age=r.get('compiled_age_delta',0)
        out.append(f"| {r['trial']} | {r['position']} | {r['band']} | {r['age']} | {n} | {r['actual_ge90']} | {r['actual_ge95']} | {age/m:.2f} | {r['positive_half_down90']} | {r['positive_performance_off_down90']} | {r['age_moderate_down90']} | {r['age_strong_down90']} |" if m else f"| {r['trial']} | {r['position']} | {r['band']} | {r['age']} | {n} | {r['actual_ge90']} | {r['actual_ge95']} | n/a | n/a | n/a | n/a | n/a |")
    out+=['','All starting Week1 club rows enter the denominator; only same-natural-position, matched Post/next roster survivors with valid ledger state receive counterfactual trait differences. Departures/position changes remain unchanged. Annual effect observed by Post vs next Reg additionally includes offseason/native changes. Immediate rollover parity is separate.','',f'Binding/checksum checks: {len(bindings)} pairs; immediate Trial55 annual control: {annual}.','',
       'All files are diagnostic. Positive learning tests retain negative learning; positive-performance-off preserves negative QB performance. The compiled age levers use a smooth rating ramp 84â€“92, age slope and the same deterministic wear, no awareness loss. QB: supplementary THA aging from age 28; DE: supplementary TAK and STR aging after age 25. Moderate and strong bracket impact; neither is implied to be approved for live use. Two additional DE-only signed performance arms mirror or strengthen the existing positive DE proxy threshold while leaving current positive awards and QB performance untouched. DE TAK taper arms moderate/strong reduce only positive practice allocation for high starting TAK (74â€“88), 45%/75% maximum, leaving performance, awareness, and existing traits untouched. FS and all other positions unchanged.','']
    return '\n'.join(out)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--trials',type=int,nargs='+',choices=F.RUNS,default=list(F.RUNS));p.add_argument('--self-test',action='store_true');a=p.parse_args()
    lib=gen_bridge()
    # Hash primitive equality and mutation check independent of archive data.
    z=b'Madden';h=HASH_SEED
    for c in z:h=((h^c)*1099511628211)&((1<<64)-1)
    assert h==check(lib,z) and lib.EM_Mix(h)==L.mix(h) and check(lib,z+b'!')!=h
    immediate=M.FOLDER/'Build Output/ReplacementProgressionTrial/Trial55'
    pre=immediate/'Post2026.fra';after=immediate/'AnnualAfter.fra';before_comp=immediate/'Post2026.fra.progression'
    validate_pair(lib,pre,before_comp);validate_pair(lib,after,immediate/'AnnualAfter.fra.progression')
    annual=P.annual(pre,before_comp,after,0,55)
    assert sum(annual['mismatched'].values())==0 and annual['overall_mismatch']==0,annual
    print(f"Hash primitive and immediate annual rollover: {annual['players']} players, {annual['cells']} cells PASS",flush=True)
    if a.self_test:return
    rows=[];detail=[];bindings=[]
    for cal in a.trials:
        r,d,b=run(cal,lib);rows+=r;detail+=d;bindings+=b
    s=summarize(rows);o=OUT/('Trials-'+'-'.join(map(str,a.trials)));o.mkdir(exist_ok=True)
    F.csvout(o/'transition_cells.csv',rows);F.csvout(o/'career_counterfactuals.csv',detail);F.csvout(o/'late_summary.csv',s)
    F.jsonout(o/'integrity.json',dict(bindings=bindings,annual_control=annual,bridge_sha=F.sha(OUT/'EliteMaintenance.dll'),cpp_sha=F.sha(HERE/'elite_maintenance_bridge.cpp')))
    (o/'Elite Maintenance Report.md').write_text(report(s,bindings,annual),encoding='utf-8')
    print('Outputs:',o,flush=True)
if __name__=='__main__':main()
