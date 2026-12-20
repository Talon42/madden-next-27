
"""One-season league QB passing-trait probe; no changes to the live roster."""
import csv, io, json, sys
from pathlib import Path
from collections import Counter
import numpy as np

ROOT=Path(__file__).resolve().parents[3]
for f in ('Rosters',):sys.path.insert(0,str(ROOT/f))
from ratings import BASE
from pathlib import Path as _HelperPath
sys.path.insert(0, str(_HelperPath(__file__).resolve().parent))
import save_probe_helpers as _probe
a=vars(_probe)
r,need,unpack=a['records'],a['require'],a['unpack']
p=a['SAVES']; seed=p/'SimTest.fra'; dest=p/'4_QBTraits.fra'; b=seed.read_bytes()
need(a['digest'](b)=='7e353d0dc4c49d7f80df83749da9438b22ba3e59b453515269f9033da01b81bd','Original SimTest changed')
m=r(b,'MOIN')[0]; se=r(b,'SEAI')[0]
need(m['MCSA']==9 and se['SEWN']==0 and se['SEWT']==25 and se['SEST']==0,'Expected regular season Week 1')
tm={x['TGID']:x for x in r(b,'TEAM') if x['TGID'] in range(32)}
players=r(b,'PLAY'); qb={x['PGID']:x for x in players if x['PPOS']==0 and x['TGID'] in tm}
needs=[x for x in r(b,'DCHT') if x['TGID'] in tm and x['PPOS']==0 and x['ddep']==0]
need(len(qb)==87 and sum(x['PPOS']==0 and x['TGID'] in tm for x in players)==len(qb),'Unexpected QB population or duplicate IDs')
need(len(needs)==len(tm)==32 and {x['TGID'] for x in needs}==tm.keys(),'Missing QB1 or team')
star={x['TGID']:qb[x['PGID']] for x in needs}
need(all(star[t]['TGID']==t for t in tm),'Invalid depth chart')
sched=[x for x in r(b,'SCHD') if x['SEWT']==25]
need(len(sched)==272 and all(x['GSTA']==1 for x in sched),'Regular games already played')
opp={t:[] for t in tm}
for x in sched:
    home,away=x['GHTG'],x['GATG']
    opp[home].append(away);opp[away].append(home)
need(all(len(x)==17 for x in opp.values()),'Expected 17 games per team')
arms=(('Control',None,0),('AWR Low','PAWR',-18),('AWR High','PAWR',18),('THP Low','PTHP',-12),('THP High','PTHP',12),('THA Low','PTHA',-12),('THA High','PTHA',12))
order=sorted(tm,key=lambda t:(star[t]['POVR'],tm[t]['TROF'],t))
cov_names=('POVR','PAWR','PTHA','PTHP','PSPD','PACC','TROF','TROL','TWRR','opponent_TRDB')
data=np.array([[star[t][g] for g in cov_names[:6]] + [tm[t][g] for g in cov_names[6:-1]] + [np.mean([tm[o]['TRDB'] for o in opp[t]])] for t in order],dtype=float)
std=data.std(axis=0)
z=(data-data.mean(axis=0))/np.where(std==0,1,std)
rng=np.random.default_rng(20261219)
best=None
for batch in range(20):
    draws=rng.random((1024,4,8)).argsort(axis=2)
    assigns=np.array([0,0,1,2,3,4,5,6])[draws].reshape((-1,32))
    score=np.zeros(len(assigns))
    weights=np.array([1.6,1.0,1.4,1.4,.65,.65,.8,.55,.55,.8])
    for g in range(7):
        means=(assigns==g).astype(float)@z/(8 if g==0 else 4)
        score+=(means**2@weights)
    i=score.argmin()
    if best is None or score[i]<best[0]:
        best=(score[i],assigns[i].copy())
assign=dict(zip(order,map(int,best[1])))
need(Counter(assign.values())=={0:8,**{g:4 for g in range(1,7)}},'Allocation must be 8/4/4/4/4/4/4')
fields=tuple(BASE)+('POVR','PTEN')
report=[]; updates={}
for t in order:
    j=assign[t]; arm,field,delta=arms[j]
    st=star[t]; expected={k:st[k] for k in fields}
    if field:expected[field]=max(0,min(99,expected[field]+delta))
    members=[x for x in qb.values() if x['TGID']==t]
    need(len(members)>=2,'Missing backup')
    for x in members:updates[x['PGID']]={k:v for k,v in expected.items() if x[k]!=v}
    report.append(dict(team=tm[t]['TSNA'],tgid=t,arm=arm,block=order.index(t)//8+1,starter=st['PFNA']+' '+st['PLNA'],qb_ids=';'.join(str(x['PGID']) for x in members),
       ovr=st['POVR'],awr_before=st['PAWR'],awr_test=expected['PAWR'],thp_before=st['PTHP'],thp_test=expected['PTHP'],tha_before=st['PTHA'],tha_test=expected['PTHA'],
       spd=st['PSPD'],acc=st['PACC'],offense=tm[t]['TROF']))
new=a['patch'](b,'PLAY',lambda x: updates.get(x['PGID'],{}) if x['PPOS']==0 and x['TGID'] in tm else {})
need(r(new,'PLAY')==[x|updates.get(x['PGID'],{}) if x['PPOS']==0 and x['TGID'] in tm else x for x in players],'Unexpected decoded edit')
changed=unpack(b);footer=changed['PLAY'].end
for name,t in changed.items():
    if name=='PLAY':continue
    ix=t.start+4*(footer==t.start)
    need(new[ix:t.end+4]==b[ix:t.end+4],f'Unrelated table drift: {name}')
receipt=dict(seed=seed.name,input_sha256=a['digest'](b),save=dest.name,sha256=a['digest'](new),qbs=len(qb),controls=8,
             method='Four QB1 OVR blocks, random search to balance pre-treatment traits and schedule strength within a single sim.',
             scope='87 rostered QB rows only. All base traits and stored OVR/PTEN copied from QB1 within each team, then change one experimental trait. Injuries, contracts, age, roster/depth and team state preserved.',teams=report)
print({k:v for k,v in receipt.items() if k not in ('teams',)})
for arm,_,_ in arms:
    rr=[row for row in report if row['arm']==arm]
    print(arm,[row['team'] for row in rr], [round(np.mean([row[k] for row in rr]),2) for k in ('ovr','awr_before','awr_test','thp_before','thp_test','tha_before','tha_test','spd','acc','offense')])
if '--apply' in sys.argv:
    folder=ROOT/'Rosters/Working Data/AwarenessQuickSim'
    buf=io.StringIO(newline='')
    w=csv.DictWriter(buf,fieldnames=list(report[0]));w.writeheader();w.writerows(report)
    outputs={folder/'LeagueQBTraits.json':(json.dumps(receipt,indent=2)+'\n').encode(),folder/'LeagueQBTraits.csv':buf.getvalue().encode(),dest:new}
    need(not any(z.exists() for z in outputs),'Existing output collision')
    need(seed.read_bytes()==b,'SimTest changed during prep')
    folder.mkdir(parents=True,exist_ok=True)
    for path,val in outputs.items():a['write'](path,val)
