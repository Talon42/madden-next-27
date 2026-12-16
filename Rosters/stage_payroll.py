"""Stage opening TEAM.TMSA from native Year 1 charges, without editing saves."""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path

from build_roster import member, records, unpack
from current_roster import CLUBS, CURRENT, NAMES, digest, read_pair, verify_pair
from db_reader import crc, need
from stage_salaries import patch_archive
from stage_team_ratings import update_team

BASE = CURRENT.parent / 'TeamRatingsCandidate-2026'
PINS = ('9a6dc5e8cb69227d185089817f2bc81af3129d57f92140b4c8f79d16b581a57e',
        'f5d9d57ad0770943ebbbb6dbedff78dbce5bec7f4796c93318200d82749776fc')
OPENING = '6ca9518e713b5c15a1455105becd741daec24cab2bc37f96cddc110ae0b732eb'


def contracts(players):
    return Counter(tuple(p[k] for k in ('PFNA','PLNA','PCON','PCYL','PTSA','PSBO'))
                   for p in players)


def opening_totals(save, roster, groups):
    need(records(save, 'SEAI')[0]['SEYR'] == 0, 'Expected opening season')
    clubs = {r['TSNA']: r for r in records(roster, 'TEAM') if r['TGID'] in CLUBS}
    players = records(save, 'PLAY')
    edits, audit = {}, []
    for team in records(save, 'TEAM'):
        fid = team['TGID']
        if fid >= 32:
            continue
        # TEN and HOU swap order between the roster and franchise.
        code = team['TSNA']
        need(code in clubs, 'Unknown franchise team')
        source = clubs[code]
        tid = source['TGID']
        need(tid not in edits and team['TCP0'] == 0, 'Duplicate club or opening penalty')
        assigned = [p for p in players if p['TGID'] == fid]
        need(contracts(assigned) == contracts(groups[tid]), 'Roster or contract drift: '+code)
        total = 0
        for p in assigned:
            slot = p['PCON'] - p['PCYL']
            need(0 <= slot < p['PCON'] <= 7, 'Invalid term: '+code)
            need(p['PCSA'] == p[f'PSA{slot}'] + p[f'PSB{slot}'], 'Invalid charge: '+code)
            total += p['PCSA']
        need(source['TMSA'] == team['TMSA'], 'Unexpected starting salary: '+code)
        edits[tid] = {'TMSA': total}
        audit.append(dict(team=code, roster_id=tid, franchise_id=fid, players=len(assigned),
                          old_usd=source['TMSA']*10000, payroll_usd=total*10000))
    need(set(edits) == CLUBS and sum(r['players'] for r in audit)==1759, 'Incomplete capture')
    return edits, audit


def verify_team(db, edits):
    table = unpack(db)['TEAM']
    need(crc(db[table.start+40:table.end]) == int.from_bytes(db[table.end:table.end+4],'little'),
         'TEAM checksum failed')
    values = {r['TGID']:r['TMSA'] for r in records(db,'TEAM') if r['TGID'] in edits}
    need(values == {i:v['TMSA'] for i,v in edits.items()}, 'Payroll readback failed')


def stage(save_path, out):
    out = out.resolve()
    need(out.parent == CURRENT.parent.resolve() and out.name.startswith('PayrollCandidate-')
         and not out.exists(), 'Choose a fresh Local/PayrollCandidate-* folder')
    save = save_path.read_bytes()
    need(digest(save) == OPENING, 'Expected the untouched opening Salary.fra')
    pair = read_pair(BASE)
    need(tuple(map(digest,pair)) == PINS, 'Team ratings candidate drifted')
    roster, groups, depth = verify_pair(pair)
    need(roster == (BASE/'MaddenNext27.ros').read_bytes(), 'Roster mismatch')
    edits, audit = opening_totals(save, roster, groups)
    updated = update_team(roster, edits, True)
    clubs = {i-1:update_team(member(pair[1],i-1), {i:v}) for i,v in edits.items()}
    result = patch_archive(pair[0], {5:updated}), patch_archive(pair[1], clubs)
    check, after, charts = verify_pair(result)
    need(check == updated and groups == after and charts == depth, 'Roster drift')
    verify_team(check, edits)
    for i,v in edits.items():
        verify_team(member(result[1],i-1), {i:v})
    receipt = dict(before=dict(zip(NAMES,PINS)), after=dict(zip(NAMES,map(digest,result))),
                   roster_sha256=digest(updated), opening_sha256=OPENING, fields=['TEAM.TMSA'],
                   status='Offline candidate only. Verify in a new franchise.')
    out.mkdir()
    for name, data in zip(NAMES,result):
        (out/name).write_bytes(data)
    (out/'MaddenNext27.ros').write_bytes(updated)
    need(read_pair(out)==result and (out/'MaddenNext27.ros').read_bytes()==updated,'Disk readback failed')
    with (out/'payroll.csv').open('w',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=audit[0])
        writer.writeheader()
        writer.writerows(audit)
    (out/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('save',type=Path)
    cli.add_argument('--out',type=Path,required=True)
    args = cli.parse_args()
    stage(args.save,args.out)
