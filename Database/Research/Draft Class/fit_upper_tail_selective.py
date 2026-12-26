"""Reproduce the research-only +2 upper interval candidate from Test9."""
import fit_physical_test8 as D
import io,csv,json,hashlib
from pathlib import Path
source=(D.OUT/'DraftHighQbTest9.db').read_bytes()
assert hashlib.sha256(source).hexdigest()=='a899149430630623b7d8874d4ba8992c4083204224e7343c450f7265d872a70b'
record=json.loads((D.OUT/'DraftUpperTailScreen.json').read_text())
# Guard against increasing the live oversupplied positions.
rules={r[-1]:r for r in record['plus2']['rules'] if r[0] not in (8,9,11,12)}
assert len(rules)==20
read=csv.DictReader(io.StringIO(D.export_csv(source,None,'SPAD')));rows=list(read)
count=0
for row in rows:
 order=int(row['SAOR'])
 if order not in rules:continue
 g,attr,lo,hi,nlo,nhi,weight,_=rules[order]
 assert (int(row['PDRP']),int(row['SPAI']),int(row['SPAM']),int(row['SPAA']),int(row['SPAP']))==(g,30+D.SLOTS.index(attr),lo,hi,weight)
 row['SPAM'],row['SPAA']=nlo,nhi;count+=1
assert count==len(rules)
buf=io.StringIO(newline='');w=csv.DictWriter(buf,fieldnames=read.fieldnames,lineterminator='\r\n');w.writeheader();w.writerows(rows)
data,changes=D.import_csv(source,None,'SPAD',buf.getvalue())
assert len(source)==len(data) and D.directory(source)==D.directory(data)
for tag,start,end in D.directory(source)[1]:
 if tag!='SPAD':assert source[start+4:end+4]==data[start+4:end+4],tag
before,after=D.read(source,None,'SPAD').rows,D.read(data,None,'SPAD').rows
assert len(before)==len(after)==6067
diff=[(x,y) for x,y in zip(before,after) if x!=y];assert len(diff)==20
for x,y in diff:
 assert x['SAOR'] in rules
 assert all(x[k]==y[k] for k in x if k not in ('SPAM','SPAA'))
 assert all(y[k]>=x[k] for k in ('SPAM','SPAA')) and y['SPAA']<=99
out=D.OUT/'DraftUpperTailSelective2.db';assert not out.exists() or out.read_bytes()==data
if not out.exists():out.write_bytes(data)
print('candidate',hashlib.sha256(data).hexdigest(),'rows',len(diff),'cells',len(changes),'byte differences',sum(a!=b for a,b in zip(source,data)))
