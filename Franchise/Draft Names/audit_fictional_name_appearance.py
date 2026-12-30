"""Aggregate historical FICTIONAL generated-name/appearance audit.
Never reads modern real-player records, outputs no names or group labels per name.
"""
from pathlib import Path
from collections import Counter,defaultdict
import hashlib,json,math,random,re,sys
sys.dont_write_bytecode=True
from audit_name_sources import ROOT,rows,source,NCAA,sha
from build_name_candidates import require,base_name
HERE=Path(__file__).resolve().parent
STOCK=HERE/'Build Output'/'Native Ordered Final Test'/'Original StreamedData.db'
PIN='c50077a833eaea9e4b67e0fdcbc2c27003c3235939481facbfbe03726d87f59a'
def spelling(s):return base_name(s).upper()
def ci(values):
    rng=random.Random(20261226)
    m=len(values)
    boot=sorted(sum(rng.choice(values) for _ in range(m))/m for _ in range(10000))
    return [boot[250],boot[9749]]
def main():
    b=STOCK.read_bytes();require(sha(b)==PIN,'Stock native DB pin changed')
    fcs={x['PFEx']:x for x in rows(b,'FCSK',['LIMD','PSKI','PFEx'])}
    p0={}
    for key,field in [('SPNM','PFNA'),('DRYR','PLNA')]:
        c=Counter(spelling(x[field]) for x in rows(b,key,[field]))
        p0[field]={n:v/sum(c.values()) for n,v in c.items()}
    banks=[];seen=set()
    for path in sorted(ROOT.rglob('RawScouting.fra')):
        data=path.read_bytes()
        ps=[v for v in rows(data,'PLAY',['PGID','POID','TGID','PFNA','PLNA','PSKI','PFEx']) if v['TGID']==1015]
        if len(ps)!=257:continue
        sig=hashlib.sha256(repr(sorted(tuple(x.values()) for x in ps)).encode()).hexdigest()
        if sig in seen:continue
        seen.add(sig)
        draft=rows(data,'DRPL',['PGID'])
        require(len(draft)==len(ps) and {r['PGID'] for r in draft}=={r['PGID'] for r in ps},'Non-fictional draft bank')
        group=re.sub(r' (Candidate|Parent)$','',path.parent.name)
        for v in ps:require(v['PFEx'] in fcs and fcs[v['PFEx']]['PSKI']==v['PSKI'],'Appearance mismatch')
        banks.append((group,[(fcs[v['PFEx']]['LIMD'],spelling(v['PFNA']),spelling(v['PLNA'])) for v in ps]))
    groups=sorted({a for a,_ in banks})
    require(len(banks)==24 and len(groups)==12,'Historical bank set changed')
    first,_=source(NCAA/'RCFN.csv','SPFN');last,_=source(NCAA/'RCLN.csv','SPLN')
    report=dict(banks=len(banks),paired_holdout_groups=len(groups),native_prospects=sum(len(x) for _,x in banks),fields={})
    for j,(field,source_names) in enumerate([('PFNA',first),('PLNA',last)],1):
        ncaa=Counter(map(spelling,source_names)); coverage={}
        hist=defaultdict(Counter);bank_hits=defaultdict(Counter)
        for g,ps in banks:
            for c in range(3):
                found=Counter(row[j] for row in ps if row[0]==c)
                hist[c].update(found)
                bank_hits[c].update(found.keys())
        for c in range(3):
            obs=hist[c];repeat={n for n,v in bank_hits[c].items() if v>=2}
            covered=sum(ncaa[n] for n in obs)
            repeated=sum(ncaa[n] for n in repeat)
            coverage[str(c)]={'historic_fictional_draws':sum(obs.values()),'distinct_spellings':len(obs),
                              'seen_in_two_banks':len(repeat),'ncaa_slots_any_match':covered,
                              'ncaa_slots_repeated_match':repeated,'weighted_any_share':covered/len(source_names),
                              'weighted_repeated_share':repeated/len(source_names)}
        # Hold out both parent/candidate banks from same original scenario.
        # Native source baseline plus training pool for any name not in source.
        fold_scores={str(t):[] for t in [200,1000,5000]}
        holdout_missing=0; total_holdout=0
        for test in groups:
            train=[x for g,ps in banks if g!=test for x in ps]
            hh=[x for g,ps in banks if g==test for x in ps]
            global_counts=Counter(x[j] for x in train); by={c:Counter(x[j] for x in train if x[0]==c) for c in range(3)}
            # Shared empirical fallback for unknown stock names; no selective
            # classification of them. Neutral prior p0 has locked true weights.
            N=len(train)
            totals={c:sum(by[c].values()) for c in range(3)}
            gains={t:[] for t in [200,1000,5000]}
            for row in hh:
                c,n=row[0],row[j];total_holdout+=1
                if n not in p0[field]:holdout_missing+=1
                common=(global_counts[n]+1000*p0[field].get(n,0))/(N+1000)
                if common<=0:continue
                for t in gains:
                    conditional=(by[c][n]+t*common)/(totals[c]+t)
                    # 50% shared common pool; use independent baseline otherwise.
                    p=.5*common+.5*conditional
                    gains[t].append(math.log(p/common))
            for t in gains:fold_scores[str(t)].append(sum(gains[t])/len(gains[t]))
        validation={t:{'mean_log_gain_nats':sum(v)/len(v),'bootstrap_95_ci':ci(v),
                        'positive_holdout_groups':sum(z>0 for z in v)}
                    for t,v in fold_scores.items()}
        report['fields'][field]={'coverage':coverage,'heldout_draws':total_holdout,'heldout_not_in_stock_pool':holdout_missing,
                                 'validation':validation}
    print(json.dumps(report,indent=2))
if __name__=='__main__':main()
