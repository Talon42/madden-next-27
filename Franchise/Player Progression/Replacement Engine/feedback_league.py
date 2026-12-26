
"""Modern empirical feedback model: use exact compiled cumulative progression,
actual replacement-era season workloads/grades, observed rookie supply/room
sizes, and a fitted market. Hold the entire validation archive out of donors
and market training. No writes to game, no simulated native game statistics."""
import sys,ctypes as C,collections as Co,struct
from pathlib import Path
import sys
sys.path.append(str(Path(__file__).resolve().parents[2]/'Simulator/Tools'))
import progression_wire as wire
import numpy as np
from functools import lru_cache
engine=Path(__file__).resolve().parent
sys.path.insert(0,str(engine))
import career_transition as M
import offline_runtime as O
from workload_feedback import WorkloadPersistence,QBRooms,OUT,DURABILITY,INJURY_DELTA
F=M.F;J=M.J
lib=M.lib
D=np.dtype({'names':['k','year','pos','age','exp','ovr','stage','base','last','work','score','rate','bonus'],'formats':['<u8','<i4','<i4','<i4','<i4','<i4','<i4',('<i4',19),('<i4',19),'<f8','<f8','<f8','<i4'],'offsets':[0,8,12,16,20,24,28,32,108,184,192,200,208],'itemsize':216})
MASK=(1<<64)-1
def mix(x):
 x=(x+0x9e3779b97f4a7c15)&MASK;x=((x^(x>>30))*0xbf58476d1ce4e5b9)&MASK;x=((x^(x>>27))*0x94d049bb133111eb)&MASK;return x^(x>>31)
def key(r,y):
 k=mix(r['PGID']);k=mix(k^r['POID']);k=mix(k^((y-r['PAGE'])&0xffffffff));return mix(k^((y-r['PYRP'])&0xffffffff))
def ledger(path,y):
 path=wire.resolve_requested_companion(path);b=path.read_bytes();w=wire.parse(b);assert w.version in (wire.V2,wire.V3)
 seed=w.seed;n=w.count
 a=np.frombuffer(b,dtype=D,count=n,offset=808).copy()
 return seed,a[(a['year']==y)&(a['pos']!=2)&(a['stage']>=0)]
def ptr(a):return C.c_void_p(a.ctypes.data)

p=C.c_void_p;i=C.c_int;q=C.c_uint64
lib.RP_Start.argtypes=[p,p,p,i,i,q];lib.RP_Start.restype=i
lib.RP_Book.argtypes=[p,p,p,p,p,i,i,q,i,i,i];lib.RP_Book.restype=i;lib.RP_AgeCal.restype=i
lib.RP_StateSize.restype=i
RUNS=M.RUNS
# Use verified real roster rows from each run (plus final-year snapshot).
@lru_cache(None)
def load_source(run):
 name=RUNS[run][2];p=M.ARCH/name
 uid={};poids={};init=set();supply=[];don=[]
 import hashlib,json
 hashes=json.loads((M.REPO/'Franchise/Simulator/Run Data/Runs'/name/'state.json').read_text())['checkpoint_hashes']
 for t in range(15):
  yr=2026+t;reg=p/f'Reg{yr}.fra';post=p/f'Post{yr}.fra'
  assert hashlib.sha256(reg.read_bytes()).hexdigest()==hashes[reg.stem]
  assert hashlib.sha256(post.read_bytes()).hexdigest()==hashes[post.stem]
  pl,d=M.snapshot(reg)
  postpl,postdata=M.snapshot(post)
  played={s['PGID']:(s['sgmp'],s['sgms']) for s in postdata['PSNG'] if s['SEYR']==t}
  seed,st=ledger(p/'Progression'/f'Reg{yr}.fra.progression',t)
  ps,po=ledger(p/'Progression'/f'Post{yr}.fra.progression',t);assert ps==seed
  sr={int(z['k']):z for z in st};pr={int(z['k']):z for z in po}
  if not t:init=set(pl)
  cap=d['SLRI'][0]['SCAD']
  for k,z in pl.items():
   if z['TGID'] not in (*range(32),1009) or z['PPOS']==2:continue
   u=uid.setdefault(k,len(uid));poids[u]=z['POID'];pos=z['PPOS'];lk=key(z,t);s=sr.get(lk);e=pr.get(lk)
   traits=[z[f] for f in J.ATTR];ov=z['POVR']
   # Only entrants need reconstructed pre-preseason attributes for a forward model.
   # Reg ledger base includes conditioning; this makes potential conditioning repeat
   # of <=7 STA transparent; native OVR does not depend on STA for tested roles.
   if s is not None and s['pos']==pos:
    traits[:19]=s['base'];ov=int(s['ovr'])
   row=[yr,u,z['PGID'],pos,J.R.GROUP[pos],z['TGID'],z['PAGE'],z['PYRP'],z['PCPH'],min(9,z['depth']),ov,int(k not in init),z['PCYL'],round(10000*z['PCSA']*10000/cap) if z['TGID']<32 else 0,z['inj'],0,0,ov,z['TGID'],-1,z['PDRO'],*traits]
   supply.append(row)
   if z['TGID']<32 and s is not None and e is not None and e['pos']==pos and s['pos']==pos and e['stage']>=3:
    end=postpl.get(k,z)
    # Observed Week1-to-Post native injury-rating change. Neither progression
    # nor annual aging modifies PINJ during these regular-season windows.
    native_delta=(end["PINJ"]-z["PINJ"]) if k in postpl and end["PAGE"]==z["PAGE"] and end["PYRP"]==z["PYRP"] and end["PPOS"]==pos else np.nan
    # Match actual Week 1 OVR to the synthetic post-preseason OVR. Preserve
    # season-end role/injury as joint outcomes; preseason OVR is diagnostic.
    don.append([pos,min(3,z['depth']),z['POVR'],min(3,z['PYRP']//3),float(e['work']),float(e['score']),int(e['stage']),*played.get(z['PGID'],(0,0)),z['PAGE'],u,yr,min(9,end['depth']),end['inj'],int(s['ovr']),z['TGID'],run,z['PINJ'],native_delta])
 return np.asarray(supply,np.int32),np.asarray(don),np.asarray([poids[u] for u in range(len(uid))],np.int32),seed
@lru_cache(None)
def model(hold,archive_limit=None,market_mode='modern'):
 data=np.load(M.FOLDER/'Replacement Engine/Evidence Data/modern-career-transitions.npz')
 assert list(data['runs'])==[z[2] for z in RUNS]
 x=data['trans']
 limit=len(RUNS) if archive_limit is None else archive_limit
 full=x[(x[:,M.RUN]!=hold)&(x[:,M.RUN]<limit)];train=full[:,:M.LEG]
 feature=M.features(full,market_mode);models={True:(F.logistic(feature,full[:,F.NSTATE]==1,8),F.logistic(feature,full[:,F.NSTATE]>=0,8))}
 role=F.fit_roles(train,archive_ids=full[:,M.RUN]);rook=F.fit_rookie(train,F.refined_features);contracts=F.contract_proxies(train)
 sources=[load_source(j)[1] for j in range(limit) if j!=hold]
 donors=np.concatenate(sources)
 # Lazily construct 0-weight and age-conditioned pools from equivalent
 # Week 1 rating checkpoints. Both now carry joint season-end market state.
 pools=AgePools(donors,0.)
 # Participation fit is estimated from observed prior Week1 club rows.
 h=train[train[:,F.TG]<32]
 def feats(x):
  p=x[:,F.POS];a=x[:,F.AGE];e=x[:,F.EXP];d=x[:,F.DEP];o=x[:,F.OV]
  v=[np.ones(len(p)),(a-26)/5,np.maximum(0,a-30)/5,e/8,(o-75)/10,d==0,d==1,d==2,d>=3]
  for j in range(21):
   if j==2:continue
   b=p==j;v.extend([b,b*(d==0),b*(d==1),b*(d==2),b*(o-75)/10])
  return np.column_stack(v)
 w=F.logistic(feats(h),h[:,F.GP]>0,8)
 return models,role,rook,contracts,pools,feats,w,donors
class AgePools:
 """Optional age-conditioned workload donors; preserve correlated grades and workload.
 Distance uses age in years, OVR points, and the existing service bucket;
 pool remains broad (at least 40 donors where available). No held-out donors.
 """
 def __init__(self,donors,weight,durability_weight=0.):
  self.weight=weight;self.durability_weight=durability_weight;self.cache={};self.index_cache={};self.groups={};self.group_indices={}
  for pos in range(21):
   if pos==2:continue
   z=donors[donors[:,0]==pos]
   for dep in range(4):
    q=z[z[:,1]==dep];self.groups[pos,dep]=q if len(q)>=20 else z
    idx=np.flatnonzero(donors[:,0]==pos);j=idx[donors[idx,1]==dep];self.group_indices[pos,dep]=j if len(j)>=20 else idx
 def __getitem__(self,k):
  if k not in self.cache:
   pos,dep,o,e=k[:4];age=k[4] if len(k)>=5 else 0;dur=k[5] if len(k)>=6 else 0;z=self.groups[pos,dep]
   d=np.abs(z[:,2]-o)+2*np.abs(z[:,3]-e)+self.weight*np.abs(z[:,9]-age)
   if self.durability_weight:d+=self.durability_weight*np.abs(z[:,DURABILITY]-dur)
   n=min(39,len(d)-1);cutoff=max(3,np.partition(d,n)[n])
   self.index_cache[k]=self.group_indices[pos,dep][d<=cutoff]
   self.cache[k]=z[d<=cutoff][:,OUT]
  return self.cache[k]
 def indices(self,k):
  self[k];return self.index_cache[k]

@lru_cache(None)
def workload_model(hold,archive_limit=None,market_mode="modern"):
 donors=(model(hold) if archive_limit is None and market_mode=="modern" else model(hold,archive_limit,market_mode))[-1]
 p=WorkloadPersistence(donors)
 return p,QBRooms(p)

def market_features(r,post=True,salary=True,kind='modern'):
 # M.features uses aged rating, prior-season end depth, work, role and cap conditions.
 z=np.zeros((len(r),M.NTEAM+1),np.int32);z[:,:M.LEG]=r
 club=r[:,F.TG]<32;z[:,M.AGED]=r[:,F.OV];z[:,M.ENDAGE]=r[:,F.AGE];z[:,M.ENDTEAM]=r[:,F.TG]
 z[:,M.ENDTERM]=r[:,F.TERM];z[:,M.ENDSHARE]=r[:,F.SHARE];z[:,M.ENDDEP]=r[:,F.DEP]
 z[:,M.DELT]=r[:,F.NSTATE];z[:,M.ENDINJ]=r[:,F.INJ]
 z[:,F.OV]=np.clip(r[:,F.P_OV]-r[:,F.NSTATE],12,99)
 for t in range(32):
  a=r[:,F.TG]==t;z[a,M.ROOM]=int(round(100-r[a,F.SHARE].sum()/100))
 return M.features(z,kind)

def runtime_row(x,poids):
 a=O.row(x);a[:,1]=poids[x[:,F.UID]];return a

def stable_uniform(seed,year,uid,tag):
 """A deterministic per-player/event stream; independent of row order/size."""
 a=np.asarray(uid,dtype=np.uint64)
 with np.errstate(over='ignore'):
  a=a^np.uint64(mix(int(seed)&MASK)^mix(int(year)&MASK)^mix(int(tag)&MASK))
  a=a+np.uint64(0x9e3779b97f4a7c15)
  a=(a^(a>>np.uint64(30)))*np.uint64(0xbf58476d1ce4e5b9)
  a=(a^(a>>np.uint64(27)))*np.uint64(0x94d049bb133111eb)
  a=a^(a>>np.uint64(31))
 return (a>>np.uint64(11)).astype(np.float64)*(1./9007199254740992.)
def clear_unsigned_season(roster):
 """No modeled club season => no carry-over GP/GS/learning or depth.
 Actual midseason FA signings are observed separately, not silently fabricated.
 """
 fa=roster[:,F.TG]>=32
 for f in (F.GP,F.GS,F.NSTATE,F.INJ):roster[fa,f]=0
 roster[fa,F.DEP]=9;roster[fa,F.P_OV]=roster[fa,F.OV]
 return roster
def step(x,t,seed,cal,pools,poids,game_seed,age_pools=None,*,workload=None,history=None,workload_mode="independent",workload_diagnostics=None,injury_mode="joint",injury_diagnostics=None):
 a=runtime_row(x,poids);before=a[:,9:].copy();state=np.zeros((len(x),216),np.uint8);learning=np.empty(len(x),np.float64)
 assert lib.RP_Start(ptr(a),ptr(state),ptr(learning),len(x),t,game_seed)==0
 zero=np.zeros(len(x));bonus=np.zeros(len(x),np.int32)
 assert lib.RP_Book(ptr(a),ptr(state),ptr(zero),ptr(zero),ptr(bonus),len(x),0,game_seed,0,1,cal)==0
 # Native Write recalculates OVR only if a trait changed; preserve a
 # legitimate stored starting OVR when no write occurs.
 changed=np.any(a[:,9:]!=before,axis=1)
 x[:,F.F:F.F+19]=a[:,9:];calc=J.overall_np(x[:,F.POS],x[:,F.F:])
 x[changed,F.OV]=calc[changed]
 # Trial43-52 did not persist seasonal kick-power awards. Native OVR
 # did use the intended target at that write; restore the actual trait.
 if cal<=52:
  a[:,9+9]=before[:,9];x[:,F.F+9]=before[:,9]
 # Actual pre-season depth depends on current ability, not archived future depth.
 rank=x[:,F.TG]*32+x[:,F.POS];order=np.lexsort((x[:,F.DEP],-x[:,F.OV],rank))
 j=np.arange(len(x));x[order,F.DEP]=j-np.maximum.accumulate(np.where(np.r_[True,np.diff(rank[order])!=0],j,0))
 snap=x.copy()
 # Sample correlated cumulative workload/grade/stage as a unit, not independent fixed scores.
 u=stable_uniform(seed,t,x[:,F.UID],439)
 vals=[]
 persistent=workload_mode in ("persistent","joint","calibrated","calibrated_joint")
 calibrated=workload_mode in ("calibrated","calibrated_joint")
 qb_rooms=workload_mode in ("qb_rooms","joint","calibrated_joint")
 pmodel,rooms=workload if workload is not None else (None,None)
 for z,r in zip(x,u):
  k=(int(z[F.POS]),min(3,z[F.DEP]),int(z[F.OV]),min(3,z[F.EXP]//3))
  pool_model=pools if age_pools is None else age_pools
  if age_pools is not None:k=k+(int(z[F.AGE]),)
  if injury_mode=="conditioned":k=k+(int(z[F.F+18]),)
  if persistent:
   prior=pmodel.prior(int(z[F.UID]),t,int(z[F.POS]),history)
   ix=(pmodel.calibrated_pick if calibrated else pmodel.pick)(pool_model.indices(k),prior,r)
   vals.append(pmodel.d[ix,OUT])
  else:
   pool=pool_model[k]
   vals.append(pool[min(len(pool)-1,int(r*len(pool)))])
 vals=np.asarray(vals)
 if qb_rooms:
  count=0;fallback=0
  for team in np.unique(x[x[:,F.POS]==0,F.TG]):
   ix=np.flatnonzero((x[:,F.POS]==0)&(x[:,F.TG]==team))
   ix=ix[np.argsort(x[ix,F.DEP],kind="stable")]
   z=x[ix];prev=None
   if persistent:
    prev=np.asarray([h if (h:=pmodel.prior(int(v[F.UID]),t,0,history)) is not None else [np.nan]*3 for v in z])
   draw=stable_uniform(seed,t,[int(team)],873)[0]
   selected=rooms.pick(z[:,F.OV],z[:,F.AGE],prev,draw,calibrated=calibrated,durability=z[:,F.F+18] if injury_mode=="conditioned" else None)
   if selected is not None:
    vals[ix]=pmodel.d[selected][:,OUT]
    assert vals[ix,4].sum()==17 and np.all(vals[ix,4]<=vals[ix,3])
    count+=1
   else:fallback+=1
  if workload_diagnostics is not None:workload_diagnostics.append((t,count,fallback))
 if persistent:
  for z,v in zip(x,vals):
   history[int(z[F.UID])]=(t,int(z[F.POS]),pmodel.residual(int(z[F.POS]),int(z[F.DEP]),int(z[F.OV]),v[[0,1,4]]))
 before_final=a[:,9:].copy()
 s=state.view(D).reshape(-1)
 s['work']=vals[:,0]-.15*(vals[:,2]==3);s['score']=vals[:,1];s['stage']=vals[:,2].astype(int)-1
 # Book final cumulative target against the same state, preserving the earlier preseason delta.
 for stage in (3,4):
  ix=vals[:,2]==stage
  if not ix.any():continue
  aa=np.ascontiguousarray(a[ix]);ss=np.ascontiguousarray(s[ix]);zz=np.zeros(len(aa));bb=np.zeros(len(aa),np.int32)
  assert lib.RP_Book(ptr(aa),ptr(ss),ptr(zz),ptr(zz),ptr(bb),len(aa),stage,game_seed,0,1,cal)==0
  a[ix]=aa
 changed=np.any(a[:,9:]!=before_final,axis=1)
 x[:,F.F:F.F+19]=a[:,9:];calc=J.overall_np(x[:,F.POS],x[:,F.F:])
 x[changed,F.OV]=calc[changed]
 if cal<=52:x[:,F.F+9]=before_final[:,9]
 x[:,F.GP]=vals[:,3];x[:,F.GS]=vals[:,4];x[:,F.NSTATE]=x[:,F.OV]-snap[:,F.OV]
 # Preserve sampled postseason depth/injury for the next market decision.
 x[:,F.DEP]=np.clip(vals[:,5],0,9);x[:,F.INJ]=np.clip(vals[:,6],0,1)
 # Preserve the jointly sampled native PINJ loss before annual aging.
 # Unverified missing endpoint deltas are explicit, not fabricated injury.
 delta=np.nan_to_num(vals[:,7],nan=0.).astype(np.int32)
 prior=x[:,F.F+18].copy()
 if injury_mode!="off":x[:,F.F+18]=np.clip(prior+delta,0,99)
 if injury_diagnostics is not None:
  injury_diagnostics.append(dict(year=2026+t,rows=np.column_stack([x[:,F.UID],x[:,F.POS],x[:,F.AGE],x[:,F.EXP],snap[:,F.F+18],x[:,F.F+18],x[:,F.GP],x[:,F.INJ],delta]).tolist(),missing=int(np.isnan(vals[:,7]).sum())))
 return snap,x
def simulate(hold,seed,cal,known_seed=False,archive_limit=None,age_weight=0,market_mode='modern',market_seed=None,workload_seed=None,progression_seed=None,diagnostics=None,workload_mode="independent",workload_diagnostics=None,draft_supply=None,draft_pool_mode="absolute",persist_technical_age=None,injury_mode="joint",injury_diagnostics=None,seasons=15,market_schedule=None,market_override=None,restore_fa=True,continuity_pool=False,market_deltas=None):
 if seasons not in (15,30):raise ValueError("Expected a full 15- or 30-season horizon")
 if seasons==30 and draft_supply is None:raise ValueError("A 30-season projection needs explicit class and market-shape supply")
 if market_schedule is not None:
  if len(market_schedule)!=seasons:raise ValueError("Every projected season needs a market-shape sample")
  if draft_pool_mode!="absolute":raise ValueError("A separate market-shape schedule requires absolute pool mode")
 if injury_mode not in ("off","joint","conditioned"):raise ValueError("Unknown injury mode")
 if draft_pool_mode not in ("absolute","delta"):raise ValueError("Unknown draft pool mode")
 if draft_supply is None:
  if draft_pool_mode!="absolute":raise ValueError("Delta pool only supports prospective class scenarios")
  source,_,poids,actual_seed=load_source(hold)
 else:
  if known_seed:raise ValueError("Prospective supply cannot use an archived future progression seed")
  source,poids,_=draft_supply;actual_seed=None
 game_seed=progression_seed if progression_seed is not None else (actual_seed if known_seed else seed);market_seed=seed if market_seed is None else market_seed;workload_seed=seed if workload_seed is None else workload_seed;models,roles,rook,contracts,pools,features,w,donors=model(hold) if archive_limit is None and market_mode=='modern' else model(hold,archive_limit,market_mode)
 age_pools=AgePools(donors,age_weight,.1 if injury_mode=="conditioned" else 0.) if age_weight or injury_mode=="conditioned" else None
 workload=workload_model(hold,archive_limit,market_mode) if workload_mode!="independent" else None
 history={}
 roster=source[source[:,F.Y]==2026].copy();out=[];forced=0;ret=Co.Counter()
 assert set(source[:,F.Y])==set(range(2026,2026+seasons)), "Incomplete projected class supply"
 for t in range(seasons):
  yr=2026+t;rng=np.random.default_rng([market_seed,t,111])
  if t:
   supply=source[source[:,F.Y]==yr];new=supply[(supply[:,F.EXP]==0)&(supply[:,F.GEN]==1)]
   shape=supply if market_schedule is None else market_schedule[t]
   pool=Co.Counter(int(z) for z in shape[:,F.POS])
   if continuity_pool and market_schedule is not None:
    # Transport sampled archive-year change, not an absolute block-reset.
    prev=np.bincount(roster[:,F.POS],minlength=21)
    if market_deltas is None or len(market_deltas)!=seasons-1:raise ValueError('Continuity pool requires same-donor annual deltas')
    delta=market_deltas[t-1]
    club_count=np.bincount(shape[shape[:,F.TG]<32,F.POS],minlength=21)
    pool=dict(enumerate(np.maximum(club_count,prev+delta).tolist()))
   if draft_pool_mode=="delta":
    from draft_supply import delta_pool
    prev=np.bincount(roster[:,F.POS],minlength=21)
    club_counts=np.bincount(supply[supply[:,F.TG]<32,F.POS],minlength=21)
    pool=dict(enumerate(delta_pool(prev,club_counts,draft_supply[2][t-1]).tolist()))
   roster=np.vstack([roster,new])
   selection={} if diagnostics is not None else None
   roster,force,_=F.choose(roster,F.quotas(shape),models,rook,contracts,rng,sum(pool.values()),lambda r,post,salary:market_features(r,post,salary,market_mode),paired_seed=(market_seed,t),diagnostics=selection,pool_by_position=pool,probability_override=market_override,restore_fa=restore_fa)
   if diagnostics is not None:
    shape_counts=np.bincount(shape[:,F.POS],minlength=21);observed_counts=np.bincount(roster[:,F.POS],minlength=21)
    selection['absolute_shape_shortfall']=int(np.maximum(0,shape_counts-observed_counts).sum())
    selection['absolute_shape_surplus']=int(np.maximum(0,observed_counts-shape_counts).sum())
    diagnostics.append({'year':yr,**selection})
   forced+=force
   # Market sees prior postseason injury status. Opening injuries are not
   # forecast separately after offseason recovery; avoid silently treating
   # the sampled prior postseason injury as an opening injury.
   roster[:,F.INJ]=0
   roster=F.rank_rooms(roster,roles)
  assert len(np.unique(roster[:,F.UID]))==len(roster)
  club=roster[:,F.TG]<32
  snap,after=step(roster[club].copy(),t,workload_seed,cal,pools,poids,game_seed,age_pools,workload=workload,history=history,workload_mode=workload_mode,workload_diagnostics=workload_diagnostics,injury_mode=injury_mode,injury_diagnostics=injury_diagnostics)
  prob=F.probability(features(snap),w)
  out.append(np.column_stack([snap[:,[F.Y,F.UID,F.POS,F.AGE,F.EXP,F.OV,F.GEN]],prob]))
  roster[club]=after;clear_unsigned_season(roster);roster[:,F.P_OV]=roster[:,F.OV]
  if t==seasons-1:break
  a=runtime_row(roster,poids);assert lib.RP_AgeCal(ptr(a),len(a),t,game_seed,1,cal)==0
  # Historical Trial50/51 live hook only persisted physical and OL blocking.
  # Explicit True is a forward-looking corrected-hook candidate, not replay.
  if persist_technical_age is False or (persist_technical_age is None and cal in (50,51)):
   for j in (5,8,11,12):a[:,9+j]=roster[:,F.F+j]
  roster[:,F.F:F.F+19]=a[:,9:];roster[:,F.OV]=J.overall_np(roster[:,F.POS],roster[:,F.F:])
  roster[:,F.Y]+=1;roster[:,F.AGE]+=1;roster[:,F.EXP]+=1
  roster[:,F.TERM]=np.maximum(0,roster[:,F.TERM]-1);roster[:,F.SHARE]=np.rint(roster[:,F.SHARE]/1.06).astype(int)
 a=np.vstack(out);results=[]
 for lo,hi in [(2026,2026),(2027,2030),(2031,2035),(2036,2040)]:
  vals=[]
  for yr in range(lo,hi+1):
   b=a[(a[:,0]==yr)&(a[:,2]<19)]
   vals.append([1695*np.mean(b[:,5]>=z) for z in (90,95,99)]+[np.average(b[:,3],weights=b[:,7]),100*np.mean(b[:,5]>=80),100*np.mean(b[:,5]>=85),100*np.mean((b[:,5]>=75)&(b[:,5]<80))])
  results.append(np.mean(vals,0))
 b=a[(a[:,0]>=2036)&(a[:,2]<19)]
 bands=[100*np.mean((b[:,5]>=l)&(b[:,5]<h)) for l,h in [(0,40),(40,50),(50,60),(60,65),(65,70),(70,75),(75,80),(80,85),(85,90),(90,95),(95,99),(99,100)]]
 m=a[(a[:,6]==1)&(a[:,4]>=4)&(a[:,4]<=7)&(a[:,2]<19)]
 cohorts=[m[(m[:,0]-m[:,4])==yr] for yr in range(2027,2034)]
 mature=[100*np.mean([np.mean(c[:,5]>=z) for c in cohorts if len(c)]) for z in (80,85,90,95)]
 pos=[(M.P[j],round(100*np.mean(b[b[:,2]==j,5]>=90),2)) for j in range(19) if j!=2]
 print('MODERN',hold,cal,seed,'known' if known_seed else 'random','periods',np.round(results,2).tolist(),'mature',np.round(mature,2).tolist(),'bands',np.round(bands,2).tolist(),'pos',pos,'forced',forced,flush=True)
 return a
# Audit v2.8.0: paired rooms use combined design reference denominators; QB is raw.
def audit_group_references():
    """Read approved design counts, never infer denominator from a live run."""
    import csv
    refs=Co.Counter()
    path=M.REPO/'Database/Research/Rosters/Distribution/ratings.csv'
    with path.open(newline='',encoding='utf-8-sig') as file:
        for row in csv.DictReader(file):
            if row['population']=='active' and row['kind']=='integer':
                refs[row['position']]+=int(row['target'])
    assert refs['ALL']==1759 and refs['K']==32 and refs['P']==32, 'Audit population changed: review v2.8.1 gates before forecasting'
    positions=(('QB',(0,)),('HB',(1,)),('WR',(3,)),('TE',(4,)),('OT',(5,9)),('OG',(6,8)),('C',(7,)),('DE',(10,11)),('DT',(12,)),('OLB',(13,15)),('MLB',(14,)),('CB',(16,)),('FS',(17,)),('SS',(18,)))
    assert sum(refs[M.P[j]] for _,ids in positions for j in ids)+refs['FB']==1695
    return tuple((name,ids,sum(refs[M.P[j]] for j in ids)) for name,ids in positions)
AUDIT_GROUPS=audit_group_references()
AUDIT_BANDS=((0,40),(40,50),(50,60),(60,65),(65,70),(70,75),(75,80),(80,85),(85,90),(90,95),(95,99),(99,100))
def audit_summary(a):
    """Equal annual weights for late years; position-player talent and Week1 club participant proxy, not complete PRG-04."""
    rows=[]
    for yr in range(2036,2041):
        b=a[(a[:,0]==yr)&(a[:,2]<19)]
        assert len(b) and np.all(b[:,2]!=2)
        vals=[1695*np.mean(b[:,5]>=z) for z in (90,95,99)]
        vals += [np.average(b[:,3],weights=b[:,7])]
        for name,ids,n in AUDIT_GROUPS:
            q=b[np.isin(b[:,2],ids)]
            assert len(q),name
            vals.append(np.sum(q[:,5]>=90) if name=='QB' else n*np.mean(q[:,5]>=90))
        vals += [100*np.mean((b[:,5]>=lo)&(b[:,5]<hi)) for lo,hi in AUDIT_BANDS]
        rows.append(vals)
    return np.mean(rows,axis=0)
def audit_horizons(a):
    """Equal-season 15/30-year OVR, composition, age proxies and mature cohorts.
    Both horizons use the same simulated path. K/P remain independent.
    Ratings use actual audit normalization; age is Week1 participation proxy.
    No claim of native cap, statistics, or season-long free-agent validation.
    """
    years=sorted(set(a[:,0].astype(int)))
    if years not in (list(range(2026,2041)),list(range(2026,2056))):
        raise ValueError("Expected a complete 15- or 30-season offline result")
    annual=[]
    for yr in years:
        x=a[a[:,0]==yr];b=x[x[:,2]<19];assert len(b) and np.all(b[:,2]!=2)
        group=[];ages=[]
        for name,ids,n in AUDIT_GROUPS:
            q=b[np.isin(b[:,2],ids)];assert len(q),name
            group.append(int((q[:,5]>=90).sum()) if name=="QB" else n*np.mean(q[:,5]>=90))
            ages.append(float(np.average(q[:,3],weights=q[:,7])))
        spec=[]
        for pos in (19,20):
            q=x[x[:,2]==pos];assert len(q)
            spec.extend([32*np.mean(q[:,5]>=v) for v in (90,95,99)])
            spec.append(float(np.average(q[:,3],weights=q[:,7])))
        elite=[1695*np.mean(b[:,5]>=v) for v in (90,95,99)]
        elite.append(int(((b[:,2]==0)&(b[:,5]>=90)).sum()))
        annual.append(dict(year=yr,elite=elite,positions=group,bands=[100*np.mean((b[:,5]>=lo)&(b[:,5]<hi)) for lo,hi in AUDIT_BANDS],
            age=float(np.average(b[:,3],weights=b[:,7])),position_age=ages,specialists=spec))
    out={"annual":annual,"position_order":[g[0] for g in AUDIT_GROUPS],"band_order":AUDIT_BANDS,
        "specialist_order":["K90","K95","K99","Kage","P90","P95","P99","Page"],
        "age_scope":"Week1 club participation proxy, not full PRG-04"}
    fields=("elite","positions","bands","age","position_age","specialists")
    def aggregate(rows):
        return {k:np.mean([z[k] for z in rows],axis=0).tolist() for k in fields}
    for n in (15,30):
        if n>len(years):continue
        rows=annual[:n];end=2025+n
        q=a[(a[:,0]<=end)&(a[:,6]==1)&(a[:,4]>=4)&(a[:,4]<=7)&(a[:,2]<19)]
        classes=[q[(q[:,0]-q[:,4])==y] for y in range(2027,end-6)]
        m=[100*np.mean([np.mean(c[:,5]>=v) for c in classes]) for v in (80,85,90,95)] if classes and all(len(c) for c in classes) else None
        out[str(n)]=dict(full=aggregate(rows),blocks=[aggregate(rows[i:i+5]) for i in range(0,n,5)],mature=m,
            mature_class_counts=[len(c) for c in classes],elite_min=np.min([z["elite"] for z in rows],axis=0).tolist(),
            elite_max=np.max([z["elite"] for z in rows],axis=0).tolist())
    return out

def elite_age_summary(a,lo=2036,hi=2040):
    """PRG-05 diagnostics from predicted Week 1 OVR, not live NFL game statistics.
    Equal annual weights; fractional top-10 ties, no treating empty elite rooms as zero.
    """
    groups=(*AUDIT_GROUPS,('K',(19,),32),('P',(20,),32))
    results={}
    for name,ids,_ in groups:
        annual=[]
        for year in range(lo,hi+1):
            x=a[(a[:,0]==year)&np.isin(a[:,2],ids)]
            if not len(x):continue
            elite=x[x[:,5]>=90];sup=x[x[:,5]>=95]
            cut=np.sort(x[:,5])[-min(10,len(x))]
            top=x[x[:,5]>=cut]
            n=int(np.sum(x[:,5]>cut))
            w=np.where(top[:,5]>cut,1.,(min(10,len(x))-n)/np.sum(x[:,5]==cut))
            def age(cohort):
                return float(np.mean(cohort[:,3])) if len(cohort) else None
            annual.append({'year':year,'all_n':len(x),'all_age':age(x),
                'elite_n':len(elite),'elite_age':age(elite),'sup_n':len(sup),'sup_age':age(sup),
                'top_n':float(w.sum()),'top_age':float(np.average(top[:,3],weights=w)),
                'top_under28':float(np.average(top[:,3]<28,weights=w)),
                'top_under30':float(np.average(top[:,3]<30,weights=w)),
                'top_30plus':float(np.average(top[:,3]>=30,weights=w))})
        metrics=('all_n','all_age','elite_n','elite_age','sup_n','sup_age','top_n','top_age','top_under28','top_under30','top_30plus')
        results[name]={k:round(float(np.mean([r[k] for r in annual if r[k] is not None])),3)
                       if any(r[k] is not None for r in annual) else None for k in metrics}
        results[name]['years']=len(annual)
    return results

def ensemble_summary(values):
    """Finite sampled paths: min/max is a sensitivity range, not a CI."""
    a=np.asarray(values)
    names=['90+','95+','99','participant age']+[z[0]+'90+' for z in AUDIT_GROUPS]+[str(lo)+'-'+str(hi-1) for lo,hi in AUDIT_BANDS]
    assert a.shape==(len(values),len(names))
    return {n:[round(float(v),3) for v in (a[:,j].mean(),a[:,j].min(),a[:,j].max())] for j,n in enumerate(names)}

if __name__=='__main__':
 import argparse
 ap=argparse.ArgumentParser()
 selection=ap.add_mutually_exclusive_group()
 selection.add_argument('--hold',type=int,default=None,help='One held-out historical source (default latest)')
 selection.add_argument('--holds',type=int,nargs='+',default=None,help='Evaluate across independent historical draft/roster supplies')
 ap.add_argument('--seed',type=int,default=1101)
 ap.add_argument('--seeds',type=int,nargs='+',default=None,help='Multiple independent workload/market seeds')
 ap.add_argument('--arms',type=int,nargs='+',default=None,help='Calibration IDs; default to installed calibration of single hold')
 ap.add_argument('--age-weights',type=float,nargs='+',default=None,help='0=original pools; 1=additional age matching; multi-source defaults to both')
 ap.add_argument('--market-mode',choices=['modern','interaction'],default='modern')
 ap.add_argument('--injury-mode',choices=['off','joint','conditioned'],default='joint',help='off: legacy no native PINJ change; joint: sample same donor season; conditioned: also favor similar opening durability')
 wm=ap.add_mutually_exclusive_group()
 modes=['independent','persistent','qb_rooms','joint','calibrated','calibrated_joint']
 wm.add_argument('--workload-mode',choices=modes,default=None)
 wm.add_argument('--workload-modes',choices=modes,nargs='+',default=None,help='Equal weighting of tested workload scenarios; multi-source defaults to QB rooms and joint persistence')
 ap.add_argument('--known-seed',action='store_true',help='Use archived replacement progression seed; not native game or draft RNG')
 ap.add_argument('--draft-mode',choices=['observed','block1','block3','whole'],default='observed',help='Observed conditional input or independent archived class-block scenario')
 ap.add_argument('--draft-seed',type=int,default=None,help='Independent class seed; default each workload seed + 50000')
 ap.add_argument('--draft-include-current',action='store_true',help='Use all compatible completed class archives (prospective, not held-out class validation)')
 ap.add_argument('--draft-source-mode',choices=['mixed','exact'],default='mixed',help='Exact current recipe only, or mix Test8 with explicitly mapped upper-QB Test9')
 ap.add_argument('--draft-recipe',choices=['test8','test9'],default=None,help='Draft data regime; default to the historical calibration association')
 ap.add_argument('--draft-pool-mode',choices=['auto','absolute','delta'],default='auto',help='Default delta for mixed blocks, absolute for a whole archive; observed always absolute')
 ap.add_argument('--market-seed',type=int,default=None)
 ap.add_argument('--workload-seed',type=int,default=None)
 ap.add_argument('--progression-seed',type=int,default=None)
 ap.add_argument('--library',type=Path,default=None,help='Absolute path to optional offline candidate library (same C ABI).')
 args=ap.parse_args()
 if args.draft_mode!="observed" and args.known_seed:ap.error("Prospective draft mode cannot use an archived future progression seed.")
 if args.draft_mode=="observed" and (args.draft_include_current or args.draft_seed is not None or args.draft_recipe is not None or args.draft_source_mode!="mixed"):ap.error("Class scenario flags require a non-observed draft mode.")
 holds=args.holds or [len(RUNS)-1 if args.hold is None else args.hold]
 if len(set(holds))!=len(holds) or any(not 0<=h<len(RUNS) for h in holds):ap.error('Hold IDs must be valid and distinct.')
 if args.arms is None:
  if len(holds)!=1:ap.error('Specify a candidate calibration for multi-source comparison.')
  args.arms=[RUNS[holds[0]][1]]
 if args.age_weights is None:args.age_weights=[0.0,1.0] if len(holds)>1 else [0.0]
 workload_modes=args.workload_modes or ([args.workload_mode] if args.workload_mode else (['qb_rooms','joint'] if len(holds)>1 else ['qb_rooms']))
 if len(set(workload_modes))!=len(workload_modes):ap.error('Workload modes must be distinct.')
 if len(set(args.age_weights))!=len(args.age_weights) or any(not np.isfinite(w) or w<0 or w>4 for w in args.age_weights):ap.error('Age weights must be distinct and between 0 and 4.')
 if args.library is None and any(cal==65 for cal in args.arms):
  if any(cal!=65 for cal in args.arms):ap.error('Run Trial65 and historical calibrations separately or specify a validated bridge.')
  args.library=M.LIB65
 if args.library is None and any(cal==55 for cal in args.arms):
  if any(cal!=55 for cal in args.arms):ap.error('Run Trial55 and historical calibrations separately or specify a validated bridge.')
  args.library=M.LIB55
 if args.library is None and any(cal==54 for cal in args.arms):
  if any(cal!=54 for cal in args.arms):ap.error('Run Trial54 and historical calibrations separately or specify a validated bridge.')
  args.library=M.LIB54
 if args.library is None and all(cal==53 for cal in args.arms):
  args.library=M.LIB53
 if args.library is None and all(cal==52 for cal in args.arms):
  args.library=M.LIB52
 if args.library is None and all(cal==51 for cal in args.arms):
  args.library=M.LIB51
 if args.library is None and any(cal==50 for cal in args.arms):
  if any(cal!=50 for cal in args.arms):ap.error('Run Trial50 and historic calibration IDs separately or specify a validated bridge.')
  args.library=M.LIB50
 if args.library:
  assert args.library.is_absolute()
  lib=C.CDLL(str(args.library));lib.RP_Start.argtypes=[p,p,p,i,i,q];lib.RP_Start.restype=i;lib.RP_Book.argtypes=[p,p,p,p,p,i,i,q,i,i,i];lib.RP_Book.restype=i;lib.RP_AgeCal.argtypes=[p,i,i,q,i,i];lib.RP_AgeCal.restype=i;lib.RP_StateSize.restype=i
 else:
  if any(not 43<=cal<=49 for cal in args.arms):ap.error('Use a matching explicit offline library for research calibration IDs.')
 assert lib.RP_StateSize()==216
 seeds=args.seeds or [args.seed]
 if len(set(seeds))!=len(seeds):ap.error('Seeds must be unique.')
 for cal in args.arms:
  summaries=[];ages=[]
  for hold in holds:
   single=[];supplies={}
   if args.draft_mode!="observed":
    import draft_supply as DS
    draft_cal=(45 if args.draft_recipe=="test8" else 50 if args.draft_recipe=="test9" else cal)
    for seed in seeds:
     ds=args.draft_seed if args.draft_seed is not None else seed+50000
     supplies[seed]=DS.make_supply(hold,draft_cal,ds,args.draft_mode,sys.modules[__name__],
         include_anchor=args.draft_include_current,source_mode=args.draft_source_mode)
     print("DRAFT SCENARIO",hold,ds,args.draft_mode,args.draft_source_mode,
           [(z["source_archive"],z["source_year"],z["qb80"]) for z in supplies[seed][2]],flush=True)
   for weight in args.age_weights:
    for seed in seeds:
     for mode in workload_modes:
      a=simulate(hold,seed,cal,args.known_seed,age_weight=weight,market_mode=args.market_mode,market_seed=args.market_seed,workload_seed=args.workload_seed,progression_seed=args.progression_seed,workload_mode=mode,draft_supply=supplies.get(seed),injury_mode=args.injury_mode,draft_pool_mode=("absolute" if args.draft_mode=="whole" else "delta") if supplies and args.draft_pool_mode=="auto" else args.draft_pool_mode if supplies else "absolute")
      single.append(audit_summary(a));diag=elite_age_summary(a)
      ages.append([diag['QB']['top_age'],diag['QB']['top_under28'],diag['QB']['top_under30']])
      print('WORKLOAD MODE',mode,'source',hold,'seed',seed,'age weight',weight,flush=True)
   summaries.extend(single)
   print('SOURCE ENSEMBLE',hold,cal,'seeds',seeds,'age weights',args.age_weights,'workload modes',workload_modes,'mean/min/max',ensemble_summary(single),flush=True)
   if len(holds)>1:model.cache_clear();workload_model.cache_clear()
  print('PARTICIPATION SCOPE: Week1 club-player participation only; in-season free-agent signings are not forecast.',flush=True)
  print('AUDIT ENSEMBLE',holds,cal,'seeds',seeds,'age weights',args.age_weights,'workload modes',workload_modes,'mean/min/max',ensemble_summary(summaries),flush=True)
  qba=np.asarray(ages)
  print('QB ELITE AGE ENSEMBLE (top10 age, under28 share, under30 share) mean/min/max',np.stack([qba.mean(0),qba.min(0),qba.max(0)]).round(3).tolist(),flush=True)
