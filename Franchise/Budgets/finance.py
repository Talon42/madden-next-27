"""Offline finance contribution for the pinned Schedule catalog. No installed writes."""
import argparse
import csv
import json
import re
from hashlib import sha256
from pathlib import Path
from struct import pack_into
from audit_budget import archive_layout, directory, read_table, records
from db_reader import crc, need

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / 'Schedule/Local/InstallerCandidate-StartupVideos'
CFG = json.loads((HERE/'finance.json').read_text())
RATE = CFG['annual_percent']
NUM, DEN = CFG['cpi']
KEYS = dict(SLRI='', SAYP='PYRP', SAYR='SEYR', OTGO='TGID OWGT',
            OWCP='CYID OWGT', OWSP='SGID OWGT', OSUI='STID', OWSM='SGID', OTVI='')
COUNTS = dict(SLRI=1, SAYP=19, SAYR=30, OWCP=1728, OWSP=198, OSUI=46, OWSM=32, OTVI=40)
OWNER = dict(OWCP=['OWGA'], OWSP=['OWGA'], OTGO=['OWGP'],
             OWSM=['OWEM'], OSUI=['STUC','STUM'], OTVI=['OTVI'])


def digest(data):
    return sha256(data).hexdigest()


def targets():
    with (HERE/'GlobalTargets.csv').open(encoding='utf-8-sig', newline='') as f:
        rows = [r for r in csv.DictReader(f) if r['year']=='2026' and r['rule'] in ('cap','minimum','RFA')]
    t = {r['category']:int(r['target_usd']) for r in rows}
    need(len(t)==len(rows)==11 and t['league']==301200000, 'Invalid 2026 targets')
    return t


def scale(value):
    return (-1 if value<0 else 1)*((abs(value)*NUM+DEN//2)//DEN)


def rules(k,r,t):
    if k=='SLRI':
        return dict(SCAD=t['league'],RFA1=t['first_refusal'],RFA2=t['original_round'],
                    RFA3=t['second_round'],RFA4=t['first_round'])
    if k=='SAYP':
        y=r['PYRP']
        return dict(SMID=t['CS'+str(y) if y<4 else 'CS4_6' if y<7 else 'CS7plus'])
    if k=='SAYR':
        return dict(SCIP=RATE,SLIP=RATE)
    return {field:scale(signed(field,r[field])) for field in OWNER[k]}


def signed(field,v):
    return v-65536 if field=='STUM' and v>=32768 else v


def patch_table(db,out,s,e,k,label,t,log,prices):
    table=read_table(db,s,e)
    rows=records(db,k)
    expected=COUNTS.get(k,704 if label[0]=='DB_TEMPLATES.dat' else 22)
    need(len(rows)==expected, f'Wrong count {label} {k}')
    seen=set()
    for i,r in enumerate(rows):
        key=tuple(r[x] for x in KEYS[k].split()) or (i,)
        need(key not in seen, f'Duplicate {k} {key}')
        seen.add(key)
        if k=='OTGO':
            group=prices[label[0]]
            need(key not in group,'Duplicate team price')
            group[key]=r['OWGP']
        pos=s+40+16*len(table.fields)+i*table.size
        bits=int.from_bytes(db[pos:pos+table.size],'little')
        for field,v in rules(k,r,t).items():
            kind,bit,width=table.fields[field]
            neg=field=='STUM'
            need((kind,width)==((2,16) if neg else (3,dict(STUC=15,OWEM=15,OWGP=12).get(field,32))),field)
            mask=(1<<width)-1
            hi=mask>>neg
            need((-32768 if neg else 0)<=v<=hi,'Out of range '+field)
            old=signed(field,r[field])
            unit=('price ticks' if field in ('OWGP','OWGA') else 'USD50000') if k in OWNER else ('percent' if k=='SAYR' else 'USD')
            error=(v*DEN-old*NUM)/DEN if k in OWNER else 0
            log.append([*label,k,i,'/'.join(map(str,key)),field,unit,old,v,
                        'CPI' if k in OWNER else 'annual' if k=='SAYR' else 'target',error,hi-v])
            bits=(bits & ~(mask<<bit)) | ((v & mask)<<bit)
            r[field]=v & mask
        out[pos:pos+table.size]=bits.to_bytes(table.size,'little')
    if k in ('SAYP','SAYR'):
        need(seen=={(i,) for i in range(expected)},k+' missing index')
    pack_into('<I',out,e,crc(out[s+40:e]))
    need(records(bytes(out),k)==rows,'Readback '+k)


def transform(name,data,t,log,prices):
    result=bytearray(data)
    if name=='StreamedData.db':
        work={0:'OWCP OWSP OWSM OSUI OTVI'}
        members=[(0,0,len(data))]
    else:
        members=archive_layout(data)[1]
        work=({3:'OTGO SLRI SAYP',6:'SLRI SAYP',9:'SAYR'} if name=='DB_TEMPLATES.dat'
              else {i:'OTGO' for i in range(32)})
    for idx,names in work.items():
        _,off,size=members[idx]
        db=data[off:off+size]
        out=bytearray(db)
        tables={k:(s,e) for k,s,e in directory(db)[1]}
        for k in names.split():
            patch_table(db,out,*tables[k],k,(name,idx),t,log,prices)
        result[off:off+size]=out
    return bytes(result)


def catalog():
    files={}
    log=[]
    prices={'DB_TEMPLATES.dat':{},'DB_TEAMS.dat':{}}
    t=targets()
    for path,pin in CFG['catalog'].items():
        src=BASE/path
        raw=src.read_bytes()
        need(digest(raw)==pin,'Unknown manifest '+path)
        mod=json.loads(raw.decode('utf-8-sig'))
        owner=mod['id']=='franchise-2026'
        controller=mod['id']=='controller-config'
        for asset in mod['assets']:
            f=src.parent/asset['path']
            data=f.read_bytes()
            need(digest(data)==asset['sha256'],'Unexpected input '+str(f))
            if owner and f.suffix in ('.db','.dat'):
                data=transform(f.name,data,t,log,prices)
                op,=[o for o in mod['operations'] if o['asset']==asset['id']]
                op['resultSha256']=asset['sha256']=digest(data)
            files[f.relative_to(BASE).as_posix()]=data
        if owner:
            mod['version']=CFG['version']
            mod['name']='2026 Franchise data, calendar and finance test'
        if controller:
            dep,=[d for d in mod['dependencies'] if d['id']=='franchise-2026']
            dep['version']='='+CFG['version']
            mod['version']='1.3.3'
        files[path]=(json.dumps(mod,indent=2)+'\n').encode() if owner or controller else raw
    a,b=prices.values()
    need(a==b and len(a)==704,'Unmatched price sources')
    return files,log


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--build',help='New folder name under Local. Default is dry run.')
    arg=parser.parse_args()
    files,log=catalog()
    pins={k:digest(v) for k,v in files.items()}
    for path,pin in CFG['outputs'].items():
        need(pins[path]==pin,'Unreviewed output '+path)
    print(len(log),'checks,',sum(r[7]!=r[8] for r in log),'changed')
    for k,v in pins.items():
        if k.startswith('Franchise/'): print(k,v)
    if arg.build:
        need(re.fullmatch('[A-Za-z0-9_-]+',arg.build),'Invalid build name')
        root=HERE/'Local'/arg.build
        root.mkdir(parents=True,exist_ok=False)
        for k,v in files.items():
            f=root/'Catalog'/k
            f.parent.mkdir(parents=True,exist_ok=True)
            f.write_bytes(v)
        with (root/'Changes.csv').open('w',newline='') as f:
            w=csv.writer(f)
            w.writerow('asset member table row key field unit old new rule rounding_error headroom'.split())
            w.writerows(log)
        receipt={k:dict(input=digest((BASE/k).read_bytes()),output=v) for k,v in pins.items()}
        (root/'Hashes.json').write_text(json.dumps(receipt,indent=2)+'\n')
        print(root)


if __name__=='__main__':
    main()
