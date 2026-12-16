"""Check a staged catalog against its pinned source, independently of the writer."""
import csv
import json
import sys
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from finance import HERE, BASE, CFG, digest, directory, read_table, records, archive_layout, need

FIELDS = dict(SLRI='SCAD RFA1 RFA2 RFA3 RFA4', SAYP='SMID', SAYR='SCIP SLIP',
              OWCP='OWGA', OWSP='OWGA', OTGO='OWGP', OSUI='STUC STUM', OWSM='OWEM', OTVI='OTVI')


def verify(root):
    cat=root/'Catalog'
    receipt=json.loads((root/'Hashes.json').read_text())
    need(set(receipt)=={f.relative_to(cat).as_posix() for f in cat.rglob('*') if f.is_file()},'Catalog contents')
    for k,pins in receipt.items():
        need(digest((BASE/k).read_bytes())==pins['input'],k)
        need(digest((cat/k).read_bytes())==pins['output']==CFG['outputs'].get(k,pins['input']),k)
    with (root/'Changes.csv').open(newline='') as f:
        log=list(csv.DictReader(f))
    check={(r['asset'],int(r['member']),r['table'],int(r['row']),r['field']):(int(r['old']),int(r['new'])) for r in log}
    need(len(check)==len(log)==3606,'Missing or repeated checks')
    prices={}
    reference={}
    clubs={}
    for name,work in [('StreamedData.db',{0:'OWSP OWCP OTVI OWSM OSUI'}),
                      ('DB_TEMPLATES.dat',{3:'SLRI SAYP OTGO',6:'SAYP SLRI',9:'SAYR'}),
                      ('DB_TEAMS.dat',{i:'OTGO' for i in range(32)})]:
        path=Path('Franchise/Assets')/name
        old=(BASE/path).read_bytes()
        new=(cat/path).read_bytes()
        restored=bytearray(new)
        members=archive_layout(old)[1] if name.endswith('.dat') else [(0,0,len(old))]
        for i,names in work.items():
            _,a,b=members[i]
            src=old[a:a+b]
            dst=new[a:a+b]
            if name=='DB_TEAMS.dat':
                team,=records(dst,'TEAM')
                clubs[team['TOID']]=team
            for k in names.split():
                _,s,e=next(t for t in directory(dst)[1] if t[0]==k)
                tab=read_table(dst,s,e)
                restored[a+e:a+e+4]=src[e:e+4]
                for j,(x,y) in enumerate(zip(records(src,k),records(dst,k),strict=True)):
                    if k=='OTGO':
                        prices[name,y['TGID'],y['OWGT']]=y['OWGP']
                    if k in ('OWSP','OWCP'):
                        reference[y['SGID' if k=='OWSP' else 'CYID'],y['OWGT']]=y['OWGA']
                    for field in FIELDS[k].split():
                        def decode(v):
                            return v-65536 if field=='STUM' and v>32767 else v
                        u,v=decode(x[field]),decode(y[field])
                        if k=='SLRI':
                            target=dict(SCAD=301200000,RFA1=3547000,RFA2=3674000,RFA3=5811000,RFA4=8107000)[field]
                        elif k=='SAYR':
                            target=8
                        elif k=='SAYP':
                            target=([885000,1005000,1075000,1145000]+[1215000]*3+[1300000]*12)[x['PYRP']]
                        else:
                            target=int((Decimal(u)*336040/197600).to_integral_value(rounding=ROUND_HALF_UP))
                        need(v==target and check.pop((name,i,k,j,field))==(u,v),f'{name} {k} {j} {field}')
                        _,bit,width=tab.fields[field]
                        start=a+s+40+16*len(tab.fields)+j*tab.size
                        for n in range(bit,bit+width):
                            pos=start+n//8
                            restored[pos]^=(old[pos]^restored[pos]) & (1<<(n%8))
        need(restored==old,'Unclaimed bytes in '+name)
    need(not check and len(clubs)==32 and len(prices)==1408,'Incomplete coverage')
    for tid,team in clubs.items():
        for g in range(22):
            value=reference[team['SGID' if g<6 else 'CYID'],g]
            need(prices['DB_TEMPLATES.dat',tid,g]==prices['DB_TEAMS.dat',tid,g]==value,f'Price {tid}/{g}')
    print('PASS: catalog, 3606 values, checksums, unchanged bytes and 704 matched prices')


if __name__=='__main__':
    verify(Path(sys.argv[1]))
