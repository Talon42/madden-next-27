"""Build one annual finance summary from completed franchise checkpoint files."""
from collections import Counter, defaultdict
import csv
from io import StringIO
import os
from pathlib import Path
import re
import uuid

import simulator as sim

PHASES=('Camp','Pre','Reg','Post','RFA','ReSign','BeforeFA','AfterFA')
SAVE_PATTERN=re.compile(r'('+'|'.join(PHASES)+r')(\d{4})\.fra\Z',re.I)
FIELDS=('season','status','saved_checkpoints','opening_cap_usd','cap_growth_pct',
        'post_cap_usd','lowest_cap_room_usd','lowest_room_club_id',
        'most_clubs_over_cap','max_player_cap_charge_usd','max_signing_bonus_usd',
        'max_next_year_penalty_usd','post_shared_revenue_usd','annual_income_total_usd',
        'annual_expenses_total_usd','annual_owner_clubs','review_flags')


def small_checkpoint(facts):
    """Retain aggregates only; no player or club ledger is written to disk."""
    clubs=facts['teams']
    sim.need(len(clubs)==32,'Cannot summarize a checkpoint without all 32 clubs')
    low=min(clubs,key=lambda t:(t['room_usd'],t['team']))
    rules=facts['rules_raw']
    review=Counter()
    for flag in facts['review_flags']:
        name=flag['rule']
        if name=='shared_revenue_differs_from_cap_floor':
            if flag.get('matches_storage_wrap'):
                name='shared_revenue_matches_storage_wrap'
            elif facts['stage']=='training_camp':
                # Next season's shared distribution is commonly not applied
                # until preseason. Do not mistake this lag for wrap.
                continue
        review[name]+=1
    history=defaultdict(lambda:[0,0,0])
    units=facts['owner_base_unit_usd']
    for team in clubs:
        for row in team['owner_history']:
            y=row['SEYR']
            sums=history[y]
            sums[0]+=row['OWIS']*units
            sums[1]+=row['OWES']*units
            sums[2]+=1
    return {'cap':rules['SCAD'],
            'min_room':low['room_usd'],'min_team':low['team'],
            'over':sum(t['room_usd']<0 for t in clubs),
            'max_charge':max((p['charge_usd'] for p in facts['contracts']),default=None),
            'max_bonus':max((p['stored_bonus_usd'] for p in facts['contracts']),default=None),
            'max_penalty':max(t['next_penalty_usd'] for t in clubs),
            'shared':facts['shared_revenue_units']*units if facts['shared_revenue_units'] is not None else None,
            'review':review,'history':dict(history)}


def annual_rows(checks,base):
    years=defaultdict(dict)
    histories={}
    for (raw,stage),summary in checks.items():
        years[raw][stage]=summary
        for old,totals in summary['history'].items():
            if old not in histories or totals[2]>=histories[old][2]:
                histories[old]=totals
    prior=None
    prior_year=None
    for raw,stages in sorted(years.items()):
        pre=stages.get('Pre')
        post=stages.get('Post')
        # A rollover Camp in a short run isn't a completed year.
        active=[v for k,v in stages.items() if k!='Camp']
        extrema=active or list(stages.values())
        low=min(extrema,key=lambda x:x['min_room'])
        cap=pre['cap'] if pre else None
        actual=round((cap/prior['cap']-1)*100,3) if cap is not None and prior and prior['cap']>0 and prior_year==raw-1 else None
        # SCAD is the league cap. Report the configured cap growth only if a
        # percentage can be compared reliably with the prior completed year.
        flags=Counter()
        for v in stages.values():
            flags.update(v['review'])
        if actual is not None and actual<0:
            flags['league_cap_decreased']+=1
        income,expenses,owners=histories.get(raw,(None,None,None))
        if owners is not None and owners!=32:
            flags['incomplete_owner_history']+=1
        if income is not None and expenses is not None and (income<0 or expenses<0):
            flags['negative_owner_ledger_total']+=1
        def peak(field):
            return max((x[field] for x in extrema if x[field] is not None),default=None)
        complete=all(stage in stages for stage in ('Pre','Reg','Post'))
        if post and not complete:
            flags['missing_annual_checkpoint']+=1
        yield dict(season=base+raw,status='complete' if complete else 'partial',
                   saved_checkpoints='; '.join(k for k in PHASES if k in stages),
                   opening_cap_usd=cap,cap_growth_pct=actual,
                   post_cap_usd=post['cap'] if post else None,
                   lowest_cap_room_usd=low['min_room'],lowest_room_club_id=low['min_team'],
                   most_clubs_over_cap=peak('over'),max_player_cap_charge_usd=peak('max_charge'),
                   max_signing_bonus_usd=peak('max_bonus'),max_next_year_penalty_usd=peak('max_penalty'),
                   post_shared_revenue_usd=post['shared'] if post else None,
                   annual_income_total_usd=income,annual_expenses_total_usd=expenses,
                   annual_owner_clubs=owners,
                   review_flags='; '.join(f'{k} ({v})' for k,v in sorted(flags.items())))
        prior=pre
        prior_year=raw


def read_checkpoints(folder,base,audit):
    found={}
    for path in sorted(folder.glob('*.fra')):
        match=SAVE_PATTERN.fullmatch(path.name)
        if not match:
            continue
        stage=next(x for x in PHASES if x.lower()==match[1].lower())
        raw=int(match[2])-base
        sim.need(0<=raw<30,f'Invalid season label in {path.name}')
        key=(raw,stage)
        sim.need(key not in found,f'Duplicate checkpoint {path.name}')
        found[key]=small_checkpoint(audit(sim.stable_read(path),stage,raw))
    return found


def write_report(folder,base,audit):
    sim.need(folder.is_dir() and folder.resolve()==folder,'Invalid or redirected finance report directory')
    checkpoints=read_checkpoints(folder,base,audit)
    sim.need(bool(checkpoints),'No completed checkpoint files were found for the report')
    rows=list(annual_rows(checkpoints,base))
    csv_text=StringIO(newline='')
    writer=csv.DictWriter(csv_text,fieldnames=FIELDS)
    writer.writeheader()
    writer.writerows(rows)
    target=folder/'Finance.csv'
    sim.need(target.resolve()==target,'Finance report path was redirected')
    tmp=folder/('.Finance-'+uuid.uuid4().hex+'.tmp')
    try:
        sim.publish(tmp,csv_text.getvalue().encode('utf-8-sig'))
        os.replace(tmp,target)
    finally:
        tmp.unlink(missing_ok=True)
    return target,len(rows),len(checkpoints)