"""Shared save-table helpers for explicit roster research fixtures, not release staging."""
from hashlib import sha256
from pathlib import Path
from struct import pack_into
import sys

REPO = Path(__file__).resolve().parents[3]
ROOT = REPO.parent
SAVES = ROOT / 'MaddenNext27' / 'Saves/Saved'
sys.path.insert(0, str(REPO / 'Rosters'))
from build_roster import records, unpack
from db_reader import crc, need


def require(ok,msg):
    if not ok: raise ValueError(msg)


def digest(b): return sha256(b).hexdigest()


def edit_table(data,table,match):
    t=unpack(data)[table]
    out=bytearray(data)
    start=t.start+40+16*len(t.fields)
    expected=[]
    for i,r in enumerate(records(data,table)):
        fields=match(r)
        expected.append(r|fields)
        addr=start+i*t.size
        word=int.from_bytes(out[addr:addr+t.size],'little')
        for key,val in fields.items():
            kind,off,w=t.fields[key]
            need(kind==3 and 0<=val<1<<w,'Bad value for '+key)
            mask=((1<<w)-1)<<off
            word=(word&~mask)|(val<<off)
        out[addr:addr+t.size]=word.to_bytes(t.size,'little')
    pack_into('<I',out,t.end,crc(out[t.start+40:t.end]))
    need(records(out,table)==expected,'Table readback differs: '+table)
    return bytes(out)


def patch(d,table,rule):
    t=unpack(d)[table]; old=records(d,table); edits=[rule(x) for x in old]
    masks={}
    for i,edit in enumerate(edits):
        start=t.start+40+16*len(t.fields)+i*t.size
        for k in edit:
            typ,off,w=t.fields[k];require(typ==3,'Unexpected writable type')
            for bit in range(off,off+w):
                j=start+bit//8;masks[j]=masks.get(j,0)|(1<<(bit%8))
    masks.update({j:255 for j in range(t.end,t.end+4)})
    new=edit_table(d,table,rule)
    require(len(d)==len(new) and all(not ((a^b)&~masks.get(i,0)) for i,(a,b) in enumerate(zip(d,new)) if a!=b),f'Unintended bits in {table}')
    require(records(new,table)==[x|e for x,e in zip(old,edits,strict=True)],f'Decode mismatch {table}')
    require(int.from_bytes(new[t.end:t.end+4],'little')==crc(new[t.start+40:t.end]),f'CRC mismatch {table}')
    return new


def write(p,b):
    with p.open('xb') as f:f.write(b)
    require(p.read_bytes()==b,f'Disk mismatch {p.name}')
