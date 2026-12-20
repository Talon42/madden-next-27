"""Read-only 2026 payroll and contract field tests. No game files written."""
from salary_scenario import *
from build_roster import encode, unpack, records
from statistics import mean
CAP=301200000
save=(HERE.parent/'Franchise/Schedule/Research Inputs/ScheduleOTIWSB.fra').read_bytes()
if digest(save) != 'bc4b5d490df3faf61539c65b50eee1c11ac8f14dc8b1de8134cc288169ac4a09':
    raise ValueError('Frozen salary-study save changed')
stock=defaultdict(list)
with (HERE/'Working Data/Stock/NFL.csv').open(encoding='utf-8-sig') as f:
    for s in csv.DictReader(f):
        stock[int(s['TGID'])-1,s['PFNA'],s['PLNA']].append(s)
audit=Counter()
for p in records(save,'PLAY'):
    if p['TGID']>=32: continue
    audit['players']+=1
    match=stock[p['TGID'],p['PFNA'],p['PLNA']]
    if len(match)==1:
        audit['matched']+=1
        for k in ['PCYL','PCON','PTSA','PSBO']:
            audit[k]+=int(match[0][k])==p[k]
    n=p['PCON']
    i=n-p['PCYL']
    assert 0<=i<n<=7
    a=[p[f'PSA{j}'] for j in range(7)]
    b=[p[f'PSB{j}'] for j in range(7)]
    audit['charge']+=a[i]+b[i]==p['PCSA']
    audit['total']+=sum(a+b)==p['PTSA']
    audit['bonus']+=sum(b)==p['PSBO']
    audit['nonflat']+=len(set(a[:n]))>1
print(audit)
def check_fields(table,values):
    raw=int.from_bytes(encode(table,{k:values.get(k,'' if t==0 else 0) for k,(t,_,_) in table.fields.items()}),'little')
    for k,v in values.items():
        _,bit,width=table.fields[k]
        assert raw>>bit & ((1<<width)-1)==v
rt=unpack(db)['PLAY']
ft=unpack(save)['PLAY']
def units(x): return (x+5000)//10000
def split(x,n): return [x//n+int(i<x%n) for i in range(n)]+[0]*(7-n)
detail=[]
for r in rows:
    n=r['years']
    oid=r['otc_id']
    d=next((d for d in by_id[oid] if d['team']==r['source_team'] and d['years']==n and usd(d['apy'] or d['value']/n)==r['annual_usd'] and d['is_active']==(r['method']!='historical 2026')),None)
    assert bool(d)==bool(oid)
    signed=d['year_signed'] if d else 2026
    total=usd(d['value']) if d and d['value'] else n*r['annual_usd']
    schedule=defaultdict(list)
    for s in (d or {}).get('season_history') or []:
        if str(s['year']).isdigit() and s['team']==r['team']:
            schedule[int(s['year'])].append(s)
    count=0
    while len(schedule[2026+count])==1 and (schedule[2026+count][0]['cash_paid'] or 0)>0:
        count+=1
    term=signed+n-2026
    left=count or max(1,term)
    reason='schedule' if count else 'signed year estimate' if term>0 else 'expired estimate'
    if not d: reason='minimum'
    issues=[]
    if left>n: issues.append('longer than deal')
    if count and count!=term: issues.append('dates differ')
    if not count and d: issues.append('check expiry')
    if n>7 or left>7: issues.append('slot overflow')
    charge=usd(schedule[2026][0]['cap_number']) if len(schedule[2026])==1 else None
    if not count or charge is None or not charge or charge<=0 or not d or r['method']=='historical 2026':
        charge=None
    t,b=units(total),units(r['bonus_usd'])
    if t>65535 or b>8191 or t<b: issues.append('amount overflow')
    valid=1<=left<=n<=7 and b<=8191 and b<=t<=65535
    test=''
    if valid:
        fields=dict(PCON=n,PCYL=left,PTSA=t,PSBO=b,PVCO=n,PVTS=t,PVSB=b)
        check_fields(rt,fields)
        a=split(t-b,n)
        bonuses=split(b,n)
        i=n-left
        test=a[i]+bonuses[i]
        assert sum(a+bonuses)==t and sum(bonuses)==b and i+left==n
        check_fields(ft,dict(fields,PCSA=test,**{f'PSA{j}':a[j] for j in range(7)},**{f'PSB{j}':bonuses[j] for j in range(7)}))
    targets=[units(usd(schedule[y][0]['cap_number'] or 0)) for y in range(2026,2026+count)]
    delta=t-sum(targets)
    fit='missing schedule'
    if count and not valid:
        fit='term conflict'
    elif count and charge and min(targets)>0:
        if delta<0 or (n==left and delta!=0) or (n>left and delta<n-left):
            fit='total conflict'
        else:
            charges=split(delta,n-left)[:n-left]+targets if n>left else targets.copy()
            charges+=[0]*(7-n)
            # Synthetic proportional allocation tests arithmetic feasibility only.
            allocated=[x*b//t for x in charges]
            for j in sorted(range(n),key=lambda j:-(charges[j]*b%t))[:b-sum(allocated)]:
                allocated[j]+=1
            bases=[x-y for x,y in zip(charges,allocated)]
            assert sum(bases)+sum(allocated)==t and sum(allocated)==b and charges[n-left:n]==targets
            if max(charges)>16383:
                fit='charge overflow'
            else:
                for j in range(n-left,n):
                    check_fields(ft,dict(fields,PCYL=n-j,PCSA=charges[j],**{f'PSA{k}':bases[k] for k in range(7)},**{f'PSB{k}':allocated[k] for k in range(7)}))
                fit='arithmetic fit'
    detail.append(dict(PGID=r['PGID'],team=r['team'],name=r['name'],source=r['source'],method=r['method'],signed=signed,deal_years=n,
        remaining_candidate=left,expiry_basis=reason,last_season=2025+left,total_usd=total,bonus_usd=r['bonus_usd'],bonus_basis=r['bonus_basis'],
        annual_usd=r['annual_usd'],cap_2026=charge or '',modeled_charge=units(charge or r['annual_usd'])*10000,
        test_PCON=n if valid else '',test_PCYL=left if valid else '',test_PTSA=t if valid else '',test_PSBO=b if valid else '',
        flat_test_PCSA=test,fit=fit,remaining_charges_usd=sum(targets)*10000 if count else '',review=', '.join(issues)))
clubs=[]
for team in teams[1:]:
    teamrows=[r for r in detail if r['team']==team]
    annual=sum(r['annual_usd'] for r in teamrows)
    mixed=sum(r['modeled_charge'] for r in teamrows)
    clubs.append(dict(team=team,players=len(teamrows),apy_sum=annual,apy_room=CAP-annual,charge_estimate=mixed,
        room=CAP-mixed,cap_pct=round(100*mixed/CAP,2),apy_fallbacks=sum(not r['cap_2026'] for r in teamrows),
        expiring_candidates=sum(r['remaining_candidate']==1 for r in teamrows)))
clubs.sort(key=lambda r:r['room'])
for name,items in [('contract_test',detail),('payroll',clubs)]:
    with (out/(name+'.csv')).open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=items[0])
        w.writeheader()
        w.writerows(items)
for k in ['apy_sum','charge_estimate']:
    v=[r[k] for r in clubs]
    print(k,min(v),mean(v),max(v),sum(x>CAP for x in v),sum(abs(x-CAP)<=CAP*.1 for x in v))
print(Counter(r['expiry_basis'] for r in detail),Counter(r['review'] for r in detail),sum(bool(r['cap_2026']) for r in detail))
print(Counter(r['fit'] for r in detail))
print(clubs[0],clubs[-1])
