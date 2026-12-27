"""Build isolated name-list candidates only; no game or canonical DB writes."""
from __future__ import annotations
from pathlib import Path
import argparse, collections, csv, hashlib, json, re, sys
sys.dont_write_bytecode=True
from audit_name_sources import STREAM,NCAA,ROOT,sha,source,expand,rows,tab,directory,read_table,counts

PINS={
'stream':'c50077a833eaea9e4b67e0fdcbc2c27003c3235939481facbfbe03726d87f59a',
'first':'46a6f939a918302c21cc4f180ee18f1d7028580b8a5e3755c12e501c5f1cb72a',
'last':'51e8170b3108a7c75647e2f9e984929a325b7d78977a8ec44bfe0d6307130f20',
'full':'f0c9a1b79882a10848a803b7f9f357bc229287153a6b35b482f68fd04af8f299',
}
OUTPUT=Path(__file__).resolve().parent/'Build Output'
def require(ok,msg):
    if not ok: raise ValueError(msg)
def bounded_sample(values,n):
    # Deterministic stratified systematic apportionment over exact spellings.
    # Each count is rounded within one slot; original proportions retained.
    weighted=collections.Counter(values)
    cumulative=[]
    total=0
    for name,count in sorted(weighted.items()):
        total+=count
        cumulative.append((total,name))
    result=[]; i=0
    for j in range(n):
        mark=((2*j+1)*total)//(2*n)
        while cumulative[i][0]<=mark: i+=1
        result.append(cumulative[i][1])
    return result
SUFFIX_RE=re.compile(r"\s+(Jr\.?|Sr\.?|II|III|IV|V)$",re.I)
def suffix(name):
    m=SUFFIX_RE.search(name)
    return m.group(1).rstrip('.').upper() if m else None
def base_name(name):
    return SUFFIX_RE.sub('',name)
def suffix_variants(values):
    # Read active modern defaults only (32 teams + FA), NOT historic templates.
    paths=sorted((ROOT/'Database').glob('TEAMS.*.PLAY.csv'))
    require(len(paths)==33,'Expected 32 default teams and FA')
    modern=[]
    pins={}
    for path in paths:
        pins[path.name]=sha(path.read_bytes())
        with path.open(encoding='utf-8-sig',newline='') as f:
            modern.extend(row['PLNA'].strip() for row in csv.DictReader(f))
    require(len(modern)==2381,'Modern roster cohort differs')
    empirical=collections.Counter(suffix(v) for v in modern if suffix(v))
    existing=collections.Counter(suffix(v) for v in values if suffix(v))
    originally_present=set(values)
    output=values[:]
    replaced=set()
    targets={}
    for label in ('Jr','II','III'):
        k=label.upper()
        target=(len(values)*empirical[k]+len(modern)//2)//len(modern)
        need=max(0,target-existing[k])
        eligible=[i for i,v in enumerate(values)
                  if i not in replaced and not suffix(v)
                  and len((v+' '+label).encode('ascii'))<=13
                  and v+' '+label not in originally_present]
        require(len(eligible)>=need,f'Insufficient eligible slots for {label}')
        eligible.sort(key=lambda i:hashlib.sha256(f'DraftNameSuffix:v1:{label}:{i}:{values[i]}'.encode('ascii')).digest())
        for i in eligible[:need]:
            output[i]=values[i]+' '+label
            replaced.add(i)
        targets[label]={'modern_rows':empirical[k],'target_rows':target,'existing_source':existing[k],
                        'converted':need,'eligible_at_selection':len(eligible)}
    require(collections.Counter(map(base_name,output))==collections.Counter(map(base_name,values)),'Base-name frequency changed')
    require(all(output[i]==v for i,v in enumerate(values) if suffix(v)),'Existing suffix was modified')
    require(all(len(v.encode('ascii'))<=13 for v in output),'Surname truncation')
    observed=collections.Counter(suffix(v) for v in output if suffix(v))
    require(all(observed[k.upper()]==v['target_rows'] for k,v in targets.items()),'Target count mismatch')
    return output,dict(modern_total=len(modern),modern_roster_sha256=pins,modern_suffix_counts=dict(empirical),
                       source_suffix_counts=dict(existing),output_suffix_counts=dict(observed),
                       targets=targets,converted_rows=len(replaced),base_frequency_exact=True,
                       selected_method='stable SHA256 ranking of eligible weighted source occurrences; no new preexisting variant, no truncation, no double suffix')

def witness(values,threshold):
    low=set(values[:threshold])
    high=[(i,v) for i,v in enumerate(values[threshold:],threshold) if v not in low]
    return {'threshold':threshold,'exclusive_rows':len(high),'distinct_exclusive_names':len(set(v for _,v in high)),'witnesses':[dict(slot=i,name=v) for i,v in high[:16]],'probability':len(high)/len(values)}
def verify(base,candidate,first,last,width):
    expected={'SPNM':('PFNA',first),'DRYR':('PLNA',last)}
    unrelated=0; native={}
    for (k,a,b),(nk,c,d) in zip(directory(base)[1],directory(candidate)[1],strict=True):
        require(k==nk,'Table order changed')
        old=read_table(base,a,b); new=read_table(candidate,c,d)
        if k not in expected:
            require(base[a+4:b]==candidate[c+4:d],f'Unexpected bytes in {k}')
            unrelated+=1
            continue
        field,values=expected[k]
        decoded=rows(candidate,k,[field,'SPSL'])
        require(decoded==[{field:v,'SPSL':i} for i,v in enumerate(values)],f'{k} slot data mismatch')
        require(new.size==old.size==16 and new.cap==new.used==len(values),'Capacity mismatch')
        require(new.fields=={**old.fields,'SPSL':(3,old.fields['SPSL'][1],width)},'Unexpected schema deviation')
        native[k]={'rows':len(values),'row_bytes':16,'key_width':width,'frequency':counts(values),
                   'boundary_slots':{str(i):values[i] for i in sorted({0,2047,2048,32767,32768,len(values)-1}) if i<len(values)},
                   'high_witnesses':[witness(values,t) for t in [2048,32768] if t<len(values)]}
    return {'native':native,'unrelated_tables_byte_exact':unrelated}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--write-isolated',action='store_true',help='write only to feature Build Output')
    args=p.parse_args()
    base=STREAM.read_bytes()
    first,fmeta=source(NCAA/'RCFN.csv','SPFN'); last,lmeta=source(NCAA/'RCLN.csv','SPLN')
    require(sha(base)==PINS['stream'],'Unrecognized game DB; no candidate built')
    require(fmeta['sha256']==PINS['first'] and lmeta['sha256']==PINS['last'],'Source CSV pins changed')
    suffix_names,suffix_meta=suffix_variants(last)
    receipt={'suffix_generation':suffix_meta,'source_pins':PINS,'source_sizes':[len(first),len(last)],'source_text_normalization':'trim only','native_execution':'not performed','candidate_files':{}}
    for label,f,l,w in [('Boundary 2048',bounded_sample(first,2048),bounded_sample(last,2048),11),('Full Weighted',first,last,16),('Full Weighted Suffix',first,suffix_names,16),('Ordered Final',sorted(first),sorted(suffix_names),16)]:
        if label=='Ordered Final':
            require(collections.Counter(f)==collections.Counter(first) and collections.Counter(l)==collections.Counter(suffix_names),'Ordering changed source probabilities')
        c,_=expand(base,'SPNM','PFNA',f,w); c,_=expand(c,'DRYR','PLNA',l,w)
        v=verify(base,c,f,l,w); digest=sha(c)
        if label=='Full Weighted': require(digest==PINS['full'],'Full candidate differs from verified structural proof')
        path=OUTPUT/label/'StreamedData.db'
        require(path.resolve().is_relative_to(OUTPUT.resolve()),'Unexpected output path')
        if args.write_isolated:
            path.parent.mkdir(parents=True,exist_ok=True)
            if path.exists(): require(path.read_bytes()==c,'Existing candidate differs')
            else: path.write_bytes(c)
            require(sha(path.read_bytes())==digest,'Output readback failed')
        receipt['candidate_files'][label]={'path':str(path),'sha256':digest,'bytes':len(c),**v}
    require(sha(STREAM.read_bytes())==PINS['stream'],'Game DB changed concurrently')
    if args.write_isolated:
        (OUTPUT/'Candidate Receipt.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(receipt,indent=2))
if __name__=='__main__': main()
