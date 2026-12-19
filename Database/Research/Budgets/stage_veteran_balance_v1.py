"""Prepare or activate the reversible, test-only veteran salary experiment."""
import argparse
import csv
from decimal import Decimal as D, ROUND_HALF_UP, ROUND_CEILING
from hashlib import sha256
import json
from pathlib import Path
import os
import subprocess
import sys

REPO = Path(__file__).resolve().parents[3]
ROOT = REPO.parent
GAME = ROOT / 'MaddenNext27'
TEMPLATE = GAME / 'data0/DB_TEMPLATES.dat'
SAVES = GAME / 'Saves/Saved'
SEED = ROOT / 'FranchiseSim/Run-20261218-104021-9377/ReSign2026.fra'
PROBE = SAVES / 'PayTestBase.fra'
OUT = REPO / 'Franchise/Budgets/Local/VeteranBalanceV1'
BENCH = REPO / 'Franchise/Budgets/Research/NFL Contract Benchmarks'
sys.dont_write_bytecode = True
sys.path.insert(0, str(REPO / 'Rosters'))
from build_roster import archive, archive_layout, member, records, unpack
from db_reader import crc
from stage_miami_cap_probe import edit_table
from stage_opening_demand_calibration import GROUPS

PINS = {
    TEMPLATE: 'c57ff72d77f6fdeef36589aa3bbea93a6d92b7ac55907a4db57bd3155c8f52b8',
    GAME/'Gameplay.dll': '628bd13f669a8537595fef5b2c0098bde39e7ad866deab406b8dd184e5dd7e28',
    GAME/'mainapp.exe': 'd809321038aefa0e0ceba439475820293f5dc17a5096a52d4f0e5dd4f133cfeb',
    SEED: '6f2df8f67d8052b589ac33879afb3625b55af3c15b51b39131ceb1eb062081a9',
    PROBE: '9cdcd1271e30082f63b31cbbed4fb01e114a9327434bba33ae535a236da984f6',
}
BASE_CAP = 301_200_000
CEILING = 90_000_000
ROLE = ('rotation_usage', 'established_usage', 'premium_extension_pay_rank')
KEYS = {(g,t) for g in range(17) for t in range(10)}
WIDTHS = {'PTSA':18,'PSBO':17,'PCSA':17, **{f'PSA{i}':16 for i in range(7)}, **{f'PSB{i}':15 for i in range(7)}}

def require(ok,msg):
    if not ok: raise ValueError(msg)

def digest(b): return sha256(b).hexdigest()
def quant(n, mode=ROUND_HALF_UP): return int((D(n)/10000).to_integral_value(rounding=mode))*10000
def inputs(p):
    with p.open(encoding='utf-8-sig',newline='') as f: return list(csv.DictReader(f))
def pinned(p):
    d=p.read_bytes();require(digest(d)==PINS[p],f'Input changed: {p.name}');return d

V = {(z['position'],z['role']):(D(z['target_apy_cap_pct'])/100,int(z['n']))
     for z in inputs(BENCH/'VeteranBands.csv') if z['target_apy_cap_pct']}
otrow = next(z for z in inputs(BENCH/'Veteran Follow-up/VeteranCohorts.csv')
             if (z['position'],z['cohort'],z['role'],z['scope'])==('OT','first_same_club','established_usage','overlapping_tackle_pool'))
OT = D(otrow['median_apy_cap_pct'])/100, int(otrow['n'])
SINGLE = {0:'QB',1:'RB',3:'WR',4:'TE',7:'C',8:'ED',9:'IDL',11:'LB',12:'CB',13:'S',14:'S'}
def pool(names,role):
    rows=[V[p,role] for p in names]
    return (sum(v*n for v,n in rows)/sum(n for v,n in rows),sum(n for v,n in rows))
def target(g):
    if g in SINGLE:
        p=SINGLE[g]
        return p, [V[p,k] for k in ROLE], None
    if g==2:
        lo,mid=[V['TE',k] for k in ROLE[:2]]
        return 'TE proxy',[lo,((lo[0]+mid[0])/2,0),mid],D('.75')
    if g==5: return 'LT/RT + pooled OT premium',[pool(('LT','RT'),k) for k in ROLE[:2]]+[OT],None
    if g==6: return 'LG/RG + sparse LG premium',[pool(('LG','RG'),k) for k in ROLE[:2]]+[V['LG',ROLE[2]]],None
    if g==10:
        return '50% LB / 50% ED', [((V['LB',k][0]+V['ED',k][0])/2,0) for k in ROLE],D('.75')
    raise ValueError(g)

def calc(d,cap,scope):
    orig=records(d,'SADP')
    m={(a['PDRP'],a['SRRI']):a for a in orig}
    require(len(orig)==170 and m.keys()==KEYS,'Unexpected salary grid')
    deltas={};report=[]
    for g in range(17):
        if g<15:
            source, (lo,mid,upper), override=target(g)
            n=upper[1]
            weight=override if override is not None else D(1 if n>=8 else '.75' if n>=5 else '.50' if n>=3 else '0')
            highrow=m[g,9]
            stock=highrow['SIDO']+highrow['SBID']
            upper_raw=max(D(cap)*mid[0],D(cap)*upper[0]*weight+(1-weight)*stock)
            aims=[D(cap)*lo[0],D(cap)*mid[0]]
            aims += [aims[1]+(upper_raw-aims[1])*i/3 for i in (1,2)]+[upper_raw]
        prev=None
        for t in range(10):
            a=m[g,t]; b={}
            why='specialist stock' if g>=15 else 'lower tier stock'
            aim=''; clamp=''
            if g<15 and t>=5:
                aim=aims[t-5]
                raw=quant(aim-a['SBID'])
                seq_required=prev if prev is not None else a['SMID']+a['SBID']
                sido=max(a['SMID'],raw,quant(seq_required-a['SBID'],ROUND_CEILING))
                effective=sido+a['SBID']
                capmax=max(a['SMAD'],sido,quant(D(effective)*D('1.15'),ROUND_CEILING))
                require(capmax<=ceiling(cap),'Row maximum exceeds branch ceiling')
                b={k:v for k,v in {'SIDO':sido,'SMAD':capmax}.items() if a[k]!=v}
                if b:deltas[g,t]=b
                why=source
                clamp='floor or adjacent-tier continuity' if sido>raw else ''
            row=a|b
            actual=row['SIDO']+row['SBID']
            report.append(dict(scope=scope,PDRP=g,group=GROUPS[g][0],SRRI=t,source=why,
                role_evidence=(('rotation:'+str(lo[1])) if t==5 else ('established:'+str(mid[1])) if t==6 else ('premium:'+str(n))) if aim!='' else '',
                premium_weight=str(weight) if aim!='' else '',target_all_in_apy=int(aim) if aim!='' else '',
                cap=cap,new_all_in_apy=actual,previous_delta='' if prev is None else actual-prev,adjustment=clamp,
                **{p+k:x[k] for p,x in (('old_',a),('new_',row)) for k in ('SIDO','SBID','SMID','SMAD')}))
            prev=actual
    return deltas,report

def patch(d,table,rule):
    t=unpack(d)[table]; old=records(d,table); edits=[rule(x) for x in old]
    masks={}
    for i,edit in enumerate(edits):
        start=t.start+40+16*len(t.fields)+i*t.size
        for k in edit:
            typ,off,w=t.fields[k];require(typ==3,'Unexpected writable type')
            for bit in range(off,off+w):
                j=start+bit//8;masks[j]=masks.get(j,0)|(1<<(bit%8))
    masks.update({j:255 for j in range(t.end,t.end+4)})
    new=edit_table(d,table,rule)
    require(len(d)==len(new) and all(not ((a^b)&~masks.get(i,0)) for i,(a,b) in enumerate(zip(d,new)) if a!=b),f'Unintended bits in {table}')
    require(records(new,table)==[x|e for x,e in zip(old,edits,strict=True)],f'Decode mismatch {table}')
    require(int.from_bytes(new[t.end:t.end+4],'little')==crc(new[t.start+40:t.end]),f'CRC mismatch {table}')
    return new

def ceiling(cap): return int((D(cap)*CEILING/BASE_CAP).to_integral_value(rounding=ROUND_HALF_UP))
def branches(d,cap,role):
    slri=records(d,'SLRI')
    require(len(slri)==1 and slri[0]['SCAD']==cap,'Unexpected league cap')
    ctrl=patch(d,'SLRI',lambda a:{'SMAD':ceiling(cap)})
    edits,rows=calc(d,cap,role)
    tune=patch(ctrl,'SADP',lambda a:edits.get((a['PDRP'],a['SRRI']),{}))
    return ctrl,tune,rows

def write(p,b):
    with p.open('xb') as f:f.write(b)
    require(p.read_bytes()==b,f'Disk mismatch {p.name}')

def prepare():
    require(not OUT.exists(),'Output already exists; never overwrite an experiment')
    b=pinned(TEMPLATE);s=pinned(SEED);x=pinned(PROBE)
    for p in (GAME/'Gameplay.dll',GAME/'mainapp.exe'):pinned(p)
    y=records(member(b,9),'SAYR')
    require(len(y)==30 and all((a['SCIP'],a['SLIP'])==(8,8) for a in y),'Inflation differs')
    for d in (member(b,3),s,x):
        t=unpack(d)
        require(t['PLAY'].size==144 and all(t['PLAY'].fields[k][2]==w for k,w in WIDTHS.items()),'Wide contract schema differs')
        for name,fs in {'FAPL':{'PESA':18,'PTSA':18,'PEBO':17,'PSBO':17},'SIOF':{'PTSA':18,'PSBO':17}}.items():
            require(all(t[name].fields[k][2]==w for k,w in fs.items()),f'Wide {name} schema differs')
    for d in (s,x):
        require(records(d,'MOIN')[0]['MCSA']==16 and not records(d,'FAPL') and not records(d,'SIOF'),'Seed not pre-quote')
    a3,b3,rows=branches(member(b,3),BASE_CAP,'opening_template')
    a6,b6,_=branches(member(b,6),BASE_CAP,'mirror_template')
    ctempl=archive(b,{3:a3,6:a6});ttempl=archive(b,{3:b3,6:b6})
    cnt=len(archive_layout(b)[1])
    require(all(member(v,i)==e for v,expected in ((ctempl,{3:a3,6:a6}),(ttempl,{3:b3,6:b6}))
                for i in range(cnt) for e in (expected.get(i,member(b,i)),)),'Archive member differs')
    c,t,seedrows=branches(s,325_295_968,'2027_seed')
    probe_rows=records(x,'PLAY')
    mills=[a for a in probe_rows if a['PGID']==1644 and a['TGID']==29 and a['PPOS']==0 and a['PCYL']==0]
    require(len(mills)==1,'Probe QB not eligible')
    xp=patch(x,'PLAY',lambda a:{'POVR':98} if a['PGID']==1644 else {})
    xc,xt,_=branches(xp,325_295_968,'2027_probe')
    items={'18_VetControl.fra':c,'19_VetTune.fra':t,'20_VetProbeC.fra':xc,'21_VetProbeT.fra':xt}
    require(not any((SAVES/n).exists() for n in items),'Test save name already exists')
    files={'Original-DB_TEMPLATES.dat':b,'Control-DB_TEMPLATES.dat':ctempl,'Tuned-DB_TEMPLATES.dat':ttempl}
    OUT.mkdir(parents=True,exist_ok=False)
    for name,d in files.items():write(OUT/name,d)
    for name,d in items.items():write(SAVES/name,d)
    for name,rr in (('VeteranCandidateBands.csv',rows),('VeteranSeedBands2027.csv',seedrows)):
        with (OUT/name).open('x',encoding='utf-8',newline='') as f:
            w=csv.DictWriter(f,list(rr[0]));w.writeheader();w.writerows(rr)
    capdata=inputs(BENCH/'CapProjection.csv')
    require(len(capdata)==30,'Missing horizon')
    horizon=[]
    for i,row in enumerate(capdata):
        year=2026+i
        factor=D('1.08')**i
        apy=D(BASE_CAP)*factor*V['QB',ROLE[2]][0]
        horizon.append(dict(year=year,premium_qb_apy=round(apy),four=round(4*apy),five=round(5*apy),
          four_crosses_signed_dollars=4*apy>2**31-1,five_exceeds_packed_total=5*apy>2_621_430_000,
          ceiling=round(CEILING*factor),ceiling_7yr_total=round(CEILING*factor*7)))
    with (OUT/'StorageHorizon.csv').open('x',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,list(horizon[0]));w.writeheader();w.writerows(horizon)
    receipt=dict(inputs={str(k.relative_to(ROOT)):v for k,v in PINS.items()},
      artifacts={n:digest(d) for n,d in (files|items).items()},opening_cap=BASE_CAP,opening_ceiling=CEILING,
      seed_cap=325295968,seed_ceiling=ceiling(325295968),
      modified_opening_rows=sum(any(a['old_'+k]!=a['new_'+k] for k in ('SIDO','SMAD')) for a in rows),
      pending=['live elite/starter/depth and rookie isolation','matched three seasons','late storage/consumer safety'])
    write(OUT/'RunReceipt.json',(json.dumps(receipt,indent=2)+'\n').encode())
    print(json.dumps(receipt,indent=2))

def activate(which):
    receipt=json.loads((OUT/'RunReceipt.json').read_text(encoding='utf-8'))
    pins=receipt['artifacts']
    for p in (GAME/'Gameplay.dll',GAME/'mainapp.exe'):pinned(p)
    for name in ('mainapp','Madden05'):
        result=subprocess.run(['tasklist','/FI',f'IMAGENAME eq {name}.exe','/FO','CSV','/NH'],check=True,capture_output=True,text=True,errors='replace')
        require(f'"{name.lower()}.exe"' not in result.stdout.lower(),'Close Madden before changing the template')
    variant, suffix = (which[:-1], True) if which.endswith('6') else (which, False)
    dst=variant+'-DB_TEMPLATES.dat'; src=(OUT/dst).read_bytes()
    require(digest(src)==pins[dst],'Trial payload changed')
    before=TEMPLATE.read_bytes()
    def with_six(blob):
        sys.path.insert(0,str(REPO/'Database/Tools'))
        from table_codec import import_csv
        data=member(blob,9)
        require([(r['SEYR'],r['SCIP'],r['SLIP']) for r in records(data,'SAYR')]==[(i,8,8) for i in range(30)],'Trial growth baseline changed')
        raw=(REPO/'Database/TEMPLATES.SAYR.csv').read_text(encoding='utf-8-sig')
        out, changes=import_csv(blob,9,'SAYR',raw)
        require(len(changes)==60 and {c.column for c in changes}=={'SCIP','SLIP'},'Unexpected growth edit')
        require(archive_layout(out)==archive_layout(blob) and all(member(blob,i)==member(out,i) for i in range(len(archive_layout(blob)[1])) if i!=9),'Unexpected archive changes')
        require([(r['SEYR'],r['SCIP'],r['SLIP']) for r in records(member(out,9),'SAYR')]==[(i,6,6) for i in range(30)],'6% growth readback failed')
        return out
    allowed=set()
    for name in ('Original','Control','Tuned'):
        file=name+'-DB_TEMPLATES.dat'
        blob=(OUT/file).read_bytes()
        require(digest(blob)==pins[file],'Trial payload changed')
        allowed.update((pins[file],digest(with_six(blob))))
    if suffix: src=with_six(src)
    require(digest(before) in allowed,'Live template changed outside this experiment')
    if before!=src:
        pending=TEMPLATE.with_name('DB_TEMPLATES.veteran-v1.pending')
        write(pending,src)
        require(TEMPLATE.read_bytes()==before,'Concurrent live template change')
        os.replace(pending,TEMPLATE)
    require(TEMPLATE.read_bytes()==src,'Live template readback mismatch')
    print('Active test template:',which,digest(src))

if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('operation',choices=('prepare','Original','Control','Tuned','Original6','Control6','Tuned6'))
    operation=a.parse_args().operation
    if operation=='prepare':prepare()
    else:activate(operation)
