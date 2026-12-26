"""Build and prove isolated prospective arms. No installed files or model cache changes.
Run python -B build_prospective_arms.py [--arms 66 67 68 69].
"""
import argparse,collections as Co,ctypes as C,hashlib,json,os,subprocess
from pathlib import Path
import numpy as np
import career_flows as F
import elite_maintenance as EM
M=F.M;L=F.L;J=F.J;B=F.B
OUT=M.FOLDER/'Build Output/ReplacementProgressionTrial/Prospective Candidates'
PARENT=M.FOLDER/'Build Output/ReplacementProgressionTrial/Trial65'
HERE=Path(__file__).resolve().parent
HEADER_SHA='06519e4ccdb5a97414ca15797af6a1d08a8ee49494aed05737f948de6375aa81'
PARENT_SHA='91ea03fa66d1e0f500a5b779346f744dad290cc75d1caf1cb6cabccfa971127f'
FIT_SHA='5e20b2452f71223ba210d3e1552463df67e6483573d521a3eed66d42572663e1'
BRIDGE_SHA='ca27a142bba6a245b9d0f390fceccb2881c9d83b33e0f822486df31452f81633'
DE_TAPER='        if(calibration==66 && (p.pos==10||p.pos==11) && t==12 && amount>0.) amount*=1.-.75*std::clamp((s.base[t]-74)/14.,0.,1.);'
QB_AGE='''    // Trial67: isolated QB supplemental accuracy aging. No other traits/positions.
    if(calibration==67 && p.pos==0){
        const double rating=std::clamp((p.ovr-84)/8.,0.,1.);
        const double loss=originalWear*rating*std::min(4.0,1.3*std::max(0,p.age-28));
        p.traits[8]=clampRating(p.traits[8]-SR(loss,U(seed,k,year,101)));
    }'''
def checked(path,h):
    assert F.sha(path)==h,(path,F.sha(path))
    return path.read_text(encoding='utf-8')
def build(cal):
    header=checked(PARENT/'ReplacementModel.h',HEADER_SHA);assert F.sha(PARENT/'OfflineModel.dll')==PARENT_SHA
    source=M.FOLDER/'Tools/OfflineModel.cpp';bridge=checked(source,BRIDGE_SHA)
    fit=M.FOLDER/'Source/ReplacementFit.inc';checked(fit,FIT_SHA)
    if cal in (66,68):
        needle='if(amount>0)amount*=std::clamp((100-target[t])/14.,0.,1.);';assert header.count(needle)==1;header=header.replace(needle,needle+'\n'+(DE_TAPER if cal==66 else DE_TAPER.replace('calibration==66','calibration==68 && s.ovr>=90 && s.ovr<=94')))
    else:
        needle='    if(trial46&&p.pos>=5&&p.pos<=9){';assert header.count(needle)==1
        header=header.replace(needle,(QB_AGE if cal==67 else QB_AGE.replace('Trial67:','Trial69:').replace('calibration==67 && p.pos==0','calibration==69 && p.pos==0 && p.age>=30 && p.age<=32 && p.ovr>=90 && p.ovr<=94'))+'\n'+needle)
    # Keep parent calibration values available in every bridge; challenger ID selects isolated branch.
    bridge=bridge.replace('#include "../Source/ReplacementModel.h"','#include "ReplacementModel.h"')
    o=OUT/f'Trial{cal}';o.mkdir(parents=True,exist_ok=True)
    (o/'ReplacementModel.h').write_text(header,encoding='utf-8');(o/'OfflineModel.cpp').write_text(bridge,encoding='utf-8')
    (o/'ReplacementFit.inc').write_bytes(fit.read_bytes())
    vs=Path(os.environ['ProgramFiles(x86)'])/'Microsoft Visual Studio/Installer/vswhere.exe'
    loc=subprocess.check_output([str(vs),'-latest','-products','*','-requires','Microsoft.VisualStudio.Component.VC.Tools.x86.x64','-property','installationPath'],text=True).strip()
    vc=Path(loc)/'VC/Auxiliary/Build/vcvars64.bat'
    cmd=o/'Build.cmd';cmd.write_text('@echo off\ncall "'+str(vc)+'" || exit /b 1\ncl /nologo /std:c++17 /W4 /WX /O2 /MT /EHsc /LD OfflineModel.cpp /link /OUT:OfflineModel.dll\nexit /b %errorlevel%\n',encoding='ascii')
    env=dict(os.environ,TEMP=str(o),TMP=str(o))
    r=subprocess.run([str(cmd)],cwd=o,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,check=False)
    (o/'Build.log').write_text(r.stdout,encoding='utf-8')
    if r.returncode:raise RuntimeError(r.stdout)
    dll=o/'OfflineModel.dll';lib=loadlib(dll)
    manifest=dict(candidate=cal,parent=65,parent_sha256=PARENT_SHA,parent_source_sha256=HEADER_SHA,
        candidate_sha256=F.sha(dll),candidate_source_sha256=F.sha(o/'ReplacementModel.h'),
        bridge_source_sha256=F.sha(o/'OfflineModel.cpp'),parent_bridge_source_sha256=BRIDGE_SHA,fit_sha256=FIT_SHA,
        runtime_only=False,approved_for_live=False,calibration=cal,
        mechanism=({66:'DE positive TAK practice taper, 75% maximum ramp74-88, no performance or aging change',67:'QB supplemental THA aging age>28, slope1.3, cap4, OVR ramp84-92, same stable wear/tag101; no DE aging change',68:'Trial66 identical taper restricted to immutable season-start State.ovr 90-94',69:'Trial67 identical supplemental aging restricted to pre-rollover age29-31 and OVR90-94 (incremented p.age30-32)'})[cal])
    F.jsonout(o/'Manifest.json',manifest)
    print('Compiled',cal,manifest['candidate_sha256'],flush=True)
    return o,lib,manifest
def loadlib(p):
    lib=C.CDLL(str(p));ptr=C.c_void_p;i=C.c_int;q=C.c_uint64
    for nm,params in [('RP_Start',[ptr,ptr,ptr,i,i,q]),('RP_Book',[ptr,ptr,ptr,ptr,ptr,i,i,q,i,i,i]),('RP_AgeCal',[ptr,i,i,q,i,i]),('RP_Age',[ptr,i,i,q,i]),('RP_StateSize',[])]:
        fn=getattr(lib,nm);fn.argtypes=params;fn.restype=i
    assert lib.RP_StateSize()==216
    return lib
def book(lib,a,ss,seed,cal):
    out=a.copy()
    for stage in range(5):
        mask=ss['stage']==stage
        if not mask.any():continue
        aa=np.ascontiguousarray(a[mask]);s2=np.ascontiguousarray(ss[mask]);s2['last']=0;s2['stage']=stage-1
        if 1<=stage<=3:s2['work']-=.15
        z=np.zeros(len(aa));bonus=np.zeros(len(aa),np.int32)
        assert lib.RP_Book(L.ptr(aa),L.ptr(s2),L.ptr(z),L.ptr(z),L.ptr(bonus),len(aa),stage,seed,0,1,cal)==0
        assert np.array_equal(bonus,s2['bonus'])
        out[mask]=aa
    return out[:,9:].copy()
def age(lib,a,y,seed,cal):
    out=a.copy();assert lib.RP_AgeCal(L.ptr(out),len(out),y,seed,1,cal)==0;return out
def start(lib,a,y,seed):
    rows=a.copy();states=np.zeros(len(a),dtype=L.D);learn=np.zeros(len(a))
    assert lib.RP_Start(L.ptr(rows),L.ptr(states),L.ptr(learn),len(rows),y,seed)==0
    return rows,states,learn
def exact(arr,b):return np.array_equal(arr,b)
def prove(cal,lib,manifest,diagnostic,reg,post,meta):
    parent=loadlib(PARENT/'OfflineModel.dll');folder=M.ARCH/F.RUNS[65]
    baseline_count=Co.Counter(); changes=Co.Counter(); outcomes=Co.Counter(); years=[];guard=Co.Counter()
    for y in range(14):
        old=reg[y][0];current=post[y][0];nxt=reg[y+1][0]
        seed,ss=L.ledger(folder/'Progression'/f'Post{2026+y}.fra.progression',y);stmap={int(s['k']):s for s in ss}
        # Every matched club player with an archival ledger, not only the affected position.
        q=[(k,p,stmap[L.key(p,y)]) for k,p in current.items() if F.status(p)=='club' and L.key(p,y) in stmap and stmap[L.key(p,y)]['pos']==p['PPOS']]
        st=np.asarray([s for k,p,s in q],dtype=L.D).copy()
        a=np.asarray([[p['PGID'],p['POID'],p['TGID'],p['PPOS'],s['age'],s['exp'],s['ovr'],0,p['depth'],*s['base']] for k,p,s in q],np.int32)
        raw=np.asarray([EM.base_record(p) for k,p,s in q],np.int32)
        native=book(parent,a,st,seed,65);same=book(lib,a,st,seed,65)
        assert exact(native,same) and exact(native,np.clip(st['base']+st['last'],0,99))
        cf=book(lib,a,st,seed,cal)
        expected=EM.candidate_book(diagnostic,a,st,seed,67) if cal in (66,68) else native
        if cal==68:
            outside=(st['ovr']<90)|(st['ovr']>94);expected[outside]=native[outside]
        assert exact(cf,expected)
        d=cf-native
        assert np.all(d[~np.isin(a[:,3],[10,11])]==0) and np.all(d[:,[i for i in range(19) if i!=12]]==0) and np.all(d<=0)
        # Annual using both candidates must preserve all baseline cal65 traits exactly.
        pa=age(parent,raw,y,seed,65);ca=age(lib,raw,y,seed,65);assert exact(pa,ca)
        ag=age(lib,raw,y,seed,cal)
        ex=EM.apply_age(diagnostic,raw,y,seed,2) if cal in (67,69) else pa
        if cal in (67,69):ex[raw[:,3]!=0]=pa[raw[:,3]!=0]
        if cal==69:
            outside=(raw[:,4]<29)|(raw[:,4]>31)|(raw[:,6]<90)|(raw[:,6]>94);ex[outside]=pa[outside]
        assert exact(ex,ag)
        ad=ag[:,9:]-pa[:,9:]
        assert np.all(ad[raw[:,3]!=0]==0) and np.all(ad[:,[i for i in range(19) if i!=8]]==0) and np.all(ad<=0)
        # RP_Start output trait state and learning bits independent of challenger.
        regrows=np.asarray([EM.base_record(z) for z in old.values() if F.status(z)=='club'],np.int32)
        pstart=start(parent,regrows,y,seed);cstart=start(lib,regrows,y,seed)
        assert all(exact(x,z) for x,z in zip(pstart,cstart))
        baseline_count.update(rows=len(q),book_cells=int(native.size),age_cells=int(ad.size),start_rows=len(regrows),start_cells=int(regrows[:,9:].size))
        changes.update(book_cells=int((d!=0).sum()),book_rows=int(np.any(d!=0,axis=1).sum()),age_cells=int((ad!=0).sum()),age_rows=int(np.any(ad!=0,axis=1).sum()))
        index={k:i for i,(k,p,s) in enumerate(q)}
        year_counts=Co.Counter()
        if y<9:continue # starting years 2035–39
        for k,z in old.items():
            if F.status(z)!='club':continue
            g=F.group(z); band=z['POVR'];page=z['PAGE']
            primary=(cal in (66,68) and g=='DE' and 90<=band<95 and page<29) or (cal in (67,69) and g=='QB' and 90<=band<95 and 29<=page<32)
            guardcase=(cal in (66,68) and g=='DE' and band>=95 and page<29) or (cal in (67,69) and g=='QB' and band>=95 and 29<=page<32)
            if not (primary or guardcase):continue
            v=nxt.get(k);p=current.get(k);i=index.get(k)
            samepos=F.status(v)=='club' and F.group(v)==g
            observed=v['POVR'] if samepos else -1
            value=observed
            if i is not None and samepos and p['PPOS']==v['PPOS'] and F.group(p)==g:
                r=raw[i:i+1].copy();target=r.copy()
                if cal in (66,68):
                    target[:,9:]=np.clip(r[:,9:]+d[i:i+1],0,99)
                    target[:,6]=EM.shift(r,r[:,9:],np.array([p['PTGH']]),r[:,6],target[:,9:]-r[:,9:])
                    changed=age(lib,target,y,seed,cal)[:,9:]-pa[i:i+1,9:]
                else:changed=ad[i:i+1]
                nv=np.array([EM.base_record(v)],np.int32)
                value=int(EM.shift(nv,nv[:,9:],np.array([v['PTGH']]),nv[:,6],changed)[0])
            if primary:
                t=95 if cal in (66,68) else 90;year_counts.update(eligible_n=1,parent_success=int(observed>=t),candidate_success=int(value>=t))
            if guardcase:guard.update(eligible_n=1,parent_95=int(observed>=95),candidate_95=int(value>=95),parent_90=int(observed>=90),candidate_90=int(value>=90))
        outcomes.update(year_counts);years.append(dict(year=2026+y,**year_counts))
    # Independent verified historical outcome aligns exactly to previous approved sensitivity.
    n=outcomes['eligible_n'];parent_n=outcomes['parent_success'];candidate_n=outcomes['candidate_success']
    expected=(21,11,8) if cal==66 else (5,5,3)
    if cal in (66,67):assert (n,parent_n,candidate_n)==expected,(n,parent_n,candidate_n)
    else:assert (n,parent_n)==((21,11) if cal==68 else (5,5)),(n,parent_n)
    effect=100*(candidate_n-parent_n)/n
    proof=dict(parent_sha256=manifest['parent_sha256'],candidate_sha256=manifest['candidate_sha256'],primary_transition='DE_90-94_club_to_95plus_age_lt29' if cal in (66,68) else 'QB_90-94_club_retained_age29-31',
        eligible_n=n,parent_success=parent_n,candidate_success=candidate_n,parent_rate_pct=100*parent_n/n,candidate_rate_pct=100*candidate_n/n,measured_effect_pp=effect,
        measured_actual_matched_compiled_result=True,unaffected_positions_verified=True,all_other_positions_match=True,
        affected_positions=['LE','RE'] if cal in (66,68) else ['QB'],baseline_mismatches=0,diagnostic_mechanism_mismatches=0,baseline_checks=dict(baseline_count),changed_cells=dict(changes),guard_95plus=dict(guard),years=years,
        scope='Trial65 actual matched fixed inputs; late 2035–39 beginning transitions; no prospective roster or market prediction',
        installed=False,direct_screen_pass=effect<=(-4 if cal in (66,68) else -20),boundary_semantics=manifest['mechanism'])
    assert changes['book_cells']>0 if cal in (66,68) else changes['age_cells']>0
    return proof
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--arms',nargs='+',type=int,choices=(66,67,68,69),default=[68,69]);a=parser.parse_args()
    diagnostic=EM.gen_bridge()
    _,reg,post,meta=F.load(65)
    for cal in a.arms:
        o,lib,manifest=build(cal)
        proof=prove(cal,lib,manifest,diagnostic,reg,post,meta)
        F.jsonout(o/'Evidence.json',proof)
        print('DIRECT_PASS' if proof['direct_screen_pass'] else 'DIRECT_FAIL',cal,'eligible=',proof['eligible_n'],'successes=',proof['parent_success'],proof['candidate_success'],'effect_pp=',proof['measured_effect_pp'],'candidate_sha256=',manifest['candidate_sha256'],flush=True)
if __name__=='__main__':main()
