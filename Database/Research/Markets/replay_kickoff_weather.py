"""Offline replay of the decoded Madden 05 Patch 6 city kickoff weather branch."""
import argparse
from collections import Counter
import csv
from pathlib import Path
import random
import re

MARKETS = Path(__file__).resolve().parent
CITY = MARKETS.parents[1] / 'TEMPLATES.CITY.csv'
TUNING = MARKETS / 'city-weather-tuned.csv'
RANKED = MARKETS / 'city-weather-season-ranked.csv'
CONSERVATIVE = MARKETS / 'city-weather-season-conservative.csv'
DEFAULT = 'CHI,BUF,ARI,NE,SEA'
EPSILON = .01

def classify(intensity, fahrenheit):
    if intensity <= EPSILON:
        return 'Fair'
    return 'Snow' if fahrenheit <= 32 else 'Rain'

def rolls(rng):
    # Reserve independent fixture draws even on skipped branches so stock and
    # tuned values are compared with identical random inputs.
    return tuple(rng.random() for _ in range(6))

def replay(fall, winter, sep, jan, swing, season, draws, gate_scale=1., roof=False):
    temp_a, temp_b, wind_gate, wind_draw, wet_gate, intensity_draw = draws
    p = (fall + (winter - fall)*season)/100
    # 0x340E0 base CITY temperature (before the separate mode/time adjustment).
    half = swing//2
    temperature = int(sep + (jan-sep)*season - half + int(temp_a*(half+1)) + int(temp_b*(half+1)))
    # 0x34210: higher band is 30..74; lower is 0..29, in native units, not mph.
    high = not roof and wind_gate <= fall/100
    wind = 0 if roof else (30 + int(wind_draw*45) if high else int(wind_draw*30))
    # 0x342A0: unscaled branch uses U, alternate branch uses 0.85*U.
    u = wet_gate*gate_scale
    passed = not roof and u <= p
    remainder = p-u if passed else 0.
    intensity = remainder + intensity_draw*(1-remainder) if passed else 0.
    return dict(forecast=classify(intensity,temperature), temperature=temperature,
                wet_gate_pass=passed, wet_threshold=p, gate_roll=u, intensity=intensity,
                wind_high=high, wind_internal=wind)

def load(path):
    with path.open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))

def self_test():
    r=(.5,.5,.10,.50,.025,.50)
    wet=replay(20,30,80,40,10,.5,r)
    assert wet['forecast']=='Rain' and wet['temperature']==61 and wet['wind_internal']==52
    assert abs(wet['intensity']-.6125)<1e-12
    assert replay(0,0,80,40,0,.5,r)['forecast']=='Fair'
    assert replay(100,100,15,15,0,.5,r)['forecast']=='Snow'
    assert replay(100,100,15,15,0,.5,r,roof=True)['forecast']=='Fair'
    assert classify(.011,32)=='Snow' and classify(.011,33)=='Rain' and classify(.01,20)=='Fair'
    borderline=(.5,.5,.3,.5,.22,.5)
    assert not replay(20,20,60,60,0,.5,borderline)['wet_gate_pass']
    assert replay(20,20,60,60,0,.5,borderline,.85)['wet_gate_pass']
    assert replay(20,40,70,30,0,1,r)['wet_threshold']==.4

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--clubs',default=DEFAULT,help='comma-separated exact club abbreviations')
    a.add_argument('--games',type=int,default=20,help='fixture games per city')
    a.add_argument('--seed',type=int,default=2026)
    a.add_argument('--samples',type=int,default=20000,help='additional comparison draws per city')
    a.add_argument('--gate-scale',choices=(1.,.85),type=float,default=1.)
    a.add_argument('--roof',action='store_true',help='indoor dry control; ignore CITY wetness')
    a.add_argument('--output',type=Path,default=MARKETS/'city-weather-replay.csv')
    o=a.parse_args()
    if o.games<2 or o.samples<10:a.error('games >= 2 and samples >= 10 required')
    self_test()
    cities={x['CYID']:x for x in load(CITY)}
    tune={c.strip():x for x in load(TUNING) for c in re.split(r'[,/]',x['clubs']) if c.strip()}
    ranked={r['CYID']:r for r in load(RANKED)} if RANKED.is_file() else {}
    safe={r['CYID']:r for r in load(CONSERVATIVE)} if CONSERVATIVE.is_file() else {}
    results=[]; marks={'Fair':'F','Rain':'R','Snow':'S'}
    fmt=lambda c,n:'/'.join(f'{100*c[k]/n:.1f}' for k in ('Fair','Rain','Snow'))
    for club in o.clubs.upper().split(','):
        x=tune.get(club.strip())
        if x is None:a.error('unknown active club: '+club)
        row=cities[x['CYID']]
        baseline=tuple(int(x[k+'_stock']) for k in ('CYFW','CYWW'))
        current=tuple(int(row[k]) for k in ('CYFW','CYWW'))
        expected=tuple(int(x[k+'_tuned']) for k in ('CYFW','CYWW'))
        r=ranked.get(x['CYID'])
        if r is not None and current!=expected:
            expected=tuple(int(r[k+'_ranked']) for k in ('CYFW','CYWW'))
        c=safe.get(x['CYID'])
        if c is not None and current!=expected:
            expected=tuple(int(c[k+'_conservative']) for k in ('CYFW','CYWW'))
        if current!=expected:raise ValueError(f'{club}: canonical values do not match a tested tuning record')
        rng=random.Random(o.seed)
        anchors=tuple(int(row[k]) for k in ('CYAS','CYAJ','CYTV'))
        labels=([],[])
        for i in range(o.games):
            phase=i/(o.games-1)
            sample=rolls(rng)
            for j,(style,pair) in enumerate((('stock',baseline),('tuned',current))):
                values=replay(*pair,*anchors,phase,sample,o.gate_scale,o.roof)
                labels[j].append(marks[values['forecast']])
                results.append(dict(club=club,city=row['CYNM'],game=i+1,variant=style,
                                    season=round(phase,5),CYFW=pair[0],CYWW=pair[1],**values))
        stat=[Counter(),Counter()]; late=[Counter(),Counter()]; high=[0,0]; wet_n=[0,0]; amount=[0.,0.]
        rng=random.Random(o.seed+1)
        total_late=0
        for _ in range(o.samples):
            phase=rng.random()
            sample=rolls(rng)
            if phase>=.75:total_late+=1
            for j,pair in enumerate((baseline,current)):
                v=replay(*pair,*anchors,phase,sample,o.gate_scale,o.roof)
                stat[j][v['forecast']]+=1
                if phase>=.75:late[j][v['forecast']]+=1
                high[j]+=v['wind_high']
                if v['forecast']!='Fair':
                    wet_n[j]+=1;amount[j]+=v['intensity']
        print(club,row['CYNM'],f'{baseline[0]}/{baseline[1]} -> {current[0]}/{current[1]}')
        print('  20-game' if o.games==20 else '  Fixture', 'stock',' '.join(labels[0]),'| tuned',' '.join(labels[1]))
        print('  model fair/rain/snow %',fmt(stat[0],o.samples),'->',fmt(stat[1],o.samples),
              '| late',fmt(late[0],total_late),'->',fmt(late[1],total_late),
              '| high wind %',*[round(100*h/o.samples,1) for h in high],
              '| mean wet intensity',*[round(amount[j]/max(1,wet_n[j]),3) for j in range(2)])
    if o.output.resolve() in {CITY.resolve(),TUNING.resolve(),RANKED.resolve(),CONSERVATIVE.resolve()}:
        a.error('refusing to overwrite project inputs')
    with o.output.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,list(results[0]),lineterminator='\n');w.writeheader();w.writerows(results)
    print(f'Wrote {len(results)} fixture rows; seed {o.seed}; gate scale {o.gate_scale:g}; roof control {o.roof}.')
if __name__=='__main__':main()
