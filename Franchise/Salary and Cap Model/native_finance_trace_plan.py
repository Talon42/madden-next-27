"""Static, read-only affordability proof and native trace plan for Trial65 CIN Week 8."""
import json
import hashlib
import struct
from math import floor
from pathlib import Path

from contract_economics import (
    MODS, ROOT, OUT, RUNS, INCIDENT, GRP, GROUP, UNIT, load, accounting
)

IMAGE = 0x400000
TEXT = MODS/'Gameplay/Kickoff/Research Captures/kickoff-before.text.bin'
TEXT_BASE = 0x401000
GAME = ROOT/'MaddenNext27'
PINNED_SHA = '71629155da1f3f07d1f9d0698216883abcb178c61fa063d21dc652f4e7d8e208'

# Only observation points. A native trace must pin the intact live bytes or
# existing trampoline target before arming. VAs below, not RVAs.
PROBES = {
    'live_review_entry': (0x734700, 15, 'team argument; route identifier'),
    'live_review_eligibility': (0x734817, 9, 'remaining/term ratio and rejection'),
    'live_renewal_quote_call': (0x734955, 5, 'same-team automatic quote arguments'),
    'live_savings_gate': (0x734A33, 8, 'old PCSA [ESP+48h], proposed charge EDI; carry included'),
    'live_commit_call': (0x734A55, 5, 'commit via 734670 to 733E50'),
    'expiry_review_entry': (0x734B30, 15, 'team argument; route identifier'),
    'expiry_quote_call': (0x734EF8, 5, 'expiry/holdout automatic quote arguments'),
    'expiry_commit_call': (0x7351E3, 5, 'normal commit via 733E50'),
    'renewal_commit_entry': (0x733E50, 12, 'caller; record old and new native deal'),
    'fa_floor_call': (0x72ADEE, 5, 'final floor clamp; before call record input tuple'),
    'fa_quote_call': (0x72C71A, 5, 'FAPL ask builder; after return capture total bonus years and player'),
    'fa_first_hit_call': (0x72C73D, 5, 'actual computed first hit; after return record EAX'),
    'fill_team_control': (0x6EB0BE, 5, 'read CFUC flag that builds controlled-team bitmask'),
    'fill_rank_affordable': (0x6EB514, 5, 'selector PSRR capped by room; record request and result'),
    'fill_rank_cheapest': (0x6EB585, 5, 'uncapped PECS fallback; record request and result'),
    'fill_price_gate': (0x6EB5AD, 6, 'PECS [ESP+40h], room EDX, player [ESP+14h]'),
    'fill_controlled_reject': (0x6EB5CC, 5, 'candidate set sentinel 7FFF; relief not dispatched'),
    'fill_relief_call': (0x6EB6A2, 5, 'planner call; record shortfall and returned relief'),
    'fill_sign_call': (0x6EB6DD, 5, 'ordinary signing via 72C170'),
    'warning_active_pool': (0x777B37, 5, 'FA count check; not an offer-price check'),
    'warning_active_code': (0x777BB1, 8, 'active shortage warning code 6D'),
}

def factor_max(bonus_ratio):
    # Pinned 704D30 constants: 1 + .3 * 5 * min(.2, bonus/total).
    # Inflate slightly to conservatively cover stored float32 rounding.
    return 1.000001 + 1.500001 * min(.200001, bonus_ratio)

def min_hit_for_floor(floor_units, max_term=7):
    """Lower bound for native first-charge units, not reconstruction of asks.

    Native final 705320 floor ensures total >= rounded minimum * term.
    We allow EVERY bonus 0..total and every term 1..7, a superset of legal
    offers. Small totals exhaustively enumerated. Larger totals bounded
    by interval arithmetic for bonus fraction. Round downward to account
    for the native .5 rounding plus integer annual bonus flooring.
    """
    if not (1<=max_term<=7 and floor_units>0): raise ValueError('invalid input')
    bounds=[]
    for n in range(1,max_term+1):
        # For cost per APY use separate conservative factors at the interval
        # edges. W increases with ratio, even when the ratio is clamped.
        step=1000
        per_apy=min(n*(1-(k+1)/step)/sum(factor_max((k+1)/step)**i for i in range(n))+k/step
                    for k in range(step))
        # Native base rounds nearest (.5), bonus floor subtracts <1.
        # Use generous 2-unit combined rounding margin in the high-total branch.
        # Make threshold high enough to beat the result in the finite branch.
        threshold=floor_units+12
        high_bound=floor(threshold*per_apy-2)
        low_bound=10**9; witness=None
        for total in range(floor_units*n,threshold*n):
            for bonus in range(total+1):
                base_lower=floor((total-bonus)/sum(factor_max(bonus/total)**i for i in range(n))+.499)
                hit_lower=base_lower+bonus//n
                if hit_lower<low_bound: low_bound=hit_lower; witness=(total,bonus)
        bounds.append(dict(term=n,low_total_bound=low_bound,high_total_bound=high_bound,
                           overall_bound=min(low_bound,high_bound),low_total_witness=witness))
    return bounds

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    s=load(INCIDENT,incident=True)
    journal=json.loads((MODS/'Franchise/Simulator/Run Data/Runs'/RUNS['65']/'run.json').read_text())
    pins=journal['pins']|journal['runtime_pins']; actual={k:sha(GAME/k) for k in pins}
    # Report any live drift, but do not alter a save or live binary.
    t=next(t for t in accounting(s) if t['team']=='CIN')
    candidates=[p for p in s['players'].values() if p['TGID']==1009 and GROUP[p['PPOS']]==13 and (1009,p['PGID']) not in s['injuries']]
    floors={p['PYRP']:p['SMID'] for p in s['SAYP']}
    min_floor=min(floors[min(max(floors),p['PYRP'])] for p in candidates)
    rounded_floor=(min_floor+UNIT//2)//UNIT
    room=(s['cap']+UNIT//2)//UNIT-t['stored_usd']//UNIT
    b=min_hit_for_floor(min_floor//UNIT)
    native=TEXT.read_bytes()
    if hashlib.sha256(native).hexdigest()!=PINNED_SHA: raise ValueError('Native capture hash drift')
    probes={k:dict(va=hex(a),rva=hex(a-IMAGE),capture_bytes=native[a-TEXT_BASE:a-TEXT_BASE+n].hex(),fields=f)
            for k,(a,n,f) in PROBES.items()}
    output=dict(incident_hash=s['sha256'],raw_room_usd=t['room_usd'],rounded_room_units=room,
                candidate_count=len(candidates),minimum_floor_usd=min_floor,
                rounded_native_floor_units=rounded_floor,conservative_floor_units=min_floor//UNIT,
                lower_bounds=b,proven_legal_floor_exceeds_room=min(x['overall_bound'] for x in b)>room,
                pin_match={k:actual[k]==v for k,v in pins.items()},expected_pins=pins,actual_pins=actual,
                probes=probes,capture_hash=PINNED_SHA,
                caveat='This bound assumes the normal FA clamp and stock schedule operate as statically verified; exact candidate selection/acceptance remains unobserved. No original save or game bytes written.')
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'native_finance_trace_plan.json').write_text(json.dumps(output,indent=2),encoding='utf-8')
    print(json.dumps({k:output[k] for k in ('candidate_count','rounded_room_units','rounded_native_floor_units','conservative_floor_units','lower_bounds','proven_legal_floor_exceeds_room','pin_match')},indent=2))

if __name__=='__main__': main()
