import pathlib,re,struct,hashlib,sys
from collections import Counter

def unpack(b,z):
 data=b+b'\0\0\0'; at=0; out=bytearray()
 def peek(n):
  ix=at//8
  bits=(data[ix]<<16)|(data[ix+1]<<8)|data[ix+2]
  return (bits>>(24-at%8-n))&((1<<n)-1)
 def take(n):
  nonlocal at
  x=peek(n);at+=n;return x
 def tree(n):
  t={}; bits=0
  for k,i in sorted((take(4),i) for i in range(n)):
   if k:t[(bits>>(15-k),k)]=i;bits+=1<<(15-k)
  return t
 def sym(t):
  nonlocal at
  v=peek(15)
  for k in range(1,16):
   code=t.get((v>>(15-k),k))
   if code is not None:at+=k;return code
  raise ValueError(f'invalid tree at {at}')
 def val(i,g,base):
  if i<2*g:return i+base
  n=i//g-1;return base+(g+i%g)*(1<<n)+take(n)
 while len(out)<z:
  take(1);a=tree(285);d=tree(30)
  while len(out)<z:
   c=sym(a)
   if c<256:out.append(c)
   elif c==256:break
   else:
    l=227 if c==284 else val(c-257,4,3);dist=val(sym(d),2,1)
    for _ in range(l):out.append(out[-dist])
 assert len(out)==z
 return bytes(out)
seen=set(); counts=Counter()
rx=re.compile(rb'player.?management|create.a.player|edit.?player|player.?edit|equipment|roster.?management|player.?creation',re.I)
def walk(b,name,depth=0):
 if depth>5 or b[:4]!=b'TERF' or len(b)<64:return
 p=0; pos={}
 while p+8<=len(b):
  tag,n=struct.unpack_from('<4sI',b,p)
  if n<8 or p+n>len(b):break
  pos[tag]=p;p+=n
 if b'DIR1' not in pos or b'DATA' not in pos:return
 for i in range(struct.unpack_from('<H',b,14)[0]):
  d=pos[b'DIR1']+8+8*i; start,n=struct.unpack_from('<II',b,d)
  if start+n+pos[b'DATA']>len(b):continue
  t,z=struct.unpack_from('<II',b,pos[b'COMP']+8+8*i) if b'COMP' in pos else (0,n)
  p=b[pos[b'DATA']+start:pos[b'DATA']+start+n]
  key=f'{name}/{i}'; h=hashlib.sha256(p).digest()
  if h in seen:continue
  seen.add(h);counts['unique']+=1
  if t==5 and z<=12000000:
   try:p=unpack(p,z)
   except (ValueError,IndexError,AssertionError):counts['codec_error']+=1;continue
  elif t!=0:continue
  if p[:4]==b'TERF':walk(p,key,depth+1);continue
  matches=set()
  for m in re.finditer(rb'[\x20-\x7e]{5,}',p):
   token=m.group()
   if len(token)<=140 and rx.search(token):matches.add(token.decode())
  if matches:print(key,len(p),sorted(matches)[:24],flush=True)
root=pathlib.Path(sys.argv[1])
for name in ['UIS_GRP_ALL','UIS_GRP_POPUPS','UIS_LIB_FRONT_END','UIS_LIB_COMMON','UIS_LIB_GAMEMODEL']:
 print('Scanning',name,flush=True)
 walk((root/(name+'.dat')).read_bytes(),name)
print(counts)