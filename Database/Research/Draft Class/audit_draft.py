"""Read-only Madden 05 franchise draft audit. Pass one or more .fra paths."""
import sys
import csv
import hashlib
import struct
from pathlib import Path


def tables(b):
 n=struct.unpack_from('<I',b,16)[0];return {b[i:i+4].decode():24+8*n+struct.unpack_from('<I',b,i+4)[0] for i in range(24,24+8*n,8)}

def rows(b,k):
 o=tables(b)[k];n=b[o+28];s=struct.unpack_from('<I',b,o+8)[0];r=struct.unpack_from('<H',b,o+22)[0];f=[struct.unpack_from('<II4sI',b,o+40+16*i) for i in range(n)];p=o+40+16*n
 for j in range(r):
  x=b[p+j*s:p+j*s+s];v=int.from_bytes(x,'little');yield {key.decode():((v>>a)&((1<<l)-1) if t else x[a//8:(a+l)//8].split(b'\0')[0]) for t,a,key,l in f}

def audit(path):
    b = path.read_bytes()
    if not b.startswith(b'DB\x00\x08'):
        raise ValueError("Expected Madden 05 DB v8")
    players = list(rows(b, 'PLAY'))
    prospects = [p for p in players if p['TGID'] == 1015]
    print(path.name, 'PLAY', len(players), 'DRPK', len(list(rows(b,'DRPK'))),
          'DRPL', len(list(rows(b,'DRPL'))), 'TGID 1015', len(prospects))
    if prospects:
        draft = {d['PGID']: d for d in rows(b, 'DRPL')}
        if '--export' in sys.argv:
            folder = Path(__file__).resolve().parent / 'Research Outputs'
            folder.mkdir(exist_ok=True)
            with (folder / (path.stem + '.csv')).open('x', newline='', encoding='utf-8-sig') as out:
                writer = csv.writer(out)
                fields = 'POVR PAGE PCOL PSPD PACC PAGI PSTR PAWR PCTH PTHP PTHA'.split()
                writer.writerow(['PGID','First','Last','Position'] + fields +
                                ['DRPL.' + k for k in next(iter(draft.values()))])
                positions = 'QB HB FB WR TE LT LG C RG RT LE RE DT LOLB MLB ROLB CB FS SS K P'.split()
                for p in sorted(prospects, key=lambda x: -x['POVR']):
                    writer.writerow([p['PGID'], p['PFNA'].decode('latin1'), p['PLNA'].decode('latin1'),
                                     positions[p['PPOS']]] + [p[k] for k in fields] +
                                    list(draft[p['PGID']].values()))
        identities = sorted((p['PFNA'], p['PLNA'], p['PPOS']) for p in prospects)
        print('Name and position SHA256', hashlib.sha256(repr(identities).encode()).hexdigest())
        for p in prospects:
            print(p['PGID'], p['PFNA'].decode('latin1'), p['PLNA'].decode('latin1'),
                  'position', p['PPOS'], 'overall', p['POVR'])


if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit('Usage: python audit_draft.py SAVE.fra [OTHER.fra ...]')
    for filename in (arg for arg in sys.argv[1:] if arg != '--export'):
        audit(Path(filename))
