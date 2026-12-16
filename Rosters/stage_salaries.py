"""Build the pinned 2026 default roster salary candidate; never installs or edits saves."""
import argparse
from collections import Counter, defaultdict
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
from struct import pack_into

from build_roster import records, unpack, member
from current_roster import CLUBS, CURRENT, FA, NAMES, read_pair, verify_pair
from db_reader import archive_layout, crc, need

SOURCE = CURRENT.parent / 'SalaryResearch' / 'combined_contracts.csv'
PINS = {
    'MaddenNext27.ros': 'fbc79c2c3cb1fe58dc0d6122a90227cca75e3836d504e8cc0a15c48243a58a39',
    'DB_TEMPLATES.dat': '145d7f082bc0ec137e83c34c16460e2554334a47dd2e8b652ca97236212be00d',
    'DB_TEAMS.dat': 'defce04dacb24e93b4d091215b42a2c4f671ac0f7a75e445ff9b95236528e4f3',
    'combined_contracts.csv': 'fabf14aaeb5dd29c5519fa35b82471b08cbd4437dc707fd9a1e4510a562abb8b',
}
PRIMARY = {'PCON', 'PCYL', 'PTSA', 'PSBO'}
MIRROR = {'PVCO', 'PVTS', 'PVSB'}
CAP = 30120  # analysis only; no global finance changes here


def digest(blob):
    return sha256(blob).hexdigest()


def units(s):
    v = int(s)
    need(v >= 0, 'Negative dollar amount')
    return (v + 5000) // 10000


def split(total, n):
    q, rem = divmod(total, n)
    return [q + (i < rem) for i in range(n)]


def contract(row, mirror=False):
    n, left = int(row['years']), int(row['remaining'])
    need(row['extension'] in {'True', 'False'}, 'Invalid extension flag')
    total, bonus, annual = units(row['total_usd']), units(row['bonus_usd']), units(row['annual_usd'])
    need(1 <= left <= n <= 7 and 0 < total <= 65535 and 0 <= bonus <= min(total, 8191),
         'Invalid term or money on PGID ' + row['PGID'])
    if row['extension'] == 'True':
        need(total == annual * n, 'Flattened extension total differs on PGID ' + row['PGID'])
        charges = [annual] * n
    else:
        charges = split(total, n)  # reconciliation proxy, NOT native-generated PCSA
    bonuses = split(bonus, n)
    bases = [t - b for t, b in zip(charges, bonuses, strict=True)]
    need(min(bases) >= 0 and max(charges) <= 16383 and sum(charges) == total and
         sum(bonuses) == bonus, 'Annual slot width or total validation failed on PGID ' + row['PGID'])
    fields = dict(PCON=n, PCYL=left, PTSA=total, PSBO=bonus)
    if mirror:
        fields.update(PVCO=n, PVTS=total, PVSB=bonus)
    return fields, charges[n-left], bases[n-left]


def patch_db(db, edits, allow):
    # Change only allowed bits in occupied PLAY records, then fix the one CRC.
    # Retain table slots, unused bits, raw free agents, and every other table.
    t = unpack(db)['PLAY']
    start = t.start + 40 + 16 * len(t.fields)
    out = bytearray(db)
    expected, seen = [], set()
    for i, old in enumerate(records(db, 'PLAY')):
        pid = old['PGID']
        fields = edits.get(pid)
        expected.append(old if fields is None else old | fields)
        if fields is None:
            continue
        need(set(fields) == allow and pid not in seen, 'Disallowed field or repeated player')
        seen.add(pid)
        at = start + i * t.size
        raw = int.from_bytes(db[at:at+t.size], 'little')
        value, permitted = raw, 0
        for key, val in fields.items():
            kind, bit, width = t.fields[key]
            need(kind != 0 and 0 <= val < 1 << width, 'Field overflow: ' + key)
            mask = ((1 << width) - 1) << bit
            need(not mask & permitted, 'Overlapping contract fields')
            permitted |= mask
            value = (value & ~mask) | (val << bit)
        need(not (value ^ raw) & ~permitted, 'Non-contract bit changed')
        out[at:at+t.size] = value.to_bytes(t.size, 'little')
    need(seen == edits.keys(), 'Missing player in destination member')
    pack_into('<I', out, t.end, crc(out[t.start+40:t.end]))
    need(records(out, 'PLAY') == expected, 'PLAY readback differs')
    need(out[:start] == db[:start] and out[start + t.used*t.size:t.end] == db[start + t.used*t.size:t.end]
         and out[t.end+4:] == db[t.end+4:], 'Non-player bytes changed')
    return bytes(out)


def patch_archive(blob, edits):
    entries = archive_layout(blob)[1]
    out = bytearray(blob)
    for i, data in edits.items():
        _, start, length = entries[i]
        need(length == len(data), 'Unexpected member resize')
        out[start:start+length] = data
    result = bytes(out)
    need(archive_layout(result)[1] == entries, 'Archive layout changed')
    need(all(member(result, i) == (edits[i] if i in edits else member(blob, i))
             for i in range(len(entries))), 'Unexpected archive member changes')
    return result


def stage(out, mirror=False, baseline=CURRENT):
    local = CURRENT.parent.resolve()
    out = out.resolve()
    need(out.parent == local and out.name.startswith('SalaryCandidate-') and not out.exists(),
         'Output must be a new Rosters/Local/SalaryCandidate-* folder')
    baseline = baseline.resolve()
    need(baseline in {CURRENT.resolve(), local/'PreSalary2026'}, 'Unsupported baseline path')
    pair = read_pair(baseline)
    reference, players, _ = verify_pair(pair)
    raw_csv = SOURCE.read_bytes()
    inputs = dict(zip(NAMES, pair)) | {'MaddenNext27.ros': (baseline/'MaddenNext27.ros').read_bytes(),
                                      SOURCE.name: raw_csv}
    need({n:digest(b) for n,b in inputs.items()} == PINS and reference == inputs['MaddenNext27.ros'],
         'Pinned inputs drifted; do not merge against an unreviewed roster')
    names = {row['TGID']:row['TDNA'] for row in records(reference, 'TEAM')}
    if names.get(26) == 'Redskins':
        names[26] = 'Commanders'  # explicit 2005 alias, not a fuzzy identity match
    assigned = {p['PGID']:p for t in CLUBS for p in players[t]}
    need(len(assigned) == 1759 and len(players[FA]) == 622, 'Unexpected baseline roster counts')
    rows = list(csv.DictReader(StringIO(raw_csv.decode('utf-8-sig'))))
    ids = [int(r['PGID']) for r in rows]
    need(len(ids) == len(set(ids)) and set(ids) == assigned.keys(), 'Duplicate, missing or extra player')
    by_id, by_team, audits, totals = {}, defaultdict(dict), [], Counter()
    for row in rows:
        pid = int(row['PGID'])
        player = assigned[pid]
        team = player['TGID']
        need(row['name'] == player['PFNA']+' '+player['PLNA'] and row['team'] == names[team],
             f'Identity mismatch on PGID {pid}')
        fields, proxy, base = contract(row, mirror)
        by_id[pid] = by_team[team][pid] = fields
        totals[team] += proxy
        audits.append(row | {'team_id':team, 'source_sha256':PINS[SOURCE.name], 'term':fields['PCON'],
                             'left':fields['PCYL'], 'first_slot':fields['PCON']-fields['PCYL'],
                             'encoded_total_usd':10000*fields['PTSA'],
                             'encoded_bonus_usd':10000*fields['PSBO'],
                             'total_rounding_usd':10000*fields['PTSA']-int(row['total_usd']),
                             'bonus_rounding_usd':10000*fields['PSBO']-int(row['bonus_usd']),
                             'flat_proxy_charge_usd':10000*proxy, 'flat_proxy_base_usd':10000*base,
                             'zero_base_proxy':base==0})
    allow = PRIMARY | (MIRROR if mirror else set())
    roster = patch_db(reference, by_id, allow)
    changed_clubs = {t-1:patch_db(member(pair[1], t-1), by_team[t], allow) for t in sorted(CLUBS)}
    candidate = (patch_archive(pair[0], {5:roster}), patch_archive(pair[1], changed_clubs))
    readback, verified, _ = verify_pair(candidate)
    need(readback == roster and verified[FA] == players[FA] and member(candidate[1],228) == member(pair[1],228),
         'Free agent or dual-archive check failed')
    team_report = [{'team_id': t, 'team': names[t], 'player_count': len(by_team[t]),
                    'flat_proxy_payroll_usd': totals[t]*10000,
                    'flat_proxy_delta_vs_301_2m_usd': (totals[t]-CAP)*10000} for t in sorted(CLUBS)]
    outputs = dict(zip(NAMES, candidate)) | {'MaddenNext27.ros': roster}
    report = {'source_hashes':PINS, 'output_hashes':{n:digest(b) for n,b in outputs.items()},
              'allow_fields':sorted(allow), 'assigned_players':len(by_id), 'free_agents_preserved':len(players[FA]),
              'player_rows_changed':sum(any(assigned[p][k]!=v for k,v in e.items()) for p,e in by_id.items()),
              'club_count':len(by_team), 'review_rows':sum(bool(r['review']) for r in audits),
              'bonus_basis':dict(Counter(r['bonus_basis'] for r in audits)),
              'zero_base_proxy_count':sum(r['zero_base_proxy'] for r in audits),
              'slot_exceptions':[r['name'] for r in audits if 'beyond seven' in r['review']],
              'flat_proxy_clubs_over_cap':sum(v>CAP for v in totals.values()),
              'status':'offline candidate; native salary generation, finance integration and rollover not tested'}
    out.mkdir()
    for n,b in outputs.items():
        (out/n).write_bytes(b)
    for filename, data in (('contracts_audit.csv', audits), ('club_payroll_proxy.csv', team_report)):
        with (out/filename).open('w', newline='', encoding='utf-8-sig') as f:
            wr = csv.DictWriter(f, fieldnames=list(data[0]))
            wr.writeheader()
            wr.writerows(data)
    (out/'receipt.json').write_text(json.dumps(report, indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--out', type=Path, required=True)
    cli.add_argument('--baseline', type=Path, default=CURRENT,
                     help='Use Local/PreSalary2026 once Current contains the salary update.')
    cli.add_argument('--mirror-trial', action='store_true',
                     help='Separate A/B candidate; also mirror primary values into PVCO, PVTS, PVSB.')
    options = cli.parse_args()
    stage(options.out, options.mirror_trial, options.baseline)
