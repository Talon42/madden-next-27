import argparse, concurrent.futures, csv, re, unicodedata, datetime, collections, json, hashlib, urllib.request
from pathlib import Path
HERE=Path(__file__).resolve().parent; R=HERE.parent
parser=argparse.ArgumentParser(description="Prepare audited Madden opening-roster historical NFL sources; no game files are changed.")
parser.add_argument('--opening-year',default=2026,type=int)
parser.add_argument('--download',action='store_true',help='Fetch the public NFLverse sources under Rosters/Working Data/CareerStats')
args=parser.parse_args()
OPENING=args.opening_year
D=HERE/'Working Data'/'CareerStats'
D.mkdir(parents=True,exist_ok=True)
BASE='https://github.com/nflverse/nflverse-data/releases/download/'
if args.download:
 jobs=[(f'stats_player_reg_{y}.csv',f'stats_player/stats_player_reg_{y}.csv') for y in range(1999,OPENING)]
 jobs += [('players_nflverse.csv','players/players.csv')]
 jobs += [(f'snap_counts_{y}.csv',f'snap_counts/snap_counts_{y}.csv') for y in range(2012,OPENING)]
 jobs += [(f'advstats_season_{tag}.csv',f'pfr_advstats/advstats_season_{tag}.csv') for tag in ('pass','rush','rec','def')]
 def fetch(job):
  name,url=job; url=BASE+url
  with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Madden-Roster-Data-Audit'}),timeout=45) as response:
   data=response.read()
  assert data and not data[:100].lstrip().startswith(b'<'),name
  (D/name).write_bytes(data)
  return dict(file=name,url=url,sha256=hashlib.sha256(data).hexdigest(),size=len(data))
 with concurrent.futures.ThreadPoolExecutor(max_workers=7) as workers:
  receipt=list(workers.map(fetch,jobs))
 (D/'source_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
def read(p):
 with Path(p).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def write(p,rows):
 assert rows
 with Path(p).open('w',encoding='utf-8',newline='') as f:
  w=csv.DictWriter(f,list(rows[0]));w.writeheader();w.writerows(rows)
def norm(s):
 s=unicodedata.normalize('NFKD',s.casefold()).encode('ascii','ignore').decode()
 s=re.sub(r'[.,\u2019\x27-]','',s)
 s=re.sub(r'\b(jr|sr|ii|iii|iv|v)\s*$','',s).strip()
 return ''.join(c for c in s if c.isalnum())
def num(x):
 try:return int(float(x))
 except (ValueError,TypeError):return None
position_sets=[
 {'QB'},{'HB','RB','FB'},{'HB','RB','FB'},{'WR','PR'},{'TE','FB'},
 *[{'OT','OL','G','T','C','LS'}]*5,
 *[{'DL','DE','DT','NT','LB','OLB'}]*3,
 *[{'LB','OLB','MLB','ILB','DE','DL'}]*3,
 *[{'DB','CB','SAF','S','FS','SS'}]*3,{'K'},{'P'}]
aliases=collections.defaultdict(list); pfr={}; members={}
for p in read(D/'players_nflverse.csv'):
 i=p['gsis_id']
 if not i:continue
 members[i]=p
 for s in {p['display_name'],p['first_name']+' '+p['last_name'],p['common_first_name']+' '+p['last_name'],p['football_name']+' '+p['last_name']}:
  aliases[norm(s)].append(p)
 if p['pfr_id']:pfr[p['pfr_id']]=p
prior_path=R/'Database/Research/Rosters/Calibration/Refined/InitialFA/opening_players.csv'
prior={int(p['PGID']):p for p in read(prior_path)} if OPENING==2026 and prior_path.is_file() else {}
stats=collections.defaultdict(dict)
for p in sorted(D.glob('stats_player_reg_*.csv')):
 for x in read(p):
  assert x['season_type']=='REG'
  y=int(x['season']); assert 1999<=y
  if y>=OPENING:continue
  i=x['player_id']
  assert y not in stats[i],(i,y)
  stats[i][y]=x
snaps=collections.defaultdict(lambda:collections.defaultdict(set))
for p in sorted(D.glob('snap_counts_*.csv')):
 for x in read(p):
  if int(x['season'])<OPENING and x['game_type']=='REG' and x['pfr_player_id'] and any((num(x[f]) or 0)>0 for f in ['offense_snaps','defense_snaps','st_snaps']):
   snaps[x['pfr_player_id']][int(x['season'])].add(x['game_id'])
def features(a,b):
 pos=b['position'] in position_sets[int(a['PPOS'])]
 try:
  dob=datetime.date.fromisoformat(b['birth_date']); ref=datetime.date(OPENING,9,8); age=(ref.year-dob.year)-((ref.month,ref.day)<(dob.month,dob.day))
 except ValueError:age=None
 age_delta=abs(age-int(a['PAGE'])) if age is not None else None
 height_delta=abs(int(b['height'])-int(a['PHGT'])) if num(b['height']) else None
 yr=num(b['rookie_season']) or num(b['draft_year'])
 experience=int(a['PYRP'])
 exp_delta=abs((OPENING-yr)-experience) if yr and yr<=OPENING else None
 return pos,age_delta,height_delta,yr,exp_delta
def plausible(a,b):
 pos,ad,hd,yr,ed=features(a,b)
 return pos and (ad is None or ad<=2) and (hd is None or hd<=3) and (yr is None or 2000<=yr<=OPENING) and not (ed is not None and ed>5)
def explain(a,b):
 pos,ad,hd,yr,ed=features(a,b)
 return f"pos_compat={pos},age_delta={ad},height_delta={hd},firstyear={yr},experience_delta={ed}"
# Reviewed aliases/truncations: source player IDs remain pinned by age, height,
# and primary or known secondary position; cross-check prior M27 PFR IDs.
OVERRIDES = {
 229:('Dru Phillips', '00-0039821'),
 310:('Mike Jackson', '00-0035277'),
 466:('Emmanuel McNeil-Warre', '00-0041471'),
 693:('Akeem Davis-Gaithe', '00-0036298'),
 789:('John Parke Romo', '00-0037542'),
 867:('Quintayvio Hutchins', '00-0041402'),
 914:('KeAndre Lambert-Smit', '00-0040184'),
 997:('Jackson Powers-Johns', '00-0039735'),
 1069:('Marquez Valdes-Scant', '00-0034272'),
 1209:('Felix Anudike-Uzom', '00-0039006'),
 1413:('John Franklin-Mye', '00-0034805'),
 1501:('C.J. Gardner-John', '00-0035253'),
 1506:('Jack Westover', '00-0039305'),
 1701:('Sean Murphy-Bunti', '00-0035239'),
 14047:('JuJu Brents', '00-0039156'),
 14150:('Nick Westbrook-Ik', '00-0036182'),
 14265:('Cam Heyward', '00-0027969'),
 14287:('Scott Matlock', '00-0038614'),
 14316:('Kris Abrams-Drain', '00-0039371'),
 14766:('Roy Robertson-Ha', '00-0032667'),
 14804:('James Smith-Willia', '00-0036351'),
 14843:('Jacory Croskey-Merr', '00-0040242'),
 15267:('Mike Danna', '00-0036378'),
 15618:('Dadrion Taylor-Demer', '00-0039864'),
 15637:('Jeremiah Owusu-Koramo', '00-0036915'),
 15659:("Tre'Daviou White", '00-0033884'),
 15701:('Nyheim Miller-Hines', '00-0034367'),
 15726:('Javontae Jean-Baptist', '00-0039412'),
 15750:('Chris Roland-Walla', '00-0039324'),
 16649:('Chukwuebuk Godrick', '00-0039174'),
 16658:('Matt Hibner', '00-0040879'),
 17081:('JuJu Smith-Schust', '00-0033857'),
 17099:('Scotty Miller', '00-0035298'),
 17145:('Jalen Reeves-Maybi', '00-0033557'),
 17180:('Dani Dennis-Sutto', '00-0040877'),
 17258:('Sedrick Van Pran-Gra', '00-0039876'),
 17308:('Nick Singleton', '00-0040886'),
 17396:('Kyle Van Noy', '00-0031360'),
 18015:('Boogie Basham Jr', '00-0036553'),
 18028:('Bobby Jamison-Trav', '00-0041095'),
 18074:('Easton Mascarenas-A', '00-0040261'),
 18087:('Jared Harrison-Hun', '00-0040283'),
 18121:('C.J. Okoye', '00-0039176'),
 18157:('David Martin-Robin', '00-0039648'),
 18160:('John Micha Gyllenborg', '00-0040955'),
 18191:('Brandon Crenshaw-Dic', '00-0040512'),
 18253:('Equanimeou St. Brown', '00-0034279'),
 18267:('Antwaun Powell-Rylan', '00-0040018'),
 18327:('Dominique Hampton', '00-0039381'),
 18356:('Jamon Dumas-Johnso', '00-0040037'),
 24164:('Robert Spears-Jenni', '00-0041401'),
 26405:('Kiko Mauigoa', '00-0040186'),
 26440:('Drew Ogletree', '00-0037292'),
 26454:('John Micha Schmitz Jr', '00-0039019'),
 26499:('Tyrion Ingram-Dawki', '00-0040173'),
}
POSITION_VARIANTS={1506,14287,17396,18327}
def choose(a):
 key=int(a['PGID'])
 if OPENING==2026 and key in OVERRIDES and a['PFNA']+' '+a['PLNA']==OVERRIDES[key][0]:
  q=members[OVERRIDES[key][1]]
  pos,ad,hd,yr,ed=features(a,q)
  assert (pos or key in POSITION_VARIANTS) and ad is not None and ad<=2 and (hd is None or hd<=3),(key,q,explain(a,q))
  return q,'reviewed_alias_or_position_variant+profile',{q['gsis_id']:q}

 name=norm(a['PFNA']+' '+a['PLNA']); old=prior.get(int(a['PGID']),{}); hint=pfr.get(old.get('pfr_id','')) if norm(old.get('Name',''))==name else None
 cand={b['gsis_id']:b for b in aliases[name]}
 c=[p for p in cand.values() if plausible(a,p)]
 if hint and hint['gsis_id'] in cand and plausible(a,hint):return hint,'verified_prior_pfr+name+profile',cand
 if len(c)==1:return c[0],'unique_normalized_name+profile',cand
 return None,'ambiguous_profile' if len(c)>1 else 'unmatched_or_profile_conflict',cand
result=[]; unresolved=[];used={}
players=sorted((x for f in (R/'Database').glob('TEAMS.*.PLAY.csv') for x in read(f)),key=lambda x:int(x['PGID']))
assert len(players)==len({a['PGID'] for a in players})
for a in players:
 b,method,cand=choose(a)
 if b and b['gsis_id'] in used:
  raise ValueError(('duplicate match',a['PGID'],used[b['gsis_id']],b['gsis_id']))
 if b:used[b['gsis_id']]=a['PGID']
 sid=b['gsis_id'] if b else ''
 pid=b['pfr_id'] if b else ''
 st=stats[sid] if sid else {}; sp=snaps[pid] if pid else {}
 first=min(set(st)|set(sp),default='')
 last=max(set(st)|set(sp),default='')
 entry=dict(PGID=a['PGID'],POID=a['POID'],TGID=a['TGID'],PPOS=a['PPOS'],PYRP=a['PYRP'],PAGE=a['PAGE'],PFNA=a['PFNA'],PLNA=a['PLNA'],GSIS_ID=sid,PFR_ID=pid,
 nfl_name=b['display_name'] if b else '',nfl_position=b['position'] if b else '',birth_date=b['birth_date'] if b else '',first_evidence_season=first,last_evidence_season=last,
 stat_seasons=len(st),snap_seasons=len(sp),match_method=method,evidence=explain(a,b) if b else '')
 result.append(entry)
 if not b:unresolved.append(dict(**entry,prior_pfr=prior.get(int(a['PGID']),{}).get('pfr_id',''),candidate_details='; '.join(f"{c['display_name']} {c['gsis_id']} {c['position']} {c['birth_date']} [{explain(a,c)}]" for c in cand.values())))
fields=list(next(iter(next(x for x in stats.values() if x).values())))
season_rows=[]
for p in result:
 sid=p['GSIS_ID']; pid=p['PFR_ID']
 if not sid:continue
 st=stats[sid]; sp=snaps[pid] if pid else {}
 for yr in sorted(set(st)|set(sp)):
  row={f:'' for f in fields}
  row.update(st.get(yr,{}));row.update(season=yr,season_type='REG',player_id=sid)
  # Stats games are only games in which the player appears in stat data; positive snap rows
  # are also direct evidence. Do not pretend a missing game count is a verified zero.
  sc=len(sp[yr]) if yr in sp else None
  gc=num(row.get('games'))
  actual=max(v for v in (sc,gc) if v is not None)
  season_rows.append(dict(PGID=p['PGID'],POID=p['POID'],roster_name=p['PFNA']+' '+p['PLNA'],PFR_ID=pid,stat_row_present=int(yr in st),snap_gp=sc if sc is not None else '',best_observed_gp=actual,gp_basis=('positive_pfr_snaps' if sc is not None and (gc is None or sc>=gc) else 'nflverse_stat_games'),**row))
write(D/'opening_identity_crosswalk.csv',result)
write(D/'unresolved_players.csv',unresolved)
write(D/'opening_player_seasons.csv',season_rows)
print('matched',sum(bool(x['GSIS_ID']) for x in result),'unresolved',len(unresolved),'unresolved exp>0',sum(int(x['PYRP'])>0 for x in unresolved),'with observed history',sum(bool(x['first_evidence_season']) for x in result),'season rows',len(season_rows))
print('methods',collections.Counter(x['match_method'] for x in result))
print('unresolved veteran examples:',[(p['PFNA']+' '+p['PLNA'],p['PYRP'],p['TGID'],p['candidate_details'],p['prior_pfr']) for p in unresolved if int(p['PYRP'])>0][:50])

# PFR advanced statistics are an independent supplement. Preserve original
# volume columns and blanks so the writer can require complete coverage.
ids={p['PFR_ID']:p['PGID'] for p in result if p['PFR_ID']}
advanced_columns={'rush':['att','yac','brk_tkl','g','gs'],'rec':['tgt','rec','drop','brk_tkl','g','gs'],'def':['g','gs','comb']}
advanced=collections.defaultdict(dict)
conflicts=[]
for cat,fields in advanced_columns.items():
 path=D/('advstats_season_'+cat+'.csv')
 if not path.is_file():continue
 rows=collections.defaultdict(list)
 for p in read(path):
  if int(p['season'])<OPENING and p['pfr_id'] in ids:
   rows[p['pfr_id'],int(p['season'])].append(p)
 for (pid,y),rs in rows.items():
  total=[r for r in rs if r['tm'].endswith('TM')]
  if len(rs)>1 and len(total)!=1:
   conflicts.append((cat,pid,y,[r['tm'] for r in rs]));continue
  p=total[0] if len(rs)>1 else rs[0]
  advanced[ids[pid],y].update({'pfr_'+cat+'_'+k:p[k] for k in fields})
if advanced:
 header=['PGID','season']+['pfr_'+cat+'_'+k for cat,fs in advanced_columns.items() for k in fs]
 with (D/'opening_pfr_advanced_seasons.csv').open('w',encoding='utf-8',newline='') as f:
  w=csv.DictWriter(f,header);w.writeheader()
  for (pgid,y),r in sorted(advanced.items(),key=lambda p:(int(p[0][0]),p[0][1])):
   w.writerow(dict(PGID=pgid,season=y,**r))
 print('PFR supplement',len(advanced),'player seasons; excluded ambiguous split rows:',conflicts)
