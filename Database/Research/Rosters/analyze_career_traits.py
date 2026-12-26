import sys,collections,hashlib,time,csv,argparse
from pathlib import Path

from pathlib import Path as _HelperPath
sys.path.insert(0, str(_HelperPath(__file__).resolve().parent))
import save_probe_helpers as _probe
a=vars(_probe)
from ratings import BASE
from derived import POSITIONS
from db_reader import directory,read_table
root=a['ROOT']/'FranchiseSim'
parser=argparse.ArgumentParser(description='Analyze regular-season player outcomes from franchise saves')
parser.add_argument('--checkpoint-manifest',type=Path,help='Limit to exact run/reg/post files and verify source SHA-256')
parser.add_argument('--verify-checkpoints',action='store_true',help='Validate manifest source bytes/order without analyzing')
parser.add_argument('--write',action='store_true')
parser.add_argument('--replace-generated',action='store_true')
args=parser.parse_args()
pinned=None
if args.checkpoint_manifest:
 with args.checkpoint_manifest.open(encoding='utf-8-sig',newline='') as stream:
  pinned=list(csv.DictReader(stream))
 if not pinned or pinned!=sorted(pinned,key=lambda r:(r['run'],r['reg'])):
  raise ValueError('Checkpoint manifest must preserve prior run/register order')
 if len({(r['run'],r['reg']) for r in pinned})!=len(pinned):
  raise ValueError('Duplicate pinned checkpoint')
 for r in pinned:
  for k in ('reg','post'):
   f=(root/r['run']/r[k]).resolve()
   if not f.is_relative_to(root.resolve()) or not f.is_file() or hashlib.sha256(f.read_bytes()).hexdigest()!=r[k+'_sha256']:
    raise ValueError('Pinned checkpoint mismatch: '+str(f))
 if args.verify_checkpoints:
  print(f'Verified {len(pinned)} ordered season pairs ({2*len(pinned)} source files)')
  raise SystemExit(0)
elif args.verify_checkpoints:
 parser.error('--verify-checkpoints requires --checkpoint-manifest')
pinned_runs={r['run'] for r in pinned} if pinned is not None else None
import pandas as pd,numpy as np
rows=[];audits=[]
fields=['PGID','POID','PFNA','PLNA','TGID','PPOS','PAGE','PYRP','POVR','PHGT','PWGT','PTEN',*BASE]
stats={
 'BOFF':'gcca gasa gaya gcya guya gacc gcyc gatd gctd gutd gacm gain gcdr gaat guat gubt gufu'.split(),
 'BDEF':'glsa gdta gdpd glff glsk glbl gdtl gsin glfr'.split(),
 'BOLN':'gopa gosa'.split(),
 'BKIC':'gkfa gkfm gkaa gkma gkac gkmc gkad gkmd gkae gkme gkea gkem gpat gpya gpny gppt gptb gknk gktb'.split(),
 'BKPR':'grka grpa grky grpy grkt grpt'.split()
}
allstats=sum(stats.values(),[])
def reader(b):
 loc={n:(s,e) for n,s,e in directory(b)[1]}
 def fetch(n,cols=None):
  tab=read_table(b,*loc[n])
  return list(tab.records(b,tab.fields if cols is None else cols))
 return fetch
for d in sorted(root.glob('Run-*')):
 if not d.is_dir() or (pinned_runs is not None and d.name not in pinned_runs):continue
 pinned_regs={r['reg']:r for r in pinned if r['run']==d.name} if pinned is not None else None
 posts={}
 for f in sorted(d.glob('Post????.fra')):
  if pinned_regs is not None and f.name not in {r['post'] for r in pinned_regs.values()}:continue
  bp=f.read_bytes(); er=reader(bp)('SEAI',['SEYR'])[0]['SEYR']
  if er not in posts:posts[er]=f
 for f in sorted(d.glob('Reg????.fra')):
  if pinned_regs is not None and f.name not in pinned_regs:continue
  b=f.read_bytes(); reg=reader(b); s=reg('SEAI')[0]; y=s['SEYR']
  if y not in posts:continue
  g=posts[y]
  if pinned_regs is not None and g.name!=pinned_regs[f.name]['post']:
   raise ValueError('Pinned post file differs: '+str(g))
  p=g.read_bytes();post=reader(p); end=post('SEAI')[0]
  start_games={(z['SEWN'],z['GHTG'],z['GATG']) for z in reg('SCHD') if z['SEWT']==25 and z['GSTA']==1}
  end_games={(z['SEWN'],z['GHTG'],z['GATG']) for z in post('SCHD') if z['SEWT']==25 and z['GSTA'] in (2,3,4)}
  if not (len(start_games)==272 and start_games==end_games and s['SEWN']==0 and s['SEWT']==25 and end['SEYR']==y):
   print('SKIP',d.name,f.name,g.name,len(start_games),len(end_games),flush=True);continue
  pre=[x for x in reg('PLAY',fields) if x['TGID'] in range(32) and x['PPOS'] in range(21)]
  finish={x['PGID']:x for x in post('PLAY',['PGID','POID','PFNA','PLNA','TGID','PPOS','PAGE','POVR'])}
  depths={(x['PGID'],x['TGID'],x['PPOS']):x['ddep'] for x in reg('DCHT')}
  team={x['TGID']:x for x in reg('TEAM','TGID TROF TRDE TROL TRQB TRRB TWRR TRDB TRDL TRLB'.split()) if x['TGID'] in range(32)}
  injury={x['PGID'] for x in reg('INJY')}
  op=collections.defaultdict(list)
  for w,h,v in start_games:op[h].append(v);op[v].append(h)
  events=collections.defaultdict(collections.Counter)
  games=collections.defaultdict(set)
  for tab,keys in stats.items():
   for z in post(tab,['PGID','TGID','SEWT','SEYR','SEWN',*keys]):
    if z['SEWT']!=25 or z['SEYR']!=y or z['TGID'] not in range(32):continue
    k=(z['PGID'],z['TGID'])
    if tab=='BKIC' and z['gpny']>=2048:z['gpny']-=4096
    # signed per-game rushing yards can also be negative; check native width below in readback.
    if tab=='BOFF':
      for sf,w in [('guya',11),('gcyc',11),('gcya',11),('gaya',12)]:
       if z[sf]>=1<<(w-1):z[sf]-=1<<w
    if tab=='BKPR':
      for sf in ('grky','grpy'):
       if z[sf]>=1024:z[sf]-=2048
    if tab=='BKIC' and z['gpya']>=2048:z['gpya']-=4096
    games[k].add(z['SEWN'])
    events[k].update({f:z[f] for f in keys})
  cnt=0
  for x in pre:
   id,t,pos=x['PGID'],x['TGID'],x['PPOS']; e=finish.get(id)
   if not e or any(x[k]!=e[k] for k in ('POID','PFNA','PLNA','PPOS','TGID','PAGE')):continue
   dep=depths.get((id,t,pos),99); event=events[(id,t)]
   rows.append(dict(run=d.name,year=y+2026,**x,position=POSITIONS[pos],depth=dep,opening_injury=id in injury,end_OVR=e['POVR'],event_games=len(games[(id,t)]),**{k:team[t][k] for k in team[t] if k!='TGID'},opp_def=np.mean([team[o]['TRDE'] for o in op[t]]),opp_off=np.mean([team[o]['TROF'] for o in op[t]]),**{k:event[k] for k in allstats}))
   cnt+=1
  audits.append(dict(run=d.name,year=y+2026,reg=f.name,post=g.name,reg_sha256=hashlib.sha256(b).hexdigest(),post_sha256=hashlib.sha256(p).hexdigest(),starting_roster=len(pre),matched_roster=cnt,regular_games=len(end_games)))
  print(d.name,y+2026,cnt,flush=True)
if pinned is not None and [(r['run'],r['reg'],r['post'],r['reg_sha256'],r['post_sha256']) for r in audits]!=[(r['run'],r['reg'],r['post'],r['reg_sha256'],r['post_sha256']) for r in pinned]:
 raise ValueError('Analyzed season selection differs from pinned manifest')
df=pd.DataFrame(rows); audit=pd.DataFrame(audits)
print('TOTAL',len(df),len(audit),'event',sum(df.event_games>0),flush=True)
# Functions for season outcomes and associations; all data from regular season only.
def pct(a,b):return a/b.replace(0,np.nan)
df['cmp']=pct(df.gacm,df.gaat)
df['ypa']=pct(df.gaya,df.gaat)
df['int_rate']=pct(df.gain,df.gaat)
df['sack_rate']=pct(df.gasa,df.gaat+df.gasa)
df['ypc']=pct(df.guya,df.guat)
df['fum_rate']=pct(df.gufu,df.guat+df.gcca)
df['yd_rec']=pct(df.gcya,df.gcca)
df['yac_rec']=pct(df.gcyc,df.gcca)
df['drop_rate']=pct(df.gcdr,df.gcca+df.gcdr)
df['fg']=pct(df.gkfm,df.gkfa)
df['fg40']=pct(df.gkmd+df.gkme,df.gkad+df.gkae)
df['punt_gross']=pct(df.gpya,df.gpat)
df['punt_net']=pct(df.gpny,df.gpat)
df['punt_i20']=pct(df.gppt,df.gpat)
df['punt_tb']=pct(df.gptb,df.gpat)
# Raw and rank-adjusted association per position/outcome. All 20 attributes screened,
# with age, initial depth, team strength, opponent strength and run-season effects.
configs={
 'QB': [('cmp','gaat',200),('ypa','gaat',200),('int_rate','gaat',200),('sack_rate','gaat',200),('guat','gaat',200),('ypc','guat',30)],
 'HB':[('ypc','guat',80),('guya','guat',80),('fum_rate','guat',80),('gubt','guat',80),('yd_rec','gcca',15)],
 'FB':[('ypc','guat',20),('yd_rec','gcca',10),('gopa','event_games',8)],
 'WR':[('yd_rec','gcca',25),('yac_rec','gcca',25),('drop_rate','gcca',25),('gcca','gcca',25),('gcya','gcca',25)],
 'TE':[('yd_rec','gcca',15),('yac_rec','gcca',15),('drop_rate','gcca',15),('gcca','gcca',15),('gcya','gcca',15)],
 'OL':[('gopa','event_games',8),('gosa','event_games',8)],
 'DL':[('glsk','event_games',8),('gdta','event_games',8),('gdtl','event_games',8)],
 'LB':[('gdta','event_games',8),('glsk','event_games',8),('gsin','event_games',8),('gdpd','event_games',8)],
 'DB':[('gsin','event_games',8),('gdpd','event_games',8),('gdta','event_games',8)],
 'K':[('fg','gkfa',15),('fg40','gkad',6)],
 'P':[('punt_gross','gpat',30),('punt_net','gpat',30),('punt_i20','gpat',30),('punt_tb','gpat',30)]}
for k,v in {'LT':'OL','LG':'OL','C':'OL','RG':'OL','RT':'OL','LE':'DL','RE':'DL','DT':'DL','LOLB':'LB','MLB':'LB','ROLB':'LB','CB':'DB','FS':'DB','SS':'DB'}.items():configs[k]=configs[v]
result=[]
traits=BASE+['POVR','PHGT','PWGT','PTEN']
for pos in POSITIONS:
 for outcome,elig,minn in configs[pos]:
  for subset in ['all','early','late','r1','r2']:
   q=df[(df.position==pos)&(df[elig]>=minn)&~df.opening_injury].copy()
   if subset=='early':q=q[q.year<=2035]
   elif subset=='late':q=q[q.year>=2040]
   elif subset=='r1':q=q[q.run==sorted(df.run.unique())[0]]
   elif subset=='r2':q=q[q.run==sorted(df.run.unique())[1]]
   if len(q)<40:continue
   # rank within each season and run; condition on workload separately and context.
   names=traits+[outcome,'PAGE','depth','TROF','TRDE','opp_def','opp_off']
   names=list(dict.fromkeys(names))
   q=q.dropna(subset=names)
   if len(q)<40:continue
   rank=q.groupby(['run','year'])[names].rank(pct=True)-.5
   R=rank[traits].to_numpy(); Y=rank[outcome].to_numpy()
   C=rank[['PAGE','depth','TROF','TRDE','opp_def','opp_off']].to_numpy()
   C=np.column_stack((np.ones(len(C)),C))
   residual=lambda x:x-C@np.linalg.lstsq(C,x,rcond=None)[0]
   A=residual(R);B=residual(Y); asd=np.std(A,axis=0);bsd=np.std(B)
   corr=np.divide((A*B[:,None]).mean(0),asd*bsd,out=np.full(len(traits),np.nan),where=(asd*bsd)>1e-10)
   for feat,val in zip(traits,corr):result.append(dict(position=pos,outcome=outcome,subset=subset,n=len(q),trait=feat,adjusted_rank_r=val))
res=pd.DataFrame(result)
assert df.query('position=="QB"').gaat.max()>500 and df.query('position=="HB"').guat.max()>250 and df.query('position=="WR"').gcca.max()>50
print('DONE',len(res),flush=True)
for (pos,out),q in res.query('subset=="all"').groupby(['position','outcome']):
 q=q[q.trait!='POVR'].sort_values('adjusted_rank_r',key=lambda a:a.abs(),ascending=False)
 print(pos,out,int(q.n.iloc[0]),'; '.join(f"{v.trait}:{v.adjusted_rank_r:+.2f}" for v in q.iloc[:4].itertuples()),flush=True)
if '--write' in sys.argv:
 outdir=Path('Rosters/Working Data/TraitOutcomeStudy')
 outdir.mkdir(parents=True,exist_ok=True)
 for name,frame in [('player_seasons',df),('checkpoints',audit),('association',res)]:
  path=outdir/(name+'.csv')
  if path.exists() and '--replace-generated' not in sys.argv:raise ValueError('Existing '+str(path))
  frame.to_csv(path,index=False,float_format='%.6f')
