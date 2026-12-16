"""Read-only preflight for the Patch 6 Franchise native-editor asset bridge."""
from hashlib import sha256
import pathlib, struct, sys

ns = {}
src = pathlib.Path(__file__).with_name('scan-edit-scenes.py').read_text(encoding='ascii')
exec(src.split('seen=set()')[0], ns)
UNPACK = ns['unpack']
ARCHIVE = '487781270144fb7792f199bf0b5f766cfb1edbd75c9de60597bf12e1a0834877'
SHARED = '0b02ddaabaaa6d827195b5959bbfd16ca3f5cf2a3c99a6792456fb0031a3d455'
EDITOR = 'b6e1f029d05cde55e85bdd5f14e1164d7cd003bd6e1b33647b1cf11ed12d08d7'
SHARED_SEQUENCE = bytes.fromhex('6f 57 18 60 03 00 f9 ff 43 53 ad 0a 00 42 42 42 42')

def require(ok, msg):
    if not ok:
        raise ValueError(msg)

def member(blob, idx):
    chunks, p = {}, 0
    require(blob[:4] == b'TERF' and 0 <= idx < struct.unpack_from('<H',blob,14)[0],
            'archive or member mismatch')
    while p+8 <= len(blob):
        tag, size = struct.unpack_from('<4sI',blob,p)
        require(8 <= size <= len(blob)-p and tag not in chunks,'bad archive chunk')
        chunks[tag] = p, size
        p += size
    directory, dsize = chunks[b'DIR1']
    data, size = chunks[b'DATA']
    require(8+8*(idx+1) <= dsize,'directory entry outside chunk')
    off, extent = struct.unpack_from('<II',blob,directory+8+8*idx)
    require(8<=off<=size and extent<=size-off,'member outside data chunk')
    raw = blob[data+off:data+off+extent]
    if b'COMP' not in chunks:
        return raw
    header, csize = chunks[b'COMP']
    require(8+8*(idx+1) <= csize,'compression entry outside chunk')
    codec, n = struct.unpack_from('<II',blob,header+8+8*idx)
    require(codec in (0,5) and n <= 12_000_000,'unsupported compression')
    return UNPACK(raw,n) if codec == 5 else raw

def u32(blob, at):
    return struct.unpack_from('<I',blob,at)[0]

def literal(v):
    return b'\x10'+struct.pack('<I',v)

def get_label(blob, i):
    p=u32(blob,12)
    require(i < u32(blob,8),'string index unavailable')
    t,n,at=struct.unpack_from('<III',blob,p+i*12)
    require(t==1 and at+n<=len(blob),'expected bounded string')
    return blob[at:at+n].rstrip(b'\0').decode('ascii')

def only_offset(blob, signature):
    p=blob.find(signature)
    require(p >= 0 and blob.find(signature,p+1)<0,'opcode signature missing or ambiguous')
    return p

def verify(blob):
    require(sha256(blob).hexdigest()==ARCHIVE,'unsupported UI archive')
    roster_group=member(blob,7)
    franchise_group=member(blob,16)
    roster=member(roster_group,14)
    require(sha256(roster).hexdigest()==SHARED and member(franchise_group,7)==roster,
            'shared Team Management template differs')
    editor=member(roster_group,17)
    require(sha256(editor).hexdigest()==EDITOR and member(franchise_group,17)!=editor,
            'editor scene mismatch')
    for mode in (0,1):
        route=b'\x41'+literal((17<<16)|7)+literal(mode)+b'\x71\x01\x42\x41'+literal((17<<16)|7)+literal(255)+b'\x72'
        p=only_offset(roster,route)
        require(p == (0xad4b2,0xad506)[mode], 'editor transition moved')
        print(f'Existing editor route mode {mode}: 0x{p:06X} -> Rosters 7/17')
    for name,first,count in (('Franchise top A',217,11),('Franchise top B',228,11),('Standalone top',239,7)):
        out=[]
        for i in range(count):
            label=get_label(roster,first+i)
            p=only_offset(roster,b'\x41'+literal(i+1)+literal(first+i)+SHARED_SEQUENCE)
            out.append(f'{i+1}:{label}@{p:06X}')
        print(name+': '+', '.join(out))
    for i in range(262,273):
        signature=literal(i)+bytes.fromhex('6f 10 fb ff ff ff 1a 0e')
        print(f'Franchise popup label {get_label(roster,i)}: 0x{only_offset(roster,signature):06X}')
    print('Pinned menu preflight passed. No asset, game, or save was modified.')

if __name__ == '__main__':
    verify(pathlib.Path(sys.argv[1]).read_bytes())
