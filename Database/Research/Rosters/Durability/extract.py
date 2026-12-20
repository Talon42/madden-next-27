"""Read-only extraction of franchise checkpoint evidence. Run with python -B."""
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import csv
import gzip
import hashlib
import sys

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[3]
ROOT = PROJECT.parent
sys.path.insert(0, str(PROJECT / 'Rosters'))
from db_reader import directory, read_table, active_records

FIELDS = 'PGID POID PFNA PLNA PHGT PCOL PAGE PYRP PCPH PPOS TGID POVR PIMP PSTA PINJ PTGH PMOR PCON PCYL PCSA PTSA PSBO PAWR PSPD PSTR PACC PAGI'.split()
GROUP = (0,1,2,3,4,5,6,7,6,5,8,8,9,10,11,10,12,13,14,15,16)
WEIGHT = (125,120,93,112,93,110,105,97,115,115,107,107,112,107,107,75,62)


def importance(players):
    """Replay VA 70AE00 over one supplied cursor population."""
    if not players:
        return {}
    groups = defaultdict(list)
    for row in players:
        groups[GROUP[row['PPOS']]].append(row['POVR'])
    mean = sum(row['POVR'] for row in players) // len(players)
    result = {}
    for row in players:
        group = GROUP[row['PPOS']]
        room = groups[group]
        ovr = row['POVR']
        score = (ovr + ovr // 4 + 50 - mean if len(room) == 1
                 else 2 * ovr + 50 - sum(room) // len(room) - mean)
        result[row['PGID']] = min(99, max(0, int(score * WEIGHT[group] / 100)))
    return result


def extract(path):
    b = path.read_bytes()
    ts = {k: (s, e) for k, s, e in directory(b)[1]}

    def rows(k, fields=None):
        if k not in ts:
            return None
        table = read_table(b, *ts[k])
        return list(active_records(b, table, fields or list(table.fields), k))

    s, = rows('SEAI', 'SEYR SSYE SEST SEWT SEWN'.split())
    m, = rows('MOIN', ['MCSA', 'MPSA'])
    options, = rows('MOPT')
    gopt, = rows('GOPT')
    slri, = rows('SLRI')
    players = rows('PLAY', FIELDS)
    assert len({r['PGID'] for r in players}) == len(players)
    # Natural primary position, exact team and ID. A missing chart slot is unknown.
    slots = defaultdict(list)
    for r in rows('DCHT'):
        slots[r['TGID'], r['PGID'], r['PPOS']].append(r['ddep'])
    injuries = defaultdict(list)
    for r in rows('INJY'):
        injuries[r['TGID'], r['PGID']].append(r)
    eligible = [r for r in players if 0 <= r['PPOS'] <= 20 and (0 <= r['TGID'] < 32 or r['TGID'] == 1009)]
    teams = defaultdict(list)
    for r in eligible:
        teams[r['TGID']].append(r)
    calc = {k: v for t in teams.values() for k, v in importance(t).items()}
    current_year = s['SEYR']
    # PS* fields are season aggregates; absence is preserved.
    stats = {}
    for k, f in [('PSNG','sgmp sgms sgdp'), ('PSOF','saat scca scya'), ('PSDE','sdtl sdta slsk')]:
        sample = rows(k, ['PGID', 'SEYR', *f.split()])
        store = defaultdict(list)
        for r in sample:
            if r['SEYR'] == current_year:
                store[r['PGID']].append(r)
        stats[k] = store
    common = {'run':path.parent.name, 'checkpoint':path.stem, **s, **m}
    result = []
    for r in players:
        pid, tid, pos = r['PGID'], r['TGID'], r['PPOS']
        depth = slots[tid, pid, pos]
        injury = injuries[tid, pid]
        # Explicit row counts distinguish absent injury record from a numerical value.
        item = {**common, **r, 'depth': min(depth) if depth else None,
                'injury_rows':len(injury), 'INJL':injury[0]['INJL'] if len(injury)==1 else None,
                'INIR':injury[0]['INIR'] if len(injury)==1 else None,
                'INJT':injury[0]['INJT'] if len(injury)==1 else None,
                'calculated_PIMP':calc.get(pid)}
        for k, store in stats.items():
            rr = store[pid]
            item[k+'_rows'] = len(rr)
            for field in {'PSNG':'sgmp sgms sgdp','PSOF':'saat scca scya','PSDE':'sdtl sdta slsk'}[k].split():
                item[field] = rr[0][field] if len(rr)==1 else None
        result.append(item)
    inventory = {**common, 'sha256':hashlib.sha256(b).hexdigest(), 'bytes':len(b),
                 'players':len(players), 'eligible':len(eligible), 'injury_rows':sum(map(len,injuries.values())),
                 'cap':slri['SCAD'], 'offer_max':slri['SMAD'], **{'MOPT_'+k:v for k,v in options.items()},
                 **{'GOPT_'+k:v for k,v in gopt.items()}}
    return inventory, result


if __name__ == '__main__':
    files = sorted((ROOT / 'FranchiseSim').glob('*/*.fra'))
    with ProcessPoolExecutor(5) as pool, gzip.open(HERE/'Research Data/checkpoints.csv.gz','wt',encoding='utf8',newline='') as f, (HERE/'checkpoint_inventory.csv').open('w',encoding='utf8',newline='') as g:
        writer = inventory_writer = None
        for inventory, observations in pool.map(extract, files, chunksize=1):
            if writer is None:
                writer = csv.DictWriter(f, fieldnames=list(observations[0])); writer.writeheader()
                inventory_writer = csv.DictWriter(g, fieldnames=list(inventory)); inventory_writer.writeheader()
            inventory_writer.writerow(inventory)
            writer.writerows(observations)
            print(inventory['run'], inventory['checkpoint'], len(observations), flush=True)
