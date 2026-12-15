"""Project selected M27 players onto the 20 user-specified Madden 05 ratings."""
import csv
from pathlib import Path

SOURCE = Path('Local/M27')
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


def project():
    with (SOURCE / 'candidate_pool.csv').open(encoding='utf-8-sig') as f:
        rows = list(csv.DictReader(f))
    output = [dict(SourcePGID=p['PGID'], Team=p['Team'], Name=p['Name'],
                   **translate(p)) for p in rows]
    if len(output) != 2232 or len({r['SourcePGID'] for r in output}) != len(output):
        raise ValueError('Expected the 2,232 unique RL5 candidates')
    with (SOURCE / 'ratings05.csv').open('w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=list(output[0]))
        writer.writeheader()
        writer.writerows(output)
    print(len(output), 'players,', len(BASE), 'base ratings')


if __name__ == '__main__':
    project()
