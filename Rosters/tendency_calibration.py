"""Fixed opening/long-franchise tendency model, calibrated 19 Dec 2026.
The native FB classifier remains unchanged. No live population quotas.
Weights are integer coefficients on the verified native 17-int trait vector.
"""
import argparse
import random
from pathlib import Path
from tendency import tendency as native_tendency

FIELDS = "PSTR PAGI PSPD PACC PAWR PCTH PCAR PTHP PTHA PKPR PKAC PBTK PTAK PPBK PRBK PJMP PKRT".split()
# Position group, coefficients, lower/upper cutoffs. Score < low => 0,
# score > high => 1, otherwise 2. Strict boundaries retain ties as balanced.
GROUPS = [
 ((0,), dict(PSPD=45,PACC=30,PAGI=25),6400,7500),
 ((1,), dict(PSPD=50,PACC=30,PAGI=20,PSTR=-55,PBTK=-45),1072,2119),
 ((3,), dict(PSPD=55,PACC=30,PAGI=15,PCTH=-55,PSTR=-25,PBTK=-20),1404,2422),
 ((4,), dict(PCTH=55,PSPD=30,PACC=15,PPBK=-50,PRBK=-50),1259,2098),
 ((5,9), dict(PPBK=100,PRBK=-100),-700,200),
 ((6,7,8), dict(PPBK=100,PRBK=-100),-800,-200),
 ((10,11), dict(PSTR=55,PTAK=45,PSPD=-45,PACC=-35,PAGI=-20),-128,1063),
 ((12,), dict(PSTR=55,PTAK=45,PSPD=-45,PACC=-35,PAGI=-20),1006,2273),
 ((13,15),dict(PSTR=50,PTAK=50,PSPD=-45,PAGI=-30,PACC=-25),-1028,-19),
 ((14,),dict(PSTR=50,PTAK=50,PSPD=-45,PAGI=-30,PACC=-25),-341,428),
 ((16,),dict(PTAK=55,PSTR=45,PSPD=-50,PAGI=-25,PACC=-25),-3695,-2530),
 ((17,18),dict(PTAK=55,PSTR=45,PSPD=-50,PAGI=-25,PACC=-25),-2635,-1670),
 # Fixed integer equivalent of normalized accuracy minus 1.6x normalized power.
 ((19,),dict(PKAC=24277,PKPR=-99068),-7615348,-7325348),
 ((20,),dict(PKAC=27506,PKPR=-76503),-4981564,-4756564),
]
ROWS = {p:([coeff.get(k,0) for k in FIELDS],lo,hi) for positions,coeff,lo,hi in GROUPS for p in positions}
assert set(ROWS)==set(range(21))-{2}

def classify(position, ratings):
    p=int(position)
    if p not in ROWS:return None
    weights,lo,hi=ROWS[p]
    values=[int(ratings[key]) for key,weight in zip(FIELDS,weights) if weight]
    if any(v<0 or v>99 for v in values):raise ValueError('Invalid tendency input rating')
    score=sum(int(ratings[k])*w for k,w in zip(FIELDS,weights) if w)
    return 0 if score<lo else 1 if score>hi else 2

def tendency(position,ratings,years_pro):
    p=int(position)
    if not 0<=p<=20 or not 0<=int(years_pro)<=31:raise ValueError('Invalid position or experience')
    code=classify(p,ratings)
    return native_tendency(p,ratings,years_pro) if code is None else code

def generate(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    def row(p):
        w,lo,hi=ROWS.get(p,([0]*len(FIELDS),0,0))
        return '{'+('true' if p in ROWS else 'false')+', {'+','.join(map(str,w))+'}, '+str(lo)+', '+str(hi)+'}'
    (out/'TendencyRows.inc').write_text('\n'.join(row(p)+',' for p in range(21))+'\n',encoding='ascii')
    rng=random.Random(271219);tests=[]
    for p in range(21):
        for _ in range(512):
            v=[rng.randrange(100) for _ in FIELDS];expected=classify(p,dict(zip(FIELDS,v)))
            tests.append('{'+str(p)+', {'+','.join(map(str,v))+'}, '+str(-1 if expected is None else expected)+'},')
    (out/'TendencyTestVectors.inc').write_text('\n'.join(tests)+'\n',encoding='ascii')
    print(len(tests),'cross-language tendency cases generated')

if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('out',type=Path);generate(a.parse_args().out)
