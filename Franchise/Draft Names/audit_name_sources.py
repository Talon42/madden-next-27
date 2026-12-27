"""Read-only audit and in-memory DB v8 capacity proof. Never writes an asset."""
from pathlib import Path
import sys, csv, json, hashlib, collections, struct, math
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'Rosters'))
from db_reader import directory,read_table,active_records,free_chain,crc
NCAA=Path(r'F:\Mod Tools\NCAA-DB-Editor_PROD\Resources\players')
STREAM=ROOT.parent/'MaddenNext27'/'data0'/'StreamedData.db'
def sha(b): return hashlib.sha256(b).hexdigest()
def tab(db,key):
    return next(read_table(db,a,b) for k,a,b in directory(db)[1] if k==key)
def rows(db,key,cols):
    return list(active_records(db,tab(db,key),cols,key))
def counts(vals):
    c=collections.Counter(vals); n=len(vals)
    return dict(rows=n,distinct=len(c),effective=round(n*n/sum(k*k for k in c.values()),3),max_chars=max(map(len,vals)),top10=c.most_common(10),top10_share=round(sum(k for _,k in c.most_common(10))/n,6))
def source(path,field):
    raw=path.read_bytes()
    with path.open(encoding='utf-8-sig',newline='') as f:
        r=csv.DictReader(f); assert r.fieldnames==[field]
        values=[row[field] for row in r]
    clean=[v.strip() for v in values]
    assert all(v and v.isascii() and '\x00' not in v for v in clean)
    return clean,dict(sha256=sha(raw),raw_distinct=len(set(values)),trimmed_casefold_distinct=len(set(v.casefold() for v in clean)),**counts(clean))
def expand(db,key,field,values,bits):
    dend,loc=directory(db); t=tab(db,key)
    assert t.cap==t.used and not free_chain(db,t,key)
    begin=t.start+40+16*len(t.fields)
    assert t.end-begin==t.cap*t.size
    kind,off,oldbits=t.fields['SPSL']; tk,tbit,tw=t.fields[field]
    assert kind==3 and tk==0 and tbit==0 and off==tw and off+bits<=t.size*8-1
    assert len(values)<=min(65535,2**bits)
    packed=b''.join((int.from_bytes(v.encode('ascii'),'little')|(i<<off)).to_bytes(t.size,'little') for i,v in enumerate(values))
    assert all(len(v.encode('ascii'))<=tw//8 for v in values)
    delta=len(packed)-(t.end-begin)
    out=bytearray(db[:begin]+packed+db[t.end:])
    struct.pack_into('<HH',out,t.start+20,len(values),len(values))
    for j, name in enumerate(t.fields):
        if name=='SPSL': struct.pack_into('<I',out,t.start+40+j*16+12,bits)
    struct.pack_into('<I',out,t.start+36,crc(out[t.start+4:t.start+36]))
    struct.pack_into('<I',out,t.end+delta,crc(out[t.start+40:t.end+delta]))
    for i,(_,a,_) in enumerate(loc):
        if a>=t.end: struct.pack_into('<I',out,28+8*i,a+delta-dend)
    struct.pack_into('<I',out,dend,crc(out[24:dend]))
    struct.pack_into('<I',out,8,len(out))
    struct.pack_into('<I',out,20,crc(out[:20]))
    untouched=0
    for (k,a,b),(nk,c,d) in zip(loc,directory(out)[1],strict=True):
        assert k==nk
        now=read_table(out,c,d)
        if k!=key:
            assert out[c+4:d]==db[a+4:b]; untouched+=1
        else:
            assert now.cap==now.used==len(values) and now.fields['SPSL']==(kind,off,bits)
    decoded=rows(out,key,[field,'SPSL'])
    assert decoded==[{field:v,'SPSL':i} for i,v in enumerate(values)]
    return bytes(out),dict(rows=len(values),key_width=bits,untouched_tables=untouched,bytes_added=delta,high_key=decoded[-1])
def main():
    db=STREAM.read_bytes()
    first,fmeta=source(NCAA/'RCFN.csv','SPFN')
    last,lmeta=source(NCAA/'RCLN.csv','SPLN')
    out=dict(source_sha256=sha(db),source_bytes=len(db),native={},ncaa={'first':fmeta,'last':lmeta})
    for k,n in [('SPNM','PFNA'),('DRYR','PLNA'),('SPCO','PCOL')]:
        t=tab(db,k); r=rows(db,k,[n,'SPSL'])
        assert sorted(x['SPSL'] for x in r)==list(range(len(r)))
        out['native'][k]=dict(start=hex(t.start),end=hex(t.end),cap=t.cap,used=t.used,row_bytes=t.size,fields=t.fields,**counts([str(x[n]) for x in r]))
    result,firstproof=expand(db,'SPNM','PFNA',first,16)
    result,lastproof=expand(result,'DRYR','PLNA',last,16)
    assert rows(result,'SPNM',['PFNA','SPSL'])==[{'PFNA':v,'SPSL':i} for i,v in enumerate(first)]
    assert rows(result,'SPCO',['PCOL','SPSL'])==rows(db,'SPCO',['PCOL','SPSL'])
    out['proof']=dict(mode='offline memory only (not native runtime)',first=firstproof,last=lastproof,result_bytes=len(result),result_sha256=sha(result),source_unchanged=sha(STREAM.read_bytes())==sha(db))
    print(json.dumps(out,indent=2))
if __name__=='__main__':main()
