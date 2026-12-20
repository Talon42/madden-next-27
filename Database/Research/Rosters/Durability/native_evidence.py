"""Index stock field references, queries, native constants and isolated arithmetic."""
from pathlib import Path
import csv
import hashlib
import os
import re
import struct
import sys

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[3]
PROGRESSION = HERE.parent.parent / 'Progression'
sys.path.insert(0, str(PROGRESSION))
os.chdir(PROGRESSION)
from native import b, code, data, exe, refs, sql, f, u, template, directory, read_table, rows, root


def write(name, records):
    with (HERE/name).open('w', encoding='utf8', newline='') as out:
        w=csv.DictWriter(out,fieldnames=list(records[0]));w.writeheader();w.writerows(records)


def addr(a):
    return f'0x{a:08X}'


def index():
    records=[]
    for field in ('PIMP','PSTA','PINJ','PTGH'):
        for spelling in (field,field[::-1]):
            for a in refs(spelling):
                typ='literal/descriptor lead'; start=a; uses=[]; query=''
                if a<0x809000:
                    typ='code tag occurrence'
                elif spelling==field[::-1] and 0x830000<=a<0x880000:
                    start=b.rfind(b'\0',0,a)+1
                    query=b[start:b.find(b'\0',a)].decode('ascii','replace')
                    query=re.sub(r"'(....)'",lambda m:m[1][::-1],query)
                    query=''.join(c if 32<=ord(c)<=126 else '?' for c in query)
                    uses=[x for x in refs(start) if x<0x809000]
                    typ='query mention' if not (field=='PSTA' and "'ATSP'" not in query and 'PSTA' in query and 'PLAY' not in query and start in (0x8676ec,0x8677d0,0x868758,0x8687b8,0x868b78)) else 'PSTA table tag, unrelated to stamina rating'
                    if start in (0x8676ec,0x8677d0,0x868758,0x8687b8,0x868b78): typ='PSTA table tag, unrelated to stamina rating'
                records.append(dict(field=field,spelling=spelling,va=addr(a),rva=addr(a-0x400000),kind=typ,query_va=addr(start) if query else '',query_rva=addr(start-0x400000) if query else '',code_xref_vas=' '.join(map(addr,uses)),code_xref_rvas=' '.join(addr(x-0x400000) for x in uses),query=query))
    write('native_refs.csv',records)
    schema=[]
    for member in range(12):
        db=template(member)
        if db[:4] != b'DB\x00\x08':
            continue
        for key,s,e in directory(db)[1]:
            if key not in ('PLAY','PLGA','INJY','IGAM','PIRA','PORC','PRCP','MOPT','GOPT','OWTS'):continue
            t=read_table(db,s,e)
            for field,(kind,bit,width) in t.fields.items():
                schema.append(dict(archive='stock DB_TEMPLATES.dat',member=member,table=key,field=field,kind=kind,bit=bit,width=width))
    write('native_schema.csv',schema)
    const=[]
    for i in range(21):
        g=u(0x8d69b0+i*40); w=b[0x8d6d04+g*40]
        const.append(dict(position=i,group=g,base_weight=w,multiplier_integer=125*w//100))
    write('importance_weights.csv',const)
    injury=[]
    for i in range(229):
        a=0x8d5a88+i*12; p=u(a+4)
        name=b[p:b.find(b'\0',p,p+150)].decode('ascii','replace') if 0x800000<=p<0x900000 else ''
        injury.append(dict(code=i,body_group=b[a],recoverable_flag=b[a+1],severity_class=struct.unpack_from('<H',b,a+2)[0],name=name,va=addr(a),rva=addr(a-0x400000)))
    write('injury_types.csv',injury)
    from native import stream
    draft=[]
    spad=rows('SPAD',stream)
    for g in sorted({r['PDRP'] for r in spad}):
        for field,spai in [('PINJ',45),('PSTA',46),('PTGH',47)]:
            rr=[r for r in spad if r['PDRP']==g and r['SPAI']==spai]
            if not rr:continue
            rr.sort(key=lambda r:r['SAOR'])
            total=sum(r['SPAP'] for r in rr); remaining=10000; expected=0.0
            for r in rr:
                mass=min(remaining,r['SPAP']); remaining-=mass
                expected+=mass*(r['SPAM']+r['SPAA'])/2
            expected+=remaining*(rr[-1]['SPAM']+rr[-1]['SPAA'])/2
            draft.append(dict(group=g,field=field,SPAI=spai,weight_sum=total,mean_if_uniform_in_band=expected/10000,min=min(r['SPAM'] for r in rr),max=max(r['SPAA'] for r in rr),bands='; '.join(f"{r['SPAM']}-{r['SPAA']}:{r['SPAP']}" for r in rr)))
    write('rookie_generation.csv',draft)
    # Native progression tables already extracted and validated by the adjacent research.
    for tab in ('PYRA','PWRA','PIRA','SPAI','SPAD','SPAS'):
        from native import stream
        db=template(9) if tab=='PIRA' else stream
        all_rows=rows(tab,db)
        if tab=='PYRA': subset=[{k:v for k,v in x.items() if k in ('PGSM','PGIN','PCPH','PGOP','PYRP','PPOS','POVR','PYRA','PGPT','PGRT','PGGR','PGRP') or k not in ('PGST','PGAG','PGSP','PGAC','PGTP','PGKP','PGJU')} for x in all_rows]
        else: subset=all_rows
        write('Research Data/'+tab+'.csv',subset)
    print('stock executable',hashlib.sha256(exe).hexdigest(),'captured text',hashlib.sha256(code).hexdigest(),'current executable',hashlib.sha256((PROJECT.parent/'MaddenNext27/mainapp.exe').read_bytes()).hexdigest())


if __name__=='__main__':
    index()
