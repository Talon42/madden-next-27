import csv, collections as C, numpy as np
from datetime import date
from pathlib import Path
root=Path(r'F:\Madden 05\Madden Mods\Rosters\Working Data\CareerStats')
def rows(f): return csv.DictReader(open(root/f,encoding='utf-8-sig',newline=''))
def num(x):
 try:return float(x)
 except:return 0.
p={r['pfr_id']:r for r in rows('players_nflverse.csv') if r['pfr_id'] and r['birth_date']}
season=C.defaultdict(lambda:C.defaultdict(lambda:[0.,0.,0.,0]))
pos=C.defaultdict(C.Counter)
for year in range(2013,2026):
 for r in rows(f'snap_counts_{year}.csv'):
  if r['game_type']!='REG' or r['pfr_player_id'] not in p:continue
  k=r['pfr_player_id'];s=[num(r[x]) for x in ('offense_snaps','defense_snaps','st_snaps')]
  if sum(s)<1:continue
  a=season[k][year]
  for i,v in enumerate(s):a[i]+=v
  a[3]+=1;pos[k][r['position']]+=max(1,max(s))
def grp(k):
 r=p[k];s=pos[k].most_common(1)[0][0];g=r['position_group'];q=r['position']
 if s in ('HB','RB'):return 'RB'
 if s in ('T','OT'):return 'OT'
 if s=='G':return 'G'
 if s=='C':return 'C'
 if s=='OL':return {'OT':'OT','G':'G','C':'C'}.get(q,'iOL')
 if s=='DE':return 'EDGE'
 if s in ('DT','NT'):return 'DT'
 if s=='DL':return {'DE':'EDGE','DT':'DT','NT':'DT'}.get(q,'DL')
 if s=='LB':return 'LB'
 if s=='CB':return 'CB'
 if s in ('FS','S','SS'):return 'S'
 if s=='DB':return {'CB':'CB','S':'S','FS':'S','SS':'S','SAF':'S'}.get(q,'DB')
 if s in ('QB','WR','TE','K','P'):return s
 return None
def age(k,y):
 b=date.fromisoformat(p[k]['birth_date'][:10]);return y-b.year-((9,1)<(b.month,b.day))
def volume(k,y,g):return season[k][y][2 if g in ('K','P') else 1 if g in ('EDGE','DT','DL','LB','CB','S','DB') else 0]*(16/(17 if y>=2021 else 16))
co=C.defaultdict(list);total=C.defaultdict(lambda:C.Counter())
for k in season:
 g=grp(k)
 if not g:continue
 ss=season[k];first=min(ss);last=max(ss);v=[(y,volume(k,y,g)) for y in sorted(ss)];peak=max(val for y,val in v)
 for y,val in v:total[g][age(k,y)]+=val
 if p[k]['rookie_season'] not in [str(y) for y in range(2013,2018)] or first-int(p[k]['rookie_season'])>1:continue
 established=peak>=(100 if g in ('K','P') else 400)
 peak_age=age(k,max(v,key=lambda x:x[1])[0]);plateau=[y for y,x in v if x>=.8*peak]
 co[g].append((len(ss),last-first+1,age(k,last),established,peak_age,len(plateau),age(k,min(plateau)),age(k,max(plateau)),last==2025))
print('group n median seasons median career span career >=5 >=8 age30+ snaps share age35+ share | established n median seasons peakage plateau first last median lastage active2025')
for g in ['QB','RB','WR','TE','OT','G','C','iOL','EDGE','DT','DL','LB','CB','S','DB','K','P']:
 if not co[g]:continue
 a=np.array(co[g]);b=a[a[:,3]==1];vol=total[g];s=sum(vol.values())
 print(g,len(a),np.median(a[:,0]),np.median(a[:,1]),round(100*np.mean(a[:,0]>=5),1),round(100*np.mean(a[:,0]>=8),1),round(100*sum(v for k,v in vol.items() if k>=30)/s,1),round(100*sum(v for k,v in vol.items() if k>=35)/s,1),'|',len(b),*[round(v,1) for v in np.median(b[:,[0,4,5,6,7,2]],axis=0)],round(100*b[:,8].mean(),1))
print('AGE VOLUME SHARE peak bins all 2013-2025')
for g in total:
 if g in ('QB','RB','WR','TE','OT','G','C','EDGE','DT','LB','CB','S','K','P'):
  a=total[g];m=sum(a.values());print(g,[(y,round(100*sum(v for k,v in a.items() if y<=k<=y+2)/m,1)) for y in (21,24,27,30,33,36,39)])

print('\n=== Qualified skill-position production ===')
import csv,numpy as np,collections as C
from pathlib import Path
from datetime import date
root=Path(r'F:\Madden 05\Madden Mods\Rosters\Working Data\CareerStats')
def rows(f):return csv.DictReader(open(root/f,encoding='utf-8-sig',newline=''))
def val(r,k):
 try:return float(r[k])
 except:return 0.
birth={r['gsis_id']:date.fromisoformat(r['birth_date'][:10]) for r in rows('players_nflverse.csv') if r['gsis_id'] and len(r['birth_date'])>=10}
data={}
for year in range(2013,2026):
 temp=C.defaultdict(list)
 for r in rows(f'stats_player_reg_{year}.csv'):
  k=r['player_id'];p=r['position'];b=birth.get(k)
  if b is None:continue
  if p=='QB':
   vol=val(r,'attempts')+val(r,'sacks_suffered')
   if vol<200:continue
   metric=(val(r,'passing_yards')+20*val(r,'passing_tds')-45*val(r,'passing_interceptions')-val(r,'sack_yards_lost'))/vol
  elif p in ('RB','HB'):
   p='RB';vol=val(r,'carries')
   if vol<100:continue
   metric=val(r,'rushing_yards')/vol
  elif p in ('WR','TE'):
   vol=val(r,'targets')
   if vol<50:continue
   metric=val(r,'receiving_yards')/vol
  else:continue
  age=year-b.year-((9,1)<(b.month,b.day));temp[p].append((k,age,metric,vol))
 for p,a in temp.items():
  avg=np.mean([x[2] for x in a])
  for k,age,metric,vol in a:data[k,year]=(p,age,metric-avg,vol,metric)
for p in ('QB','RB','WR','TE'):
 print(p,'age bands: n, season-adjusted efficiency above positional mean, raw efficiency')
 for lo,hi in [(21,23),(24,26),(27,29),(30,32),(33,35),(36,38),(39,45)]:
  a=[z for z in data.values() if z[0]==p and lo<=z[1]<=hi]
  if a:print(lo,hi,len(a),round(np.mean([x[2] for x in a]),3),round(np.mean([x[4] for x in a]),3))
 print('adjacent paired year-to-year efficiency delta')
 for lo,hi in [(21,23),(24,26),(27,29),(30,32),(33,35),(36,38),(39,45)]:
  a=[data[k,y+1][2]-z[2] for (k,y),z in data.items() if z[0]==p and lo<=z[1]<=hi and (k,y+1) in data and data[k,y+1][0]==p]
  if a:print(lo,hi,len(a),round(np.mean(a),3))
