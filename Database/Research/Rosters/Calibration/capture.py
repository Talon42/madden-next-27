from pathlib import Path
import hashlib,shutil,json,sys
import pandas as pd
if Path('hashes.json').exists():raise RuntimeError("Use a new capture directory to protect the frozen snapshot")
I=Path("inputs")
I.mkdir(exist_ok=True)
R=Path('../../../../Rosters')
L=R/'Working Data'
M=L/'M27'
D=Path('../Distribution')
I=Path('inputs')
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def read(p):return pd.read_csv(p,keep_default_na=False)
raw=(M/'ROSTER-Official').read_bytes()
assert hashlib.sha256(raw).hexdigest()=='74156b370de1dd7f421747b015b8a5fd93cf71906b15c0d09bbcd9ebef930264'
import zlib
src=(R/'intake27.py').read_text()
exec(src[src.index('class Reader'):src.index('def write')])
fields=read(M/'PLAY.csv')
assert list(fields.astype(str).to_dict('records'))==[{k:str(row.get(k,'')) for k in fields} for row in tables['PLAY']]
cross=[M/'portrait_slots.csv',L/'FA400/supplement.csv',L/'History/2026-12-15/RosterBalance-Dec15/Candidate/supplement.csv']
w=pd.concat([read(p).rename(columns={'source_id':'SourcePGID','converted_id':'PGID','name':'Name'})[['PGID','SourcePGID','Name']].assign(origin=p.parent.name) for p in cross])
a=read(D/'installed.csv')
x=w.merge(a,on='PGID',validate='1:1').merge(fields,left_on='SourcePGID',right_on='PGID',validate='1:1',suffixes=('','_m'))
assert len(x)==2381 and (x.Name==x.PFNA_m+' '+x.PLNA_m).all()
print(x[(x.PFNA!=x.PFNA_m)|(x.PLNA!=x.PLNA_m)][['Name','PFNA','PLNA']].to_string(index=False))
w.to_csv(I/'ids.csv',index=False)
for f in [M/'PLAY.csv',D/'installed.csv',D/'ratings.csv',D/'diagnostic.csv',D/'qb_evidence.csv',L/'TraitOutcomeStudy/association.csv',L/'Stock/NFL.csv',M/'ratings05.csv']:
 shutil.copyfile(f,I/f.name)
for f in ['derived.py','ratings.py']:shutil.copyfile(R/f,f)
files=[M/'ROSTER-Official',R/'intake27.py',*cross,*I.glob('*.csv'),Path('derived.py'),Path('ratings.py')]
Path('hashes.json').write_text(json.dumps({p.as_posix():sha(p) for p in sorted(files)},indent=2))
