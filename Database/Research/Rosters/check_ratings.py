"""Compare stock players to read-only franchise snapshots via original ID."""
import csv
import sys
from pathlib import Path
ROSTERS=Path(__file__).resolve().parents[3]/"Rosters"
sys.path.insert(0,str(ROSTERS))
from db_reader import directory, read_table, u32
from ratings import BASE


def compare(file, stock):
    raw = file.read_bytes()
    db = raw[:u32(raw, 8)]
    tables = {n: read_table(db, s, e) for n, s, e in directory(db)[1]
              if n in ('SEAI', 'PLAY')}
    state = next(tables['SEAI'].records(db, ['SEYR', 'SEWT', 'SEWN']))
    matched = {}
    for row in tables['PLAY'].records(db, tables['PLAY'].fields):
        key = row['POID']
        original = stock.get(key)
        if original and all(original[k] == row[k] for k in ('PFNA', 'PLNA')):
            if key in matched:
                raise ValueError(f'Ambiguous original ID {key}')
            matched[key] = row
    if len(matched) != len(stock):
        raise ValueError(f'Only {len(matched)} stock identities matched')
    stable = {i for i, p in matched.items() if all(
        p[k] == int(stock[i][k]) for k in BASE + ['PPOS'])}
    print(file.name, state, len(matched), 'matched,', len(stable), 'unchanged inputs')
    for field in ('PIMP', 'POVR'):
        changed = {i for i, p in matched.items() if p[field] != int(stock[i][field])}
        print(field, len(changed), 'changed,', len(changed & stable), 'with unchanged inputs')


if __name__ == '__main__':
    with (ROSTERS/'Working Data/Stock/NFL.csv').open(encoding='utf-8-sig') as f:
        baseline = {int(p['POID']): p for p in csv.DictReader(f)}
    for path in sys.argv[1:]:
        compare(Path(path), baseline)
