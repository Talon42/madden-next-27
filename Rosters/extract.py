"""Read-only Madden 05 PC stock roster explorer. Run from Rosters."""
import csv
from audit import audit
import json
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from hashlib import sha256
from collections import Counter

from db_reader import archive_layout, directory, read_table, need

out = Path('Working Data/Stock')
stock = Path('../Borderless Window/Game/data0')
live = Path('../../Madden NFL 2005/data0')
stats = dict(line.split(' ',1) for line in Path('stats.txt').read_text().splitlines())
labels = {}
with zipfile.ZipFile('Working Data/ref/setup/mdb05_data_dict.ods') as z:
    sheets = ET.fromstring(z.read('content.xml')).findall('.//{*}table')
for name,sheet in zip(('PLAY','TEAM','DCHT','INJY'),sheets[1:]):
    for row in sheet.findall('.//{*}table-row')[1:]:
        cells = [''.join(c.itertext()) for c in row]
        if len(cells)<3: continue
        if len(cells[1])==4: cells.insert(1,'')
        cells += ['']*7
        if cells[3]:
            labels[name,cells[2]] = (cells[3],cells[4],cells[6])

def write(path,rows):
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

def archive(path,digest):
    data=path.read_bytes()
    need(sha256(data).hexdigest()==digest,'Unexpected build '+str(path))
    return [data[o:o+l] for _,o,l in archive_layout(data)[1]]

def decode(db):
    for n,s,e in directory(db)[1]:
        t=read_table(db,s,e)
        yield n,t,list(t.records(db,t.fields))

templates=archive(stock/'DB_TEMPLATES.dat','14506eb0c7d200a49bfbed9e773a63e31f0fac72a9fd2b6ba2fc5214ee63c2ae')
teams=archive(stock/'DB_TEAMS.dat','ce550fb2c3eacedae235dafb1c5c605d6dedb455f1daa518c7a4f2e6bbe5b639')
out.mkdir(parents=True,exist_ok=True)
atlas=[]
tables={}
for i in (5,9):
    folder=out/str(i)
    folder.mkdir(exist_ok=True)
    db=templates[i]
    (folder/'member.db').write_bytes(db)
    for n,t,rows in decode(db):
        if rows:
            write(folder/(n+'.csv'),rows)
            tables[n]=rows
        for k,(kind,bit,width) in t.fields.items():
            counts=Counter(r[k] for r in rows)
            label,group,logic=labels.get((n,k),('','',''))
            source='PS2 dictionary' if label else 'Unresolved'
            if n[:2] in ('PC','PS') and n[2:] in ('OF','NG','KI','KP','DE') or n=='PICO':
                group={'PC':'Career','PS':'Season','PI':'Other'}[n[:2]]
                label=stats.get(k,stats.get(k[1:],'')) or labels.get(('PLAY',k),('',))[0]
                source='Inferred' if label else 'Unresolved'
            atlas.append(dict(member=i,table=n,field=k,meaning=label,group=group,evidence=source,
                bit=bit,bits=width,type='text' if kind==0 else str(kind),rows=t.used,capacity=t.cap,
                bytesPerRow=t.size,firstRowOffset=t.start+40+16*len(t.fields),distinct=len(counts),
                minimum=min(counts,default=''),maximum=max(counts,default=''),guide=logic))
players={p['PGID']:p for p in tables['PLAY']}
need(len(players)==11571,'Player key mismatch')
clubs={t['TGID']:t['TSNA'] for t in tables['TEAM']}
positions='QB HB FB WR TE LT LG C RG RT LE RE DT LOLB MLB ROLB CB FS SS K P'.split()
summary=[]
extra=[]
matched=set()
for i,db in enumerate(teams):
    data={n:r for n,t,r in decode(db)}
    roster=data.get('PLAY',[])
    for p in roster:
        if players.get(p['PGID'])==p:
            matched.add(p['PGID'])
        else:
            extra.append(dict(member=i,**p))
    summary.append(dict(member=i,teams=' '.join(str(t['TGID']) for t in data.get('TEAM',[])),
        players=len(roster),identical=sum(players.get(p['PGID'])==p for p in roster),
        sha256=sha256(db).hexdigest()))
write(out/'team_members.csv',summary)
pool=[p for p in players.values() if 1<=p['TGID']<=32 or p['TGID']==1009]
def describe(p):
    return dict(Team='FA' if p['TGID']==1009 else clubs[p['TGID']],Name=p['PFNA']+' '+p['PLNA'],
        Position=positions[p['PPOS']],Overall=p['POVR'],Age=p['PAGE'],YearsPro=p['PYRP'],
        Pounds=160+p['PWGT'],Inches=p['PHGT'],SalaryEstimateUSD=p['PTSA']*10000,
        BonusEstimateUSD=p['PSBO']*10000,YearsLeft=p['PCYL'],**p)
write(out/'NFL.csv',[describe(p) for p in pool])
for n,r in tables.items():
    if 'PGID' in r[0]:
        print(n,len(r),'unmatched',sum(x['PGID'] not in players for x in r))
print('NFL + FA',len(pool),'identical team rows',sum(x['identical'] for x in summary))
print('First-pass unknown PLAY',[x['field'] for x in atlas if x['table']=='PLAY' and not x['meaning']])
for i in (5,9):
    data=(live/'DB_TEMPLATES.dat').read_bytes()
    _,o,l=archive_layout(data)[1][i]
    print('Installed member',i,'matches stock',templates[i]==data[o:o+l])
need(matched==set(players),'Missing team copy')
write(out/'additional_PLAY.csv',extra)
ids={p['PGID'] for p in extra}
need(all(x['PGID'] in players or x['PGID'] in ids for x in tables['DCHT']),'Unknown depth ID')
print('Additional rows',len(extra))
for x in atlas:
    if x['table'] in ('PCKI','PSKI') and x['field'][1:3] in ('ka','km'):
        x.update(meaning='Field goal '+('attempts' if x['field'][2]=='a' else 'makes')+' by distance group '+x['field'][3],evidence='Inferred')
    if x['field']=='sgYY' and x['table']=='PSNG':
        x.update(meaning='Season team code (check against TGID)',evidence='Inferred')
audit(atlas,tables,pool,out,write)
write(out/'fields.csv',atlas)
related={n:r for n,r in tables.items() if n in ('INJY','DCHT','PICO') or n[:2] in ('PC','PS') and 'PGID' in r[0]}
for n,rows in related.items():
    if n[:2] not in ('PC','PS'): continue
    widths={x['field']:x['bits'] for x in atlas if x['table']==n and x['type']=='2'}
    for row in rows:
        for k,w in widths.items():
            if row[k]>=1<<(w-1):
                row[k]-=1<<w
        if 'SEYR' in row:
            row['YearEstimate']=2004+row['SEYR']
    write(out/(n+'_readable.csv'),rows)
payload=json.dumps([atlas,[describe(p) for p in pool],related],ensure_ascii=True).replace('<',r'\u003c')
(out/'Atlas.html').write_text(Path('viewer.html').read_text(encoding='utf8').replace('/*DATA*/',payload),encoding='utf8')
