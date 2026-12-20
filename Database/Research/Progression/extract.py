from pathlib import Path
import sys,csv,hashlib,gzip,pickle
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0,'../../../Rosters')
from db_reader import directory,read_table,active_records
from derived import overall,POSITIONS
A='PSPD PSTR PAWR PAGI PACC PCTH PCAR PJMP PBTK PTAK PTHP PTHA PPBK PRBK PKPR PKAC PSTA PINJ PTGH'.split()
def extract(f):
 b=f.read_bytes()
 tables={k:(s,e) for k,s,e in directory(b)[1]}
 def rows(k,fields):
  return list(active_records(b,read_table(b,*tables[k]),fields.split(),k))
 s,=rows('SEAI','SEYR SSYE SEST SEWT SEWN')
 m,=rows('MOIN','MCSA MPSA')
 y=s['SEYR']
 starts={r['PGID']:r['sgms'] for r in rows('PSNG','PGID SEYR sgms') if r['SEYR']==y}
 injured={r['PGID'] for r in rows('INJY','PGID')}
 players=rows('PLAY','PGID POID PFNA PLNA PHGT PCOL PAGE PYRP PPOS TGID POVR PTEN PMOR PDRO '+' '.join(A))
 for r in players:
  r['starts']=starts.get(r['PGID'],-1)
  r['inj']=int(r['PGID'] in injured)
  r['est']=overall(r['PPOS'],r)
 return [f.parent.name,f.name,hashlib.sha256(b).hexdigest(),*s.values(),*m.values(),len(players),len(starts)],players
if __name__=='__main__':
 with ProcessPoolExecutor(5) as pool,gzip.open('Evidence Data/cache.gz','wb',compresslevel=1) as out:
  for item in pool.map(extract,sorted(Path('../../../../FranchiseSim').glob('*/*.fra'))):
   pickle.dump(item,out)
