"""Build the 2026 candidate pool and compare against PC stock template capacities."""
import csv
from pathlib import Path
from collections import Counter
from db_reader import archive_layout, directory, read_table

folder = Path('Working Data/M27')

def read(name):
    with (folder / (name + '.csv')).open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))

def export(name, rows):
    with (folder / (name + '.csv')).open('w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

archive = Path('../Borderless Window/Game/data0/DB_TEMPLATES.dat').read_bytes()
members = archive_layout(archive)[1]
for i in (1, 2, 3, 5):
    _, start, size = members[i]
    db = archive[start:start+size]
    limits = {n:read_table(db,s,e).cap for n,s,e in directory(db)[1]
              if n in ('PLAY','INJY','DCHT')}
    print(i, limits)
    if i == 2:
        single = limits

players = read('players')
ir = {r['PGID'] for r in read('INJY') if r['INIR']=='1'}
for p in players:
    p['IR_Flag'] = int(p['PGID'] in ir)
# Madden 05 has no dedicated long snapper position. Filter before ranking.
excluded = [p for p in players if p['PPOS']=='21']
players = [p for p in players if p['PPOS']!='21']
club = [p for p in players if 1 <= int(p['TGID']) <= 32]
free = sorted((p for p in players if p['TGID']=='1009'),
              key=lambda p: (-int(p['POVR']), int(p['PGID'])))[:300]
assert len(excluded)==41 and len(club)==1932 and len(free)==300
assert len({p['PGID'] for p in club+free})==2232
export('excluded_long_snappers',excluded)
export('top300',free)
export('candidate_pool',club+free)
teams = []
for name in sorted({p['Team'] for p in club}):
    rows = [p for p in club if p['Team']==name]
    injuries = sum(p['IR_Flag'] for p in rows)
    teams.append(dict(Team=name, Total=len(rows), IR=injuries, NonIR=len(rows)-injuries,
                      ExtraPlayerSlots=max(0,len(rows)-single['PLAY']),
                      ExtraInjurySlots=max(0,injuries-single['INJY'])))
export('capacity',teams)
print(len(teams), Counter(t['NonIR'] for t in teams),
      sum(t['ExtraInjurySlots']>0 for t in teams),sum(t['ExtraInjurySlots'] for t in teams),
      sum(p['IR_Flag'] for p in free))
