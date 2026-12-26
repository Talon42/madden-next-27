"""Verified native season pairs; opening features never inspect Post."""
import argparse,hashlib,json,sys,collections as C
from pathlib import Path
HERE=Path(__file__).resolve().parent; REPO=HERE.parents[2]; ARCH=REPO.parent/'FranchiseSim'; OUT=HERE.parent/'Build Output/PredictionModel'
sys.path.insert(0,str(REPO/'Rosters'))
from db_reader import directory,read_table,active_records,u32
RUNS=[
('SIM-022',43,'Run-20261222-163314-27458','20536a1881121538234dc1edfb82fc391d6d68ba8fe3690b438fa9751a5c8c18','pre-adaptive'),
('SIM-023',44,'Run-20261222-181240-14173','0fb8897ace68a5bf5666eba5f94dc0a6fd87f87dc6668de76251ae5d094a00f0','adaptive'),
('SIM-024',45,'Run-20261222-192210-27790','234430f3bcb5feddc8029218fb869b9d175cfeb831f5ab1abfb303335007839c','mature'),
('SIM-025',46,'Run-20261222-210904-15821','44facceeed7868be973988be1bce95db761b6656c9fedc4283494ba250532650','mature'),
('SIM-026',47,'Run-20261222-215727-25291','26b21335ffd4823cde51c4aff85266d12ea31659ec320441e5ee52442e837b1f','mature'),
('SIM-027',48,'Run-20261222-223815-83','007b64d6b8a896a69ff23df55441d8e2f1c1946e6074024f5087d3b76698fd41','mature'),
('SIM-028',49,'Run-20261222-233141-11019','5023b8c525847be9e6fdd80971ff865a5f17183bbbf635e86ae114d796fd43b8','mature'),
('SIM-029',50,'Run-20261223-094000-Trial50','610ac5439f31b5ffade72cca2d27ee81c09002c502c56c2e743a6dfdb4c44161','mature'),
('SIM-030',51,'Run-20261223-122000-Trial51','3a96b252f7f28ce2c0b05ec7c560d142b3a95ccb023cbfd2960ccb63fb38a490','mature'),
('SIM-031',53,'Run-20261223-133000-Trial53','b2e5d9373bd17ac6d8400f857f1f490980a756a39b7e960acf216de1f33b7f7f','mature')]
CACHE_SCHEMA=1
ATTR='POVR PSPD PSTR PAGI PACC PAWR PCTH PCAR PBTK PTAK PTHP PTHA PPBK PRBK PKPR PKAC PINJ PSTA PAGE PYRP'
OPEN={'SEAI':'SEYR SEWT SEWN','PLAY':'PGID PPOS TGID '+ATTR,'DCHT':'PGID TGID PPOS ddep','INJY':'PGID TGID INIR','COCH':'TGID COPS COTR COTA CDTR CDTA CRBT CDEF COFF','SCHD':'GSTA GATG GHTG SEWN SEWT'}
POST={'SEAI':'SEYR SEWT SEWN','PLAY':'PGID TGID PPOS','SCHD':'GSTA GASC GHSC GATG GHTG SGNM SEWN SEWT','BTES':'TGID SGNM SEWN SEYR SEWT tspa tsra tspc ts3c ts3d ts4c ts4d tspu tsfl tsfu tsfr','BOFF':'PGID TGID SGNM SEWN SEYR SEWT gaat gacm gaya gatd gain guat guya gasa gcca gcya gufu','BDEF':'PGID TGID SGNM SEWN SEYR SEWT gdta glsk gdpd gsin glff glfr','BKIC':'PGID TGID SGNM SEWN SEYR SEWT gkfa gkfm gpya gpny gpat'}
def load(f,fields):
 b=f.read_bytes();at=b.index(b'DB\x00\x08');b=b[at:at+u32(b,at+8)];d={k:(s,e) for k,s,e in directory(b)[1]}
 return {k:list(active_records(b,read_table(b,*d[k]),v.split(),k)) for k,v in fields.items()}
def mean(xs):return sum(xs)/len(xs)
def opening(f):
 d=load(f,OPEN);year=d['SEAI'][0]['SEYR'];assert d['SEAI'][0]['SEWT']==25 and d['SEAI'][0]['SEWN']==0
 club=[z for z in d['PLAY'] if z['TGID']<32 and z['PPOS']!=2];inj={z['PGID'] for z in d['INJY']};depth={(z['TGID'],z['PPOS'],z['PGID']):z['ddep'] for z in d['DCHT']}
 hc={z['TGID']:z for z in d['COCH'] if z['COPS']==0 and z['TGID']<32};assert len(hc)==32
 rooms={}
 for t in range(32):
  x=[z for z in club if z['TGID']==t];rt={p:sorted([z for z in x if z['PPOS']==p],key=lambda z:(z['PGID'] in inj,depth.get((t,p,z['PGID']),99),-z['POVR'],z['PGID'])) for p in range(21) if p!=2}
  def wmean(players,weights,a):
   if not players:return 0.
   w=weights[:len(players)];return sum(p[a]*q for p,q in zip(players,w))/sum(w)
  def room(p,w):return rt[p][:len(w)],w
  groups={'qb':room(0,[.85,.15]),'hb':room(1,[.7,.25,.05]),'wr':room(3,[.45,.35,.20]),'te':room(4,[.85,.15]),'ol':([rt[p][0] for p in range(5,10) if rt[p]],[.2]*5),'dl':([z for p in (10,11,12) for z in rt[p][:1]],[1.]*3),'lb':([z for p in (13,14,15) for z in rt[p][:1]],[1.]*3),'db':([z for p,n in ((16,2),(17,1),(18,1)) for z in rt[p][:n]],[1.]*4),'k':room(19,[1.]),'p':room(20,[1.])}
  attrs={'qb':'POVR PAWR PTHA PTHP PSPD PINJ PAGE','hb':'POVR PSPD PACC PBTK PCAR PINJ PAGE','wr':'POVR PSPD PCTH PAWR PINJ','te':'POVR PCTH PAWR PSPD PINJ','ol':'POVR PSTR PPBK PRBK PAWR','dl':'POVR PSTR PSPD PTAK','lb':'POVR PSPD PTAK PAWR','db':'POVR PSPD PACC PAWR PCTH PTAK','k':'PKPR PKAC','p':'PKPR PKAC'}
  feat={k:float(hc[t][k]) for k in ('COTR','COTA','CDTR','CDTA','CRBT','CDEF','COFF')}
  feat.update(roster=len(x),injured=sum(z['PGID'] in inj for z in x),durability=mean([z['PINJ'] for z in x]),age=mean([z['PAGE'] for z in x]))
  for g,(players,w) in groups.items():feat.update({g+'_'+a:wmean(players,w,a) for a in attrs[g].split()})
  for p,g in [(0,'qb'),(1,'hb'),(3,'wr'),(4,'te')]:
   pl=rt[p];feat[g+'_depth']=len(pl);feat[g+'_first']=pl[0]['POVR'] if pl else 0;feat[g+'_second']=pl[1]['POVR'] if len(pl)>1 else 0;feat[g+'_gap']=feat[g+'_first']-feat[g+'_second']
  rooms[t]=feat
 opp=C.defaultdict(list);games=[s for s in d['SCHD'] if s['SEWT']==25]
 assert len(games)==272 and all(s['GSTA']==1 for s in games),(f,len(games),C.Counter(s['GSTA'] for s in games))
 for s in games:opp[s['GATG']].append(s['GHTG']);opp[s['GHTG']].append(s['GATG'])
 assert all(len(opp[t])==17 for t in range(32))
 keys=list(rooms[0])
 return year,{t:{**rooms[t],**{'opp_'+k:mean([rooms[u][k] for u in opp[t]]) for k in keys if k.startswith(('dl_','lb_','db_','ol_','qb_','hb_','wr_','te_')) or k in ('COTR','COTA','durability')},**{'league_'+k:mean([rooms[u][k] for u in range(32)]) for k in keys if k.endswith(('_POVR','_PTAK','_PTHA','_PAWR','_PPBK','_PRBK','_PCTH','_PSPD')) or k in ('COTR','COTA','CRBT','durability','age','injured')}} for t in range(32)}
SIGNED={'gaya':12,'guya':11,'gcya':11,'gpny':12,'gpya':12}
MILES=[('qb4k',0,'gaya',4000),('qb30',0,'gatd',30),('rb1k',1,'guya',1000),('wr100',3,'gcca',100),('wr1k',3,'gcya',1000),('wr1500',3,'gcya',1500),('te1k',4,'gcya',1000),('tackles100',None,'gdta',100),('sack10',None,'glsk',10),('int5',None,'gsin',5),('pd15',None,'gdpd',15)]
def outcomes(f,year):
 d=load(f,POST);assert d['SEAI'][0]['SEYR']==year;fin=[s for s in d['SCHD'] if s['SEWT']==25]
 assert len(fin)==272 and all(s['GSTA'] in (2,3,4) for s in fin)
 pts=C.Counter();games=C.Counter()
 for s in fin:
  for team,score in ((s['GATG'],s['GASC']),(s['GHTG'],s['GHSC'])):pts[team]+=score;games[team]+=1
 assert len(games)==32 and set(games.values())=={17}
 pl={z['PGID']:z for z in d['PLAY']};raw={t:C.Counter() for t in range(32)};ppl=C.defaultdict(C.Counter);lastteam=C.defaultdict(C.Counter)
 for table in ('BTES','BOFF','BDEF','BKIC'):
  rows=[z for z in d[table] if z['SEYR']==year and z['SEWT']==25 and z['TGID']<32]
  if table=='BTES':assert len(rows)==544 and len({(z['TGID'],z['SGNM'],z['SEWN']) for z in rows})==544
  for z in rows:
   stat={k:(v-(1<<SIGNED[k]) if k in SIGNED and v>=1<<(SIGNED[k]-1) else v) for k,v in z.items() if k not in ('PGID','TGID','SGNM','SEWN','SEYR','SEWT')}
   raw[z['TGID']].update(stat)
   if 'PGID' in z:
    ppl[z['PGID']].update(stat);lastteam[z['PGID']][z['TGID']]+=1
    if table=='BOFF' and pl.get(z['PGID'],{}).get('PPOS')==4:raw[z['TGID']]['tecatches']+=stat['gcca']
 actual={}
 for t,v in raw.items():
  assert v['tspa']==v['gaat']+v['gasa'] and v['tsra']==v['guat'],(f,t,v)
  actual[t]={'plays':(v['tspa']+v['tsra'])/17,'pass_share':100*v['tspa']/(v['tspa']+v['tsra']),'cmp':100*v['gacm']/v['gaat'],'ypa':v['gaya']/v['gaat'],'ypc':v['guya']/v['guat'],'ppg':pts[t]/17,'int':100*v['gain']/v['gaat'],'sack':100*v['gasa']/v['tspa'],'third':100*v['ts3c']/v['ts3d'],'fourth':100*v['ts4c']/v['ts4d'],'fourth_try':v['ts4d']/17,'fg':100*v['gkfm']/v['gkfa'],'puntgross':v['gpya']/v['tspu'],'puntnet':v['gpny']/v['tspu'],'te_share':100*v['tecatches']/max(1,v['gcca']),'third_attempts':v['ts3d']/17,'fg_attempts':v['gkfa']/17,'punt_attempts':v['tspu']/17,'pass_plays':v['tspa']/17,'rush':v['tsra']/17}
  actual[t].update({k:0 for k,p,f,m in MILES})
 for id,v in ppl.items():
  if id not in pl:
   assert not any(v[f]>=m for k,p,f,m in MILES),(f,id);continue
  pos=pl[id]['PPOS'];team=lastteam[id].most_common(1)[0][0]
  for k,p,f,m in MILES:
   if (p is None or p==pos) and v[f]>=m:actual[team][k]+=1
 return actual
def extract(registry=RUNS,rebuild=False):
 OUT.mkdir(parents=True,exist_ok=True);allrows=[]
 for identity,cal,name,pin,profile in registry:
  root=ARCH/name;j=REPO/'Franchise/Simulator/Run Data/Runs'/name
  cfg=json.loads((j/'run.json').read_text());state=json.loads((j/'state.json').read_text())
  assert state['step']=='complete' and cfg['runtime_pins']['MaddenMods.dll'].lower()==pin
  hashes=state['checkpoint_hashes'];cache=OUT/(name+'.json')
  if cache.exists() and not rebuild:
   doc=json.loads(cache.read_text());assert doc.get('schema')==CACHE_SCHEMA and doc['hashes']==hashes and doc['runtime']==cfg['runtime_pins']['MaddenMods.dll'];rows=doc['rows']
  else:
   rows=[]
   for yr in range(2026,2041):
    rf=root/f'Reg{yr}.fra';pf=root/f'Post{yr}.fra'
    for f in (rf,pf):assert hashlib.sha256(f.read_bytes()).hexdigest()==hashes[f.stem],f
    season,features=opening(rf);assert season==yr-2026;target=outcomes(pf,season)
    for team in range(32):rows.append(dict(run=identity,cal=cal,profile=profile,season=yr,team=team,x=features[team],y=target[team]))
   cache.write_text(json.dumps(dict(schema=CACHE_SCHEMA,hashes=hashes,runtime=cfg['runtime_pins']['MaddenMods.dll'],rows=rows),separators=(',',':')))
  allrows.extend(rows);print('Extracted',identity,cal,profile,len(rows),flush=True)
 return allrows
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--rebuild',action='store_true');args=ap.parse_args();print(len(extract(rebuild=args.rebuild)),'team-seasons')

