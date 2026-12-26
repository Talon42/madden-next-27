"""Reproduce selected upper-tail QB recipe Test9 from pinned Trial8 (no live writes)."""
import sys,io,csv,hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
import fit_physical_test8 as D
base=HERE/'Research Outputs/DraftPhysicalTest8.db'
source=base.read_bytes()
assert hashlib.sha256(source).hexdigest()=='5e5fb82c35f0cd6a8dd28a85bbd0437f3a841191cc906b4894aa6f004d34e951'
reader=csv.DictReader(io.StringIO(D.export_csv(source,None,'SPAD')))
rows=list(reader);fields=reader.fieldnames
rules={34:(59,82,61,86,270),37:(95,99,97,99,302),38:(80,92,82,96,311)}
n=0
for row in rows:
 slot=int(row['SPAI'])
 if int(row['PDRP'])==0 and slot in rules:
  lo,hi,nlo,nhi,order=rules[slot]
  if int(row['SAOR'])!=order:continue
  assert (int(row['SPAM']),int(row['SPAA']))==(lo,hi)
  row['SPAM'],row['SPAA']=nlo,nhi;n+=1
assert n==3
buf=io.StringIO(newline='');w=csv.DictWriter(buf,fieldnames=fields,lineterminator='\r\n');w.writeheader();w.writerows(rows)
data,changes=D.import_csv(source,None,'SPAD',buf.getvalue())
assert len(source)==len(data) and D.directory(source)==D.directory(data)
for tag,start,end in D.directory(source)[1]:
 if tag!='SPAD':assert source[start+4:end+4]==data[start+4:end+4],tag
before,after=D.read(source,None,'SPAD').rows,D.read(data,None,'SPAD').rows
assert len(before)==len(after)==6067
diff=[(x,y) for x,y in zip(before,after) if x!=y];assert len(diff)==3
for x,y in diff:
 assert x['PDRP']==0 and x['SPAI'] in rules
 assert all(x[k]==y[k] for k in x if k not in ('SPAM','SPAA'))
 meta_rule=rules[x['SPAI']];assert (x['SPAM'],x['SPAA'],y['SPAM'],y['SPAA'])==meta_rule[:4]
out=HERE/'Research Outputs/DraftHighQbTest9.db'
assert not out.exists() or out.read_bytes()==data
if not out.exists():out.write_bytes(data)
print('candidate',hashlib.sha256(data).hexdigest(),'changed rows',len(diff),'cells',len(changes),'byte differences',sum(x!=y for x,y in zip(source,data)))
