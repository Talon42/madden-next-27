"""Extend only the decoded 16/7 object graph. Never repack UIS_GRP_ALL."""
from pathlib import Path
import runpy,struct
here=Path(__file__).resolve().parent
output=here.parent/'Build Output'
output.mkdir(parents=True,exist_ok=True)
ns=runpy.run_path(str(here/'build-cancel.py'))
s=ns['s']
b=ns['out']
branch=ns['branch']
def u(p):return struct.unpack_from('<I',b,p)[0]
def w(p,x):struct.pack_into('<I',b,p,x)
def f(p,x):struct.pack_into('<f',b,p,x)
def add(x):
    b.extend(bytes(-len(b)%4))
    pos=len(b)
    b.extend(x)
    return pos
def pack(*args):return struct.pack('<'+'I'*len(args),*args)
# The root's popup arrays are native VM arrays: dimension count, extent,
# then elements. Both stock extents are eleven. The VM clamps out-of-range
# reads AND writes to the last element, so a twelve-row popup on stock
# storage overwrites Progression and reads Edit for both final rows.
# Root properties are addressed relative to object 0's scene-buffer pointer.
# Allocate independent twelve-element arrays in the expanded scene, leaving
# the adjacent root fields and standalone scene intact.
root=u(48)
assert root==0x24be4
def array_refs(scene,offset):
    operand=pack(offset)
    return [i for i in range(0x8a000,len(s)-6)
            if scene[i] in (0x5f,0x60) and scene[i+1:i+5]==operand]

for old,initial,expected_refs in [(0x168,[1]*11,50),(0x19c,list(range(1,12)),5)]:
    assert s[root+old:root+old+52]==pack(1,11,*initial)
    refs=array_refs(s,old)
    assert len(refs)==expected_refs
    if old==0x168:
        # The new eligibility assignment in build-layout's trampoline.
        refs.append(0xae175)
    assert sorted(refs)==array_refs(b,old)
    new=add(pack(1,12,*initial,0))-root
    for pc in refs:
        w(pc+1,new)
    assert not array_refs(b,old)
    assert array_refs(b,new)==sorted(refs)
    assert u(root+new)==1 and u(root+new+4)==12
    assert b[root+old:root+old+52]==s[root+old:root+old+52]
    print('Expanded popup array',hex(old),'->',hex(new),'with',len(refs),'references')
# Reserve room for an additional button at the end of the contiguous
# property area. Move the first eleven shape records as a unit.
base=0x5d694
src=0x5b954
size=0x340
shapeEnd=base+11*76
moved=add(s[base:shapeEnd])
refs=[i for i in range(0xe19c,0x24be4,4) if base<=u(i)<shapeEnd]
assert [u(i) for i in refs]==list(range(base,shapeEnd,76))
for i in refs:w(i,moved+u(i)-base)
# Clone Progression's five-object subtree, including all private references.
assert u(0)==1416 and u(4)==48
table=add(s[48:0x6ed0]+s[48+1411*20:0x6ed0])
w(0,1421);w(4,table)
def row(i):return table+i*20
desc=add(s[0xe130:0xe19c])
links=add(s[0x24aa4:0x24be4])
b[base:base+size]=s[src:src+size]
def remap(x):
    for lo,hi,new in [(src,src+size,base),(0xe130,0xe19c,desc),(0x24aa4,0x24be4,links),(1411,1416,1416)]:
        if lo<=x<hi:return new+x-lo
    return x
for lo,n in [(row(1416),100),(desc,108),(links,320),(base,size)]:
    for p in range(lo,lo+n,4):w(p,remap(u(p)))
assert u(row(1416))==base and u(links+16)==1417
# Give both writable string slots independent storage.
assert u(8)==775 and u(16)==188
# Each text shape points to its string descriptor relative to the
# shape start. The loader fixes up the active table only.
clone=add(s[0x7d170:0x7d1c0])
strings=add(s[0x7de50:0x7de50+775*12]+bytes(48))
w(8,779);w(12,strings)
refs=[]
for shape in range(0x5d694,0x7db60,4):
    if s[shape+2:shape+4] not in (b'\x0b\x01',b'\x0c\x01',b'\x0d\x01',b'\x0f\x01'):continue
    old=shape+u(shape+32)
    assert old in range(0x7de50,0x802a4,12)
    new=strings+old-0x7de50
    w(shape+32,new-shape)
    refs.append((shape,old))
assert len(refs)==296
for j in range(4):
    old=strings+(739+j)*12
    assert u(old)==1
    n=u(old+4)
    data=add(s[u(old+8):u(old+8)+n+1])
    new=strings+(775+j)*12
    b[new:new+12]=pack(1,n,data)
    if j<2:
        w(base+[0xc8,0xd4][j],775+j)
    else:
        shape=clone+40*(j-2)
        ptr=base+0x334+8*(j-2)
        assert u(ptr)==0x7d170+40*(j-2)
        w(ptr,shape)
        w(shape+32,new-shape)
        refs.append((shape,0x7de50+(739+j)*12))
for shape,old in refs:
    new=shape+u(shape+32)
    assert new in range(strings,strings+779*12,12)
    assert b[new:new+8]==s[old:old+8]
    n=u(new+4)
    assert b[u(new+8):u(new+8)+n]==s[u(old+8):u(old+8)+n]
print('Validated',len(refs),'relative text references')
slots=add(s[0x7db60:0x7de50]+pack(base+0xc8,base+0xd4))
w(16,190);w(20,slots)
# Register an independent twelfth child and its native click callback.
assert u(0xdcf0)==11 and u(0xdcf4)==0x23dcc
children=add(s[0x23dcc:0x23e24]+pack(0xffffffff,1416))
w(0xdcf0,12);w(0xdcf4,children)
click=add(s[0xaac5e:0xaac73]);w(click+2,12)
parent=row(1348)
q=u(parent+16)
assert u(parent+12)==39
events=add(s[q:q+23*8]+pack(0xffffc000,1416)+s[q+23*8:q+36*8]+pack(0x170000+1416,click)+s[q+36*8:q+39*8])
w(parent+12,41);w(parent+16,events)
# Keep existing labels and layout calculations. Reserve room on the right
# by scaling the entire row, including its hit-test coordinate system.
f(0x5abfc+44,0.93)
f(base+8,965.0);f(base+12,-18.0)
assert u(0x5abfc+8)==0x42780000
def divert(pc,body):
    start=add(body)
    b[pc:pc+6]=branch(pc,start)
    return start
# Initialize after the standard eleven width reads, before layout.
assert s[0xab18a:0xab192]==bytes.fromhex('41 10 fd ff ff ff 1a 43')
init=bytes.fromhex('41 10 f5 00 00 00 6f 57 98 2a 00 00 fc ff 43 a5 95 0a 00 42 42 42')
enable=bytes.fromhex('41 10 01 00 00 00 57 98 2a 00 00 fc ff 43 97 94 0a 00 42 42 42')
divert(0xab18a,init+enable+s[0xab18a:0xab199])
# Match the position calculation used for Progression, substituting
# Progression's measured start and width as the preceding button.
assert s[0xa9d58:0xa9d74]==bytes.fromhex(
    '55 0c 01 00 00 fd ff 55 e0 00 00 00 fc ff 2a 11 00 00 80 3f 2a 56 60 0d 00 00 fc ff')
xedit=base-0x5abfc+8
assert xedit==0x2aa0
place=bytearray(s[0xa9d58:0xa9d74])
for off,val in [(1,0x110),(8,0xe4),(22,xedit)]:
    struct.pack_into('<I',place,off,val)
assert s[0xa9d82:0xa9da0].endswith(b'\x42\x44')
divert(0xa9d82,place+s[0xa9d82:0xa9da0])
# Move the final marker past Edit on the eleven-button layout.
end=bytearray(s[0xa9fbf:0xa9fdd])
struct.pack_into('<I',end,1,xedit)
struct.pack_into('<I',end,8,base-0x5abfc+0xbc)
divert(0xa9fbf,end)
# Leave the shared button class untouched. Only the top row's own
# horizontal scale changes. Include the new control in hover checks.
assert s[0xaabff:0xaac06]==bytes.fromhex('55 b0 00 00 00 fc ff')
hover=bytearray(s[0xaaad7:0xaaaeb])
struct.pack_into('<I',hover,2,base-0x5abfc)
assert hover[-1]==0x1b
def trampoline(pc,body,ret):
    at=add(body)
    b.extend(branch(len(b),ret))
    b[pc:pc+6]=branch(pc,at)
trampoline(0xaa9cd,hover,0xaaaeb)
trampoline(0xaabff,bytes.fromhex('10 0c 00 00 00'),0xaac06)
assert b[0xaac06]==0x33
assert u(click+2)==12 and u(click+13)==0xaa637
assert b[0xaac5e:0xaad45]==s[0xaac5e:0xaad45]
assert b[0xab18a+6:0xab199]==s[0xab18a+6:0xab199]
assert all(u(row(i))==struct.unpack_from('<I',s,48+i*20)[0] for i in range(1416))
print('Top object',hex(base),'callback',hex(click),'size',len(b))
# Emit only the changed spans, relative to the stock decoded scene.
with (output/'Flow.inc').open('w') as file:
    print('constexpr size_t topSize=%d;'%len(b),file=file)
    print('void ApplyTop(unsigned char* dst){',file=file)
    i=0
    while i<len(b):
        if i<len(s) and s[i]==b[i]:i+=1;continue
        a=i
        while i<len(b) and i-a<512 and (i>=len(s) or b[i:i+8]!=s[i:i+8]):i+=1
        print('{static constexpr unsigned char x[]={'+','.join(map(str,b[a:i]))+'}; std::memcpy(dst+%d,x,sizeof x);}'%a,file=file)
    print('}',file=file)



# Information (7/11) is shared with standalone Create/Edit. Generate a
# Franchise-only copy: preserve the display strings, turn off text entry,
# and skip both name keyboard-popup paths, leaving other controls intact.
info=ns['v']['member'](ns['v']['member'](ns['data'],7),11)
sha=bytes.fromhex('69661a0c64c6f520782a5c1a1a1fb55b16fd2b537e656931f3c14afe6f15c840')
assert len(info)==347258 and ns['v']['sha256'](info).digest()==sha
assert [ns['v']['get_label'](info,i) for i in (51,52)]==['First Name','Last Name']
patches=[]
for at,obj in [(0x54827,0x9d8),(0x5487c,0xb84)]:
    assert info[at:at+21]==b'\x41'+ns['lit'](1)+b'\x57'+pack(obj)+bytes.fromhex('f9 ff 43 f8 af 04 00 42 42 42')
    patches.append((at+2,b'\x00'))
activate,end=0x5409b,0x54153
assert info[activate:activate+7]==b'\x41'+ns['lit'](46)+b'\x6f' and info[end]==0x44
assert info[0x54969:0x5496e]==b'\x43'+pack(activate)
assert info[activate:end].count(ns['lit'](0x80000003))==2
patches.append((activate,branch(activate,end)))
# The inline widgets have separate clickable focus and typed-character
# callbacks. Keep lifecycle, draw, and focus-loss callbacks. Remove hit
# testing so keyboard navigation and clicks cannot pick the name boxes.
entry_events=[(0xfffe8000,0x4a8ef),(0xfff58000,0x4a957),
              (0xfffc8000,0x4a9bd),(0xfffb8000,0x4a9d9),
              (0x188000,0x4a9e8),(0x178000,0x4ab1c),
              (0x208000,0x4ab29),(0x218000,0x4abe9)]
blocked={0xfff58000,0x188000,0x218000}
kept=[event for event in entry_events if event[0] not in blocked]
for index,prop,events in [(19,0x15b54,0x8568),(223,0x15d00,0xb8a8)]:
    slot=48+20*index
    assert struct.unpack_from('<5I',info,slot)[0::3]==(prop,8)
    assert struct.unpack_from('<I',info,slot+16)[0]==events
    assert list(struct.iter_unpack('<2I',info[events:events+64]))==entry_events
    patches.extend(((slot+12,pack(len(kept))),
                    (events,b''.join(pack(*event) for event in kept)+bytes(8*len(blocked)))))
# Make the names look inactive rather than like two editable text boxes:
# remove border/fill vertices, and keep the two text layers in muted gray.
for at in (0x37478,0x374c4,0x37538,0x37584,0x37620,0x3766c,0x376e0,0x3772c):
    assert info[at:at+20]==bytes.fromhex('00000000 ffffffff ffffffff 00000000 00000000')
    patches.append((at+20,bytes(16)))
for at,j in [(0x37510,80),(0x375d0,81),(0x376b8,86),(0x37778,87)]:
    assert info[at:at+4]==bytes.fromhex('10000d01')
    assert info[at+24:at+28] in (b'\xff'*4,bytes.fromhex('000000ff'))
    desc=at+struct.unpack_from('<I',info,at+32)[0]
    assert desc==0x44edc+12*j
    patches.append((at+24,bytes.fromhex('929292ff')))
patched=bytearray(info)
changed=set()
for at,part in patches:
    indexes=set(range(at,at+len(part)))
    assert not indexes & changed
    changed.update(indexes)
    patched[at:at+len(part)]=part
assert ns['target'](patched,activate)==end
assert all(a==b or i in changed for i,(a,b) in enumerate(zip(info,patched)))
for index,events in [(19,0x8568),(223,0xb8a8)]:
    assert struct.unpack_from('<I',patched,48+20*index+12)[0]==len(kept)
    assert list(struct.iter_unpack('<2I',patched[events:events+len(kept)*8]))==kept
with (output/'ReadOnlyNames.inc').open('w',encoding='ascii') as file:
    print('constexpr size_t infoSize=%d;'%len(info),file=file)
    print('constexpr unsigned char infoSha[]={'+','.join(map(str,sha))+'};',file=file)
    print('void ApplyReadOnlyNames(unsigned char* dst){',file=file)
    for at,part in patches:
        print('{static constexpr unsigned char x[]={'+','.join(map(str,part))+'}; std::memcpy(dst+%d,x,sizeof x);}'%at,file=file)
    print('}',file=file)
print('Validated Franchise-only first and last name lock spans')
