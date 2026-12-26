"""Historical research screen: paired Trial44/45 archive replay, not a live forecast.
Requires numpy, native research captures and the pinned Trial45 OfflineModel.dll.
Run from Madden Mods: python -B 'Franchise/Player Progression/Replacement Engine/aging_youth_screen.py'.
No writes, no game process, no stage/install. The control must match every archived state.
Aging loss deltas include deterministic native hash/rounding; recorded work and moves
remain fixed. Trial45 mathematics is shared with the installed code; new age/learning
candidate is research-only. Candidate early age-related retirement outcomes not simulated.
"""
import os,sys,pathlib,struct,ctypes as C,numpy as np,math
folder=pathlib.Path(__file__).resolve().parent.parent
os.chdir(folder/'Native Research');sys.path.insert(0,os.getcwd())
import joint_talent as J
sys.path.insert(0,str(folder.parent.parent/'Rosters'));from db_reader import *
root=folder.parent.parent.parent/'FranchiseSim'
lib=C.CDLL(str(folder/'Build Output/ReplacementProgressionTrial/Trial45/OfflineModel.dll'));lib.RP_StateSize.restype=C.c_int;assert lib.RP_StateSize()==216
ptr=lambda a:C.c_void_p(a.ctypes.data)
lib.RP_Book.argtypes=[C.c_void_p]*5+[C.c_int,C.c_int,C.c_uint64,C.c_int,C.c_int,C.c_int];lib.RP_Book.restype=C.c_int
D=np.dtype({'names':['k','year','pos','age','exp','ovr','stage','base','last','work','score','rate','bonus'],'formats':['<u8','<i4','<i4','<i4','<i4','<i4','<i4',('<i4',19),('<i4',19),'<f8','<f8','<f8','<i4'],'offsets':[0,8,12,16,20,24,28,32,108,184,192,200,208],'itemsize':216})
M=(1<<64)-1
def mix(x):
 x=(x+0x9e3779b97f4a7c15)&M;x=((x^(x>>30))*0xbf58476d1ce4e5b9)&M;x=((x^(x>>27))*0x94d049bb133111eb)&M;return x^(x>>31)
def U(seed,k,yr,tag):return ((mix(mix(mix(seed^k)^yr)^tag)>>11)+.5)/9007199254740992
def Z(seed,k,yr,tag):return math.sqrt(-2*math.log(U(seed,k,yr,tag)))*math.cos(2*math.pi*U(seed,k,yr,tag+1))
def KEY(r,y):
 k=mix(r['PGID']);k=mix(k^r['POID']);k=mix(k^((y-r['PAGE'])&0xffffffff));return mix(k^((y-r['PYRP'])&0xffffffff))
def read(path):
 raw=path.read_bytes();i=raw.index(b'DB\x00\x08');b=raw[i:i+u32(raw,i+8)];d={k:(s,e) for k,s,e in directory(b)[1]};return list(active_records(b,read_table(b,*d['PLAY']),'PGID POID TGID PPOS PAGE PYRP POVR'.split(),'PLAY'))
def readledger(path,y):
 b=path.read_bytes();seed=struct.unpack_from('<Q',b,16)[0];n=struct.unpack_from('<I',b,36)[0];a=np.frombuffer(b,dtype=D,count=n,offset=808).copy();return seed,a[(a['year']==y)&(a['pos']!=2)&(a['stage']>=0)]
W=J.W[:,:19];den=J.den;intercept=-J.lo*J.W.sum(1)/den
def ov(p,a):return np.clip(np.floor((a*W[p]).sum(1)/den[p]+intercept[p]+.5),12,99).astype(int)
def book(st,base,rate,seed,cal):
 s=st.copy();o=np.clip(st['ovr']+ov(st['pos'],base)-ov(st['pos'],st['base']),12,99);s['ovr']=o;s['base']=base;s['last']=0;s['rate']=rate;s['stage']-=1
 s['work']-=.15*((st['stage']>=1)&(st['stage']<=3))
 a=np.zeros((len(st),28),dtype=np.int32);a[:,0:3]=1;a[:,3:7]=np.column_stack((s['pos'],s['age'],s['exp'],o));a[:,9:]=base
 for stage in np.unique(st['stage']):
  ix=st['stage']==stage;aa=np.ascontiguousarray(a[ix]);ss=np.ascontiguousarray(s[ix]);zero=np.zeros(len(aa),np.float64);bonus=np.zeros(len(aa),np.int32)
  rc=lib.RP_Book(ptr(aa),ptr(ss),ptr(zero),ptr(zero),ptr(bonus),len(aa),int(stage),seed,0,1,cal);assert rc==0,(stage,rc);a[ix]=aa
 return a[:,9:]
onset=[30,26,27,27,29,30,31,31,31,30,28,28,29,28,28,28,27,28,28,32,32]
G=['QB','HB','FB','WR','TE','OT','OG','C','OG','OT','DE','DE','DT','LB','LB','LB','CB','S','S','K','P']
newmob={'WR':.38,'DE':.38,'LB':.36,'CB':.39,'S':.37};newstr={'DE':.295,'LB':.26}
def age_offset(z,seed,y,wearmode,strength=1):
 k=int(z['k']);p=int(z['pos']);g=G[p];a=int(z['age']);ex=int(z['exp']);df=np.zeros(19,int)
 if g not in ('OT','OG','C',*newmob):return df
 oldwear=np.clip(1+.22*Z(seed,k,max(0,y-ex),50),.45,1.6)
 wear=oldwear if not wearmode else np.clip(oldwear*(.75 if oldwear<.80 else 1.04),.35,1.65)
 # physical attributes only; hold durability, THP, KPR fixed. 
 for j,t in enumerate([1,2,3,15,0]):
  o=30 if t==0 else onset[p];s=.22 if t==0 else .32;ss=s+strength*((newstr.get(g,s) if t==0 else newmob.get(g,s))-s)
  u=U(seed,k,y-1,60+j);old=1.15*oldwear*min(4.,s*max(0,a-o));new=1.15*wear*min(4.,ss*max(0,a-o));df[t]=int(old+u)-int(new+u)
 if g in ('OT','OG','C'):
  for j,t in enumerate([13,14]):df[t]=-int(wear*min(2.5+.5*(strength-1),(.35+.10*(strength-1))*max(0,a-30))+U(seed,k,y-1,80+j))
 return df
def gain(st,modified,level,latecut=0,shape=0,top=0):
 p=st['pos'];e=st['exp'];o=st['ovr']+ov(p,modified)-ov(p,st['base'])
 maxgain=np.array(([.25,.50,0,.30,.65,.40,.40,.60,.40,.40,0,0,0,0,0,0,.45,.50,.50,0,0] if shape==0 else [.25,.55,0,.15,.60,.50,.50,.80,.50,.50,0,0,0,0,0,0,.22,.28,.28,0,0] if shape==1 else [.25,.45,0,.15,.60,.48,.48,.70,.48,.48,0,0,0,0,0,0,.30,.33,.33,0,0]))[p]
 # boost positive early promising athletes; soften on either low end or existing elite.
 ramp=np.clip((o-65)/8,0,1)*np.clip((91-o)/7,0,1)
 life=np.where(e<=2,1.,np.where(e<=4,.50,0.))
 return (1+level*maxgain*ramp*life*(st['rate']>0))*(1-latecut*np.clip((o-82)/7,0,1)*((e>=3)&(e<=8)&(st['rate']>0)))*(1+top*np.clip((o-94)/4,0,1)*((o<99)&(p<19)&(st['rate']>0)))
arms={'control':(False,False,0,0,1,0,0),'compromise35':(True,True,.35,0,2,2,0),'compromise40':(True,True,.40,0,2,2,0),'compromise45':(True,True,.45,0,2,2,0),'top200':(True,True,.40,0,2,2,2),'top500':(True,True,.40,0,2,2,5)}
for run,cal in [('Run-20261222-192210-27790',45),('Run-20261222-181240-14173',44)]:
 pth=root/run;initial={KEY(r,0) for r in read(pth/'Reg2026.fra')};carry={m:{} for m in arms};hist={};results={m:[] for m in arms};errors=0;n=0;missing=0
 for year in range(2026,2041):
  y=year-2026
  seed,reg=readledger(pth/'Progression'/f'Reg{year}.fra.progression',y);_,post=readledger(pth/'Progression'/f'Post{year}.fra.progression',y)
  rs=read(pth/f'Reg{year}.fra');lookup={KEY(r,y):r for r in rs if r['TGID']<32 and r['PPOS']!=2}
  rkey=np.array([int(z) in lookup for z in reg['k']]);missing+=len(lookup)-int(rkey.sum())
  q=np.array([lookup[int(k)]['POVR'] for k in reg['k'][rkey]],int);g=np.array([lookup[int(k)]['PYRP'] for k in reg['k'][rkey]],int)
  ctrl={}
  for label,st in [('reg',reg),('post',post)]:
   actual=np.clip(st['base']+st['last'],0,99);v=book(st,st['base'],st['rate'],seed,cal);errors+=int(np.any(v!=actual,axis=1).sum());n+=len(st);ctrl[label]=(actual,v)
  # Per-season annual aging deltas only once for matched returning players.
  for name,(aging,wear,level,cut,strength,shape,top) in arms.items():
   off=carry[name].copy();seen=set()
   if aging and y:
    for z in np.concatenate([reg,post]):
     k=int(z['k'])
     if k in seen:continue
     seen.add(k)
     if k in hist and int(z['age'])==hist[k]+1:off[k]=off.get(k,np.zeros(19,int))+age_offset(z,seed,y,wear,strength)
   nextoff=off.copy()
   for label,st in [('reg',reg),('post',post)]:
    actual,control=ctrl[label]; base=np.clip(st['base']+np.array([off.get(int(k),np.zeros(19,int)) for k in st['k']]),0,99);new=book(st,base,st['rate']*gain(st,base,level,cut,shape,top),seed,cal);now=np.clip(actual+new-control,0,99)
    if label=='reg':
     rating=np.clip(q+ov(st['pos'][rkey],now[rkey])-ov(st['pos'][rkey],actual[rkey]),12,99)
     results[name].append((st['pos'][rkey].copy(),st['age'][rkey].copy(),g.copy(),rating,np.array([int(k) not in initial for k in st['k'][rkey]],bool)))
    else:
     for k,d in zip(st['k'],now-actual):nextoff[int(k)]=d
   carry[name]=nextoff
  hist.update({int(z['k']):int(z['age']) for z in np.concatenate([reg,post])})
 print('RUN',run,'exact control mismatches',errors,n,'missing active Reg keys',missing,flush=True)
 if errors or missing:raise RuntimeError('Control or active identity reconstruction differs; do not interpret candidate.')
 for name,ys in results.items():
  print(name,flush=True)
  for lab,ss in [('early',ys[1:5]),('mid',ys[5:10]),('late',ys[10:]),('allgen',ys[1:])]:
   P,A,E,Q,GEN=map(np.concatenate,zip(*ss));scope=P<19
   if lab!='allgen':
    print(lab,'90/95/99',*[round(1695*np.mean(Q[scope]>=i),2) for i in [90,95,99]],'30+ elite',round(100*np.mean(A[scope&(Q>=90)]>=30),2),'34+ elite',round(100*np.mean(A[scope&(Q>=90)]>=34),2),'bands',np.round(100*np.array([np.mean((Q[scope]>=l)&(Q[scope]<h)) for l,h in zip([0,50,60,70,75,80,85,90,95,99],[50,60,70,75,80,85,90,95,99,100])]),2).tolist(),flush=True)
   if lab=='late':
    print('pos90',[(g,round(np.sum(np.isin(P,[i for i,v in enumerate(G) if v==g])&(Q>=90))/5,1)) for g in ['QB','HB','WR','TE','OT','OG','C','DE','DT','LB','CB','S']],flush=True)
   if lab=='allgen':
    for g in ['ALL']:
     px=(scope if g=='ALL' else np.isin(P,[i for i,v in enumerate(G) if v==g]))&GEN; vals=[]
     for lo,hi in [(1,2),(3,4),(4,7)]:
      ix=px&(E>=lo)&(E<=hi);vals.append([round(100*np.mean(Q[ix]>=i),2) for i in [80,85,90,95]])
     print(g,vals,flush=True)
