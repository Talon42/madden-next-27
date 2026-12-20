"""Shared Madden roster archive readback and guarded rebuild primitives."""
from struct import pack_into

from db_reader import archive_layout, directory, read_table, need, crc, free_chain


def unpack(db):
    return {n:read_table(db,s,e) for n,s,e in directory(db)[1]}


def records(db,name):
    _,s,e = next(row for row in directory(db)[1] if row[0]==name)
    table = read_table(db,s,e)
    return list(table.records(db,table.fields))


def encode(t,row):
    value = 0
    for key,(kind,bit,width) in t.fields.items():
        field = row[key]
        if kind==0:
            field = int.from_bytes(field.encode('latin1'),'little')
        need(0<=field<1<<width, f'{key} overflow {field}')
        value |= field<<bit
    return value.to_bytes(t.size,'little')


def rebuild(db,changes,capacities=None):
    end,locations = directory(db)
    out = bytearray(db[:end+4])
    for i,(name,start,stop) in enumerate(locations):
        pos = len(out)-4
        pack_into('<I',out,28+i*8,pos-end)
        if name not in changes and name not in (capacities or {}):
            out.extend(db[start+4:stop+4])
            continue
        t = read_table(db,start,stop)
        need(not free_chain(db,t,name), "Whole-row rebuild requires no deleted slots: "+name)
        rows = changes.get(name,[])
        if name not in changes:
            need(t.used==0,'Expected empty template')
        cap = max(len(rows),(capacities or {}).get(name,t.cap))
        at = start+40+16*len(t.fields)
        sparse = at==stop and not t.used
        need(sparse or at+t.size*t.cap==stop,'Unexpected table trailer '+name)
        out.extend(db[start+4:at])
        pack_into('<HH',out,pos+20,cap,len(rows))
        pack_into('<I',out,pos+36,crc(out[pos+4:pos+36]))
        for row in rows:
            out.extend(encode(t,row))
        if not sparse or rows:
            out.extend(bytes((cap-len(rows))*t.size))
        out.extend(crc(out[pos+40:]).to_bytes(4,'little'))
    pack_into('<I',out,8,len(out))
    pack_into('<I',out,20,crc(out[:20]))
    pack_into('<I',out,end,crc(out[24:end]))
    checked = unpack(out)
    for name,rows in changes.items():
        need(not free_chain(out,checked[name],name),"Rebuilt table has deleted slots: "+name)
        need(name in checked and records(out,name)==rows,'Readback failed '+name)
    return bytes(out)


def archive(data,updates):
    base,entries = archive_layout(data)
    out = bytearray(data[:entries[0][1]])
    for i,(slot,start,length) in enumerate(entries):
        out.extend(bytes((-len(out))%64))
        member = updates.get(i,data[start:start+length])
        pack_into('<II',out,slot,len(out)-base,len(member))
        out.extend(member or bytes(64))
    out.extend(bytes((-len(out))%64))
    pack_into('<I',out,base+4,len(out)-base)
    for i,(_,o,l) in enumerate(archive_layout(out)[1]):
        _,s,n = entries[i]
        need(out[o:o+l]==updates.get(i,data[s:s+n]),'Archive readback')
    return bytes(out)


def member(data,index):
    _,start,size = archive_layout(data)[1][index]
    return data[start:start+size]


def changed_members(before,after):
    n=len(archive_layout(before)[1])
    need(len(archive_layout(after)[1])==n,'Archive member count changed')
    return {i for i in range(n) if member(before,i)!=member(after,i)}
