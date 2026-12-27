"""Isolated data-only drafting appearance recipe. No names, real-person labels or game writes."""
from pathlib import Path
from collections import Counter
import csv,hashlib,json,math,struct,sys
sys.dont_write_bytecode=True
from audit_name_sources import ROOT,STREAM,rows,tab,directory,read_table,free_chain,crc,sha
from build_name_candidates import require
sys.path.insert(0,str(ROOT/'Rosters'))
from db_reader import archive_layout
HERE=Path(__file__).resolve().parent
DB=HERE/'Build Output'/'Ordered Final'/'StreamedData.db'
OUT=HERE/'Build Output'/'Position Appearance Research'
GAME=ROOT.parent/'MaddenNext27'/'data0'
PIN='930bf3a18608403e62a5d208b9d067da54a1440d961efe5c167b0ace4361f08f'
TPIN='9d0835c2b645f4d206ec7a2867915429e9093f7172b908afd2cc9491f07ba5be'
GROUP=[0,1,2,3,4,5,6,7,6,5,8,8,9,10,11,10,12,13,14,15,16]
LABEL=['QB','HB','FB','WR','TE','OT','OG','C','DE','DT','OLB','MLB','CB','FS','SS','K','P']
COLS=['SPAA','SPAI','SPAM','SPAP','PDRP','SAOR']
def group_counts(players,skin):
    counts={g:Counter() for g in range(17)}
    for r in players:counts[GROUP[r['PPOS']]][skin[r['PSKI']]]+=1
    return counts
def freq(c):
    n=sum(c.values())
    return [c[i]/n if n else 0 for i in range(3)]
def hamilton(probs,n):
    x=[p*n for p in probs];w=[math.floor(v) for v in x]
    for i in sorted(range(len(x)),key=lambda j:(-(x[j]-w[j]),j))[:n-sum(w)]:w[i]+=1
    require(sum(w)==n and min(w)>0,'Invalid probability weight')
    return w
def main():
    source=DB.read_bytes(); require(sha(source)==PIN and sha(STREAM.read_bytes())==PIN,'Unrecognized accepted name baseline')
    templ=(GAME/'DB_TEMPLATES.dat').read_bytes();require(sha(templ)==TPIN,'Modern roster pin mismatch')
    _,ent=archive_layout(templ);_,at,n=ent[5]
    roster=[r for r in rows(templ[at:at+n],'PLAY',['TGID','PPOS','PSKI','PFEx','PAGE']) if 1<=r['TGID']<=32 or r['TGID']==1009]
    require(len(roster)==2381,'Modern default cohort mismatch')
    fcs=rows(source,'FCSK',['LIMD','PSKI','PFEx']);faces={x['PFEx']:x for x in fcs};skin={x['PSKI']:x['LIMD'] for x in fcs}
    require(len(faces)==435 and all(r['PFEx'] in faces and faces[r['PFEx']]['PSKI']==r['PSKI'] for r in roster),'Modern appearance mismatch')
    # Direct native recipes use PDRP; skin is SPAI2, singleton bins.
    sp=rows(source,'SPAD',COLS);t=tab(source,'SPAD')
    require(t.cap==t.used==len(sp) and t.size==8 and not free_chain(source,t,'SPAD'),'Unexpected source SPAD layout')
    require(len({r['SAOR'] for r in sp})==len(sp),'Duplicate SPAD order key')
    ai=rows(source,'SPAI',['SPAI','SPAG','SPAY']); require(next(r for r in ai if r['SPAI']==2)=={'SPAI':2,'SPAG':15,'SPAY':0},'Skin recipe metadata changed')
    dep=[r['SPAI'] for r in ai if r['SPAY']==1];require(dep==[26,27,73,77,78],'Unexpected skin-dependent modules')
    ss=rows(source,'SPAS',['SPAI','PSKI','SPAA','SPAM','SPAP'])
    require(all(any(r['SPAI']==i and r['PSKI']==k for r in ss) for i in dep for k in range(8)),'Missing appearance recipe')
    require(all(k in faces and faces[k]['PSKI']==r['PSKI'] for r in ss if r['SPAI']==73 for k in range(r['SPAA'],r['SPAM']+1)),'Invalid native skin/face combination')
    # Actual native generated bank data only, position/appearance fields (no names).
    banks=[];seen=set()
    paths=list(ROOT.rglob('RawScouting.fra'))+[HERE/'Build Output'/'Native Ordered Final Test'/'DraftGenerated.fra']
    for path in paths:
        a=[r for r in rows(path.read_bytes(),'PLAY',['TGID','PPOS','PSKI','PFEx','PGID','POID']) if r['TGID']==1015]
        if len(a)!=257:continue
        key=hashlib.sha256(repr(sorted(tuple(x.values()) for x in a)).encode()).hexdigest()
        if key in seen:continue
        seen.add(key)
        require(all(r['PFEx'] in faces and faces[r['PFEx']]['PSKI']==r['PSKI'] for r in a),'Native face mismatch')
        banks.append(a)
    require(len(banks)==25,'Native bank cohort changed')
    allmodern=group_counts(roster,skin)
    active=group_counts([r for r in roster if r['TGID']!=1009],skin)
    free=group_counts([r for r in roster if r['TGID']==1009],skin)
    young=group_counts([r for r in roster if r['PAGE']<=25],skin)
    draft=group_counts([r for a in banks for r in a],skin)
    target={};metrics={};new_rows=[];changed=0
    raw_start=t.start+40+16*len(t.fields)
    raw=bytearray(source[raw_start:t.end]);require(len(raw)==len(sp)*t.size,'Wrong table data extent')
    skmask=((1<<14)-1)<<25
    old_keys={r['SAOR'] for r in sp}
    for g in range(17):
        old=sorted([r for r in sp if r['PDRP']==g and r['SPAI']==2],key=lambda r:r['SAOR'])
        require(all(r['SPAA']==r['SPAM'] and r['SAOR']==724*g+5+r['SPAA'] for r in old),'Skin range/order key unexpected')
        old_cat=Counter()
        for r in old:old_cat[skin[r['SPAA']]]+=r['SPAP']
        if g==2:continue # user removed FB; never alter inactive recipe
        tone=Counter(r['PSKI'] for r in roster if GROUP[r['PPOS']]==g)
        cp=allmodern[g]; N=sum(cp.values())
        # One pseudo-count per appearance category, then half per available tone
        # within category. Small groups remain open to every cosmetic tone.
        cat_probs=[(cp[c]+1)/(N+3) for c in range(3)]
        probs=[cat_probs[skin[k]]*(tone[k]+.5)/(cp[skin[k]]+.5*sum(skin[t]==skin[k] for t in range(8))) for k in range(8)]
        require(abs(sum(probs)-1)<1e-12,'Probability sum')
        w=hamilton(probs,10000); target[g]=w
        for i,r in enumerate(sp):
            if r['SPAI']==2 and r['PDRP']==g:
                value=int.from_bytes(raw[i*8:(i+1)*8],'little')
                q=w[r['SPAA']]
                if q!=r['SPAP']:changed+=1
                raw[i*8:(i+1)*8]=((value&~skmask)|(q<<25)).to_bytes(8,'little')
        present={r['SPAA'] for r in old}
        for k in range(8):
            if k in present:continue
            row={'SPAA':k,'SPAI':2,'SPAM':k,'SPAP':w[k],'PDRP':g,'SAOR':724*g+5+k}
            require(row['SAOR'] not in old_keys,'Reserved row key occupied')
            old_keys.add(row['SAOR']);new_rows.append(row)
            v=sum(row[field]<<t.fields[field][1] for field in COLS)
            raw+=v.to_bytes(8,'little')
        proposed=Counter()
        for k,q in enumerate(w):proposed[skin[k]]+=q
        metrics[LABEL[g]]=dict(default_n=N,default=freq(cp),active_n=sum(active[g].values()),active=freq(active[g]),
            fa_n=sum(free[g].values()),fa=freq(free[g]),young_n=sum(young[g].values()),young=freq(young[g]),
            draft_n=sum(draft[g].values()),draft_actual=freq(draft[g]),old_recipe=freq(old_cat),
            proposed_recipe=freq(proposed),spap_weights=w,added_skin_codes=sorted(set(range(8))-present))
    # Preserve all original raw row positions; append only new singleton rows
    # in previously unused SAOR coordinates. Native SQL sorts by SAOR.
    dend,loc=directory(source); delta=len(raw)-(t.end-raw_start)
    out=bytearray(source[:raw_start]+raw+source[t.end:])
    struct.pack_into('<HH',out,t.start+20,t.cap+len(new_rows),t.used+len(new_rows))
    struct.pack_into('<I',out,t.start+36,crc(out[t.start+4:t.start+36]))
    struct.pack_into('<I',out,t.end+delta,crc(out[t.start+40:t.end+delta]))
    for i,(_,a,_) in enumerate(loc):
        if a>=t.end:struct.pack_into('<I',out,28+8*i,a+delta-dend)
    struct.pack_into('<I',out,dend,crc(out[24:dend]));struct.pack_into('<I',out,8,len(out));struct.pack_into('<I',out,20,crc(out[:20]))
    unrelated=0
    for (k,a,z),(nk,c,d) in zip(loc,directory(out)[1],strict=True):
        require(k==nk,'Table order change');read_table(out,c,d)
        if k!='SPAD':
            require(source[a+4:z]==out[c+4:d],f'Unexpected change {k}');unrelated+=1
    check=rows(out,'SPAD',COLS); require(len(check)==len(sp)+len(new_rows),'Unexpected count')
    for a,c in zip(sp,check[:len(sp)],strict=True):
        expected=a.copy()
        if a['SPAI']==2 and a['PDRP']!=2:expected['SPAP']=target[a['PDRP']][a['SPAA']]
        require(c==expected,'Non-target original row altered')
    require(check[len(sp):]==new_rows and len({x['SAOR'] for x in check})==len(check),'Wrong added rows')
    for g,w in target.items():
        sks=sorted([r for r in check if r['PDRP']==g and r['SPAI']==2],key=lambda r:r['SAOR'])
        require([r['SPAA'] for r in sks]==list(range(8)) and [r['SPAP'] for r in sks]==w,'Skin deck incomplete')
    require(sha(STREAM.read_bytes())==PIN and target,'Installed source changed')
    projected=[sum(sum(draft[g].values())*metrics[LABEL[g]]['proposed_recipe'][c] for g in target)/6425 for c in range(3)]
    before=[sum(sum(draft[g].values())*metrics[LABEL[g]]['old_recipe'][c] for g in target)/6425 for c in range(3)]
    OUT.mkdir(exist_ok=True,parents=True)
    dest=OUT/'StreamedData.db'
    if dest.exists():require(dest.read_bytes()==out,'Candidate already exists with different bytes')
    else:dest.write_bytes(out)
    rep=dict(source_sha256=PIN,template_sha256=TPIN,candidate_sha256=sha(out),candidate_bytes=len(out),
             unchanged_tables=unrelated,old_spad_rows=len(sp),new_spad_rows=len(check),modified_existing_weights=changed,
             appended_skin_rows=new_rows,face_recipe_unchanged=True,positions=metrics,
             native_banks=len(banks),native_prospects=6425,actual_draft=freq(sum(draft.values(),Counter())),
             modern_all=freq(sum(allmodern.values(),Counter())),projected_old=before,projected_candidate=projected,
             source_unchanged=True,note='Offline isolated data-only SPAI2 recipe. No game launch, rating/position or nonappearance fields altered.')
    (OUT/'Candidate Receipt.json').write_text(json.dumps(rep,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(rep,indent=2))
if __name__=='__main__':main()
