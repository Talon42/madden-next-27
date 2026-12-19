from reader import *
from db_reader import directory,read_table
import csv
def save(name,rows):
 with open(name+'.csv','w',newline='',encoding='utf8') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def extract(b):
 _,a,e=next(x for x in directory(b)[1] if x[0]=='PLAY')
 return read_table(b,a,e).records(b,'PGID POID PFNA PLNA TGID PPOS PAGE PYRP PDRO POVR PCSA PCON PCYL PTSA PSBO'.split())
save('anchors',records(d,'SADP'));save('minimum',records(d,'SAYP'))
save('mirror',records(member(t,6),'SADP'))
assert [(x['SCIP'],x['SLIP']) for x in records(member(t,9),'SAYR')]==[(6,6)]*30
a=[dict(x,recalc=overall(x['PPOS'],x)) for x in records(member(t,5),'PLAY') if x['TGID'] in [*range(1,33),1009]]
save('installed',a)
save('opening',[dict(x,recalc=overall(x['PPOS'],x)) for x in records(s,'PLAY')])
save('teams',records(s,'TEAM'))
rows=[];log=[]
for p in sorted((M.parent/'FranchiseSim/Run-20261218-104021-9377').glob('Reg????.fra')):
 b=p.read_bytes();y=int(p.stem[-4:])
 log.append(dict(year=y,sha=hashlib.sha256(b).hexdigest(),cap=records(b,'SLRI')[0]['SCAD'],**records(b,'SEAI')[0]))
 rows.extend(dict(year=y,**x) for x in extract(b))
save('career',rows);save('checkpoints',log)
save('career',rows)
camp=[];depth=[];meta=[]
for p in sorted((M.parent/'FranchiseSim/Run-20261218-104021-9377').glob('Camp????.fra')):
 b=p.read_bytes();y=int(p.stem[-4:])
 meta.append(dict(year=y,sha=hashlib.sha256(b).hexdigest(),**records(b,'SEAI')[0]))
 camp.extend(dict(year=y,**x) for x in extract(b) if x['PYRP']==0 and x['TGID']<32)
for p in sorted((M.parent/'FranchiseSim/Run-20261218-104021-9377').glob('Reg????.fra')):
 b=p.read_bytes();y=int(p.stem[-4:])
 dep={(x['PGID'],x['TGID'],x['PPOS']):x['ddep'] for x in records(b,'DCHT')}
 inj={x['PGID'] for x in records(b,'INJY')}
 depth.extend(dict(year=y,PGID=x['PGID'],slot=dep.get((x['PGID'],x['TGID'],x['PPOS'])),injury_row=x['PGID'] in inj) for x in rows if x['year']==y and x['TGID']<32)
save('depth',depth);save('camp',camp);save('camp_meta',meta)
