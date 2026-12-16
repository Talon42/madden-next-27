"""Map source data onto verified PC target fields; no in-place writes."""
from pathlib import Path
from csv import DictReader
from decimal import Decimal, ROUND_HALF_UP

ALIASES={'SD':'LAC','STL':'LAR','OAK':'LV','JAC':'JAX','WSH':'WAS'}
WEATHER={'sun':0,'rain':1,'snow':2}
REGION={'LV':1,'LAC':1,'LAR':1}
def integer(x):
    return int(Decimal(x).quantize(Decimal(1),rounding=ROUND_HALF_UP))
def plan(tables,source):
    with Path(source).open(encoding='utf-8-sig',newline='') as f: research=list(DictReader(f))
    data={r['team_key']:r for r in research}
    teams={ALIASES.get(r['TSNA'],r['TSNA']):r for r in tables['TEAM'] if 1<=r['TOID']<=32 and r['TGID']==r['TOID']}
    if len(data)!=len(research) or len(teams)!=32 or teams.keys()!=data.keys(): raise ValueError('nonmatching 32-team crosswalk')
    result={'CITY':{},'OWCI':{}}
    for table,v in result.items():
        ids={r['CYID']:i for i,r in enumerate(tables[table])}
        if len(ids)!=len(tables[table]): raise ValueError(f'{table}: duplicate CYID')
        for k,t in teams.items():
            rr=data[k]; cid=t['CYID']; i=ids[cid]; old=tables[table][i]
            if table=='CITY':
                fields={'CPOP':int(rr['pop_2025'])}
                if k in REGION: fields['CREG']=REGION[k]
                if not 0<fields['CPOP']<(1<<24): raise ValueError(f'CPOP overflow {k}')
            else:
                signed=integer(rr['growth_pct'])
                if not -128<=signed<=127: raise ValueError('CGPT overflow')
                fields=dict(CASH=integer(rr['sep_high_f']),CASO=integer(rr['sep_low_f']),CADH=integer(rr['dec_high_f']),CADO=integer(rr['dec_low_f']),CGPT=signed&255,CAVI=int(rr['mean_household_income_2024_usd']),CWTY=WEATHER[rr['typical_weather']])
                if not 0<fields['CAVI']<(1<<19) or any(not 0<=fields[key]<128 for key in ('CASH','CASO','CADH','CADO')): raise ValueError(f'OWCI scale range {k}')
                if fields['CASH']<fields['CASO'] or fields['CADH']<fields['CADO']: raise ValueError('temperature high/low swapped')
            changes={f:val for f,val in fields.items() if old[f]!=val}
            if i in v and v[i]!=changes: raise ValueError(f'{table}: inconsistent shared city {cid}')
            v[i]=changes
    return {k:{i:v for i,v in edits.items() if v} for k,edits in result.items()}
