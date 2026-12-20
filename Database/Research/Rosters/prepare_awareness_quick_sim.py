
"""Create pinned one-field Madden quick-sim fixtures from a Week 1 save."""
import argparse, csv, json, sys
from collections import Counter
from pathlib import Path
from hashlib import sha256
ROOT=Path(__file__).resolve().parents[3]

from pathlib import Path as _HelperPath
sys.path.insert(0, str(_HelperPath(__file__).resolve().parent))
import save_probe_helpers as _probe
a=vars(_probe)
r=a['records']; unpack=a['unpack']; save=a['SAVES']; need=a['require']
OUT=ROOT/'Rosters/Working Data/AwarenessQuickSim'
parser=argparse.ArgumentParser()
parser.add_argument('seed',nargs='?',default='SimTestReg')
parser.add_argument('--field',choices=('PAWR','PTHP','PTHA'),default='PAWR')
parser.add_argument('--pgid',type=int,default=306) # Baker Mayfield, confirmed in SimTest
parser.add_argument('--apply',action='store_true')
ns=parser.parse_args()
need(Path(ns.seed).name==ns.seed and '.' not in ns.seed,'Supply only the in-game save name')
seed=save/(ns.seed+'.fra')
b=seed.read_bytes(); h=sha256(b).hexdigest()
m=r(b,'MOIN')[0]; se=r(b,'SEAI')[0]; p=r(b,'PLAY'); tr=r(b,'TEAM')
q=[x for x in p if x['PGID']==ns.pgid and x['PPOS']==0 and 0<=x['TGID']<32]
need(len(q)==1 and sum(x['PGID']==ns.pgid for x in p)==1,'Target identity missing or ambiguous')
q=q[0]; team=next(x for x in tr if x['TGID']==q['TGID'])
need(ns.pgid!=306 or (q['POID'],q['PFNA'],q['PLNA'],team['TSNA'])==(1504,'Baker','Mayfield','TB'),'Baker identity drift')
dch=[x for x in r(b,'DCHT') if x['TGID']==q['TGID'] and x['PPOS']==0 and x['ddep']==0]
need(len(dch)==1 and dch[0]['PGID']==q['PGID'],'QB not the starter; choose a healthy QB1')
need(not any(x.get('PGID')==q['PGID'] for x in r(b,'INJY')),'QB has a tracked injury')
sched=r(b,'SCHD')
need(m['MCSA']==9 and se['SEWN']==0 and se['SEWT']==25 and se['SEST']==0,'Seed is not at regular-season Week 1')
need(len(sched)>=272 and Counter(x['GSTA'] for x in sched)[1]==273,'Schedule does not match documented unplayed Week 1')
need(not any(x['PGID']==q['PGID'] and x['SEYR']==se['SEYR'] and x['saat'] for x in r(b,'PSOF')),'QB already has season pass attempts')
layout=unpack(b); footer=layout['PLAY'].end
prefix={'PAWR':'AWR','PTHP':'THP','PTHA':'THA'}[ns.field]
levels={'PAWR':(50,70,90),'PTHP':(65,80,95),'PTHA':(65,80,95)}[ns.field]
outputs={}; changed={}
def identity(x):return tuple(x[k] for k in ['PGID','POID','TGID','PFNA','PLNA','PPOS'])
for i,value in enumerate(levels,1):
    out=a['patch'](b,'PLAY',lambda x:{ns.field:value} if identity(x)==identity(q) else {})
    pp=r(out,'PLAY')
    need(pp==[x|{ns.field:value} if identity(x)==identity(q) else x for x in p],'Unexpected decoded fields changed')
    for name,t in layout.items():
        start=t.start+4*(t.start==footer)
        need(name=='PLAY' or b[start:t.end+4]==out[start:t.end+4],f'Unrelated table changed: {name}')
    path=save/f'{i}_{prefix}{value}.fra'
    outputs[path]=out;changed[path.name]=sha256(out).hexdigest()
receipt=dict(seed=seed.name,seed_sha256=h,field=ns.field,levels=levels,player=identity(q),
    fixed={k:q[k] for k in ('POVR','PTHA','PTHP','PAWR','PTEN','PIMP','PSPD','PACC')},team=team['TSNA'],
    phase=m['MCSA'],season=se['SEYR'],schedule_status=dict(Counter(x['GSTA'] for x in sched)),outputs=changed)
print(json.dumps(receipt,indent=2))
if ns.apply:
    fp=OUT/(prefix+'-Fixture.json')
    need(not any(x.exists() for x in (*outputs,fp)),'Output name collision')
    need(seed.read_bytes()==b,'Seed changed during preparation')
    OUT.mkdir(parents=True,exist_ok=True)
    for path,out in outputs.items(): a['write'](path,out)
    a['write'](fp,(json.dumps(receipt,indent=2)+'\n').encode())
