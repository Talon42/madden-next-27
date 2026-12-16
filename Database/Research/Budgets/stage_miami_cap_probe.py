"""Isolated Miami 2026 cap/signing probe, not a league-wide cap patch."""
import csv
from hashlib import sha256
import json
from pathlib import Path
from struct import pack_into
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[2]/'Rosters'))
from build_roster import records,unpack
from db_reader import crc,directory,need
from stage_salaries import patch_db
from stage_team_ratings import update_team

ROOT=HERE.parents[2]/'Franchise/Budgets/Local'
BASE=ROOT/'CapSweep-2026'/'CapSweepFix.fra'
LEDGER=ROOT/'OpeningLedger-2026'/'OpeningLedger.csv'
PLAYERS=LEDGER.with_name('PlayerCharges.csv')
OUT=ROOT/'MiamiCapProbe-2026'
PINS={
    BASE:'77f87fe4c9be786acce84d6da773ff1386ce9a4230d680655b820d33d67f0742',
    LEDGER:'88f4d0f802911a732f7743bf90255a98a9c0807bf09fd4628898ac06a0f64c98',
    PLAYERS:'2794f4d4e64dc01a1b5e5d281927f5b74a16b133c4b6fbb9a8a61e9244721bba',
}
def sha(blob):return sha256(blob).hexdigest()

def read(path):
    with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))

def edit_table(data,table,match):
    t=unpack(data)[table]
    out=bytearray(data)
    start=t.start+40+16*len(t.fields)
    expected=[]
    for i,r in enumerate(records(data,table)):
        fields=match(r)
        expected.append(r|fields)
        addr=start+i*t.size
        word=int.from_bytes(out[addr:addr+t.size],'little')
        for key,val in fields.items():
            kind,off,w=t.fields[key]
            need(kind==3 and 0<=val<1<<w,'Bad value for '+key)
            mask=((1<<w)-1)<<off
            word=(word&~mask)|(val<<off)
        out[addr:addr+t.size]=word.to_bytes(t.size,'little')
    pack_into('<I',out,t.end,crc(out[t.start+40:t.end]))
    need(records(out,table)==expected,'Table readback differs: '+table)
    return bytes(out)

def run():
    need(not OUT.exists(),'Probe directory already exists')
    need(all(sha(p.read_bytes())==hx for p,hx in PINS.items()),'A pinned input changed')
    base=BASE.read_bytes()
    need(records(base,'SEAI')[0]['SEYR']==0 and records(base,'SLRI')[0]['SCAD']==301200000
         and records(base,'GOPT')[0]['OSCP']==1,'Opening cap/penalties baseline differs')
    led=next(r for r in read(LEDGER) if r['team']=='MIA')
    approved={int(r['pgid']):r for r in read(PLAYERS) if r['team']=='MIA'}
    src_players={p['PGID']:p for p in records(base,'PLAY')}
    src_teams=records(base,'TEAM')
    users=[r['TGID'] for r in records(base,'OWNR') if r['CFUC']]
    mia=next(t['TGID'] for t in src_teams if t['TSNA']=='MIA')
    need(users==[24] and mia==11 and {i for i,x in src_players.items() if x['TGID']==mia}==approved.keys(),
         'User owner, Miami team or club roster differs')
    edits={}
    for pid,r in approved.items():
        x=src_players[pid]
        n,left=x['PCON'],x['PCYL']
        slot=n-left
        old=x['PCSA']
        new=int(r['opening_charge_rounded_usd'])//10000
        need(r['name']==x['PFNA']+' '+x['PLNA'] and old*10000==int(r['native_charge_usd'])
             and 0<=slot<n<=7 and old==x[f'PSA{slot}']+x[f'PSB{slot}'],
             f'Player or installment differs: {pid}')
        if new==old: continue
        base_pay=new-x[f'PSB{slot}']
        remain=old-new
        move={}
        # Retain the signed headline when the difference fits in the already
        # elapsed slots. Never change a scheduled future charge or bonus.
        for i in range(slot):
            a,b=x[f'PSA{i}'],x[f'PSB{i}']
            delta=min(remain,16383-a-b) if remain>=0 else -min(-remain,a-1)
            if delta:move[f'PSA{i}']=a+delta
            remain-=delta
        total=x['PTSA']-remain
        need(0<base_pay<=new<=16383 and x['PSBO']<=total<=65535,f'Contract bit limit on {pid}')
        edits[pid]={'PCSA':new,'PTSA':total,f'PSA{slot}':base_pay}|move
    data=base
    for keys in {tuple(sorted(e)) for e in edits.values()}:
        data=patch_db(data,{i:e for i,e in edits.items() if tuple(sorted(e))==keys},set(keys))
    salaries=sum(p['PCSA'] for p in records(data,'PLAY') if p['TGID']==mia)
    dead=int(led['current_dead_money_usd'])//10000
    cap=int(led['adjusted_cap_usd'])
    combined=salaries+dead
    need((salaries,dead,combined,cap,cap-10000*combined)==(11171,19281,30452,308110000,3590000),
         'Miami totals did not reconcile')
    data=update_team(data,{mia:{'TMSA':combined,'TCP0':dead}})
    data=edit_table(data,'SLRI',lambda r:{'SCAD':cap})
    # Transfer only the verified owner and head-coach control settings;
    # leave other coaches, owner attributes, and every roster slot alone.
    flags='CFDA CFFA CFUC CFDP CFRP CFFR CFRR CFEX'.split()
    for table in ('OWNR','COCH'):
        heads={r['TGID']:r for r in records(data,table)
                if (table=='OWNR' or r['COPS']==0) and r['TGID'] in (mia,24)}
        need(set(heads)=={mia,24} and heads[24]['CFUC']==1 and heads[mia]['CFUC']==0,'Control baseline differs')
        def swap(r):
            if (table=='COCH' and r['COPS']!=0) or r['TGID'] not in heads:return {}
            other=heads[24 if r['TGID']==mia else mia]
            return {k:other[k] for k in flags}
        data=edit_table(data,table,swap)
    need([r['TGID'] for r in records(data,'OWNR') if r['CFUC']]==[mia] and
         [r['TGID'] for r in records(data,'COCH') if r['CFUC'] and r['COPS']==0]==[mia],
         'Miami is not the sole verified user team')
    old={n:base[s+4:e+4] for n,s,e in directory(base)[1]}
    new={n:data[s+4:e+4] for n,s,e in directory(data)[1]}
    need(old.keys()==new.keys() and {k for k in old if old[k]!=new[k]}=={'SLRI','PLAY','TEAM','OWNR','COCH'},
         'Changed an unrelated table')
    OUT.mkdir()
    (OUT/'MiamiCap26.fra').write_bytes(data)
    receipt=dict(hash=sha(data),user_team='Miami Dolphins',cap_limit_usd=cap,payroll_usd=salaries*10000,
        penalty_usd=dead*10000,combined_usd=combined*10000,room_usd=cap-10000*combined,
        contract_rows_changed=len(edits),probe_only='The save uses Miami’s cap globally to test Miami only; do not sim the league or use for a long franchise.')
    (OUT/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(receipt,indent=2))
if __name__=='__main__':run()
