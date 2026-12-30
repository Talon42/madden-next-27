"""Offline fictional-profile CDF proposal, exact name marginals and no appearance inputs.
Six anonymous latent profiles; no classification of people. No runtime asset staging.
"""
from pathlib import Path
from collections import Counter
import bisect,hashlib,json,math,random,struct,sys
sys.dont_write_bytecode=True
from audit_name_sources import rows,sha
from audit_census_name_coverage import load,FILES,ROOT as CENSUS,norm
from build_name_candidates import require,base_name
HERE=Path(__file__).resolve().parent
DB=HERE/'Build Output'/'Ordered Final'/'StreamedData.db'
OUTPUT=HERE/'Build Output'/'Fictional Profile Research'
PIN='930bf3a18608403e62a5d208b9d067da54a1440d961efe5c167b0ace4361f08f'
G=6
UNIT=1024
ROW=G*UNIT
COMMON=.5
SHRINK=500

def fit(values,counts,alpha,surname=False):
    keys=[norm(base_name(v) if surname else v) for v in values]
    w=Counter(keys); n=len(values)
    prior=[1/G]*G
    known={k for k in w if k in counts}
    known_n=sum(w[k] for k in known)
    j={}
    for k in sorted(known):
        a=counts[k]; total=sum(a)
        q=[(a[g]+SHRINK*prior[g])/(total+SHRINK) for g in range(G)]
        j[k]=[w[k]*((1-alpha)*prior[g]+alpha*q[g]) for g in range(G)]
    for it in range(120):
        cols=[sum(r[g] for r in j.values()) for g in range(G)]
        for k,r in j.items():
            for g in range(G):r[g]*=(known_n/G)/cols[g]
            total=sum(r)
            j[k]=[v*w[k]/total for v in r]
        err=max(abs(sum(r[g] for r in j.values())-known_n/G) for g in range(G))
        if err<1e-9:break
    require(err<1e-7,'IPF convergence failure')
    targets={}
    for k in w:
        if k not in known: targets[k]=[float(UNIT)]*G
        else: targets[k]=[ROW*((1-COMMON)*j[k][g]/w[k]+COMMON/G) for g in range(G)]
    integer=[]
    for k in keys:
        t=targets[k]; a=[math.floor(x) for x in t]
        order=sorted(range(G),key=lambda g:(-(t[g]-a[g]),g))
        for g in order[:ROW-sum(a)]:a[g]+=1
        require(sum(a)==ROW,'Row quantization error')
        integer.append(a)
    col=[sum(a[g] for a in integer) for g in range(G)]
    diff=[x-n*UNIT for x in col]
    # Exact integer transport. Never move an unknown row away from neutral.
    # Transfer one unit per selected known row, choosing smallest squared-error increase.
    while any(diff):
        donor=next(i for i in range(G) if diff[i]>0)
        receiver=next(i for i in range(G) if diff[i]<0)
        count=min(diff[donor],-diff[receiver])
        def cost(i):
            a=integer[i];t=targets[keys[i]]
            return (a[donor]-1-t[donor])**2+(a[receiver]+1-t[receiver])**2-(a[donor]-t[donor])**2-(a[receiver]-t[receiver])**2
        eligible=[i for i,k in enumerate(keys) if k in known and integer[i][donor]>UNIT*COMMON]
        require(len(eligible)>=count,'Integer correction not feasible')
        for i in sorted(eligible,key=lambda i:(cost(i),i))[:count]:
            integer[i][donor]-=1;integer[i][receiver]+=1
        diff[donor]-=count;diff[receiver]+=count
    require(all(sum(x)==ROW and min(x)>0 for x in integer),'Lost marginal or overlap')
    require(all(sum(x[g] for x in integer)==n*UNIT for g in range(G)),'Column mismatch')
    require(all(integer[i]==[UNIT]*G for i,k in enumerate(keys) if k not in known),'Unknown not neutral')
    cdf=[]
    for g in range(G):
        run=0; out=[]
        for a in integer:run+=a[g];out.append(run)
        require(run==n*UNIT and all(b>a for a,b in zip([0]+out[:-1],out)),'CDF invalid')
        cdf.append(out)
    tv=[sum(abs(a[g]/(n*UNIT)-1/n) for a in integer)/2 for g in range(G)]
    return cdf,integer,dict(slots=n,unknown_slots=n-known_n,ipf_iterations=it+1,
                            exact_each_slot_marginal=True,exact_each_profile_mass=True,
                            relative_min=min(min(r) for r in integer)/UNIT,
                            relative_max=max(max(r) for r in integer)/UNIT,max_tv=max(tv))
def draw(bound,entropy,domain):
    # Local stateless, unbiased rejection. No engine RNG read/write.
    limit=(1<<64)-((1<<64)%bound)
    counter=0
    while True:
        h=hashlib.sha256(entropy+domain+struct.pack('<I',counter)).digest()
        r=int.from_bytes(h[:8],'little')
        if r<limit:return r%bound
        counter+=1
def pick(cdf,entropy,domain):
    return bisect.bisect_right(cdf,draw(cdf[-1],entropy,domain))
def sample(first,last,entropy):
    g=draw(G,entropy,b'profile')
    return pick(first[g],entropy,b'first'),pick(last[g],entropy,b'last'),g
def encode(first,last):
    # Standalone research format; not consumed by any released runtime.
    n,m=len(first[0]),len(last[0])
    out=bytearray(b'DNPROF1\0'+struct.pack('<4I',G,UNIT,n,m)+bytes.fromhex(PIN))
    for c in first+last:out+=struct.pack('<'+str(len(c))+'I',*c)
    return bytes(out)
def decode(b):
    require(b[:8]==b'DNPROF1\0','Magic mismatch')
    g,u,n,m=struct.unpack_from('<4I',b,8);require((g,u)==(G,UNIT) and b[24:56].hex()==PIN,'Header mismatch')
    p=56; all_arrays=[]
    for count in [n]*G+[m]*G:
        c=list(struct.unpack_from('<'+str(count)+'I',b,p)); p+=4*count
        require(c[-1]==count*UNIT and all(x<y for x,y in zip([0]+c[:-1],c)),'Invalid decoded CDF')
        all_arrays.append(c)
    require(p==len(b),'Extra bytes'); return all_arrays[:G],all_arrays[G:]
def exact_pair_affinity(wf,wl):
    def moments(w):
        den=len(w)*UNIT*UNIT
        return [[sum(x[g]*x[h] for x in w)/den for h in range(G)] for g in range(G)]
    a,b=moments(wf),moments(wl)
    expected=sum(a[g][h]*b[g][h] for g in range(G) for h in range(G))/(G*G)
    # The full-pair joint differs from independent by an outer-product
    # mixture. Triangle inequality yields a conservative exact TV bound.
    def tv(w,g):return sum(abs(x[g]-UNIT) for x in w)/(2*len(w)*UNIT)
    bound=2*sum(tv(wf,g)*tv(wl,g) for g in range(G))/G
    return dict(shared_profile_expected_affinity=expected,independent_expected_affinity=1.0,
                conservative_full_pair_total_variation_bound=bound)

def package(cdf,first,last):
    # Offline candidate only; immutable fixed-length strings paired to the
    # exact validated DB and existing CDF. No extra native SQL queries.
    names=b''.join(f.encode('ascii').ljust(12,b'\0') for f in first)+b''.join(l.encode('ascii').ljust(14,b'\0') for l in last)
    require(all(len(f.encode('ascii'))<=11 for f in first) and all(len(l.encode('ascii'))<=13 for l in last),'Name overflow')
    out=b'DNPACK1\0'+struct.pack('<3I',len(cdf),len(first),len(last))+bytes.fromhex(PIN)+cdf+names
    offset=52+len(cdf)
    check_f=[out[offset+i*12:offset+(i+1)*12].split(b'\0',1)[0].decode('ascii') for i in range(len(first))]
    offset+=12*len(first)
    check_l=[out[offset+i*14:offset+(i+1)*14].split(b'\0',1)[0].decode('ascii') for i in range(len(last))]
    require(check_f==first and check_l==last and offset+14*len(last)==len(out),'Fixed-width names roundtrip failure')
    require(out[52:52+len(cdf)]==cdf,'Embedded CDF changed')
    return out

def experiment(first,last,wf,wl,valuesf,valuesl):
    # Purely synthetic draft IDs and entropy; no real names/skin identity used.
    sx=Counter();sy=Counter();pg=Counter();sf=0;sl=0;cross=0.0;baseline=0.0
    for i in range(257*1000):
        entropy=struct.pack('<III',i//257,i%257,0x01234567)
        x,y,g=sample(first,last,entropy)
        require(0<=x<len(wf) and 0<=y<len(wl),'Out-of-range draw')
        sx[x]+=1;sy[y]+=1;pg[g]+=1
        # Aggregate compatibility score, not a label or person classification.
        cross+=sum(wf[x][h]*wl[y][h] for h in range(G))/(G*UNIT*UNIT)
        xb=draw(len(wf),entropy,b'basefirst');yb=draw(len(wl),entropy,b'baselast')
        baseline+=sum(wf[xb][h]*wl[yb][h] for h in range(G))/(G*UNIT*UNIT)
        sl+=valuesl[y].endswith((' Jr',' II',' III'))
    n=sum(pg.values())
    def zmax(counter,size):
        mu=n/size;std=math.sqrt(mu*(1-1/size))
        return max(abs(counter[i]-mu)/std for i in range(size))
    # Aggregate only; no per-name profile or real-person outputs.
    return dict(synthetic_prospects=n,profile_counts=dict(pg),first_slot_max_standardized_residual=zmax(sx,len(wf)),
                last_slot_max_standardized_residual=zmax(sy,len(wl)),requested_suffix_share=sl/n,
                mean_fictional_pair_affinity=cross/n,independent_name_affinity=baseline/n,
                note='Affinity 1 is neutral. No claim about real ethnicity or skin. Slots have exact theoretical marginals; finite sample noise expected.')
def main():
    b=DB.read_bytes();require(sha(b)==PIN,'Candidate pin changed')
    first=[r['PFNA'] for r in rows(b,'SPNM',['PFNA','SPSL'])]
    last=[r['PLNA'] for r in rows(b,'DRYR',['PLNA','SPSL'])]
    dbs={k:load(CENSUS/f,p) for k,(f,p) in FILES.items()}
    results={}
    selected=None
    for alpha in [.35,.65,.90]:
        cf,wf,mf=fit(first,dbs['first'],alpha)
        cl,wl,ml=fit(last,dbs['last'],alpha,True)
        results[str(alpha)]={'first':mf,'last':ml,'affinity':experiment(cf,cl,wf,wl,first,last),'exact_pair_effect':exact_pair_affinity(wf,wl)}
        if alpha==.65:selected=encode(cf,cl)
    # Moderate 0.65 dose preselected; 50% common and shrinkage limit divergence.
    a,b=decode(selected)
    require(encode(a,b)==selected,'Binary readback mismatch')
    OUTPUT.mkdir(parents=True,exist_ok=True)
    dst=OUTPUT/'Fictional Profile CDF.bin'
    if dst.exists():require(dst.read_bytes()==selected,'Existing candidate bytes differ')
    else:dst.write_bytes(selected)
    pack=package(selected,first,last)
    packdst=OUTPUT/'Fictional Profile Candidate.pack'
    if packdst.exists():require(packdst.read_bytes()==pack,'Existing candidate pack differs')
    else:packdst.write_bytes(pack)
    report=dict(pack_sha256=sha(pack),pack_bytes=len(pack),approved_baseline=PIN,source_census=FILES,selected_alpha=.65,common_pool_fraction=COMMON,shrinkage=SHRINK,
                profile_count=G,integer_unit=UNIT,exact_slot_marginals=True,data_only_offline=True,
                cdf_sha256=sha(selected),cdf_bytes=len(selected),cases=results,
                notes='No PSKI/PFEx/position or real player information in sampler. Not built into runtime or installed.')
    (OUTPUT/'Offline Proof.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report,indent=2))
if __name__=='__main__':main()
