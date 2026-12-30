"""Read-only aggregate Census coverage and overlapping fictional-pool math.
No real-person prediction, portrait or skin-tone linkage, or data modification.
Outputs aggregate diagnostics only; never a per-name race/ethnicity label.
"""
from pathlib import Path
from zipfile import ZipFile
import xml.etree.ElementTree as ET
import collections, json, re, math, sys
sys.dont_write_bytecode=True
from audit_name_sources import source,NCAA,sha
from build_name_candidates import base_name,require
ROOT=Path(__file__).resolve().parent/'Build Output'/'Census Research'
FILES={
 'first':('Names2020_FirstNames_RaceHispanic.xlsx','881e092953c2eac345c4d4adea8df14fab2c892c1046231e2d9be3cd23850033'),
 'last':('Names2020_LastNames_RaceHispanic.xlsx','2e773c7edd934bb340b09be46e5d991b74a65cd63f547c94f80b6e233db462b3')
}
NS={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
def norm(v):return re.sub('[^A-Z]','',v.upper())
def load(path,pin):
    require(sha(path.read_bytes())==pin,'Unrecognized Census workbook')
    result={}; sums=[0]*6
    with ZipFile(path) as z:
        ss=[''.join(t.text or '' for t in x.findall('.//m:t',NS)) for x in ET.fromstring(z.read('xl/sharedStrings.xml'))]
        with z.open('xl/worksheets/sheet1.xml') as f:
            for event,row in ET.iterparse(f,events=['end']):
                if not row.tag.endswith('}row'): continue
                vals={}
                for c in row:
                    v=c.find('m:v',NS)
                    if v is None: continue
                    val=v.text
                    if c.get('t')=='s':val=ss[int(val)]
                    vals[re.match(r'[A-Z]+',c.get('r')).group()]=val
                if vals.get('B','').isdigit():
                    name=vals['A']; count=int(vals['C'])
                    cats=tuple(int(vals[k]) for k in 'FGHIJK')
                    require(name not in result and all(n>=0 for n in cats) and sum(cats)==count,'Unexpected Census row')
                    result[name]=cats
                row.clear()
    return result
def coverage(values,db):
    n=len(values)
    c=collections.Counter(values)
    strict={v for v in c if v.upper() in db}
    matched={v for v in c if norm(v) in db}
    byname=collections.Counter(norm(v) for v in values)
    weights={k:nj/n for k,nj in byname.items()}
    known=sum(weights[k] for k in weights if k in db)
    weighted_mix=[0.0]*6
    for k,p in weights.items():
        if k in db:
            a=db[k]; total=sum(a)
            for g,x in enumerate(a): weighted_mix[g]+=p*x/total
    return dict(rows=n,unique_exact=len(c),strict_rows=sum(c[v] for v in strict),strict_unique=len(strict),
                normalized_rows=sum(c[v] for v in matched),normalized_unique=len(matched),
                normalized_coverage=known,neutral_unknown_rows=n-sum(c[v] for v in matched)),weights,[v/known for v in weighted_mix]
def example_marginal_preserving(weights,db,pi,minority_weight=.35,prior_strength=500):
    # All category shares are positive. Unknown names retain neutral pi exactly.
    # Split fictional category/name joint weights by iterative proportional fitting.
    names=list(weights)
    p=[weights[n] for n in names]
    known=[i for i,n in enumerate(names) if n in db]
    unknown=1-sum(p[i] for i in known)
    # Row targets match the existing NCAA probabilities; column targets
    # are chosen synthetic shares, NOT inferred population race totals.
    J=[]
    for i in known:
        a=db[names[i]]; total=sum(a)
        q=[(a[g]+prior_strength*pi[g])/(total+prior_strength) for g in range(6)]
        J.append([p[i]*((1-minority_weight)*pi[g]+minority_weight*q[g]) for g in range(6)])
    for step in range(1000):
        col=[sum(row[g] for row in J) for g in range(6)]
        for row in J:
            for g in range(6):row[g]*=(1-unknown)*pi[g]/col[g]
        for i,row in zip(known,J,strict=True):
            s=sum(row)
            for g in range(6):row[g]*=p[i]/s
        err=max(abs(sum(row[g] for row in J)-(1-unknown)*pi[g]) for g in range(6))
        if err<1e-13:break
    # Shared unknown rows are analytically neutral. Blend another 50% pure
    # NCAA pool AFTER fitting; this retains both marginals and bounds overlap.
    J=[[.5*row[g]+.5*p[i]*pi[g] for g in range(6)] for i,row in zip(known,J,strict=True)]
    rowerr=max(abs(sum(row)-p[i]) for i,row in zip(known,J,strict=True))
    colerr=max(abs(sum(row[g] for row in J)+unknown*pi[g]-pi[g]) for g in range(6))
    ratios=[row[g]/(p[i]*pi[g]) for i,row in zip(known,J,strict=True) for g in range(6)]
    tv=max(.5*sum(abs(row[g]/pi[g]-p[i]) for i,row in zip(known,J,strict=True)) for g in range(6))
    require(rowerr<1e-12 and colerr<1e-11 and min(ratios)>=.5,'Marginal or overlap check failed')
    return dict(iterations=step+1,unknown_neutral_weight=unknown,max_name_marginal_error=rowerr,
                max_background_marginal_error=colerr,relative_probability_floor=min(ratios),
                relative_probability_max=max(ratios),max_total_variation_from_common_pool=tv)
def main():
    datasets={k:load(ROOT/f,pin) for k,(f,pin) in FILES.items()}
    first,_=source(NCAA/'RCFN.csv','SPFN'); last,_=source(NCAA/'RCLN.csv','SPLN')
    inputs={'first':first,'last':[base_name(v) for v in last]}
    cov={}; measured={}
    for k,values in inputs.items():
        c,weights,mix=coverage(values,datasets[k]); c['census_names']=len(datasets[k])
        cov[k]=c;measured[k]=(weights,mix)
    # Illustrative fictional pool proportions are deliberately chosen equal
    # for mathematical stress test, not estimated from people or Madden skins.
    pi=[1/6]*6
    proof={k:example_marginal_preserving(measured[k][0],datasets[k],pi) for k in inputs}
    print(json.dumps({'sources':FILES,'coverage':cov,'proof':proof,
                      'unrelated_candidate_files':'not written','note':'Coverage follows Census normalization. Synthetic pool math is a hypothetical population-level demonstration; no individual classification or skin linkage.'},indent=2))
if __name__=='__main__':main()
