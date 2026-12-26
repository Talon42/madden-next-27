"""Compare Week 18 awards using saved game rows; estimates, not native score logs."""
import replay as R
from pathlib import Path
from collections import Counter,defaultdict
import statistics as S
from db_reader import directory,read_table
root=Path('F:/Madden 05')
d=root/'MaddenNext27/Saves/Saved'
stream=(Path('Evidence Data')/'BeforeModernProgressionTrial.db').read_bytes()
assert __import__('hashlib').sha256(stream).hexdigest()=='85553b48171bb01990bf58166c9586d8a8700426cd2a71c37b908518e398ed0a'
print('pin',__import__('hashlib').sha256(stream).hexdigest())
pl=R.idx('PLLO','PDRP PRGR PCPH',stream)
pw=R.idx('PWRA','PDRP PLEV PRGR',stream)
def replay(arm):
 z=(d/f'1_Bal{arm}End.fra').read_bytes()
 st=lambda k:{(x['TGID'],x['SEWN'],x.get('PGID')):x for x in R.rows(k,z) if x['SEYR']==23 and x['SEWT']==25 and 11<=x['SEWN']<18}
 boff,bdef,boln,btes,bkpr=map(st,('BOFF','BDEF','BOLN','BTES','BKPR'))
 team={x['TGID']:x for x in R.rows('TEAM',z) if x['TGID']<32}
 pror={x['PGID']:x for x in R.rows('PROR',z)}
 games=defaultdict(list)
 for x in R.rows('SCHD',z):
  if x['SEWT']!=25 or not 11<=x['SEWN']<18 or x['GSTA'] not in (2,3,4):continue
  for home,away,ph,pa in [('GHTG','GATG','GHSC','GASC'),('GATG','GHTG','GASC','GHSC')]:
   games[x[home]].append((x['SEWN'],x[away],x[ph],x[pa]))
 def level(x,t,gap=0):
  if x>=t['PL3P']+gap:return 0
  if x>=t['PL2P']:return 1
  if x>=t['PL1P']:return 2
  return 4 if x<t['PLSP'] else 3
 out=[]
 for p in R.rows('PLAY',z):
  pos,tg,gid=p['PPOS'],p['TGID'],p['PGID']
  if tg>=32 or pos not in (0,5,6,7,8,9,16,17,18) or gid not in pror:continue
  pre=pror[gid];g=R.GROUP[pos]; tier=R.tier(pre['POVR']);phase=p['PCPH']
  t=pl[g,tier,phase]
  obs=[]
  for l in range(5):
   if all(p[f]==R.clip(pre[f]+(R.signed(pw[g,l,tier][c],5) if l!=3 else 0)) for c,f in R.DEV.items()):obs.append(l)
  scores=[]
  for w,opp,ours,theirs in games[tg]:
   bkey=(tg,w,gid)
   s=(boff if g==0 else boln if g<=7 else bdef).get(bkey)
   if s is None:scores.append(t['PLSP']);continue
   s={**s,**(bkpr.get(bkey) or dict(grkt=0,grpt=0,grpy=0,grky=0))}
   for f,bits in (('gaya',12),('guya',11),('grky',11),('grpy',11)):
    if f in s:s[f]=R.signed(s[f],bits)
   own=btes[tg if g<=7 else opp,w,None]
   if g==0 and s['gaat']<15:scores.append(None);continue
   scores.append(R.points(g,3,R.situation(g,team[opp]),s,own,ours if g<=7 else theirs))
  if len(scores)!=len(games[tg]) or not scores:continue
  direct=sum((tg,w,gid) in (boff if g==0 else boln if g<=7 else bdef) for w,opp,_,_ in games[tg])
  if direct!=len(scores) or None in scores:continue
  value=R.div(sum(scores),len(scores))
  if not obs:continue
  levels=level(value,t)
  out.append(dict(arm=arm,g=g,tier=tier,ph=phase,ovr=pre['POVR'],n=len(scores),score=value,obs=obs,model=levels,match=levels in obs))
 return out
trial=R.idx('PLLO','PDRP PRGR PCPH',(Path('Evidence Data')/'ModernProgressionTrial.db').read_bytes())
def level(x,t):
 return next((v for v,k in enumerate(('PL3P','PL2P','PL1P')) if x>=t[k]),4 if x<t['PLSP'] else 3)
for arm in ['Both','Lines']:
 v=replay(arm)
 for grids in [[0],[5,6,7],[12,13,14]]:
  a=[x for x in v if x['g'] in grids]
  old=Counter(x['model'] for x in a)
  new=Counter(level(x['score'],trial[x['g'],x['tier'],x['ph']]) for x in a)
  print(arm,grids,len(a),sum(x['match'] for x in a),[old[i] for i in range(5)],[new[i] for i in range(5)],'unique fits',sum(len(x['obs'])==1 for x in a))
