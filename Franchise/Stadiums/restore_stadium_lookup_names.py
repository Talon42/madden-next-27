from pathlib import Path
from hashlib import sha256
from struct import pack_into
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'Rosters'))
from db_reader import directory,read_table,archive_layout,crc
if len(sys.argv)!=4:
 raise SystemExit('Usage: restore_stadium_lookup_names.py STOCK_DB_TEMPLATES OWNER_CANDIDATE OUTPUT')
before,src,dst=map(Path,sys.argv[1:])
native=before.read_bytes()
assert sha256(native).hexdigest()=='2f58dcbbd1654020e97b1afffd485f187aad7d5e3e1ad7a16b4fef8d5e7da4f6'
receipt=json.loads((src/'receipt.json').read_text())
def digest(b):return sha256(b).hexdigest()
archive=(src/'DB_TEMPLATES.dat').read_bytes()
assert digest(archive)==receipt['after']['DB_TEMPLATES.dat']
span=lambda ar:archive_layout(ar)[1][5][1:]
def stad(ar):
 s,l=span(ar); d=ar[s:s+l]
 ss,end=next((u,v) for n,u,v in directory(d)[1] if n=='STAD')
 return d,read_table(d,ss,end)
original,stock=stad(native); candidate,live=stad(archive)
assert stock.fields==live.fields
w=bytearray(candidate)
_,bit,width=stock.fields['SNAM']
def fields(db,t):
 o=t.start+40+16*len(t.fields)+bit//8
 return {r['SGID']:(o+t.size*i,r['SNAM']) for i,r in enumerate(t.records(db,['SGID','SNAM']))}
stock_fields,new_fields=fields(original,stock),fields(candidate,live)
assert len(stock_fields)==len(new_fields)==53 and stock_fields.keys()==new_fields.keys()
changed=0
for sid,(dst_off,new_label) in new_fields.items():
 src_off,original_label=stock_fields[sid]
 old=original[src_off:src_off+width//8]
 if w[dst_off:dst_off+width//8]!=old:
  w[dst_off:dst_off+width//8]=old
  receipt['changes'].append(dict(scope="DB_TEMPLATES.dat:5",table="STAD",stadium_id=sid,field="SNAM",old=new_label,new=original_label))
  changed+=1
assert changed==35
pack_into('<I',w,live.end,crc(w[live.start+40:live.end]))
s,l=span(archive); output=archive[:s]+bytes(w)+archive[s+l:]
checkdb,check=stad(output)
for (r1,r2) in zip(check.records(checkdb,check.fields),live.records(candidate,live.fields)):
 assert r1.pop('SNAM')==stock_fields[r1['SGID']][1]
 r2.pop('SNAM');assert r1==r2
dst.mkdir(exist_ok=False)
for fn in ('DB_TEAMS.dat','StreamedData.db'):
 b=(src/fn).read_bytes()
 assert digest(b)==receipt['after'][fn]
 (dst/fn).write_bytes(b)
(dst/'DB_TEMPLATES.dat').write_bytes(output)
(dst/'MaddenNext27.ros').write_bytes(bytes(w))
receipt['after']['DB_TEMPLATES.dat']=digest(output)
receipt['roster_sha256']=digest(w)
(dst/'receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf8')
print('Verified name-key-only restoration on installed 2026 candidate; 35 renamed keys restored, capacity and age untouched.')
