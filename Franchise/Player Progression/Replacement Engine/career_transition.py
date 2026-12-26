"""Modern replacement-engine career transition calibration (offline only).

Run from Madden Mods: python -B "Franchise/Player Progression/Replacement Engine/career_transition.py".
Train on complete separate runs; never fit the held-out run. One-year
conditional forecasts use actual Post scores, known next-year rookie entrants
and a compiled annual aging step; not a full simulated league or cap forecast.
"""
import collections as C
import ctypes
import hashlib
import json
import os
from pathlib import Path
import sys
import numpy as np
FOLDER=Path(__file__).resolve().parent.parent
REPO=FOLDER.parent.parent
ROOT=REPO.parent
sys.path.insert(0,str(REPO/'Rosters'))
sys.path.insert(0,str(FOLDER/'Native Research'))
from db_reader import directory,read_table,active_records,u32
os.chdir(FOLDER/'Native Research')
import joint_talent as J
import joint_feedback as F

ARCH=ROOT/'FranchiseSim'
RUNS=[
 ('SIM-022',43,'Run-20261222-163314-27458'),
 ('SIM-023',44,'Run-20261222-181240-14173'),
 ('SIM-024',45,'Run-20261222-192210-27790'),
 ('SIM-025',46,'Run-20261222-210904-15821'),
 ('SIM-026',47,'Run-20261222-215727-25291'),
 ('SIM-027',48,'Run-20261222-223815-83'),
 ('SIM-028',49,'Run-20261222-233141-11019'),
 ('SIM-029',50,'Run-20261223-094000-Trial50'),
 ('SIM-030',51,'Run-20261223-122000-Trial51'),
 ('SIM-031',53,'Run-20261223-133000-Trial53'),
 ('SIM-032',54,'Run-20261223-152400-Trial54-Retry'),
 ('SIM-033',55,'Run-20261223-165000-Trial55-FA768')]
ATTR=J.ATTR[:19]
assert ATTR==['PSTR','PAGI','PSPD','PACC','PAWR','PCTH','PCAR','PTHP','PTHA','PKPR','PKAC','PBTK','PTAK','PPBK','PRBK','PJMP','PKRT','PSTA','PINJ']
P='QB HB FB WR TE LT LG C RG RT LE RE DT LOLB MLB ROLB CB FS SS K P'.split()
G='QB HB FB WR TE OT OG C OG OT DE DE DT LB LB LB CB S S K P'.split()
LEG=F.F+len(J.ATTR)
# Extra fields on legacy-compatible rows, all known before next annual team decision.
AGED,ENDTERM,ENDTEAM,ENDSHARE,ENDDEP,DELT,ENDINJ,ROOM,ENDAGE=range(LEG,LEG+9)
RUN,Y2,NOV,NAGE,NPART,NTEAM=range(LEG+9,LEG+15)
LIB=FOLDER/'Build Output/ReplacementProgressionTrial/Trial49/OfflineModel.dll'
# The pinned Trial49 bridge retains earlier calibration behavior.
assert hashlib.sha256(LIB.read_bytes()).hexdigest()=="9f95480de5e1af355528ae86b021b0010ea55841449e36f7d4f471435b5ffb98", "Pinned Trial49 offline model changed"
lib=ctypes.CDLL(str(LIB))
lib.RP_AgeCal.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_uint64,ctypes.c_int,ctypes.c_int]
lib.RP_AgeCal.restype=ctypes.c_int
assert lib.RP_StateSize()==216
LIB50=FOLDER/'Build Output/ReplacementProgressionTrial/Trial50/OfflineModel.dll'
assert hashlib.sha256(LIB50.read_bytes()).hexdigest()=="a5c3ca96aae99e2262c1dc40d6abefb2ea97185e1db3980986954a7b2103daec", "Pinned Trial50 offline model changed"
lib50=ctypes.CDLL(str(LIB50))
lib50.RP_AgeCal.argtypes=lib.RP_AgeCal.argtypes
lib50.RP_AgeCal.restype=ctypes.c_int
assert lib50.RP_StateSize()==216
LIB51=FOLDER/'Build Output/ReplacementProgressionTrial/Trial51/OfflineModel.dll'
assert hashlib.sha256(LIB51.read_bytes()).hexdigest()=="b403b568fb57fa2009c9d565a0c03e0a5d555c47a543c4563381ca45c9249e43"
lib51=ctypes.CDLL(str(LIB51))
lib51.RP_AgeCal.argtypes=lib.RP_AgeCal.argtypes
lib51.RP_AgeCal.restype=ctypes.c_int
assert lib51.RP_StateSize()==216
LIB52=FOLDER/'Build Output/ReplacementProgressionTrial/Trial52/OfflineModel.dll'
assert hashlib.sha256(LIB52.read_bytes()).hexdigest()=="38d51852b87b234aa00e408832dcca622cecf451d072dfb9730a4b181b56b5db"
lib52=ctypes.CDLL(str(LIB52))
lib52.RP_AgeCal.argtypes=lib.RP_AgeCal.argtypes
lib52.RP_AgeCal.restype=ctypes.c_int
assert lib52.RP_StateSize()==216
LIB53=FOLDER/'Build Output/ReplacementProgressionTrial/Trial53/OfflineModel.dll'
assert hashlib.sha256(LIB53.read_bytes()).hexdigest()=="0cdb61b35a83889f896eb0aa3fdf96775b35c4abadcfbe184b20538938a5e0dd"
lib53=ctypes.CDLL(str(LIB53))
lib53.RP_AgeCal.argtypes=lib.RP_AgeCal.argtypes
lib53.RP_AgeCal.restype=ctypes.c_int
assert lib53.RP_StateSize()==216
LIB54=FOLDER/'Build Output/ReplacementProgressionTrial/Trial54/OfflineModel.dll'
assert hashlib.sha256(LIB54.read_bytes()).hexdigest()=="590d8228cb6539cb24946d739ea7ec853c2bf61689d7f310ce12c2d55ad38bb0"
lib54=ctypes.CDLL(str(LIB54))
lib54.RP_AgeCal.argtypes=lib.RP_AgeCal.argtypes
lib54.RP_AgeCal.restype=ctypes.c_int
assert lib54.RP_StateSize()==216
LIB55=FOLDER/'Build Output/ReplacementProgressionTrial/Trial55/OfflineModel.dll'
assert hashlib.sha256(LIB55.read_bytes()).hexdigest()=="6487a5b60a10c7ca1603192e32fbfc36219aa6e71f9c4c750e0d8e4019daaa17"
lib55=ctypes.CDLL(str(LIB55))
lib55.RP_AgeCal.argtypes=lib.RP_AgeCal.argtypes
lib55.RP_AgeCal.restype=ctypes.c_int
assert lib55.RP_StateSize()==216
LIB65=FOLDER/'Build Output/ReplacementProgressionTrial/Trial65/OfflineModel.dll'
assert hashlib.sha256(LIB65.read_bytes()).hexdigest()=="91ea03fa66d1e0f500a5b779346f744dad290cc75d1caf1cb6cabccfa971127f"
lib65=ctypes.CDLL(str(LIB65))
lib65.RP_AgeCal.argtypes=lib.RP_AgeCal.argtypes
lib65.RP_AgeCal.restype=ctypes.c_int
assert lib65.RP_StateSize()==216
def rows(path,fields):
 b=path.read_bytes();i=b.index(b'DB\x00\x08');b=b[i:i+u32(b,i+8)]
 ds={k:(s,e) for k,s,e in directory(b)[1]}
 d={}
 for k,f in fields.items():
  if k in ds:d[k]=list(active_records(b,read_table(b,*ds[k]),f.split(),k))
  else:d[k]=[]
 return d
def key(p):return tuple(p[k] for k in ('PGID','POID','PFNA','PLNA','PHGT','PCOL'))
PF='PGID POID PFNA PLNA PHGT PCOL TGID PPOS PAGE PYRP PCPH POVR PCYL PCON PCSA PDRO '+' '.join(J.ATTR)
def snapshot(path):
 r=rows(path,{'PLAY':PF,'DCHT':'PGID TGID PPOS ddep','INJY':'PGID TGID INIR','PSNG':'PGID SEYR sgmp sgms','SLRI':'SCAD','TEAM':'TGID TMSA'})
 depth={(z['PGID'],z['TGID'],z['PPOS']):z['ddep'] for z in r['DCHT']}
 injury={z['PGID'] for z in r['INJY']}
 for z in r['PLAY']:z['depth']=depth.get((z['PGID'],z['TGID'],z['PPOS']),99);z['inj']=int(z['PGID'] in injury)
 pl={key(z):z for z in r['PLAY']}
 assert len(pl)==len(r['PLAY'])
 return pl,r
def project_age(players,y,seed,cal):
 if not players:return np.empty(0,int)
 a=np.asarray([[z['PGID'],z['POID'],z['TGID'],z['PPOS'],z['PAGE'],z['PYRP'],z['POVR'],0,0,*[z[f] for f in ATTR]] for z in players],np.int32)
 old=a[:,9:].copy()
 bridge=lib65 if cal==65 else lib55 if cal==55 else lib54 if cal==54 else lib53 if cal==53 else lib52 if cal==52 else lib51 if cal==51 else lib50 if cal==50 else lib
 assert bridge.RP_AgeCal(ctypes.c_void_p(a.ctypes.data),len(a),y,seed,1,cal)==0
 # Trial50/51 annual hook never persisted these technical attributes.
 if cal in (50,51):a[:,[9+5,9+8,9+11,9+12]]=old[:,[5,8,11,12]]
 # Preserve the stored overall offset, because native OVR may have other components.
 # Only the computed change from aging is used in the roster predictor.
 x=np.column_stack([old,np.array([z['PTGH'] for z in players])])
 zz=np.column_stack([a[:,9:],x[:,-1]])
 p=a[:,3];return np.clip(a[:,6]+J.overall_np(p,zz)-J.overall_np(p,x),12,99)
def extract(runid,cal,name):
 root=ARCH/name
 import struct
 manifest=json.loads((REPO/'Franchise/Simulator/Run Data/Runs'/name/'run.json').read_text())
 state=json.loads((REPO/'Franchise/Simulator/Run Data/Runs'/name/'state.json').read_text())
 assert state['step']=='complete'
 seed=struct.unpack_from('<Q',(root/'Progression/Reg2026.fra.progression').read_bytes(),16)[0]
 # Hash pins make a later archive change explicit.
 snaps=[];posts=[]
 for y in range(2026,2041):
  for ph,out in [('Reg',snaps),('Post',posts)]:
   path=root/f'{ph}{y}.fra'
   assert hashlib.sha256(path.read_bytes()).hexdigest()==state['checkpoint_hashes'][path.stem]
   out.append(snapshot(path))
 base=set(snaps[0][0]); uid={}; transitions=[]; rookie=[]; roster=[]
 for y in range(14):
  pre,r=snaps[y];post,pr=posts[y];nxt,nr=snaps[y+1];future,_=posts[y+1]
  gp={z['PGID']:(z['sgmp'],z['sgms']) for z in pr['PSNG'] if z['SEYR']==y}
  nextgp={z['PGID']:z['sgmp'] for z in posts[y+1][1]['PSNG'] if z['SEYR']==y+1}
  cap=r['SLRI'][0]['SCAD'];pcap=pr['SLRI'][0]['SCAD']
  room={z['TGID']:100*(1-z['TMSA']*10000/pcap) for z in pr['TEAM'] if z['TGID']<32}
  keys=[k for k,z in pre.items() if z['TGID']<32 or z['TGID']==1009]
  prior=[post.get(k,pre[k]) for k in keys]
  aged=project_age(prior,y,seed,cal)
  for k,end,ao in zip(keys,prior,aged):
   z=pre[k];v=nxt.get(k);nstate=int(v['TGID']<32) if v and (v['TGID']<32 or v['TGID']==1009) else -1
   i=uid.setdefault(k,len(uid));a,g=gp.get(z['PGID'],(0,0));t=z['TGID'];pos=z['PPOS']
   if pos==2:continue
   row=[2026+y,i,z['PGID'],pos,J.R.GROUP[pos],t,z['PAGE'],z['PYRP'],z['PCPH'],min(9,z['depth']),z['POVR'],int(k not in base),z['PCYL'],int(round(10000*z['PCSA']*10000/cap)) if t<32 else 0,z['inj'],a,g,end['POVR'],end['TGID'],nstate,z['PDRO'],*[z[f] for f in J.ATTR]]
   row += [ao,end['PCYL'],end['TGID'],int(round(10000*end['PCSA']*10000/pcap)) if end['TGID']<32 else 0,min(9,end['depth']),end['POVR']-z['POVR'],end['inj'],int(round(room.get(end['TGID'],0))),end['PAGE'],runid,2027+y,v['POVR'] if v else -1,v['PAGE'] if v else -1,int(nextgp.get(v['PGID'],0)>0) if v else 0,v['TGID'] if v else -1]
   # Resolve ID reuse or unexpected year/experience discontinuity rather than silently joining.
   if v and (v['PAGE']!=z['PAGE']+1 or v['PYRP']!=z['PYRP']+1):
    # Same composite key with discontinuity is not a verified career continuation.
    row[F.NSTATE]=-1;row[NOV:NTEAM+1]=[-1,-1,0,-1]
   transitions.append(row)
  for k,v in nxt.items():
   if v['TGID']>=32 or v['PPOS']==2:continue
   if k not in pre or pre[k]['TGID'] not in (*range(32),1009):
    rookie.append([runid,2027+y,v['PPOS'],v['PAGE'],v['PYRP'],v['POVR'],int(nextgp.get(v['PGID'],0)>0)])
   roster.append([runid,2027+y,v['PPOS'],v['PAGE'],v['PYRP'],v['POVR'],int(nextgp.get(v['PGID'],0)>0)])
  print('extract',name,2026+y,flush=True)
 return np.asarray(transitions,int),np.asarray(rookie,int),np.asarray(roster,int)
def features(x,kind='modern'):
 if kind=='old':return F.refined_features(x[:,:LEG],True,True)
 p=x[:,F.POS];o=x[:,AGED];a=x[:,ENDAGE];e=x[:,F.EXP];t=x[:,ENDTERM];club=x[:,ENDTEAM]<32;d=x[:,ENDDEP];g=x[:,F.GP]/17.;s=x[:,F.GS]/17.
 # Model real roster retention; don't identify absolute disappearance as retirement.
 v=[np.ones(len(x)),(o-75)/10,np.maximum(0,o-82)/10,np.maximum(0,72-o)/10,(a-26)/5,np.maximum(0,a-28)/4,np.maximum(0,a-32)/4,e/8,club,d==0,d==1,g,s,x[:,ENDINJ],x[:,DELT]/5,club*(t<=1),club*(t==2),np.minimum(t,6)/4,np.log1p(np.maximum(0,x[:,ENDSHARE]))/5,x[:,ROOM]/20,(e==3)&(t<=1),((e>=4)&(e<=7)),club*(t<=1)*(o-75)/10,club*(t<=1)*g,club*(t<=1)*(a>=30),x[:,F.GEN],(x[:,F.OV]-o)/10]
 # Position interactions are regularized. This is a sensitivity model, not an NFL target.
 for j in range(21):
  if j==2:continue
  b=p==j;v.extend([b,b*(o-75)/10,b*np.maximum(0,a-28)/4,b*(club&(t<=1)),b*g,b*(e==3)])
 if kind=='interaction':
  # Let age-related market retention depend on talent and role; a high-OVR
  # veteran is not equivalent to a similarly aged replacement-level player.
  old=np.maximum(a-28,0)/4;top=np.maximum(o-82,0)/8;low=np.maximum(75-o,0)/10
  v.extend([old*top,old*low,old*top*club,old*top*club*(t<=1)])
  for ids in [(0,),(1,),(3,),(4,),(5,9),(6,8),(7,),(10,11),(12,),(13,15),(14,),(16,),(17,18),(19,),(20,)]:
   b=np.isin(p,ids)
   v.extend([b*old*top,b*old*low,b*top,b*old*club*(t<=1),b*old*g])
 elif kind!='modern':raise ValueError(kind)
 return np.column_stack(v).astype(float)
def predict(w,x):return F.probability(features(x),w)
def metrics(x,p):
 y=x[:,F.NSTATE]==1;return F.evaluate(p,y)
# Existing cache tracks prior Week1 players into the next Week1 snapshot.
# NPART is postseason evidence of playing a regular-season game, including some
# next-Week1 free agents. Club participant predictions are a joint event;
# conditional probabilities alone are meaningful only among Week1 club players.
def participation_masks(x):
    club=x[:,F.NSTATE]==1; played=x[:,NPART]>0
    return club, club & played, (x[:,NTEAM]==1009) & played, played

def observed_participant_cohorts(test,roster):
    """Observed age references, not fitting data; exclude specialist positions.

    Cache roster rows cover all next-Week1 clubs. Transitions only follow players
    observed the previous Week1, so the FA extension is a lower bound, not the
    full PRG-04 regular-season population (new FA participants may be missing).
    """
    _,_,fa,_=participation_masks(test)
    result=[]
    for y in sorted(set(roster[:,1])):
        a=roster[(roster[:,1]==y)&(roster[:,2]<19)&(roster[:,6]>0),3]
        m=(test[:,Y2]==y)&(test[:,F.POS]<19)&(test[:,NAGE]>=0)
        b=test[m&fa,NAGE]
        c=np.concatenate([a,b])
        result.append(dict(year=int(y),club_n=len(a),club_age=float(a.mean()) if len(a) else None,
            observed_fa_n=len(b),observed_fa_age=float(b.mean()) if len(b) else None,
            extended_partial_n=len(c),extended_partial_age=float(c.mean()) if len(c) else None))
    return dict(definition='Position players only; Week1 club participants; extended partial reference adds recovered next-Week1 FA participants only; not full PRG-04',years=result)

def calibration(x,p,participant,condition_new,actual):
 """Expected Week1 club count and age of Week1 club participants only."""
 years=sorted(set(x[:,Y2]));out=[]
 for y in years:
  a=x[x[:,Y2]==y];q=p[x[:,Y2]==y];part=participant[x[:,Y2]==y]
  obs=actual[(actual[:,1]==y)&(actual[:,2]<19)];new=condition_new[(condition_new[:,1]==y)&(condition_new[:,2]<19)]
  m=a[:,F.POS]<19;a=a[m];q=q[m];part=part[m]
  age=a[:,ENDAGE]+1
  den=q.sum()+len(new);pa=(part*age).sum()+new[new[:,6]>0,3].sum();pd=part.sum()+new[:,6].sum()
  actualage=obs[obs[:,6]>0,3].mean()
  # Predict participant age and club counts, using the known supply only.
  out.append([y,den,len(obs),pa/pd,actualage,*(list((q[:,None]*(a[:,AGED,None]>=np.array([80,85,90,95,99]))).sum(0)+(new[:,5,None]>=np.array([80,85,90,95,99])).sum(0))),*(list((obs[:,5,None]>=np.array([80,85,90,95,99])).sum(0)))])
 return np.array(out)
def main():
 import argparse
 ap=argparse.ArgumentParser();ap.add_argument('--refresh',action='store_true');ap.add_argument('--append',action='store_true',help='Append newly archived runs to a verified prefix cache');ap.add_argument('--cache-only',action='store_true',help='Verify and update transition cache without fitting legacy benchmarks');args=ap.parse_args()
 cache=Path(__file__).resolve().parent/'Evidence Data'/'modern-career-transitions.npz'
 if args.refresh or args.append or not cache.exists():
  names=[z[2] for z in RUNS]
  values=[]
  start=0
  if args.append and not args.refresh and cache.exists():
   with np.load(cache) as prior:
    start=len(prior['runs'])
    assert list(prior['runs'])==names[:start] and start<=len(names), 'Cache must be an exact archive prefix; use --refresh'
    for j in range(start):
     assert np.sum(prior['trans'][:,RUN]==j)>0
    values.append((prior['trans'],prior['new'],prior['roster']))
  values.extend(extract(i,cal,name) for i,(_,cal,name) in enumerate(RUNS) if i>=start)
  tmp=cache.with_name(cache.stem+'.pending.npz')
  np.savez_compressed(tmp,trans=np.concatenate([v[0] for v in values]),new=np.concatenate([v[1] for v in values]),roster=np.concatenate([v[2] for v in values]),runs=np.asarray(names))
  with np.load(tmp) as check:
   assert list(check['runs'])==names and set(check['trans'][:,RUN])==set(range(len(names)))
  os.replace(tmp,cache)
 f=np.load(cache);assert list(f['runs'])==[z[2] for z in RUNS];x=f['trans'];new=f['new'];actual=f['roster']
 if args.cache_only:
  print('CACHE',len(x),'transitions',len(new),'entrants',len(actual),'rostered rows',flush=True);return
 # Old model from the original native era: genuine legacy retention fit.
 old=F.fit_retention(F.load('train'),F.refined_features)[True][0]
 for i,(name,cal,r) in enumerate(RUNS):
  train=x[x[:,RUN]!=i];test=x[x[:,RUN]==i];xt=features(train)
  w=F.logistic(xt,train[:,F.NSTATE]==1,8)
  p,pt,_=conditioned_age_model(train,test,w);part=p*pt
  q=F.probability(features(test,'old'),old)
  # old usage proxy from prior observed participation; compare with updated head
  prev=np.clip((test[:,F.GP]+1)/18,0,1)*q
  print('HOLDOUT',name,'n',len(test),'old',metrics(test,q),'new',metrics(test,p),flush=True)
  _,target,fa,_=participation_masks(test)
  print('WEEK1 CLUB PARTICIPANT Brier old/new',np.mean((prev-target)**2),np.mean((part-target)**2),'observed FA participants',int(fa.sum()))
  o=calibration(test,q,prev,new[new[:,0]==i],actual[actual[:,0]==i]);n=calibration(test,p,part,new[new[:,0]==i],actual[actual[:,0]==i])
  print('COMPOSITION MAE club count, participant age old/new',np.mean(abs(o[:,1]-o[:,2])),np.mean(abs(n[:,1]-n[:,2])),np.mean(abs(o[:,3]-o[:,4])),np.mean(abs(n[:,3]-n[:,4])))
  for title,m in [('first renewal',(test[:,F.EXP]==3)&(test[:,ENDTEAM]<32)&(test[:,ENDTERM]<=1)),('old OL',(test[:,F.POS]>=5)&(test[:,F.POS]<=9)&(test[:,ENDAGE]>=30)&(test[:,ENDTEAM]<32)),('young WR/TE',(np.isin(test[:,F.POS],[3,4]))&(test[:,F.EXP]<=2)&(test[:,ENDTEAM]<32))]:
   print(title,'n',m.sum(),'actual/old/new',np.mean(test[m,F.NSTATE]==1),np.mean(q[m]),np.mean(p[m]))
  print('late projected and actual new age',n[-5:,3:5].mean(0).round(3),'club',n[-5:,1:3].mean(0).round(1))
  print('late threshold projected/actual aged (no camp)',n[-5:,5:10].mean(0).round(1),n[-5:,10:15].mean(0).round(1))
  if i==len(RUNS)-1:
   print('LATEST transitions:')
   for j in (None,0,1,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18):
    a=test[(test[:,F.POS]<19) if j is None else (test[:,F.POS]==j)]
    for lo,hi in ((0,3),(4,7),(8,50)):
     b=a[(a[:,F.EXP]>=lo)&(a[:,F.EXP]<=hi)&(a[:,ENDTEAM]<32)]
     if len(b)==0:continue
     print('group',('ALL' if j is None else P[j]),lo,hi,len(b),round(np.mean(b[:,F.NSTATE]==1),3),round(np.mean(b[:,AGED]-b[:,F.P_OV]),2),round(np.mean(b[:,DELT]),2))

THRESHOLDS=np.array([80,85,90,95,99])
def rating_distribution(train,test,thresholds=THRESHOLDS):
    """Offseason residual given age-adjusted rating, position and career stage.

    Fit only known surviving club players. Back off to position+5-OVR bin,
    then position+stage, then global. Return probabilities for each threshold.
    """
    x=train[(train[:,F.NSTATE]==1)&(train[:,NOV]>=0)]
    err=x[:,NOV]-x[:,AGED]
    pools=C.defaultdict(list)
    def keys(z):
        p=int(z[F.POS]);o=int(z[AGED])//5;e=min(3,int(z[F.EXP])//3)
        return ((p,o,e),(p,o),(p,e),(p,),())
    for z,v in zip(x,err):
        for k in keys(z):pools[k].append(int(v))
    for k,v in pools.items():pools[k]=np.sort(v)
    out=np.zeros((len(test),len(thresholds)))
    for j,z in enumerate(test):
        r=next(pools[k] for k in keys(z) if k in pools and len(pools[k])>=30)
        out[j]=1-np.searchsorted(r,thresholds-z[AGED],side='left')/len(r)
    return out
def conditioned_age_model(train,test,w):
    """Return Week1 club probability and participation probability conditional on club membership."""
    p=F.probability(features(test),w)
    keep=train[:,F.NSTATE]==1
    wp=F.logistic(features(train[keep]),train[keep,NPART]>0,8)
    participation=F.probability(features(test),wp)
    return p,participation,wp
def quota_adjust(test,p,new,actual):
    """Hold observed position slots fixed for a local counterfactual, not a forecast."""
    q=p.copy()
    for y in set(test[:,Y2]):
        for pos in set(test[:,F.POS]):
            m=(test[:,Y2]==y)&(test[:,F.POS]==pos)
            n=np.sum((actual[:,1]==y)&(actual[:,2]==pos))-np.sum((new[:,1]==y)&(new[:,2]==pos))
            z=np.clip(p[m],1e-6,1-1e-6);logit=np.log(z/(1-z))
            if n<=0:q[m]=0;continue
            if n>=len(z):q[m]=1;continue
            a,b=-30.,30.
            for _ in range(35):
                mid=(a+b)/2
                if np.sum(1/(1+np.exp(-np.clip(logit+mid,-30,30))))<n:a=mid
                else:b=mid
            q[m]=1/(1+np.exp(-np.clip(logit+(a+b)/2,-30,30)))
    return q
def annual_projection(test,p,part,grade,new,actual):
    """Model Week1 club participants, excluding players joining later."""
    out=[]
    for y in sorted(set(test[:,Y2])):
        m=(test[:,Y2]==y)&(test[:,F.POS]<19);a=test[m];q=p[m];u=part[m];g=grade[m]
        obs=actual[(actual[:,1]==y)&(actual[:,2]<19)]
        rook=new[(new[:,1]==y)&(new[:,2]<19)]
        age=a[:,ENDAGE]+1
        den=q.sum()+len(rook);agepred=((u*age).sum()+rook[rook[:,6]>0,3].sum())/(u.sum()+rook[:,6].sum())
        stock=1695*((q[:,None]*g).sum(0)+(rook[:,5,None]>=THRESHOLDS).sum(0))/den
        obsstock=1695*(obs[:,5,None]>=THRESHOLDS).mean(0)
        out.append([y,agepred,obs[obs[:,6]>0,3].mean(),*stock,*obsstock])
    return np.asarray(out)
def sensitivity(train,test,w,wp,new,actual):
    # These are prospective rating-shift stress tests only, no direct assignment in user game.
    arms={
        'unchanged':(0,0,0),
        'older-1':(1,0,0),'older-2':(2,0,0),'older-3':(3,0,0),
        'young+1':(0,1,0),'young+2':(0,2,0),
        'older-2+young1':(2,1,0),'older-3+young2':(3,2,0),
        'combined+top-taper':(2,1,1),
    }
    for name,(old,young,top) in arms.items():
        z=test.copy()
        # Additional OVR decline for older high-retention trenches (not a proposed flat game penalty).
        a=(z[:,ENDAGE]>=30)&np.isin(z[:,F.POS],[5,6,7,8,9,12])
        # More competitive young 65-84 non-specialists; no boosts to existing top-end players.
        b=(z[:,F.EXP]<=2)&(z[:,AGED]>=65)&(z[:,AGED]<=84)&(z[:,F.POS]<19)
        # Sensitivity to less top-end learning in WR/TE, preserving low OVR development.
        c=np.isin(z[:,F.POS],[3,4])&(z[:,AGED]>=85)&(z[:,F.EXP]<=7)
        z[:,AGED]=np.clip(z[:,AGED]-old*a+young*b-top*c,12,99)
        pp=F.probability(features(z),w);q=quota_adjust(z,pp,new,actual)
        part=q*F.probability(features(z),wp);gr=rating_distribution(train,z)
        m=annual_projection(z,q,part,gr,new,actual)
        print('SENSITIVITY',name,'late age',round(m[-5:,1].mean(),3),'late 80/85/90/95/99',m[-5:,3:8].mean(0).round(1),'middle',m[4:9,3:8].mean(0).round(1))
        hold=(z[:,F.EXP]==3)&(z[:,ENDTEAM]<32)&(z[:,ENDTERM]<=1)
        oldol=(z[:,ENDAGE]>=30)&np.isin(z[:,F.POS],[5,6,7,8,9,12])&(z[:,ENDTEAM]<32)
        print('retention conditional first renewal/older trenches',round(q[hold].mean(),4),round(q[oldol].mean(),4))
def validate_composition():
    cache=Path(__file__).resolve().parent/'Evidence Data'/'modern-career-transitions.npz'
    f=np.load(cache);assert list(f['runs'])==[z[2] for z in RUNS];x=f['trans'];new=f['new'];actual=f['roster']
    old=F.fit_retention(F.load('train'),F.refined_features)[True][0]
    for i,(name,cal,r) in enumerate(RUNS):
        train=x[x[:,RUN]!=i];test=x[x[:,RUN]==i];rook=new[new[:,0]==i];obs=actual[actual[:,0]==i]
        w=F.logistic(features(train),train[:,F.NSTATE]==1,8)
        p,pt,wp=conditioned_age_model(train,test,w);part=p*pt
        grade=rating_distribution(train,test)
        q=F.probability(features(test,'old'),old)
        basepart=q*np.clip((test[:,F.GP]+1)/18,0,1)
        basegrade=test[:,AGED,None]>=THRESHOLDS
        a=annual_projection(test,q,basepart,basegrade,rook,obs)
        b=annual_projection(test,p,part,grade,rook,obs)
        c=annual_projection(test,p,part,basegrade,rook,obs)
        brier0=np.mean((basepart-((test[:,NPART]>0)&(test[:,F.NSTATE]==1)))**2)
        brier1=np.mean((part-((test[:,NPART]>0)&(test[:,F.NSTATE]==1)))**2)
        print('VALID',name,'Week1 club participant Brier',round(brier0,4),round(brier1,4),'age MAE',round(np.mean(abs(a[:,1]-a[:,2])),4),round(np.mean(abs(b[:,1]-b[:,2])),4))
        print('threshold MAE old/modern-age-only/modern-residual',*[np.mean(abs(z[:,3:8]-z[:,8:13]),0).round(2).tolist() for z in (a,c,b)])
        print('late 80/85/90/95/99 pred/observed',b[-5:,3:8].mean(0).round(1),b[-5:,8:13].mean(0).round(1))
        if i==len(RUNS)-1:
            print('actual 14-year holdout; sensitivity uses exogenous observed slot counts and entrant pool; no live effects guaranteed')
            sensitivity(train,test,w,wp,rook,obs)

def compare_archive_update():
    """Matched leave-one-run-out comparison; newest run is never its own training data."""
    cache=Path(__file__).resolve().parent/'Evidence Data'/'modern-career-transitions.npz'
    with np.load(cache) as f:
        assert list(f['runs'])==[z[2] for z in RUNS]
        x,new,actual=f['trans'],f['new'],f['roster']
    thresholds=np.array([40,50,60,65,70,75,80,85,90,95,99])
    latest=len(RUNS)-1
    outcomes=[]
    for i,(name,cal,_) in enumerate(RUNS):
        test=x[x[:,RUN]==i];rook=new[new[:,0]==i];obs=actual[actual[:,0]==i]
        fits=[]
        for label,include in [('prior',False),('updated',True)]:
            if i==latest and include:continue
            train=x[(x[:,RUN]!=i)&((x[:,RUN]<latest)|include)]
            w=F.logistic(features(train),train[:,F.NSTATE]==1,8)
            q,pt,_=conditioned_age_model(train,test,w);part=q*pt
            probs=rating_distribution(train,test,thresholds)
            annual=[];pos90=[];posage=[];bands=[]
            for y in sorted(set(test[:,Y2])):
                m=(test[:,Y2]==y)&(test[:,F.POS]<19);a=test[m];z=q[m];u=part[m];v=probs[m]
                o=obs[(obs[:,1]==y)&(obs[:,2]<19)];r=rook[(rook[:,1]==y)&(rook[:,2]<19)]
                pred=((z[:,None]*v).sum(0)+(r[:,5,None]>=thresholds).sum(0))/(z.sum()+len(r))
                act=(o[:,5,None]>=thresholds).mean(0)
                annual.append([abs(((u*(a[:,ENDAGE]+1)).sum()+r[r[:,6]>0,3].sum())/(u.sum()+r[:,6].sum())-o[o[:,6]>0,3].mean()),*1695*abs(pred[-3:]-act[-3:])])
                bands.append(100*np.abs(np.diff(np.r_[1,pred,0])-np.diff(np.r_[1,act,0])).mean())
                for j in range(19):
                    if j==2:continue
                    b=a[:,F.POS]==j;c=o[o[:,2]==j];d=r[r[:,2]==j]
                    if len(c)==0 or z[b].sum()+len(d)==0:continue
                    pred90=((z[b]*v[b,-3]).sum()+(d[:,5]>=90).sum())/(z[b].sum()+len(d))
                    pos90.append(abs(pred90-np.mean(c[:,5]>=90))*100)
                    if u[b].sum()+d[:,6].sum()>0 and np.any(c[:,6]>0):
                        posage.append(abs(((u[b]*(a[b,ENDAGE]+1)).sum()+d[d[:,6]>0,3].sum())/(u[b].sum()+d[:,6].sum())-c[c[:,6]>0,3].mean()))
            result=[np.mean((q-(test[:,F.NSTATE]==1))**2),np.mean((part-((test[:,NPART]>0)&(test[:,F.NSTATE]==1)))**2),*np.mean(annual,0),np.mean(bands),np.mean(pos90),np.mean(posage)]
            fits.append(result)
            print('MATCHED',name,label,'retention/Week1 club participant Brier, club-participant age MAE, 90/95/99 count MAE, band pp MAE, positional90 pp MAE, positional age MAE',np.round(result,4).tolist(),flush=True)
        if len(fits)==2:outcomes.append(fits)
    print('MATCHED PREVIOUS RUNS MEAN prior/updated',np.mean(outcomes,axis=0).round(4).tolist(),flush=True)

if __name__=='__main__':
    if '--compare-update' in sys.argv:compare_archive_update()
    elif '--composition' in sys.argv:validate_composition()
    else:main()
