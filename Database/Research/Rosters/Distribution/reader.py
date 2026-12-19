from pathlib import Path
import sys,hashlib
M=Path.cwd().parents[3]
G=M.parent/'MaddenNext27'
R=M/'Rosters'
sys.path.insert(0,str(R))
from build_roster import records,member
from derived import overall,POSITIONS as P
t=(G/'data0/DB_TEMPLATES.dat').read_bytes()
d=member(t,3)
s=(G/'Saves/Saved/SimTest.fra').read_bytes()
if __name__=='__main__':
 print(hashlib.sha256(t).hexdigest(),hashlib.sha256((G/'Gameplay.dll').read_bytes()).hexdigest())
 print(records(member(t,9),'SAYR')[:1])
 for b in [d,s]:
  print(records(b,'SLRI')[0],records(b,'SADP')[:2],records(b,'SAYP')[:2])
 print(records(s,'PLAY')[0])
 print(records(member(t,5),'PLAY')[0]['PLNA'])
