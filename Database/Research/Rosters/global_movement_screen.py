"""Read-only 2026 opener sensitivity for global athletic charts. No database writes.
Run from repository (python -B Database/Research/Rosters/global_movement_screen.py).
Uses the actual installed/stage template, prior identity crosswalk, official/mixed
combine archives and the exact native-formula shared model bridge. Outputs local
research only; no model or audit settings changed."""
from pathlib import Path
import csv,collections,hashlib,math,ctypes as C,json,re,sys,struct
import numpy as np
D=Path(__file__).resolve().parent;ROOT=D.parents[2];OUT=D/'Build Output/Global Movement Screen';OUT.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(ROOT/'Database/Tools'));from table_codec import read
I=D/'Calibration/inputs';STAGE=ROOT/'Database/Build Data/Staged/data0/DB_TEMPLATES.dat';LIVE=ROOT.parent/'MaddenNext27/data0/DB_TEMPLATES.dat'
BRIDGE=ROOT/'Franchise/Player Progression/Build Output/ReplacementProgressionTrial/Prospective Candidates/Trial76 Combined Specialists/Specialist Stability Review/Candidate Bounded B60/OfflineModel.dll'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();assert sha(BRIDGE)=='15bea3f26ec84cad5becb821aa62fae0ec25c0a12401728819c36aeb4008912f'
def rows(p):
 with p.open(encoding='utf-8-sig',newline='')as f:return list(csv.DictReader(f))
def norm(s):return re.sub('[^a-z0-9]','',re.sub(r'\s+(jr\.?|sr\.?|ii|iii|iv|v)$','',s.lower()))
def z(v):
 try:return float(v)
 except (ValueError,TypeError):return None
P='QB HB FB WR TE LT LG C RG RT LE RE DT LOLB MLB ROLB CB FS SS K P'.split();F='PSTR PAGI PSPD PACC PAWR PCTH PCAR PTHP PTHA PKPR PKAC PBTK PTAK PPBK PRBK PJMP PKRT PSTA PINJ'.split();T=['PSPD','PACC','PAGI']
IDS={int(x['PGID']):x for x in rows(I/'ids.csv')};MOD={int(x['PGID']):x for x in rows(I/'PLAY.csv')}
def opening(path):
 a={int(x['PGID']):x for x in read(path.read_bytes(),5,'PLAY').rows if int(x['PGID'])in IDS};assert len(a)==len(IDS)==2381
 for k,r in a.items():
  assert int(r['TGID']) in list(range(1,33))+[1009]
  m=MOD[int(IDS[k]['SourcePGID'])];name=norm(str(r['PFNA'])+' '+str(r['PLNA']));old=norm(IDS[k]['Name']);srcname=norm(m['PFNA']+' '+m['PLNA']);assert srcname==old,(k,srcname,old)
  # Madden05 separately truncates first and last name storage; check each
  # against the original mapped source, not concatenated full-name prefix.
  f0,f1=norm(str(r['PFNA'])),norm(m['PFNA']);l0,l1=norm(str(r['PLNA'])),norm(m['PLNA']);assert name==old or (f1.startswith(f0) and (l1.startswith(l0) or l0.startswith(l1))),(k,name,old)
 return a
A=opening(LIVE);B=opening(STAGE);assert all(A[k][f]==B[k][f]for k in A for f in T+F+['TGID','PPOS','POVR','PAGE','PYRP','PHGT','PWGT','POID']);keys=sorted(A);a=[A[k] for k in keys]
Q=np.array([[int(r[x])for x in ['PGID','POID','TGID','PPOS','PAGE','PYRP','POVR','PTEN']]+[0]+[int(r[f])for f in F]for r in a],dtype=np.int32)
assert all(Q[:,3]!=2);assert len(Q[Q[:,2]!=1009])==1760
lib=C.CDLL(str(BRIDGE));lib.RP_FormulaOverall.argtypes=[C.c_void_p,C.c_void_p,C.c_int];lib.RP_FormulaOverall.restype=C.c_int
def bridge_overall(ath):
 v=Q.copy();v[:,[9+F.index(t)for t in T]]=ath;out=np.zeros(len(v),np.int32);assert lib.RP_FormulaOverall(v.ctypes.data,out.ctypes.data,len(v))==0;return out
PORC=sorted(read(LIVE.read_bytes(),9,'PORC').rows,key=lambda r:int(r['PPOS']));assert PORC==sorted(read(STAGE.read_bytes(),9,'PORC').rows,key=lambda r:int(r['PPOS'])) and len(PORC)==21
WKEY='PSTW PAGW PSEW PACW PAWW PCAW PCRW PTPW PTAW PKPW PKAW PBTW PTCW PPBW PRBW PJUW PKRW'.split();assert len(WKEY)==17
fl=lambda x:struct.unpack('<f',struct.pack('<I',int(x)))[0]
weights=np.array([[fl(r[w])for w in WKEY]for r in PORC]);tot=weights.sum(1);lo=np.array([fl(r['PRDL'])for r in PORC]);hi=np.array([fl(r['PRDH'])for r in PORC]);constant=float(np.float32(1/99));den=(hi-lo)*tot*constant;off=lo*tot
assert not weights[19:21,1:4].any()
# These are the stock native 17 fetched weight fields; PINW is absent from
# native fetch. The exact formula in Native Research/replay.py has been
# independently replayed against 5040 decoded x86 vectors. Read active PORC
# instead of trusting the progression PhaseOVR convenience table.
def overall(ath):
 v=Q[:,9:9+17].copy();v[:,[F.index(t)for t in T]]=ath;pp=Q[:,3];score=(v*weights[pp]).sum(1);return np.clip(np.trunc((score-off[pp])/den[pp]+.5),12,99).astype(np.int32)
base=Q[:,[9+F.index(t)for t in T]].copy();native=overall(base);stored=Q[:,6];pos=Q[:,3];club=Q[:,2]!=1009;pp=club&(pos<19);fa=~club
src=np.array([[int(MOD[int(IDS[k]['SourcePGID'])][t]) for t in T]for k in keys]);assert np.all((src>=0)&(src<=99))
# Proposed anchors reconstructed literally from Codex final (midpoint per
# 40 bucket, specified elite plateau, and explicitly provisional slow tail).
CURVES={
 'forty':([4.20,4.25,4.26,4.29,4.345,4.445,4.545,4.645,4.745,4.845,4.945,5.045,5.145,5.245,5.345,5.495,5.60,5.80,6.00,6.20],[99,99,98,98,95,90,86,80,73,67,61,57,54,51,48,45,43,35,25,15]),
 'split':([1.48,1.52,1.55,1.60,1.65,1.70,1.75,1.80,1.85,1.95,2.05],[99,95,91,81,74,68,62,55,43,25,20]),
 'shuttle':([3.85,4.00,4.12,4.22,4.37,4.57,4.79,5.08,5.55],[99,94,88,81,71,59,46,32,18]),
 'cone':([6.45,6.65,6.81,6.96,7.16,7.50,7.87,8.31,9.00],[99,94,88,81,71,59,46,32,18])}
LIMITS={'forty':(4.15,6.25),'split':(1.25,2.25),'cone':(6.,10.),'shuttle':(3.5,6.)}
def curve(k,x):return float(np.interp(x,*CURVES[k]))
def measurement(k,v):
 x=z(v);return x if x is not None and LIMITS[k][0]<=x<=LIMITS[k][1] else None
def idx(file,name,year,height,mass,fields,pc=False):
 ix=collections.defaultdict(list)
 for r in rows(file):
  yr=z(r[year]);h=z(r[height]);w=z(r[mass]);
  if pc and '-'in r[height]:
   try:u,v=r[height].split('-');h=float(u)*12+float(v)
   except ValueError:h=None
  if yr is None:continue
  ix[(norm(r[name]),int(yr))].append((h,w,{k:measurement(k,r[field]) for k,field in fields.items()},r.get('pos',r.get('position',r.get('POS','')))))
 return ix
maps={
 'pfr_combine':idx(I/'combine.csv','player_name','season','ht','wt',{'forty':'forty','cone':'cone','shuttle':'shuttle'},True),
 'official_archive':idx(I/'drills.csv','player','year','height','weight',{'forty':'forty_yard_dash','split':'ten_yard_split','cone':'three_cone_drill','shuttle':'twenty_yard_shuttle'}),
 'mixed_combine_pro_day':idx(I/'combine_pro_day.csv','player','Year','Height (in)','Weight (lbs)',{'forty':'40 Yard','split':'10-Yard Split','cone':'3Cone','shuttle':'Shuttle'})}
source_keys=[(norm(IDS[k]['Name']),2026-int(MOD[int(IDS[k]['SourcePGID'])].get('PYRP') or 0))for k in keys];keyn=collections.Counter(source_keys)
data=[];matchcounts=collections.Counter();conflicts=collections.Counter();raw=np.full((len(a),3),np.nan);strict=np.full_like(raw,np.nan);quality=np.zeros_like(raw);ages=np.zeros(len(a));choices=[]
for i,(k,r,sk)in enumerate(zip(keys,a,source_keys)):
 h=int(r['PHGT']);w=int(r['PWGT'])+160;yrs=max(0,2026-sk[1]);ages[i]=yrs;matched={}
 for source,mp in maps.items():
  v=mp.get(sk,[])
  if keyn[sk]!=1 or len(v)!=1 or not int(r['PWGT']) or v[0][0] is None or v[0][1] is None or abs(v[0][0]-h)>2 or abs(v[0][1]-w)>35:continue
  matched[source]=v[0][2];matchcounts[source]+=1
 if IDS[k]['Name'] in ['Dallas Turner','Armand Membou'] and sk[1] in [2024,2025]:matched['NFL_verified_split']={'split':1.54 if sk[1]==2024 else 1.74}
 vals={};levels={};sources={};conf={}
 for field in CURVES:
  ordered=[(name,matched[name][field])for name in ['NFL_verified_split','official_archive','pfr_combine','mixed_combine_pro_day'] if name in matched and matched[name].get(field) is not None]
  if not ordered:continue
  source,val=ordered[0];direct=[x for x in ordered if x[0]!='mixed_combine_pro_day'];diff=(max(v for _,v in direct)-min(v for _,v in direct))if len(direct)>1 else 0
  # Divergent published results imply uncertain timing/condition, don't call
  # them strict. Use 0.04s sprint/split or .10s change-direction tolerance.
  clash=diff>(.04 if field in ('forty','split') else .10)+1e-9
  if clash:conflicts[field]+=1
  vals[field]=val;levels[field]=(.40 if source=='mixed_combine_pro_day'else .55 if clash else .85);sources[field]=source;conf[field]=clash
 data.append(dict(PGID=k,name=IDS[k]['Name'],position=P[pos[i]],team=int(Q[i,2]),age=int(Q[i,4]),entry_year=sk[1],measurement_age=int(Q[i,4])-yrs,source_rows=','.join(matched),**{t:vals.get(t) for t in CURVES},**{t+'_source':sources.get(t) for t in CURVES},**{t+'_conflict':conf.get(t,False)for t in CURVES}))
 for j,fields in enumerate([['forty'],['split'],['shuttle','cone']]):
  present=[f for f in fields if f in vals];good=[f for f in present if levels[f]==.85]
  if good:strict[i,j]=np.mean([curve(f,vals[f])for f in good])
  if present:
   primary=good or present;raw[i,j]=np.mean([curve(f,vals[f])for f in primary]);quality[i,j]=np.mean([levels[f]for f in primary])*(.85 if j==2 and len(primary)==1 else 1.)
 choices.append((vals,sources,conf))

def age_loss(age,years):
 # Explicit sensitivity, not empirical NFL tracking estimate: no loss through 25,
 # one point per subsequent year under 30, 1.5 from 30. Only elapsed years.
 return sum(0 if y<=25 else 1 if y<30 else 1.5 for y in range(max(18,int(age-years)+1),int(age)+1))
loss=np.array([age_loss(age,yr)for age,yr in zip(Q[:,4],ages)])[:,None];aged=np.clip(raw-loss,15,99)
def fill(x):return np.rint(np.where(np.isfinite(x),x,base)).clip(0,99).astype(np.int32)
def shrink(target,weight):return fill(np.where(np.isfinite(target),base+weight*(target-base),base))
# The only fallback that changes an unmeasured attribute: global monotone
# empirical map from raw modern trait to measured chart. Not conditioned on position/OVR.
def pava_fit(x,y):
 # Valid nonempty source bins, pair-order monotone, linear interpolation;
 # preserve flat endpoint beyond observed evidence (never extrapolate).
 blocks=[]
 for key in sorted(set(map(int,x))):
  arr=y[x==key];blocks.append([key,key,float(arr.sum()),len(arr)])
  while len(blocks)>1 and blocks[-2][2]/blocks[-2][3]>blocks[-1][2]/blocks[-1][3]:
   b=blocks.pop();a=blocks.pop();blocks.append([a[0],b[1],a[2]+b[2],a[3]+b[3]])
 xp=[];yp=[]
 for l,r,total,n in blocks:
  xp.append(l);yp.append(total/n)
  if r!=l:xp.append(r);yp.append(total/n)
 return np.array(xp),np.array(yp)
fallback=np.empty_like(raw);cv={};fresh=ages<=2
for j,t in enumerate(T):
 valid=np.isfinite(strict[:,j]);train=valid&~fresh;test=valid&fresh;scheme='older entry train vs 2024-26 held out'
 if min(train.sum(),test.sum())<20:
  # Official archived splits are concentrated in recent cohorts. A longtime
  # age holdout cannot be established; independent identity holdout instead.
  held=np.array([int(hashlib.sha256(str(k).encode()).hexdigest()[:8],16)%5==0 for k in keys]);train=valid&~held;test=valid&held;scheme='deterministic independent identity 80/20; recent data concentration prevents temporal test'
 assert min(train.sum(),test.sum())>0,(t,int(valid.sum()),int(train.sum()),int(test.sum()))
 xp,yp=pava_fit(src[train,j],strict[train,j]);est=np.interp(src[test,j],xp,yp)
 cv[t]=dict(scheme=scheme,train=int(train.sum()),holdout=int(test.sum()),global_MAE=float(np.mean(abs(est-strict[test,j]))),current_MAE=float(np.mean(abs(base[test,j]-strict[test,j]))),global_bias=float(np.mean(est-strict[test,j])),current_bias=float(np.mean(base[test,j]-strict[test,j])))
 xp,yp=pava_fit(src[valid,j],strict[valid,j]);fallback[:,j]=np.interp(src[:,j],xp,yp)
weight=quality*np.select([ages[:,None]<=2,ages[:,None]<=5,ages[:,None]<=8],[1.,.80,.60],default=.45)
# A mixed/pro-day split and direct 40 may not be from the same trial.
# For guard screening only, hold the mixed split when pairing would imply
# 25+ mph average across yards 11-40. This rejects data ambiguity, not the
# player or claim, and does not infer replacement values. Raw stress remains.
suspect=[];guarded=aged.copy();guard_weight=weight.copy()
for i,(v,source,_) in enumerate(choices):
 if source.get('split')=='mixed_combine_pro_day' and 'forty' in v and 0<v['forty']-v['split']<30*0.9144/(25*0.44704):
  suspect.append(dict(name=data[i]['name'],PGID=keys[i],forty=v['forty'],split=v['split'],last30_average_mph=30*.9144/((v['forty']-v['split'])*.44704)));guarded[i,1]=np.nan;guard_weight[i,1]=0
spdonly=strict.copy();spdonly[:,1:]=np.nan;spdage=np.clip(spdonly-loss,15,99);spdweight=np.where(np.isfinite(spdonly),weight,0)
# Low-confidence mixed-only (strongly shrunk); unmeasured stays stock. Age
# uncertainty and drift jointly assessed; chart never conditioned on PPOS/OVR.
SC={'strict_spd_only_unaged':fill(spdonly),'strict_spd_only_confidence_age':shrink(spdage,spdweight),'strict_direct_unaged':fill(strict),'all_sources_unaged':fill(raw),'all_sources_aged':fill(aged),'half_strength_unaged':shrink(raw,.5),'confidence_age_shrink':shrink(aged,weight),'confidence_age_shrink_guarded':shrink(guarded,guard_weight),'global_source_fallback_full_unaged':fill(np.where(np.isfinite(raw),raw,fallback)),'global_fallback_25pct_plus_shrink':shrink(np.where(np.isfinite(raw),aged,fallback),np.where(np.isfinite(raw),weight,.25))}
def dist(x):return dict(min=int(x.min()),p10=float(np.quantile(x,.1)),median=float(np.median(x)),p90=float(np.quantile(x,.9)),max=int(x.max()),mean=float(x.mean()))
def diff(x):return dict(changed=int((x!=0).sum()),mean=float(x.mean()),MAE=float(abs(x).mean()),p10=float(np.quantile(x,.1)),median=float(np.median(x)),p90=float(np.quantile(x,.9)),min=int(x.min()),max=int(x.max()),abs3=int((abs(x)>=3).sum()),abs5=int((abs(x)>=5).sum()),abs10=int((abs(x)>=10).sum()))
def tails(v,mask):return dict(n=int(mask.sum()),mean=float(v[mask].mean()),n80=int((v[mask]>=80).sum()),n85=int((v[mask]>=85).sum()),n90=int((v[mask]>=90).sum()),n95=int((v[mask]>=95).sum()),n99=int((v[mask]==99).sum()),qb90=int(((v>=90)&mask&(pos==0)).sum()))
def stats(mask,ath,ov):return dict(n=int(mask.sum()),traits={t:dist(ath[mask,j])for j,t in enumerate(T)},trait_changes={t:diff((ath-base)[mask,j])for j,t in enumerate(T)},native_overall=diff((ov-native)[mask]),stored_overall=diff((ov-stored)[mask]),tails=tails(ov,mask),stored_anchored_delta_tails=tails(np.clip(stored+ov-native,0,99),mask),coverage={t:int(np.isfinite(strict[mask,j]).sum())for j,t in enumerate(T)},coverage_all={t:int(np.isfinite(raw[mask,j]).sum())for j,t in enumerate(T)})
summary={'input_hashes':{str(p):sha(p)for p in [LIVE,STAGE,BRIDGE,I/'ids.csv',I/'PLAY.csv',I/'combine.csv',I/'drills.csv',I/'combine_pro_day.csv']},'method':'actual PGID/source identity, unique normalized name+entry year, height within2in weight within35lb; no unmeasured trait fabricated in direct/shrink scenarios','curves':CURVES,'matched_source_rows':matchcounts,'conflict_counts':conflicts,'fallback_holdout':cv,'native_formula':dict(source='active DB_TEMPLATES member9 PORC exact 17 fetched weights, Native Research/replay.py formula verified 5040 native cases; bridge compared separately',weight_fields=WKEY,weights=weights.tolist(),floor=lo.tolist(),ceiling=hi.tolist(),constant=constant,bridge_delta=diff(bridge_overall(base)-native)), 'opening':dict(club=tails(stored,club),position_players=tails(stored,pp),fa=tails(stored,fa),formula_club=tails(native,club),formula_position_players=tails(native,pp),formula_fa=tails(native,fa),native_vs_stored=diff(native-stored),position_baseline={P[p]:stats(pos==p,base,native) for p in sorted(set(pos))}),'scenarios':{}}
ovrs={}
for name,ath in SC.items():
 ov=overall(ath);ovrs[name]=ov;summary['scenarios'][name]=dict(club=stats(club,ath,ov),position_players=stats(pp,ath,ov),fa=stats(fa,ath,ov),bridge_vs_active_native=diff(bridge_overall(ath)-ov),positions={P[p]:stats((pos==p)&club,ath,ov)for p in sorted(set(pos))},extreme_changes=[dict(PGID=keys[i],name=data[i]['name'],position=P[pos[i]],old_traits=base[i].tolist(),new_traits=ath[i].tolist(),native_old=int(native[i]),native_new=int(ov[i]),stored=int(stored[i]),age=int(Q[i,4]),source=choices[i][1])for i in sorted(np.flatnonzero(club),key=lambda i:-abs(int((ov-native)[i])))[:20]])
 print(name,'clubPP',tails(ov,pp),'pure OVR',diff((ov-native)[pp]),'traits',[(t,round(float((ath-base)[pp,j].mean()),2))for j,t in enumerate(T)],flush=True)
examples=['Derrick Henry','Xavier Worthy','Lamar Jackson','Josh Allen','Patrick Mahomes','Jahmyr Gibbs','Saquon Barkley','Tyreek Hill','Travis Kelce','Myles Garrett','Micah Parsons','Armand Membou','Dallas Turner','Jordan Davis','Penei Sewell','Jayden Daniels','Anthony Richardson']
summary['examples']=[dict(**d,old_traits=base[i].tolist(),source_traits=src[i].tolist(),stored=int(stored[i]),native=int(native[i]),raw_chart=[round(float(x),2)if np.isfinite(x)else None for x in raw[i]],strict_chart=[round(float(x),2) if np.isfinite(x)else None for x in strict[i]],age_loss=float(loss[i,0]),confidence_weights=weight[i].tolist(),scenarios={n:{'traits':v[i].tolist(),'native_ovr':int(ovrs[n][i])}for n,v in SC.items()})for i,d in enumerate(data) if d['name']in examples]
summary['reconciliation']={'source_name_count':len(IDS),'club_ids':sorted(set(Q[club,2].tolist())),'club_position_players':int(pp.sum()),'source_forecast_only':True,'no_game_changes':True,'available_tracking':False,'suspect_mixed_splits_guarded':suspect,'raw_global_population':{'full':len(a),'strict_trait_counts':np.isfinite(strict).sum(0).tolist(),'all_trait_counts':np.isfinite(raw).sum(0).tolist(),'strict_all3':int(np.isfinite(strict).all(1).sum()),'any_all3':int(np.isfinite(raw).all(1).sum()),'club_strict_trait_counts':np.isfinite(strict[club]).sum(0).tolist(),'club_all_trait_counts':np.isfinite(raw[club]).sum(0).tolist(),'club_strict_all3':int(np.isfinite(strict[club]).all(1).sum()),'club_any_all3':int(np.isfinite(raw[club]).all(1).sum())}}
for i,d in enumerate(data):
 d.update({t+'_old':int(base[i,j])for j,t in enumerate(T)});d.update({t+'_raw':float(raw[i,j])if np.isfinite(raw[i,j])else None for j,t in enumerate(T)});d.update({t+'_strict':float(strict[i,j])if np.isfinite(strict[i,j])else None for j,t in enumerate(T)});d['stored_ovr']=int(stored[i]);d['native_ovr']=int(native[i]);d['age_loss']=float(loss[i,0])
 for n,v in SC.items():d.update({n+'_'+t:int(v[i,j])for j,t in enumerate(T)});d[n+'_ovr']=int(ovrs[n][i])
with (OUT/'Player Sensitivities.csv').open('w',encoding='utf-8',newline='')as f:
 w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
(OUT/'Global Movement Evidence.json').write_text(json.dumps(summary,indent=2),encoding='utf-8');print('FINAL',sha(OUT/'Global Movement Evidence.json'), 'coverage',summary['reconciliation'],'fallback',cv,flush=True)
