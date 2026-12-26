"""Read-only secondary scoring replay; run here with python -B replay_secondary.py."""
import sys
import replay as R
from pathlib import Path
from collections import Counter,defaultdict
from hashlib import sha256
import statistics as S
sys.path.insert(0,str(Path(__file__).resolve().parents[3] / 'Franchise/Player Progression/Tools'))
from calibrate_modern import secondary_loss, secondary_weight

root=Path(__file__).resolve().parents[4] / 'FranchiseSim'
runs={
 'old':('Run-20261220-101236-11179','BeforeModernProgressionTrial.db','85553b48171bb01990bf58166c9586d8a8700426cd2a71c37b908518e398ed0a'),
 'trial':('Run-20261220-123605-6531','ModernProgressionOLTrial.db','ad0ca753e3beb9954bde530c00571666d9c752ad4b1fd5ba2a59f1536322c67a')
}
def level(x,t):
 return next((l for l,k in enumerate(('PL3P','PL2P','PL1P')) if x>=t[k]),4 if x<t['PLSP'] else 3)
def pack(pw,g,tr,l,x,mode):
 z={k:x[k] for k in R.OVR.values()}
 if l!=3:
  for code,t in R.DEV.items():
   amount=R.signed(pw[g,l,tr][code],5)
   if t=='PTAK' and mode != 'now' and (g in (13,14) and l==4):
    amount=secondary_loss(g,l,-2)
   z[t]=R.clip(x[t]+amount)
 return z
MODES=('now','loss','floor2','floor1','floor2td','safetyplus')
def weights(base,mode,g):
 new=base.copy()
 for (sit,period,i),v in base.items():
  if period not in (1,2,3) or mode in ('now','loss'):continue
  if mode=='floor2td':
   new[sit,period,i]=secondary_weight(period,i,v)
   continue
  if i in (14,15,20,25):
   # Opponent points, yards and first-down penalties only.
   bottom=-1 if mode=='floor1' or (mode=='safetyplus' and g==14) else -2
   new[sit,period,i]=max(v,bottom)
 return new
def read(run,year):
 path,name,pin=runs[run]
 stream=(Path('Evidence Data')/name).read_bytes()
 assert sha256(stream).hexdigest()==pin
 pl=R.idx('PLLO','PDRP PRGR PCPH',stream);pw=R.idx('PWRA','PDRP PLEV PRGR',stream)
 stock=R.pt
 R.pt=[{k:R.signed(v['PSTP'],6) for k,v in R.idx(t,'PSIT PPRD PSTT',stream).items()} for t in R.PT]
 b=(root/path/f'Post{year}.fra').read_bytes(); offset=year-2026
 starts={x['PGID']:x for x in R.rows('PLAY',(root/path/f'Reg{year}.fra').read_bytes())}
 table={g:{m:weights(R.pt[g],m,g) for m in MODES} for g in (12,13,14)}
 sec=lambda k:R.rows(k,b)
 def indexed(k):
  return {(x['TGID'],x['SEWN'],x.get('PGID')):x for x in sec(k) if x['SEYR']==offset and x['SEWT']==25}
 bdef,btes,bkpr=map(indexed,('BDEF','BTES','BKPR'))
 team={x['TGID']:x for x in sec('TEAM') if x['TGID']<32}
 occ={x['PGID']:x['sgmp'] for x in sec('PSNG') if x['SEYR']==offset}
 pror={x['PGID']:x for x in sec('PROR')}
 games=defaultdict(list)
 sch=sec('SCHD')
 playoff={x[k] for x in sch if x['SEWT'] in (50,75,100,125) and x['GSTA'] in (2,3,4) for k in ('GHTG','GATG')}
 for x in sch:
  if x['SEWT']!=25 or x['GSTA'] not in (2,3,4):continue
  for home,away,ph,pa in [('GHTG','GATG','GHSC','GASC'),('GATG','GHTG','GASC','GHSC')]:
   games[x[home]].append((x['SEWN'],x[away],x[pa]))
 out=[];diag=Counter()
 for p in sec('PLAY'):
  pos,tg,gid=p['PPOS'],p['TGID'],p['PGID']
  if tg not in team or tg in playoff or pos not in (16,17,18) or gid not in pror:continue
  pre=pror[gid];g=R.GROUP[pos]; tr=R.tier(pre['POVR']);phase=p['PCPH'];t=pl[g,tr,phase]
  obs=[l for l in range(5) if all(p[f]==R.clip(pre[f]+(R.signed(pw[g,l,tr][c],5) if l!=3 else 0)) for c,f in R.DEV.items())]
  late=[(w,opp,pts) for w,opp,pts in games[tg] if 11<=w<18]
  n=len(late)
  allreg=sum((tg,w,gid) in bdef for w,_,_ in games[tg])
  direct=sum((tg,w,gid) in bdef for w,_,_ in late)
  diag[(pos,'all')]+=1
  if not obs:diag[(pos,'unfit')]+=1;continue
  # Either every window game has a box-score row, or season appearance counts
  # confirm no missing appearances across all regular games.
  # The latter could still have a zero-play stat row, so label separately.
  source='full' if direct==n else 'count' if allreg==occ.get(gid,0) else 'unknown'
  if not n or source=='unknown':diag[(pos,'unknown')]+=1;continue

  rec=dict(run=run,year=year,pos=R.POS[pos],exp=p['PYRP'],ovr=pre['POVR'],full=source=='full',played=direct,n=n,obs=obs,unique=len(obs)==1)
  windows={w:defaultdict(list) for w in MODES}
  for wk,opp,pts in sorted(games[tg]):
   period=1 if wk<5 else 2 if wk<11 else 3
   bf=bdef.get((tg,wk,gid))
   if bf is None:
    for mode in MODES:windows[mode][period].append(None)
    continue
   sr={**bf,**bkpr.get((tg,wk,gid),dict(grkt=0,grpt=0,grpy=0,grky=0))}
   for f,bits in [('grpy',11),('grky',11)]:sr[f]=R.signed(sr[f],bits)
   tm=btes[opp,wk,None];sit=R.situation(g,team[opp])
   for mode in MODES:
    R.pt[g]=table[g][mode]
    windows[mode][period].append(R.points(g,period,sit,sr,tm,pts))
  actual_start=starts.get(gid)
  rec['season_ready']=bool(allreg==17 and actual_start and all(actual_start[f]==p[f] for f in ('POID','PFNA','PLNA','PCOL','PHGT','PAGE','PYRP','PPOS','TGID','PCPH')))
  for mode in MODES:
   scores=windows[mode][3]
   score=R.div(sum(t['PLSP'] if v is None else v for v in scores),len(scores))
   l=level(score,t)
   zz=pack(pw,g,tr,l,pre,mode)
   rec[mode]=(l,R.overall(pos,zz)-R.overall(pos,pre),zz['PAWR']-pre['PAWR'],zz['PTAK']-pre['PTAK'],score)
   if rec['season_ready']:
    z=actual_start.copy(); o=z['POVR']
    levelhist=[]; predicted_pror=None
    for period in (1,2,3):
     if period==3:predicted_pror=z
     q=R.tier(z['POVR']);tt=pl[g,q,phase]; vv=windows[mode][period]
     assert None not in vv and vv
     ll=level(R.div(sum(vv),len(vv)),tt)
     levelhist.append(ll)
     z={**z,**pack(pw,g,q,ll,z,mode)}
     if ll!=3:z['POVR']=R.overall(pos,z)
    rec['s_'+mode]=(z['POVR']-o,z['PAWR']-actual_start['PAWR'],z['PTAK']-actual_start['PTAK'],tuple(levelhist))
    if mode=='now':
     rec['s_fit']=all(z[f]==p[f] for f in R.DEV.values())
     rec['pre_fit']=all(predicted_pror[f]==pre[f] for f in R.DEV.values())
     rec['s_ovr_error']=z['POVR']-p['POVR']
  out.append(rec)
 R.pt=stock
 return out,diag
def report(out):
 for run in runs:
  src=[x for x in out if x['run']==run]
  q=[x for x in src if x['full']]
  print('FINAL BASELINE FIT',run,len(q),sum(x['now'][0] in x['obs'] for x in q))
  for a,z in [(2026,2030),(2031,2035),(2036,2040),(2041,2055)]:
   print(run,a,z)
   for p in ['CB','FS','SS']:
    q=[x for x in src if a<=x['year']<=z and x['pos']==p and x['full']]
    ss=[x for x in q if x['season_ready']]
    if not q:continue
    print(p,len(q),'season fit',len(ss),sum(x['s_fit'] for x in ss),'pre',sum(x['pre_fit'] for x in ss),'ovr MAE',round(S.mean(abs(x['s_ovr_error']) for x in ss),2) if ss else None)
    for mode in MODES:
     c=Counter(x[mode][0] for x in q)
     mat=[x for x in ss if x['s_fit']]
     print(mode,[sum(c[i] for i in range(3)),c[3],c[4]],'final',round(S.mean(x[mode][1] for x in q),3),'season',[round(S.mean(x['s_'+mode][i] for x in mat),3) for i in range(3)] if mat else None)
if __name__=='__main__':
 import argparse
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--sample', action='store_true', help='Run a faster early, middle and late sample.')
 args=parser.parse_args()
 out=[]; dg=Counter()
 for run in runs:
  upper=2056 if run=='old' else 2041
  for y in range(2026,upper):
   if args.sample and y not in (2026,2031,2036,2040,2045,2050,2055):continue
   z,c=read(run,y);out+=z;dg.update(c)
  print('done',run,len(out),flush=True)
 print(dg)
 report(out)
