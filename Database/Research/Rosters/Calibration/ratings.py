"""Project selected M27 players onto the 22 Madden 05 ratings."""
import csv
from pathlib import Path
from derived import overall, importance

SOURCE = Path('Working Data/M27')
DIRECT = 'PSPD PSTR PAWR PAGI PACC PCTH PCAR PJMP PTAK PTHP PPBK PRBK PKPR PKAC PKRT PSTA PINJ PTGH'.split()
ACCURACY = ('PTAS', 'PTAM', 'PTAD')
BASE = DIRECT + ['PBTK', 'PTHA']


def translate(row):
    def rating(key):
        value = int(row[key])
        if not 0 <= value <= 99:
            raise ValueError(f'{key} outside 0-99: {value}')
        return value

    result = {key: rating(key) for key in DIRECT}
    result['PBTK'] = rating('PBKT')
    # A mean of three integers can never fall exactly halfway.
    result['PTHA'] = (sum(map(rating, ACCURACY)) + 1) // 3
    return result


def project(expected_count=2232):
    with (SOURCE / 'candidate_pool.csv').open(encoding='utf-8-sig') as f:
        rows = list(csv.DictReader(f))
    depths = {}
    with (SOURCE / 'DCHT.csv').open(encoding='utf-8-sig') as f:
        for entry in csv.DictReader(f):
            key = (entry['PGID'], entry['TGID'], int(entry['PPOS'] or 0))
            if key in depths:
                raise ValueError(f'Duplicate depth chart entry {key}')
            depths[key] = int(entry['DDEP'] or 0)

    output = []
    for p in rows:
        position = int(p['PositionCode'])
        depth = depths.get((p['PGID'], p['TGID'], position), 0)
        ratings = translate(p)
        ovr = overall(position, ratings)
        output.append(dict(SourcePGID=p['PGID'], Team=p['Team'], Name=p['Name'],
                           **ratings, POVR=ovr, PIMP=importance(position, ovr, depth)))
    if len(output) != expected_count or len({r['SourcePGID'] for r in output}) != len(output):
        raise ValueError(f'Expected {expected_count:,} unique RL5 candidates')
    with (SOURCE / 'ratings05.csv').open('w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=list(output[0]))
        writer.writeheader()
        writer.writerows(output)
    print(len(output), 'players,', len(BASE), 'base ratings plus Overall and Importance')


if __name__ == '__main__':
    project()
