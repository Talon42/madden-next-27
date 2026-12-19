"""Recalculate opening-roster PTEN in the canonical mirrored CSV tables.
Dry run by default. --apply only changes PTEN, with an exact local backup.
Run the normal database import/stage command separately; never edit a save.
"""
import argparse
import csv
import io
import sys
from pathlib import Path
from collections import Counter
from tendency_calibration import tendency
from derived import POSITIONS

DB = Path(__file__).resolve().parents[1] / 'Database'

def read(path):
    raw = path.read_bytes()
    encoding = 'utf-8-sig' if raw.startswith(b'\xef\xbb\xbf') else 'utf-8'
    reader = csv.DictReader(io.StringIO(raw.decode(encoding), newline=''))
    fields = reader.fieldnames
    rows = list(reader)
    def encode():
        stream = io.StringIO(newline='')
        writer = csv.DictWriter(stream, fields, lineterminator='\r\n' if b'\r\n' in raw else '\n')
        writer.writeheader(); writer.writerows(rows)
        return stream.getvalue().encode(encoding)
    if encode() != raw:
        raise ValueError(f'Non-lossless CSV readback: {path}')
    return raw, rows, encode

def main(apply):
    clubs = sorted(DB.glob('TEAMS.*.PLAY.csv'))
    if len(clubs) != 33:
        raise ValueError('Expected the 32 clubs and FA opening tables')
    main = DB/'TEMPLATES.PLAY.csv'
    data = {p:read(p) for p in [main,*clubs]}
    peers = {}
    for path in clubs:
        for row in data[path][1]:
            pgid = row['PGID']
            if pgid in peers or int(row['TGID']) not in (*range(1,33),1009):
                raise ValueError(f'Invalid opening identity {pgid}')
            new = str(tendency(row['PPOS'],row,row['PYRP']))
            peers[pgid] = (row,new)
    seen = set(); counts = Counter(); allfields = Counter()
    for row in data[main][1]:
        pgid = row['PGID']
        if pgid not in peers: continue
        peer, new = peers[pgid]
        if pgid in seen or any(row[k]!=peer[k] for k in ('PGID','TGID','PPOS','PYRP','PTEN','POVR','PSTR','PAGI','PSPD','PACC','PCTH','PBTK','PTAK','PPBK','PRBK','PKPR','PKAC')):
            raise ValueError(f'Unmatched opening player {pgid}')
        seen.add(pgid); pos=POSITIONS[int(row['PPOS'])]
        allfields[pos,row['PTEN'],new]+=1
        if row['PTEN']!=new: counts[pos]+=1
        row['PTEN']=peer['PTEN']=new
    if seen != peers.keys():raise ValueError('Opening roster missing mirror rows')
    updated={p:encode() for p,(old,rows,encode) in data.items() if encode()!=old}
    print(f'{len(seen)} opening players; {sum(counts.values())} recalculated tendencies; {len(updated)} changed physical tables')
    for position in POSITIONS:
        print(position,counts[position], 'of',sum(v for (p,a,b),v in allfields.items() if p==position))
    if apply and updated:
        sys.path.insert(0,str(DB/'Tools'))
        from database_tables import make_backup,finish_backup
        backup=make_backup(DB)
        for p,content in updated.items(): (backup/p.name).write_bytes(data[p][0])
        for p in updated:
            if p.read_bytes()!=data[p][0]: raise ValueError(f'Concurrent CSV edit: {p}')
        written=[]
        try:
            for p,content in updated.items():
                written.append(p)
                p.write_bytes(content)
            for p,content in updated.items():
                if p.read_bytes()!=content: raise ValueError(f'Write verification failed: {p}')
        except Exception:
            for p in written:p.write_bytes(data[p][0])
            raise
        finish_backup(backup)
        print('CSV rollback:',backup)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply',action='store_true')
    main(parser.parse_args().apply)
