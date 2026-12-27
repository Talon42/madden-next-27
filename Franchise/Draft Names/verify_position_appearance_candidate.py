"""Read-only exhaustive native weight and class variation test of isolated appearance candidate."""
from pathlib import Path
from collections import Counter
import bisect,json,math,random,sys
sys.dont_write_bytecode=True
from audit_name_sources import ROOT,rows,sha
from build_name_candidates import require
from build_position_appearance_candidate import GROUP,LABEL,OUT,PIN
BASE=Path(__file__).resolve().parent/'Build Output'/'Ordered Final'/'StreamedData.db'
CAND=OUT/'StreamedData.db'
def pct(x,q):return x[min(len(x)-1,int(q*(len(x)-1)))]
def main():
    report=json.loads((OUT/'Candidate Receipt.json').read_text())
    before=BASE.read_bytes();after=CAND.read_bytes()
    require(sha(before)==PIN and sha(after)==report['candidate_sha256'],'Candidate pin mismatch')
    fcs=rows(after,'FCSK',['PSKI','LIMD','PFEx']);skin={r['PSKI']:r['LIMD'] for r in fcs}
    require(rows(before,'SPNM',['PFNA','SPSL'])==rows(after,'SPNM',['PFNA','SPSL']) and rows(before,'DRYR',['PLNA','SPSL'])==rows(after,'DRYR',['PLNA','SPSL']),'Name tables changed')
    s=rows(after,'SPAD',['SPAA','SPAM','SPAI','PDRP','SPAP','SAOR'])
    lookup={}
    for g in range(17):
        if g==2:continue
        rr=sorted([r for r in s if r['SPAI']==2 and r['PDRP']==g],key=lambda r:r['SAOR'])
        cumulative=[];total=0
        for r in rr:total+=r['SPAP'];cumulative.append(total)
        require(total==10000 and len(rr)==8,'Weight normalization')
        got=Counter(rr[bisect.bisect_left(cumulative,roll)]['SPAA'] for roll in range(1,10001))
        require(got=={r['SPAA']:r['SPAP'] for r in rr} and all(got[i]>0 for i in range(8)),'Exact weighted draw mismatch')
        lookup[g]=(cumulative,rr)
    # Use actual draft quota distribution from latest exact bank. Prior 25
    # classes had same 257 quota with paired sides. Model ordinary independent
    # random draws, not deterministic appearance quota or live franchise.
    f=Path(__file__).resolve().parent/'Build Output'/'Native Ordered Final Test'/'DraftGenerated.fra'
    draft=[r for r in rows(f.read_bytes(),'PLAY',['TGID','PPOS']) if r['TGID']==1015]
    counts=Counter(GROUP[r['PPOS']] for r in draft)
    require(sum(counts.values())==257 and 2 not in counts,'Unexpected native draft quota')
    rng=random.Random(2718);trials=10000
    per_position={g:[[],[],[]] for g in counts};overall=[[],[],[]]
    for _ in range(trials):
        allc=Counter()
        for g,n in counts.items():
            cumulative,rr=lookup[g];c=Counter()
            for i in range(n):
                r=rr[bisect.bisect_left(cumulative,rng.randint(1,10000))]
                c[skin[r['SPAA']]]+=1
            allc.update(c)
            for cat in range(3):per_position[g][cat].append(c[cat])
        for cat in range(3):overall[cat].append(allc[cat])
    def pack(a):
        a=sorted(a)
        return {'mean':sum(a)/len(a),'central90':[pct(a,.05),pct(a,.95)],'central95':[pct(a,.025),pct(a,.975)]}
    stats={LABEL[g]:{'draft_size':counts[g],'LMD_counts':[pack(a) for a in z]} for g,z in per_position.items()}
    out=dict(exhaustive_native_weight_draws=16*10000,each_group_exact=True,all_name_rows_unchanged=True,offline_trials=trials,per_position=stats,overall={'size':257,'LMD_counts':[pack(a) for a in overall]},
             note='Statistical illustration only. No actual game launch or native RNG trace.')
    (OUT/'Static Distribution Verification.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(out,indent=2))
if __name__=='__main__':main()
