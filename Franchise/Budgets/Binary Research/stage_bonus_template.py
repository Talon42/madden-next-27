"""Stage ONLY the empty franchise-template PSBO width; never overwrite a live file."""
import argparse
import hashlib
import json
from pathlib import Path
from struct import pack_into
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[2]/'Rosters'))
from build_roster import member, unpack
from db_reader import need, crc
from stage_salaries import patch_archive

PIN='2f58dcbbd1654020e97b1afffd485f187aad7d5e3e1ad7a16b4fef8d5e7da4f6'
OLD={'PSBO':(3,746,13), 'PVCO':(3,759,4)}
NEW={'PSBO':(3,746,14), 'PVCO':(3,1080,4)}

def sha(blob):
    return hashlib.sha256(blob).hexdigest()

def change_empty_template(data):
    t=unpack(data)['PLAY']
    need((t.size,t.used,t.cap)==(136,0,11064),'Not the empty franchise PLAY template')
    start=t.start+40
    need(t.end==start+16*len(t.fields),'Empty table has unexpected payload')
    need({k:t.fields[k] for k in OLD}==OLD,'Layout has drifted')
    bitset=0
    for _, bit, width in (t.fields|NEW).values():
        region=((1<<width)-1)<<bit
        need(region & bitset==0 and bit+width<=8*t.size,'Target schema overlaps or grows the record')
        bitset|=region
    new=bytearray(data)
    changed=set()
    for i in range(start,t.end,16):
        k=data[i+8:i+12].decode('ascii')
        if k in NEW:
            _,offset,width=NEW[k]
            pack_into('<I',new,i+4,offset)
            pack_into('<I',new,i+12,width)
            changed.add(k)
    need(changed==NEW.keys(),'Missing field descriptors')
    pack_into('<I',new,t.end,crc(new[start:t.end]))
    rebuilt=unpack(new)
    t2=rebuilt['PLAY']
    need(t2.fields==t.fields|NEW and (t2.start,t2.end,t2.size,t2.used,t2.cap)==(t.start,t.end,t.size,t.used,t.cap),
         'Schema readback failed')
    need(new[:start]==data[:start] and new[t.end+4:]==data[t.end+4:],'Unrelated DB bytes changed')
    return bytes(new)

def stage(archive,out):
    old=archive.read_bytes()
    need(sha(old)==PIN,'Current template differs from the verified stock-roster cap baseline')
    new=patch_archive(old,{3:change_empty_template(member(old,3))})
    out.mkdir(parents=True,exist_ok=False)
    (out/'Before-DB_TEMPLATES.dat').write_bytes(old)
    dest=out/'DB_TEMPLATES.dat'
    dest.write_bytes(new)
    need(dest.read_bytes()==new and archive.read_bytes()==old,'Disk verification failed')
    receipt={'target':str(archive),'before_sha256':sha(old),'candidate_sha256':sha(new),'archive_member':3,
             'old_fields':OLD,'new_fields':NEW,'franchise_payload_rows':0,
             'test':'Boot and create only a new franchise. Do not load any existing save with this archive installed.'}
    (out/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(receipt,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('archive',type=Path)
    p.add_argument('out',type=Path)
    a=p.parse_args()
    stage(a.archive,a.out)
