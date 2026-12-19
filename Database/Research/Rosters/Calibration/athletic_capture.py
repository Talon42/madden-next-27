from pathlib import Path
import sys,hashlib,json,zlib,pandas as pd
sys.path.insert(0,'../../../../Rosters')
from build_roster import member,records
R=Path('../../../../Rosters')
f=Path('../../../../_Texture Tools/Xbox-Labels-Rollback-20261213-224031/DB_TEMPLATES.dat')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(f)=='14506eb0c7d200a49bfbed9e773a63e31f0fac72a9fd2b6ba2fc5214ee63c2ae'
b=member(f.read_bytes(),5)
assert b==(R/'Local/Stock/5/member.db').read_bytes()
stock=pd.DataFrame(records(b,'PLAY'))
q=stock[stock.TGID.isin([*range(1,33),1009])].sort_values('PGID')
e=pd.read_csv('inputs/NFL.csv').sort_values('PGID')
for k in 'PGID PPOS PSPD PACC PAGI PJMP PSTR POVR TGID'.split():assert (q[k].values==e[k].values).all()
pd.DataFrame(records(b,'DCHT')).to_csv('inputs/stock_depth.csv',index=False)
raw=(R/'Local/M27/ROSTER-Official').read_bytes()
source=(R/'intake27.py').read_text()
exec(source[source.index('class Reader'):source.index('def write')])
pd.DataFrame(tables['DCHT']).fillna(0).astype(int).to_csv('inputs/modern_depth.csv',index=False)
h=json.loads(Path('hashes.json').read_text())
for p in [f,*Path('inputs').glob('*.csv')]:
 k=p.as_posix()
 if k in h:assert h[k]==sha(p)
 h[k]=sha(p)
Path('hashes.json').write_text(json.dumps(h,indent=2))
