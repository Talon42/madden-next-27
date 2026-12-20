"""Specialist quick-sim fixture. No edits to installed assets or the source save."""
import sys, json, csv, io
from pathlib import Path
from collections import Counter
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
for f in ('Rosters',):sys.path.insert(0,str(ROOT/f))
from derived import overall
from pathlib import Path as _HelperPath
sys.path.insert(0, str(_HelperPath(__file__).resolve().parent))
import save_probe_helpers as _probe
a=vars(_probe)
r,need=a['records'],a['require']
p=a['SAVES']; seed=p/'SimTest.fra'; dest=p/'6_KPTraits.fra'; b=seed.read_bytes()
need(a['digest'](b)=='7e353d0dc4c49d7f80df83749da9438b22ba3e59b453515269f9033da01b81bd','Seed differs')
se=r(b,'SEAI')[0]; need((se['SEWN'],se['SEWT'],se['SEST'])==(0,25,0),'Expected Week 1')
teams={x['TGID']:x for x in r(b,'TEAM') if x['TGID'] in range(32)}
players=r(b,'PLAY'); specialists={(x['TGID'],x['PPOS']):x for x in players if x['TGID'] in teams and x['PPOS'] in (19,20)}
need(len(specialists)==64 and sum(x['TGID'] in teams and x['PPOS'] in (19,20) for x in players)==64,'Unexpected specialist count')
depth=r(b,'DCHT'); need(all(any(x['TGID']==t and x['PPOS']==pos and x['ddep']==0 and x['PGID']==specialists[t,pos]['PGID'] for x in depth) for t,pos in specialists),'Unexpected specialist starter')
sched=[x for x in r(b,'SCHD') if x['SEWT']==25]
need(len(sched)==272 and all(x['GSTA']==1 for x in sched),'Need 272 unplayed regular games')
opp={t:[] for t in teams}
for x in sched:opp[x['GHTG']].append(x['GATG']);opp[x['GATG']].append(x['GHTG'])
need(all(len(v)==17 for v in opp.values()),'Schedule issue')
arms=(('Control',None,None),('Accuracy low','PKAC',72),('Accuracy high','PKAC',98),('Power low','PKPR',78),('Power high','PKPR',99),('Awareness low','PAWR',50),('Awareness high','PAWR',95))
rng=np.random.default_rng(20261219)
prior={}
rows=[]; updates={}
for pos in (19,20):
    order=sorted(teams,key=lambda t:(specialists[t,pos]['POVR'],t))
    data=np.array([[specialists[t,pos][g] for g in ('POVR','PKAC','PKPR','PAWR')]+[teams[t][g] for g in ('TROF','TRDE')]+[np.mean([teams[o]['TROF'] for o in opp[t]]),np.mean([teams[o]['TRDE'] for o in opp[t]])] for t in order],dtype=float)
    z=(data-data.mean(axis=0))/np.where(data.std(0)==0,1,data.std(0))
    weights=np.array([1.5,1.5,1.5,1.5,1,1,.7,.7])
    if prior:
        z=np.column_stack([z,np.array([[prior[t]==k for k in range(7)] for t in order],dtype=float)-np.array([.25]+[.125]*6)])
        weights=np.r_[weights,[1]*7]
    best=None
    for batch in range(20):
        draws=rng.random((1024,4,8)).argsort(axis=2)
        assigns=np.array([0,0,1,2,3,4,5,6])[draws].reshape(-1,32)
        score=np.zeros(len(assigns))
        for j in range(7):
            means=(assigns==j).astype(float)@z/(8 if j==0 else 4)
            score+=means**2@weights
        idx=score.argmin()
        if best is None or score[idx]<best[0]:best=(score[idx],assigns[idx].copy())
    assign=dict(zip(order,map(int,best[1])))
    need(Counter(assign.values())=={0:8,**{g:4 for g in range(1,7)}},'Allocation issue')
    if pos==19:prior=assign
    for t in order:
        arm,field,value=arms[assign[t]]; x=specialists[t,pos]
        edit={} if field is None else {field:value}
        if field is not None:edit['POVR']=overall(pos,x|edit)
        updates[x['PGID']]={k:v for k,v in edit.items() if x[k]!=v}
        row={'position':'K' if pos==19 else 'P','team':teams[t]['TSNA'],'tgid':t,'pgid':x['PGID'],'name':x['PFNA']+' '+x['PLNA'],'arm':arm}
        for k in ('PKAC','PKPR','PAWR','POVR'):row[k+'_before']=x[k];row[k+'_test']=edit.get(k,x[k])
        rows.append(row)
new=a['patch'](b,'PLAY',lambda x:updates.get(x['PGID'],{}))
need(r(new,'PLAY')==[x|updates.get(x['PGID'],{}) for x in players],'Unexpected decoded change')
changed=a['unpack'](b); footer=changed['PLAY'].end
for name,t in changed.items():
    if name=='PLAY':continue
    start=t.start+4*(footer==t.start)
    need(new[start:t.end+4]==b[start:t.end+4],f'Unrelated table drift {name}')
receipt=dict(seed=seed.name,input_sha256=a['digest'](b),save=dest.name,sha256=a['digest'](new),method='Four blocks of eight per position; balance pre-test ratings, team strength, schedule strength; cross-position covariates for P. Each arm changes one rating and recomputes estimated OVR. Eight controls remain unchanged. Monitor cross-position backup usage and actual end ratings.',teams=rows)
print('Fixture',receipt['sha256'],'edited',sum(bool(v) for v in updates.values()))
for pos in ('K','P'):
    for arm,_,_ in arms:
        rr=[x for x in rows if x['position']==pos and x['arm']==arm]
        print(pos,arm,len(rr),[round(np.mean([x[k] for x in rr]),1) for k in ('PKAC_test','PKPR_test','PAWR_test','POVR_test')],','.join(x['team'] for x in rr))
if '--apply' in sys.argv:
    folder=ROOT/'Rosters/Working Data/AwarenessQuickSim'
    buf=io.StringIO(newline='');w=csv.DictWriter(buf,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    outputs={folder/'SpecialistTraits.json':(json.dumps(receipt,indent=2)+'\n').encode(),folder/'SpecialistTraits.csv':buf.getvalue().encode(),dest:new}
    need(not any(z.exists() for z in outputs),'Output collision')
    need(seed.read_bytes()==b,'Seed changed')
    for path,val in outputs.items():a['write'](path,val)
