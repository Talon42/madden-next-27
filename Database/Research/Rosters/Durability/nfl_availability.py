"""Build public 2022–24 NFL report/availability targets. Standard library only."""
import argparse, collections as C, csv, hashlib, json, pathlib, re, urllib.request
HERE=pathlib.Path(__file__).resolve().parent
LOCAL=HERE/'Research Data'
ROOT=HERE.parents[3]
YEARS=(2022,2023,2024)
BASE='https://github.com/nflverse/nflverse-data/releases/download/'
def download():
 LOCAL.mkdir(exist_ok=True)
 jobs=[('games.csv','schedules/games.csv')]
 for y in YEARS:
  jobs += [(f'injuries_{y}.csv',f'injuries/injuries_{y}.csv'),
           (f'roster_weekly_{y}.csv',f'weekly_rosters/roster_weekly_{y}.csv'),
           (f'snap_counts_{y}.csv',f'snap_counts/snap_counts_{y}.csv')]
 records=[]
 for filename,remote in jobs:
  path=LOCAL/filename
  url=BASE+remote
  with urllib.request.urlopen(url,timeout=45) as src:data=src.read()
  assert b'season' in data.splitlines()[0], filename
  path.write_bytes(data)
  records.append(dict(file=filename,url=url,size=len(data),sha256=hashlib.sha256(data).hexdigest()))
 (LOCAL/'nfl_availability_sources.json').write_text(json.dumps(records,indent=2)+'\n',encoding='utf-8')
def read(path):
 with path.open(encoding='utf-8-sig',newline='') as f:
  yield from csv.DictReader(f)
def emit(name,recs):
 with (HERE/name).open('w',encoding='utf-8',newline='') as f:
  w=csv.DictWriter(f,list(recs[0]));w.writeheader();w.writerows(recs)
def team(s):
 return {'JAX':'JAC','LAR':'LA','WSH':'WAS'}.get(s,s)
def position(q):
 s=q['depth_chart_position'] or q['position']
 return {'T':'OT','LT':'OT','RT':'OT','G':'OG','LG':'OG','RG':'OG','NT':'DT',
         'ILB':'LB','OLB':'LB','MLB':'LB','FS':'S','SS':'S'}.get(s,s)
def nonphysical(s):
 s=s.strip().casefold()
 return not s or any(k in s for k in ('not injury related','non-injury','non injury','personal','suspension','coach','rest','illness','covid','flu','sick'))
def physical(row,source):
 return any(not nonphysical(row[source+'_'+side+'_injury']) for side in ('primary','secondary'))
def pct(a,b):return round(100*a/b,3) if b else ''
def n(x):return int(float(x or 0))
IR={'R01','R48'}
ALL='ALL'
PANEL_FILTER_COUNTERS=('regular_roster_rows','missing_ids','not_played_team_game','not_eligible_status','multiple_eligible_clubs','ir_conflicting_snap','retained_panel_rows','injury_rows_without_panel')
def main():
 sched={}
 by_team=C.defaultdict(list)
 for row in read(LOCAL/'games.csv'):
  if row['game_type']!='REG' or n(row['season']) not in YEARS or not row['home_score'] or not row['away_score']:continue
  y,w=n(row['season']),n(row['week'])
  for t in (team(row['home_team']),team(row['away_team'])):
   assert (y,w,t) not in sched
   sched[y,w,t]=row['game_id']
   by_team[y,t].append(w)
 indexes={(y,w,t):k for (y,t),weeks in by_team.items() for k,w in enumerate(sorted(weeks))}
 assert dict(C.Counter(y for y,_,_ in sched))=={2022:542,2023:544,2024:544}
 panel={}
 quality=C.defaultdict(C.Counter)
 status_seen=C.defaultdict(C.Counter)
 for y in YEARS:
  counts=quality[y]
  snaps_path=LOCAL/f'snap_counts_{y}.csv'
  if not snaps_path.is_file():snaps_path=ROOT/'Rosters'/'Working Data'/'CareerStats'/snaps_path.name
  played=set()
  games=set()
  for row in read(snaps_path):
   if row['game_type']!='REG':continue
   games.add(row['game_id'])
   if row['pfr_player_id'] and any(n(row[k])>0 for k in ('offense_snaps','defense_snaps','st_snaps')):
    played.add((row['game_id'],row['pfr_player_id']))
  assert set(v for (yy,_,_),v in sched.items() if yy==y)<=games, f'Incomplete snap data: {y}'
  reports={}
  for row in read(LOCAL/f'injuries_{y}.csv'):
   if row['game_type']!='REG' or not row['gsis_id']:continue
   t,w=team(row['team']),n(row['week'])
   if (y,w,t) not in sched:continue
   k=(y,w,t,row['gsis_id'])
   if k not in reports or row['date_modified']>reports[k]['date_modified']:reports[k]=row
  eligible=C.defaultdict(list)
  for row in read(LOCAL/f'roster_weekly_{y}.csv'):
   if row['game_type']!='REG':continue
   counts['regular_roster_rows']+=1
   if not row['gsis_id'] or not row['pfr_id']:counts['missing_ids']+=1;continue
   t,w=team(row['team']),n(row['week'])
   if (y,w,t) not in sched:counts['not_played_team_game']+=1;continue
   pg=sched[y,w,t]
   status,sub=row['status'],row['status_description_abbr']
   # Explicit game-roster pool or injury reserve. Do not infer eligibility from
   # eventual snaps, except that a snap detects contradictory reserve snapshots.
   is_ir=status=='RES' and sub in IR
   is_rostered=status in {'ACT','INA'} and sub in {'A01','I01','I02'}
   if not (is_ir or is_rostered):counts['not_eligible_status']+=1;status_seen[y][status+':'+sub]+=1;continue
   has_snap=(pg,row['pfr_id']) in played
   if is_ir and has_snap:counts['ir_conflicting_snap']+=1;continue
   eligible[y,w,row['gsis_id']].append((t,position(row),is_ir,has_snap))
  for (yy,w,p),observed in eligible.items():
   obs=set(observed)
   if len(obs)>1:counts['multiple_eligible_clubs']+=1;continue
   t,pos,ir,snap=next(iter(obs))
   k=(yy,w,t,p); report=reports.get(k)
   game_inj=bool(report and physical(report,'report'))
   practice_inj=bool(report and physical(report,'practice'))
   report_status=(report or {}).get('report_status','').casefold().strip()
   direct=game_inj and report_status in {'out','doubtful'} and not snap
   panel[k]=dict(y=yy,week=w,club=t,player=p,pos=pos,ir=ir,snap=snap,
                 report=game_inj,practice_only=practice_inj and not game_inj,
                 out_or_doubtful_no_snap=bool(direct),time_loss=bool(ir or direct))
   counts['retained_panel_rows']+=1
  counts['injury_rows_without_panel']=sum(1 for k,r in reports.items() if k not in panel and
                                    (physical(r,'report') or physical(r,'practice')))
 # Workload / opportunity denominators and binary occurrence, not medical injury counts.
 measures=('report','practice_only','out_or_doubtful_no_snap','ir','time_loss','snap')
 agg=C.defaultdict(C.Counter)
 season_seen=C.defaultdict(set); season_out=C.defaultdict(set)
 for row in panel.values():
  for y in (ALL,row['y']):
   for pos in (ALL,row['pos']):
    key=y,pos; counter=agg[key]; counter['player_games']+=1
    for f in measures:counter[f]+=row[f]
    season_key=(row['y'],row['player'],pos)
    season_seen[key].add(season_key)
    if row['time_loss']:season_out[key].add(season_key)
 # Same team, consecutive TEAM game opportunities; byes already absent. Drop
 # neither unmatched nor season-end spells silently: report both censor flags.
 stints=C.defaultdict(dict)
 for row in panel.values():
  k=row['y'],row['club'],row['player']
  i=indexes[row['y'],row['week'],row['club']]
  assert i not in stints[k]
  stints[k][i]=row
 spells=C.defaultdict(C.Counter)
 for key,obs in stints.items():
  rem=sorted(k for k,r in obs.items() if r['time_loss'])
  while rem:
   start=stop=rem.pop(0)
   while rem and rem[0]==stop+1:stop=rem.pop(0)
   left=not bool(obs.get(start-1,{}).get('snap'))
   right=not bool(obs.get(stop+1,{}).get('snap'))
   g=stop-start+1
   for pos in (ALL,obs[start]['pos']):
    c=spells[pos];c['spells']+=1
    c['left_censored']+=left;c['right_censored']+=right
    c['observed_loss_total']+=g
    c['uncensored']+=not (left or right)
    if not (left or right):
     c['1' if g==1 else '2-3' if g<=3 else '4-6' if g<=6 else '7+']+=1
    if g>=7:c['all_observed_7plus']+=1
 records=[]
 for (y,pos),c in sorted(agg.items(),key=lambda z:(str(z[0][0]),z[0][1])):
  b=c['player_games']
  records.append(dict(season=y,position=pos,player_game_opportunities=b,player_seasons=len(season_seen[y,pos]),
                      player_seasons_any_supported_loss=len(season_out[y,pos]),
                      player_seasons_any_supported_loss_pct=pct(len(season_out[y,pos]),len(season_seen[y,pos])),
                      **{k:c[k] for k in measures},**{k+'_pct':pct(c[k],b) for k in measures}))
 emit('NFL Availability 2022-24.csv',records)
 emit('NFL Availability Spells 2022-24.csv',[dict(position=pos,**{k:c[k] for k in ('spells','observed_loss_total','left_censored','right_censored','uncensored','1','2-3','4-6','7+','all_observed_7plus')}) for pos,c in sorted(spells.items())])
 print(json.dumps({y:dict(quality[y]) for y in YEARS},indent=2))
 print('Excluded statuses', {y:status_seen[y].most_common(10) for y in YEARS})
 print('Pooled', next(r for r in records if r['season']==r['position']==ALL),dict(spells[ALL]))
if __name__=='__main__':
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--download',action='store_true')
 if parser.parse_args().download:download()
 main()
