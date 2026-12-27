"""Read-only native appearance mapping and abstract fictional-profile design proof.
Does not classify names, real people, or write player/game data.
"""
from pathlib import Path
from collections import Counter
import hashlib,json,sys
sys.dont_write_bytecode=True
from audit_name_sources import ROOT,STREAM,rows,sha
from build_name_candidates import require

def ipf_joint(a,b,k):
    # Abstract profile columns only, no demographic or name mapping.
    # An illustrative diagonal preference matrix is balanced to exact
    # row and column shares before common/neutral blending.
    q=[[a[i]*b[j]*(3 if i==j else 1) for j in range(3)] for i in range(3)]
    for iteration in range(200):
        for i in range(3):
            n=sum(q[i]);q[i]=[v*a[i]/n for v in q[i]]
        for j in range(3):
            n=sum(q[i][j] for i in range(3))
            for i in range(3):q[i][j]*=b[j]/n
        err=max(abs(sum(q[i])-a[i]) for i in range(3))
        if err<1e-13:break
    result=[[(1-k)*a[i]*b[j]+k*q[i][j] for j in range(3)] for i in range(3)]
    re=max(abs(sum(result[i])-a[i]) for i in range(3))
    ce=max(abs(sum(result[i][j] for i in range(3))-b[j]) for j in range(3))
    tv=max(.5*sum(abs(result[i][j]/a[i]-b[j]) for j in range(3)) for i in range(3))
    require(re<1e-10 and ce<1e-10 and all(v>0 for x in result for v in x),'Joint margin/support error')
    return dict(max_row_error=re,max_column_error=ce,max_profile_tv=tv,
                minimum_relative_profile_weight=min(result[i][j]/(a[i]*b[j]) for i in range(3) for j in range(3)),
                maximum_relative_profile_weight=max(result[i][j]/(a[i]*b[j]) for i in range(3) for j in range(3)))
def main():
    b=STREAM.read_bytes()
    require(sha(b)=='930bf3a18608403e62a5d208b9d067da54a1440d961efe5c167b0ace4361f08f','Unrecognized test DB pin')
    faces=rows(b,'FCSK',['LIMD','PSKI','PFEx'])
    m={x['PFEx']:x for x in faces}
    require(len(faces)==len(m)==435,'Unexpected face table')
    category_skin={str(i):dict(Counter(x['LIMD'] for x in faces if x['PSKI']==i)) for i in range(8)}
    paths=list(ROOT.rglob('RawScouting.fra'))+[Path(__file__).resolve().parent/'Build Output'/'Native Ordered Final Test'/'DraftGenerated.fra']
    seen=set();banks=[];pins=[];mismatch=0
    for path in paths:
        data=path.read_bytes()
        ps=[v for v in rows(data,'PLAY',['PGID','POID','TGID','PPOS','PSKI','PFEx']) if v['TGID']==1015]
        if len(ps)!=257:continue
        signature=hashlib.sha256(repr(sorted(tuple(v.values()) for v in ps)).encode()).hexdigest()
        if signature in seen:continue
        seen.add(signature)
        counter=Counter()
        for v in ps:
            f=m.get(v['PFEx'])
            if not f or f['PSKI']!=v['PSKI']:mismatch+=1;continue
            counter[f['LIMD']]+=1
        banks.append(counter);pins.append({'path':str(path.relative_to(ROOT)),'sha256':sha(data)})
    require(mismatch==0 and len(banks)==25,'Unexpected bank cohort or FCSK mismatch')
    aggregate=sum(banks,Counter())
    proofs={}
    for strength in [0,.1,.15,.2]:
        each=[ipf_joint([bank[g]/257 for g in range(3)],[1/3]*3,strength) for bank in banks]
        proofs[str(strength)]={field:max(v[field] for v in each) for field in ('max_row_error','max_column_error','max_profile_tv','maximum_relative_profile_weight')}
        proofs[str(strength)]['minimum_relative_profile_weight']=min(v['minimum_relative_profile_weight'] for v in each)
    print(json.dumps(dict(source_db_sha256=sha(b),category_skin=category_skin,face_counts=dict(Counter(x['LIMD'] for x in faces)),
                         unique_native_banks=len(banks),native_prospects=sum(aggregate.values()),appearance_fcs_matches=sum(aggregate.values()),
                         category_counts=dict(aggregate),per_bank_ranges={g:[min(x[g] for x in banks),max(x[g] for x in banks)] for g in range(3)},
                         synthetic_profile_examples=proofs,pins=pins,note='Synthetic profile A/B/C have no name, ethnicity or complexion meaning; matrix is an algebraic demonstration only.'),indent=2))
if __name__=='__main__':main()
