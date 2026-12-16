"""Compare native Franchise saves read-only. Require exactly one requested gear change."""
from pathlib import Path
import sys,runpy,hashlib
reader=runpy.run_path(str(Path(__file__).resolve().parents[3]/'Rosters/db_reader.py'))
def read(path):
    raw=Path(path).read_bytes()
    db=raw[:reader['u32'](raw,8)]
    tables={n:reader['read_table'](db,a,b) for n,a,b in reader['directory'](db)[1] if n in ('PLAY','DCHT','TEAM','SEAI','INJY','CONT')}
    if not {'PLAY','SEAI','TEAM','DCHT'}<=tables.keys(): raise ValueError('Missing league tables')
    rows={}
    for n,t in tables.items():
        records=list(t.records(db,list(t.fields)))
        if n=='PLAY':
            rows[n]={r['PGID']:r for r in records}
            if len(rows[n])!=len(records): raise ValueError('Duplicate player IDs')
        else:rows[n]=sorted(tuple(sorted(r.items())) for r in records)
    return rows
def compare(old,new,player,field):
    if field not in {'PVIS','PEYE'}:raise ValueError('Expected a visor or eye paint test')
    if old.keys()!=new.keys() or old['PLAY'].keys()!=new['PLAY'].keys():raise ValueError('Roster or tables changed')
    changes=[(p,k) for p,row in old['PLAY'].items() for k in row.keys()|new['PLAY'][p].keys() if row.get(k)!=new['PLAY'][p].get(k)]
    other=[n for n in old if n!='PLAY' and old[n]!=new[n]]
    if changes!=[(player,field)] or other:raise ValueError(f'Unexpected changes {changes[:10]} tables {other}')
    print(player,field,old['PLAY'][player][field],'->',new['PLAY'][player][field])
if __name__=='__main__':
    compare(read(sys.argv[1]),read(sys.argv[2]),int(sys.argv[3]),sys.argv[4])
