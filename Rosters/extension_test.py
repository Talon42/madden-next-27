"""Flatten pending extensions for a read-only Madden 05 contract trial."""
from contract_test import *

def combine(original, remaining, added, annual):
    assert 1<=remaining<=original and added>0
    years=min(7,original+added)
    left=remaining+added
    return years,min(left,7),units(annual),max(0,left-7)

assert combine(5,2,3,50000000)==(7,5,5000,0)
assert combine(5,1,3,50000000)==(7,4,5000,0)
assert combine(4,2,6,50000000)==(7,7,5000,1)
output=[]
for r,base in zip(rows,detail,strict=True):
    assert r['PGID']==base['PGID']
    added=r['years']
    left=base['remaining_candidate']
    oid=r['otc_id']
    # LaPorta has two active records. The schedule still shows only the rookie year.
    if oid==10858 and added==4 and base['signed']==2026:
        left=5
    if left<=added: continue
    d=next(x for x in by_id[oid] if x['team']==r['source_team'] and x['years']==added and x['year_signed']==base['signed'] and x['is_active'])
    prior=[h for h in d['contract_history'] or [] if h['year_signed'] and h['year_signed']<base['signed'] and h['yrs'] and h['apy']]
    old=max(prior,key=lambda h:h['year_signed'],default=None)
    remaining=left-added
    notes=[]
    if old:
        annual=usd(old['apy'])
        original=max(old['yrs'],remaining)
        if old['yrs']<remaining or old['year_signed']+old['yrs']!=2026+remaining:
            notes.append('check prior dates')
    else:
        annual=next((usd(s['cash_paid']) for s in d['season_history'] or [] if s['year']=='2026' and s['team']==r['team'] and s['cash_paid']),None)
        original=remaining
        notes.append('no prior APY, cash proxy')
    if not annual: raise ValueError(r['name'])
    n,yl,pay,excess=combine(original,remaining,added,annual)
    if excess: notes.append('season beyond seven slots')
    total=pay*n
    if annual<r['minimum_usd']: notes.append('below experience minimum')
    # Retain the existing bonus only if it fits the revised total.
    bonus=units(r['bonus_usd'])
    basis=r['bonus_basis']
    if bonus>total and old:
        start=[s for s in d['season_history'] or [] if s['year']==str(old['year_signed']) and s['prorated_bonus'] is not None]
        if len(start)==1:
            bonus=units(usd(start[0]['prorated_bonus']*min(original,5)))
            basis='prior deal proration estimate'
    if bonus>total or bonus>8191 or total>65535:
        notes.append('review amount')
        bonus=None
    if bonus is not None:
        fields=dict(PCON=n,PCYL=yl,PTSA=total,PSBO=bonus,PVCO=n,PVTS=total,PVSB=bonus)
        check_fields(rt,fields)
        b=split(bonus,n)
        a=[pay-x if i<n else 0 for i,x in enumerate(b)]
        assert min(a)>=0 and sum(a+b)==total and sum(b)==bonus
        for j in range(n-yl,n):
            assert a[j]+b[j]==pay
            check_fields(ft,dict(fields,PCYL=n-j,PCSA=pay,**{f'PSA{k}':a[k] for k in range(7)},**{f'PSB{k}':b[k] for k in range(7)}))
    output.append(dict(PGID=r['PGID'],team=r['team'],name=r['name'],prior_years=original,prior_left=remaining,
        added=added,extension_apy=r['annual_usd'],current_rate=annual,PCON=n,PCYL=yl,PCSA=pay,PTSA=total,PSBO=bonus,
        annual_usd=pay*10000,total_usd=total*10000,bonus_basis=basis,last_season=2025+yl,
        unrepresented_years=excess,review=', '.join(notes),source=r['source']))
with (out/'extensions.csv').open('w',newline='',encoding='utf-8-sig') as f:
    w=csv.DictWriter(f,fieldnames=output[0])
    w.writeheader()
    w.writerows(output)
print(len(output),Counter(r['review'] for r in output))
print([(r['name'],r['current_rate'],r['PCON'],r['PCYL']) for r in output if 'no prior' in r['review'] or 'amount' in r['review'] or r['unrepresented_years']])

changes={r['PGID']:r for r in output}
model=[]
for r in detail:
    ext=changes.get(r['PGID'])
    model.append(dict(PGID=r['PGID'],team=r['team'],name=r['name'],extension=bool(ext),
        years=ext['PCON'] if ext else r['deal_years'],remaining=ext['PCYL'] if ext else r['remaining_candidate'],
        annual_usd=ext['annual_usd'] if ext else r['annual_usd'],total_usd=ext['total_usd'] if ext else r['total_usd'],
        bonus_usd=(ext['PSBO']*10000 if ext['PSBO'] is not None else '') if ext else r['bonus_usd'],
        bonus_basis=ext['bonus_basis'] if ext else r['bonus_basis'],review=ext['review'] if ext else r['review']))
assert all(1<=m['remaining']<=m['years']<=7 for m in model)
with (out/'combined_contracts.csv').open('w',newline='',encoding='utf-8-sig') as f:
    w=csv.DictWriter(f,fieldnames=model[0])
    w.writeheader()
    w.writerows(model)
