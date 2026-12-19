'''Offline veteran salary-ask preview; never reads or writes the game or a save.'''
import argparse
import csv
from fractions import Fraction as F
import sys

REFERENCE_CAP = 338_428_256
STEP = 10_000
# VetAll pre-renewal SADP row 5/7 SIDO + SBID, rounded to native quote units.
# Non-QB anchors and their rating assignments are hypotheses, not native-path proof.
ANCHORS = {
    'QB': (455, 6700), 'HB': (381, 2107), 'FB': (336, 891),
    'WR': (225, 3800), 'TE': (335, 1821), 'OT': (191, 3096),
    'OG': (216, 1885), 'C': (317, 1326), 'DE': (485, 4160),
    'DT': (356, 3203), 'OLB': (400, 2568), 'MLB': (314, 1726),
    'CB': (182, 3388), 'FS': (172, 2003), 'SS': (172, 2004),
    'K': (79, 180), 'P': (70, 176),
}
QB_SHAPE = (455,865,1275,1685,2094,2500,2934,3396,3841,4224,4500,
            4672,4796,4904,5028,5200,5481,5866,6294,6700,6700)
FLOOR_2026 = (885000,1005000,1075000,1145000,1215000,1215000,1215000,1300000)


def round_step(dollars):
    return int(dollars / STEP + F(1,2)) * STEP


def ask(position, ovr, cap, dial=F(1), floor=0, ceiling=None):
    if not 80 <= ovr <= 100:
        raise ValueError('Preview covers OVR 80-100 only')
    if cap <= 0 or dial <= 0 or floor < 0 or (ceiling is not None and ceiling < 0):
        raise ValueError('Invalid cap, multiplier, or limits')
    low, high = ANCHORS[position]
    weight = F(QB_SHAPE[ovr-80] - QB_SHAPE[0], QB_SHAPE[-1] - QB_SHAPE[0])
    raw = (low + (high-low)*weight) * STEP * F(cap, REFERENCE_CAP)
    floor_tick = ((floor+STEP-1)//STEP) * STEP
    bound = None if ceiling is None else ceiling//STEP*STEP
    if bound is not None and bound < floor_tick:
        raise ValueError('Offer range has no valid quote tick')
    # Only scale the amount above the protected minimum. Salary input to the
    # real negotiation still needs its own base-vs-bonus and per-term checks.
    target = max(floor_tick, round_step(floor_tick + max(0,raw-floor_tick)*dial))
    return min(target,bound) if bound is not None else target


def check():
    assert len(ANCHORS) == 17
    assert [ask('QB',i,REFERENCE_CAP) for i in range(80,101)] == [x*STEP for x in QB_SHAPE]
    for cap in (301_200_000, REFERENCE_CAP, 1_632_000_000):
        for pos in ANCHORS:
            for floor in (0, *set(FLOOR_2026)):
                previous = None
                for dial in (F(4,5),F(1),F(6,5)):
                    vals = [ask(pos,i,cap,dial,floor,80_000_000) for i in range(80,101)]
                    assert vals == sorted(vals)
                    assert all(floor <= a <= 80_000_000 and a%STEP==0 for a in vals)
                    assert previous is None or all(a<=b for a,b in zip(previous,vals))
                    previous=vals
    try:
        ask('K',80,REFERENCE_CAP,floor=1_005_000,ceiling=1_005_000)
    except ValueError:
        pass
    else:
        raise AssertionError('Conflicting bounds accepted')


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--cap',type=int,default=REFERENCE_CAP)
    ap.add_argument('--dial',type=F,default=F(1))
    ap.add_argument('--floor',type=int,default=0,help='Supply the applicable player floor for this preview')
    ap.add_argument('--ceiling',type=int,help='Optional maximum for this preview')
    ap.add_argument('--self-test',action='store_true')
    ns=ap.parse_args()
    if ns.self_test:
        check()
        print('Verified QB replay and monotonicity, minimums, ceilings, and the global dial across 17 groups.')
        return
    out=csv.writer(sys.stdout,lineterminator='\n')
    out.writerow(('position','ovr','cap','dial','floor','annual_ask_target'))
    for pos in ANCHORS:
        for i in range(80,101):
            out.writerow((pos,i,ns.cap,str(ns.dial),ns.floor,ask(pos,i,ns.cap,ns.dial,ns.floor,ns.ceiling)))


if __name__ == '__main__':
    main()
