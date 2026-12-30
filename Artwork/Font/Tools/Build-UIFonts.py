"""Build exactly the accepted Sofia Sans UI font pack from official OFL font sources and local Madden data. No interim font or live game dependency."""
from pathlib import Path
import argparse, json, hashlib, struct, itertools, math, collections
import numpy as np
from PIL import Image, ImageDraw
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.pens.recordingPen import DecomposingRecordingPen,RecordingPen
from fontTools.pens.qu2cuPen import Qu2CuPen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.transformPen import TransformPen
sha=lambda b:hashlib.sha256(b).hexdigest()
FACE={}
def face(f,weight,italic=False):
 key=(f,weight,italic)
 if key in FACE:return FACE[key]
 p=S/f/(f+('-Italic' if italic else '')+'[wght].ttf');t=instantiateVariableFont(TTFont(p),{'wght':weight},inplace=True)
 cmap=t.getBestCmap();assert all(c in cmap for c in range(32,127));hd=t['hmtx'].metrics;gs=t.getGlyphSet();kp={}
 tab=t['GPOS'].table;ids=sorted({i for rec in tab.FeatureList.FeatureRecord if rec.FeatureTag=='kern' for i in rec.Feature.LookupListIndex});names=set(cmap[c] for c in range(32,127))
 # Native pair kerning consumes XAdvance only. Respect first matching subtable per lookup.
 for idx in ids:
  lk=tab.LookupList.Lookup[idx];matched=set()
  for sub in lk.SubTable:
   if lk.LookupType==9:assert sub.ExtensionLookupType==2;sub=sub.ExtSubTable
   else:assert lk.LookupType==2
   assert sub.ValueFormat1==4 and sub.ValueFormat2==0
   if sub.Format==1:
    for l,pairs in zip(sub.Coverage.glyphs,sub.PairSet):
     if l not in names:continue
     for v in pairs.PairValueRecord:
      r=v.SecondGlyph;k=(l,r)
      if r in names and k not in matched:kp[k]=kp.get(k,0)+v.Value1.XAdvance;matched.add(k)
   elif sub.Format==2:
    for l in names.intersection(sub.Coverage.glyphs):
     cl=sub.ClassDef1.classDefs.get(l,0)
     for r in names:
      k=(l,r)
      if k in matched:continue
      cr=sub.ClassDef2.classDefs.get(r,0);v=sub.Class1Record[cl].Class2Record[cr].Value1
      kp[k]=kp.get(k,0)+(v.XAdvance if v else 0);matched.add(k)
   else:raise ValueError(sub.Format)
 # Native digital strikes retained; true default proportional digits for the
 # ordinary text faces (native one-character records have no feature context).
 ret=dict(t=t,p=p,cmap=cmap,hd=hd,gs=gs,kp=kp,f=f,weight=weight,italic=italic);FACE[key]=ret;return ret
def round_int(v):return int(math.floor(v+.5)) if v>=0 else int(math.ceil(v-.5))

def bounds(c,sx,sy,shear):
 pen=BoundsPen(GS);tp=TransformPen(pen,(sx,0,shear*sy,sy,0,0));GS[CM[c]].draw(tp);return pen.bounds

def raster(c,sx,sy,shear,erosion,baseline,advance,S=20):
 # Exact native outline origin, integer logical bbox. Scaling/slant
 # common to entire strike, not individually optimized.
 x0,y0,x1,y1=bounds(c,sx,sy,shear);l=math.floor(x0+1e-8);r=math.ceil(x1-1e-8);top=math.floor(baseline-y1+1e-8);bot=math.ceil(baseline-y0-1e-8);w=r-l;h=bot-top
 assert w>0 and h>0 and w<=255 and h<=255 and -128<=l<=127 and -128<=top<=127 and -128<=advance<=127
 def tr(p):x,y=p;return np.array([(sx*x+shear*sy*y-l)*S,(baseline-sy*y-top)*S],float)
 contours=[];out=[];cur=None
 for op,coords in PATH[c]:
  if op=='moveTo':
   assert not out;cur=tr(coords[0]);out=[cur]
  elif op=='lineTo':
   cur=tr(coords[0]);out.append(cur)
  elif op=='curveTo':
   assert len(coords)%3==0
   for j in range(0,len(coords),3):
    p1,p2,p3=map(tr,coords[j:j+3]);length=np.linalg.norm(cur-p1)+np.linalg.norm(p1-p2)+np.linalg.norm(p2-p3);n=max(10,int(math.ceil(length/1.4)))
    for t in np.linspace(0,1,n+1)[1:]:out.append((1-t)**3*cur+3*(1-t)**2*t*p1+3*(1-t)*t*t*p2+t**3*p3)
    cur=p3
  elif op in ('closePath','endPath'):
   assert len(out)>=3
   contours.append(np.array(out));out=[]
  else:raise ValueError(op)
 assert not out and contours
 # Actual CFF contours nonzero winding; preserve hole geometry.
 winding=np.zeros((h*S,w*S),np.int16)
 for p in contours:
  signed=float(np.dot(p[:,0],np.roll(p[:,1],-1))-np.dot(p[:,1],np.roll(p[:,0],-1)))
  im=Image.new('1',(w*S,h*S));ImageDraw.Draw(im).polygon([tuple((q-.5).tolist())for q in p],fill=1)
  winding+=(np.array(im,dtype=np.int16) if signed>0 else -np.array(im,dtype=np.int16))
 binary=(winding!=0).astype(np.uint8)
 if erosion:
  # Uniform stroke inset in high-resolution logical space. Original outline
  # bounds/advance retained, no glyph-specific deformation. Supersampling.
  padded=np.pad(binary,2);dist=cv2.distanceTransform(padded,cv2.DIST_L2,5)[2:-2,2:-2]
  binary=(dist>erosion*sy*S).astype(np.uint8)
 assert binary.max()==1,('stroke vanished',c)
 alpha=np.round(binary.reshape(h*4,S//4,w*4,S//4).mean((1,3))*255).astype(np.uint8)
 assert alpha.max()>0
 return dict(code=c,width=w,height=h,advance=advance,b1=l,b2=top),alpha

def pack(glyphs,masks):
 # Deterministic shelf packing, one logical transparent pixel around cells.
 # Pack all glyphs sorted by height as texture only; metadata retains original code order.
 items=sorted(glyphs,key=lambda q:(-q['height'],-q['width'],q['code']))
 possible=[]
 for w in (64,128,256,512):
  if any(q['width']+2>w for q in items):continue
  x,y,row=1,1,0;rects={}
  for q in items:
   gw,gh=q['width'],q['height']
   if x+gw+1>w:x=1;y+=row+2;row=0
   rects[q['code']]=(x,y);x+=gw+2;row=max(row,gh)
  needed=y+row+1;h=1<<(needed-1).bit_length()
  if h>256:continue
  possible.append((w*h,w,h,rects))
 assert possible,'cannot pack within native 512x256'
 _,w,h,rect=min(possible,key=lambda q:(q[0],abs(q[1]-q[2])))
 atlas=np.zeros((h*4,w*4),np.uint8);occupancy=np.zeros((h,w),np.uint8)
 for q in glyphs:
  c=q['code'];x,y=rect[c];gw,gh=q['width'],q['height'];assert occupancy[y:y+gh,x:x+gw].max()==0;occupancy[y:y+gh,x:x+gw]=1
  q['x']=x;q['y']=y;z=masks[c];assert z.shape==(gh*4,gw*4);atlas[y*4:(y+gh)*4,x*4:(x+gw)*4]=z
 assert (atlas[np.repeat(np.repeat(occupancy==0,4,0),4,1)]==0).all()
 return w,h,atlas
def dot_fit(old,i):
 """Fit discrete digital lattice, then render clean rounded-square vector LEDs."""
 h,w=old.shape;a=old.astype(float)/255;mass=a.sum()
 if mass<=0:return np.repeat(np.repeat(old,4,0),4,1),{}
 yy,xx=np.mgrid[:h,:w];X=xx+.5;Y=yy+.5;best=None;R=8
 # The source glyphs reveal ~3 px lattice; optimize phase/period from actual dot ink.
 nominal=3.15 if i==1 else 2.88
 for pitch in [nominal-.15,nominal-.075,nominal,nominal+.075,nominal+.15]:
  phase=[]
  for axis in (X,Y):
   angle=np.angle(np.sum(a*np.exp(2j*np.pi*axis/pitch)));phase.append((angle/(2*np.pi)*pitch)%pitch)
  for dx in (-.24,0,.24):
   for dy in (-.24,0,.24):
    px=(phase[0]+dx)%pitch;py=(phase[1]+dy)%pitch
    xs=px+np.arange(-1,math.ceil(w/pitch)+1)*pitch;ys=py+np.arange(-1,math.ceil(h/pitch)+1)*pitch
    ix=np.argmin(abs(X[:,:,None]-xs),2);iy=np.argmin(abs(Y[:,:,None]-ys),2);cells=[]
    for yi,y in enumerate(ys):
     for xi,x in enumerate(xs):
      mask=(ix==xi)&(iy==yi);v=a[mask];m=v.sum()
      if v.size and m>=.65 and v.max()>=.32:cells.append((float(x),float(y),float(m)))
    if not cells:continue
    side=min(pitch*.82,max(.8,math.sqrt(mass/len(cells))+.05));rad=.20*side
    im=Image.new('L',(w*R,h*R));dr=ImageDraw.Draw(im);coords=[]
    for x,y,m in cells:
     # All complete vector dots fit the old glyph rectangle; edge dots are
     # shifted only the minimum amount necessary to avoid clipping.
     x=max(side/2,min(w-side/2,x));y=max(side/2,min(h-side/2,y))
     dr.rounded_rectangle(((x-side/2)*R,(y-side/2)*R,(x+side/2)*R-.5,(y+side/2)*R-.5),radius=rad*R,fill=255);coords.append((x,y,side,rad))
    z=np.array(im);low=z.reshape(h,R,w,R).mean((1,3));err=float(np.sqrt(np.mean(((low-old)/255)**2)));area=float(abs(low.sum()-old.sum())/max(1,old.sum()));score=err+.19*area
    if best is None or score<best[0]:best=(score,im,coords,pitch,err,area)
 if best is None:
  # Single faint punctuation dot: derive clean geometric center/area.
  x=float((a*X).sum()/mass);y=float((a*Y).sum()/mass);side=min(w,h,math.sqrt(mass)+.05);x=max(side/2,min(w-side/2,x));y=max(side/2,min(h-side/2,y))
  im=Image.new('L',(w*R,h*R));ImageDraw.Draw(im).rounded_rectangle(((x-side/2)*R,(y-side/2)*R,(x+side/2)*R-.5,(y+side/2)*R-.5),radius=.2*side*R,fill=255);best=(0,im,[(x,y,side,.2*side)],0,0,0)
 return np.array(best[1].resize((w*4,h*4),Image.Resampling.BOX)),dict(rounded_square_vectors=best[2],pitch=best[3],source_rmse=best[4],source_ink_error=best[5])


def apply_delta(base,delta):
 magic,size,n=struct.unpack_from('<8sQI',delta);assert magic==b'M05DLTA1' and 0<size<8*1024**3 and n<1000000
 out=bytearray();p=20
 for _ in range(n):
  op,length=struct.unpack_from('<BQ',delta,p);p+=9;assert length and len(out)+length<=size
  if op==0:
   at=struct.unpack_from('<Q',delta,p)[0];p+=8;assert at+length<=len(base);out+=base[at:at+length]
  elif op==1:
   assert p+length<=len(delta);out+=delta[p:p+length];p+=length
  else:raise ValueError(op)
 assert p==len(delta) and len(out)==size;return bytes(out)

def native_member(b,i):
 o,n=struct.unpack_from('<II',b,0xc8+i*8);f=b[0x180+o:0x180+o+n];assert f[:4]==b'FNTS';t=struct.unpack_from('<I',f,28)[0];w,h=struct.unpack_from('<HH',f,t+4);c=struct.unpack_from('<H',f,10)[0];fmt=struct.unpack_from('<I',f,t)[0];pix=np.frombuffer(f[t+16:t+16+w*h//2],np.uint8);a=np.stack([pix&15,pix>>4],axis=1).reshape(h,w)*17
 ko=struct.unpack_from('<I',f,24)[0];kern={}
 if ko:
  for j in range(struct.unpack_from('<I',f,ko)[0]):
   x,y,v=struct.unpack_from('<HHb',f,ko+4+j*8);kern[x,y]=v
 gs={x:dict(code=x,x=gx,y=gy,w=gw,h=gh,advance=adv,bx=bx,by=by,flag=flag)for x,gw,gh,gx,gy,adv,bx,by,flag in [struct.unpack_from('<HBBHHbbbb',f,32+12*j)for j in range(c)]}
 return f,a,gs,kern,fmt

def configure(p):
 global TT,UPM,GS,CM,HD,KP,PATH
 TT=p['t'];UPM=TT['head'].unitsPerEm;GS=p['gs'];CM=p['cmap'];HD=p['hd'];KP=p['kp'];PATH={}
 for c in range(33,127):
  rec=DecomposingRecordingPen(GS);GS[CM[c]].draw(rec);out=RecordingPen();rec.replay(Qu2CuPen(out,max_err=.1,all_cubic=True));PATH[c]=out.value

def ident(v):return sha(json.dumps(v,sort_keys=True,separators=(',',':')).encode())
def generate(i,b,approved):
 f,src,old,oldk,fmt=native_member(b,i);assert sha(f)==approved['source_member_sha256'];h,w=src.shape
 native_w=1<<(w-1).bit_length();native_h=1<<(h-1).bit_length();padded=np.zeros((native_h,native_w),np.uint8);padded[:h,:w]=src
 if i in (1,10):
  # Original LED role kept: procedural geometric dot lattice derived from local stock alpha, original metrics.
  atlas=np.repeat(np.repeat(padded,4,0),4,1);pw,ph=native_w,native_h;glyphs=[]
  for c,g in old.items():
   x,y,gw,gh=g['x'],g['y'],g['w'],g['h'];crop=src[y:y+gh,x:x+gw]
   if 33<=c<=126 and crop.max()>0:atlas[4*y:4*(y+gh),4*x:4*(x+gw)]=dot_fit(crop,i)[0]
   glyphs.append(dict(code=c,width=gw,height=gh,x=x,y=y,advance=g['advance'],b1=g['bx'],b2=g['by'],b3=g['flag'],role='digital_or_special_unchanged'))
  ker=[[a,b,v]for (a,b),v in sorted(oldk.items())]
 else:
  prof=approved['profile'];p=face(prof['family'],prof['weight'],prof['italic']);assert sha(p['p'].read_bytes())==approved['font_source_sha256'];configure(p);scale=prof['scale_x'];base=prof['baseline_y'];codes=[c for c in old if 32<=c<=126 and not(i==9 and c==35)];advance={c:round_int(HD[CM[c]][0]*scale)for c in codes};kern={(x,y):round_int(KP.get((CM[x],CM[y]),0)*scale)for x in codes for y in codes};kern={k:v for k,v in kern.items()if v};glyphs=[];masks={}
  for c,g in old.items():
   if c in codes and c!=32:
    q,z=raster(c,scale,scale,0,0,base,advance[c]);q['b3']=g['flag'];q['role']='sofia_vector';glyphs.append(q);masks[c]=z
   elif c==32 and c in codes:
    q=dict(code=32,width=1,height=1,advance=advance[c],b1=0,b2=0,b3=g['flag'],role='sofia_space');glyphs.append(q);masks[c]=np.zeros((4,4),np.uint8)
   else:
    q=dict(code=c,width=g['w'],height=g['h'],advance=g['advance'],b1=g['bx'],b2=g['by'],b3=g['flag'],role='stock_special');glyphs.append(q);masks[c]=np.repeat(np.repeat(src[g['y']:g['y']+g['h'],g['x']:g['x']+g['w']],4,0),4,1)
  pw,ph,atlas=pack(glyphs,masks);glyphs.sort(key=lambda q:q['code']);kern.update({q:v for q,v in oldk.items()if q[0]not in codes or q[1]not in codes});ker=[[x,y,v]for (x,y),v in sorted(kern.items())if v and -128<=v<=127]
 assert [pw,ph]==[approved['logical_width'],approved['logical_height']] and f[19]==approved['nominal']
 assert sha(atlas.tobytes())==approved['alpha_sha256'],(i,'alpha mismatch',sha(atlas.tobytes()),approved['alpha_sha256']);assert ident(glyphs)==approved['glyphs_sha256'],(i,'glyphs mismatch');assert ident(ker)==approved['kerning_sha256'],(i,'kerning mismatch')
 return f,padded,atlas,glyphs,ker

def arr(name,a):return f'alignas(4) constexpr unsigned char {name}[]={{\n'+''.join('  '+','.join(str(x)for x in a[i:i+24])+',\n' for i in range(0,len(a),24))+'};\n'
def signed(n):return n if -128<=n<128 else n-256 if 128<=n<=255 else (_ for _ in ()).throw(ValueError(n))
def glyphpack(g):return struct.pack('<HBBHHbbbb',int(g['code']),int(g['width']),int(g['height']),int(g['x']),int(g['y']),signed(g['advance']),signed(g['b1']),signed(g['b2']),signed(g['b3']))
def render_pack(b,out,profiles):
 faces=[];headers=bytearray();native_glyphs=bytearray();native_kerns=bytearray();glyphs=bytearray();kerns=bytearray();runs=[];native_faces=[];native_packed=bytearray()
 for i in range(19):
  f,padded,atlas,rows,ks=generate(i,b,profiles[i]);count=struct.unpack_from('<H',f,10)[0];k,t=struct.unpack_from('<II',f,24);ng=f[32:32+count*12];nk=f[k:k+4+8*struct.unpack_from('<I',f,k)[0]]if k else b'';native_go=len(native_glyphs);native_ko=len(native_kerns);native_glyphs+=ng;native_kerns+=nk;headers+=f[:32]
  codes=[struct.unpack_from('<H',ng,j)[0]for j in range(0,len(ng),12)];by={g['code']:g for g in rows};gs=b''.join(glyphpack(by[c])for c in codes);kb=struct.pack('<I',len(ks))+b''.join(struct.pack('<HHb3x',x,y,z)for x,y,z in ks)if ks else b'';go=len(glyphs);ko=len(kerns);glyphs+=gs;kerns+=kb;first=len(runs)
  for val,g in itertools.groupby(atlas.tobytes()):
   n=sum(1 for _ in g)
   while n>65535:runs.append((65535,val));n-=65535
   if n:runs.append((n,val))
  w,h=atlas.shape[1]//4,atlas.shape[0]//4;faces.append((w,h,native_go,native_ko,len(nk),go,ko,len(kb),count,t,k,len(f),first,len(runs)-first,True))
  nh,nw=padded.shape;native_faces.append((nw,nh,len(native_packed)));v=(padded.flatten()//17).astype(np.uint8);native_packed+=(v[::2]|(v[1::2]<<4)).tobytes();print('PASS exact strike',i,'atlas',w,h,flush=True)
 parts=['#pragma once\nnamespace SuppliedFontData {\nstruct Face { unsigned w,h,nativeGlyphOffset,nativeKernOffset,nativeKernBytes,glyphOffset,kernOffset,kernBytes,glyphCount,nativeAtlas,nativeKern,nativeExtent,first,count;bool enabled; };\nstruct Run {unsigned short n;unsigned char a;};\nconstexpr Face Faces[]={\n'];parts.extend('{'+','.join(str(x).lower()for x in f)+'},\n' for f in faces);parts.append('};\n');parts.extend(arr(k,v) for k,v in [('NativeHeaders',headers),('NativeGlyphs',native_glyphs),('NativeKerns',native_kerns or b'\0'),('Glyphs',glyphs),('Kerns',kerns or b'\0')]);parts.append('constexpr Run Runs[]={\n');parts.extend(''.join('{%d,%d},'%(n,a)for n,a in runs[i:i+12])+'\n' for i in range(0,len(runs),12));parts.append('};\n}\n');p=out/'SuppliedFontData.generated.h';p.write_text(''.join(parts));assert sha(p.read_bytes())=='88608771c230ac80f30e4d01df34a20f7f812b2485fecb11466676147949b1c3'
 native='#pragma once\nnamespace UiFontData {\nstruct Face {unsigned w,h,nativeFirst,unusedAtlasFirst,unusedAtlasCount,unusedAliasFirst,unusedAliasCount;};\nconstexpr Face Faces[]={\n'+''.join('{'+','.join(map(str,(*f,0,0,0,0)))+'},\n'for f in native_faces)+'};\n'+arr('NativePacked',native_packed)+'constexpr unsigned Native(Face f,unsigned p){return (NativePacked[f.nativeFirst+p/2]>>((p&1)*4))&15u;}\n}\n';(out/'UiFontData.generated.h').write_text(native)
 print('PASS exact accepted supplied bank',sha(p.read_bytes()),'native verifier only',sha((out/'UiFontData.generated.h').read_bytes()))

def editable_pack(b,out):
 # Exact accepted natural-width editable bank. Preserve all native cursor advances,
 # kerning, flags and special glyphs; prefer real wider Sofia outlines where they fit.
 f,src,old,k,fmt=native_member(b,13);assert len(old)==101
 families=['SofiaSans','SofiaSansSemiCondensed','SofiaSansCondensed','SofiaSansExtraCondensed']
 choices={}
 for name in families:
  p=face(name,400,False);configure(p);sc=8.0/p['t']['OS/2'].sCapHeight
  for c,g in old.items():
   if not 33<=c<=126:continue
   q,z=raster(c,sc,sc,0,0,10,g['advance']);q['b3']=g['flag']
   l,t,r,bt=Image.fromarray(z).getbbox();crop=z[:,l:r];cw=crop.shape[1];adv=g['advance']
   if cw>adv*4-2:continue
   target=(adv*4-cw)//2;x0=target//4;pad=target%4;w=(pad+cw+3)//4
   mask=np.zeros((z.shape[0],w*4),np.uint8);mask[:,pad:pad+cw]=crop
   q.update(width=w,b1=x0)
   choices.setdefault(c,[]).append((name,q,mask))
 assert all(c in choices for c in range(33,127))
 selected={c:0 for c in choices}
 def getbank():
  glyphs=[];masks={}
  for c,x in old.items():
   if c in selected:
    _,q,mask=choices[c][selected[c]];q=q.copy()
   else:
    q=dict(code=c,width=x['w'],height=x['h'],advance=x['advance'],b1=x['bx'],b2=x['by'],b3=x['flag'])
    mask=np.repeat(np.repeat(src[x['y']:x['y']+x['h'],x['x']:x['x']+x['w']],4,0),4,1)
   glyphs.append(q);masks[c]=mask
  return glyphs,masks
 def collisions(gs,ms):
  by={q['code']:q for q in gs};bad=[]
  for l in range(33,127):
   for r in range(33,127):
    x,y=by[l],by[r];a0,b0=ms[l],ms[r]
    dx=(x['advance']+k.get((l,r),0)+y['b1']-x['b1'])*4;dy=(y['b2']-x['b2'])*4
    L=max(0,dx);R=min(a0.shape[1],dx+b0.shape[1]);T=max(0,dy);B=min(a0.shape[0],dy+b0.shape[0])
    if L<R and T<B and ((a0[T:B,L:R]>=128)&(b0[T-dy:B-dy,L-dx:R-dx]>=128)).any():bad.append((l,r))
  return bad
 for attempt in range(100):
  gs,ms=getbank();bad=collisions(gs,ms)
  if not bad:break
  cts=collections.Counter(c for pair in bad for c in pair if selected[c]+1<len(choices[c]))
  assert cts,bad
  c=cts.most_common(1)[0][0];selected[c]+=1
 else:raise ValueError('Unresolved editable glyph collisions')
 w,h,alpha=pack(gs,ms);gs.sort(key=lambda q:q['code']);packed=b''.join(glyphpack(q)for q in gs);raw=f[32:32+1212]
 assert len(packed)==1212 and list(old)==[q['code']for q in gs] and (w,h)==(128,128)
 assert all(packed[i+8]==raw[i+8] and packed[i+11]==raw[i+11] for i in range(0,1212,12))
 for q in gs:
  c=q['code'];g=old[c]
  if c not in selected:
   assert (q['width'],q['height'],q['b1'],q['b2'])==(g['w'],g['h'],g['bx'],g['by'])
   assert np.array_equal(ms[c],np.repeat(np.repeat(src[g['y']:g['y']+g['h'],g['x']:g['x']+g['w']],4,0),4,1))
 rr=[]
 for val,group in itertools.groupby(alpha.ravel().tolist()):
  n=sum(1 for _ in group)
  while n>65535:rr.append((65535,val));n-=65535
  if n:rr.append((n,val))
 parts=['#pragma once\nnamespace EditableFontData {\nstruct Run {unsigned short n;unsigned char a;};\nconstexpr unsigned Strike=13, Width=%d, Height=%d;\nconstexpr Run Runs[]={\n'%(w,h)]
 parts.extend(''.join('{%d,%d},'%(n,v)for n,v in rr[i:i+12])+'\n'for i in range(0,len(rr),12));parts.append('};\nconstexpr unsigned Count=sizeof(Runs)/sizeof(*Runs);\nconstexpr unsigned char Glyphs[]={\n')
 parts.extend(''.join(str(v)+','for v in packed[i:i+24])+'\n'for i in range(0,len(packed),24));parts.append('};\n}\n')
 p=out/'EditableFontData.generated.h';p.write_text(''.join(parts),encoding='ascii')
 assert sha(p.read_bytes())=='bca777abecb5d0e539662221734db55c3388650868a9897c9236aed728a9ed4f'
 print('PASS exact natural-width editable font bank; 101 stock advances and flags, 8836 ASCII pairs, zero opaque collisions')

if __name__=='__main__':
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--baseline',required=True,type=Path);parser.add_argument('--delta',required=True,type=Path);parser.add_argument('--sources',required=True,type=Path);parser.add_argument('--out',required=True,type=Path);args=parser.parse_args();S=args.sources;out=args.out;out.mkdir(parents=True,exist_ok=True);here=Path(__file__).resolve().parent;profiles=json.loads((here/'Approved Profiles.json').read_text());source_receipt=json.loads((here/'Sofia Sources.json').read_text());assert len(profiles)==19
 for e in source_receipt['files']:assert sha((S/e['path']).read_bytes())==e['sha256'],e['path']
 b0=args.baseline.read_bytes();d=args.delta.read_bytes();assert sha(b0)=='c3bacdb9d26e1686c496c256421f4d7241a7703d2c4aa7338ea3d293b09e03be' and sha(d)=='d03003b9d27b17f9fcc559de02abf74abad9648bd98f66e12c58df14ff5786c1';b=apply_delta(b0,d);assert sha(b)=='61608117111c9a838a2c5bfa3ca432baff9dee950da3d84e884751d297ac87ec';render_pack(b,out,profiles);editable_pack(b,out)