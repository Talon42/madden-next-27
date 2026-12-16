"""Stage an isolated contract-demand pilot from the verified opening save."""
import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys
from statistics import median

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'Rosters'))
from build_roster import records,unpack
from db_reader import need,crc,u32
from stage_miami_cap_probe import edit_table

BASE='dc24aff74282e025b7839ca30f046fc5ee6193ed648ba160cdf88462955fdde9'
CEILING=65_000_000
# Candidate inputs, not promised generated asks. Tiers are native, not hard-coded OVR thresholds.
# Base anchor / bonus anchor / band maximum in $M; portable low-end rows stay untouched.
BANDS={
    0:('QB',(0,),[(3.8,.5,8),(9.6,2,17),(22,5,34),(35,8,48),(48,12,65)]),
    8:('DE',(10,11),[(2.5,.3,5),(5.6,.9,9),(10,2.6,17),(16,4.8,26),(25,7.5,40)]),
    11:('MLB',(14,),[(2.1,.25,4),(4.2,.7,8),(7.5,1.6,13),(10.8,2.8,18),(14,4.5,24)]),
}

def sha(data):
    return sha256(data).hexdigest()

def changed_row(row, safer_bonus=False):
    band=BANDS.get(row['PDRP'])
    if band is None or row['SRRI']<5:
        return {}
    base,bonus,maximum=(round(v*1_000_000) for v in band[2][row['SRRI']-5])
    if safer_bonus and row['PDRP']==0 and row['SRRI']>=7:
        bonus={7:4_000_000,8:5_000_000,9:7_000_000}[row['SRRI']]
    need(row['SMID']<=base<=maximum<=CEILING,'Invalid demand band bounds')
    return dict(SIDO=base,SBID=bonus,SMAD=maximum)

def report_market(data):
    players=records(data,'PLAY')
    groups=[]
    for label,positions,_ in BANDS.values():
        for lo in range(65,100,5):
            ps=[p for p in players if p['TGID']<32 and p['PCON'] and p['PPOS'] in positions
                and lo<=p['POVR']<lo+5]
            if ps:
                groups.append(dict(position=label,ovr_min=lo,ovr_max=lo+4,players=len(ps),
                    median_base_apy_usd=round(median(10000*(p['PTSA']-p['PSBO'])/p['PCON'] for p in ps)),
                    median_bonus_apy_usd=round(median(10000*p['PSBO']/p['PCON'] for p in ps)),
                    median_total_apy_usd=round(median(10000*p['PTSA']/p['PCON'] for p in ps))))
    return groups

def stage(base_path,out_dir,safer_bonus=False):
    b=base_path.read_bytes()
    need(sha(b)==BASE,'Expected unmodified DemandTest.fra')
    slri=records(b,'SLRI')
    need(len(slri)==1 and slri[0]['SCAD']==301200000 and slri[0]['SMAD']==14000000 and
         records(b,'SEAI')[0]['SEYR']==0 and records(b,'GOPT')[0]['OSCP']==1,'Opening rules differ')
    tables=records(b,'SADP')
    need({(r['PDRP'],r['SRRI']) for r in tables}=={(p,t) for p in range(17) for t in range(10)}
         and len(tables)==170,'Demand tier layout differs')
    alter=lambda r:changed_row(r,safer_bonus)
    new=edit_table(edit_table(b,'SADP',alter),'SLRI',lambda r:{'SMAD':CEILING})
    expected=[r|alter(r) for r in tables]
    need(records(new,'SADP')==expected and records(new,'SLRI')==[slri[0]|{'SMAD':CEILING}],
         'Field readback differs')
    need(sum(x!=y for x,y in zip(tables,expected,strict=True))==15,'Wrong count of demand rows')
    verified=bytearray(b)
    for key in ('SADP','SLRI'):
        t=unpack(b)[key]
        start=t.start+40+16*len(t.fields)
        need(u32(new,t.end)==crc(new[t.start+40:t.end]),'CRC readback failed')
        verified[start:start+t.size*t.used]=new[start:start+t.size*t.used]
        verified[t.end:t.end+4]=new[t.end:t.end+4]
    need(new==verified,'Unexpected bytes outside approved records and checksums')
    need(records(new,'PLAY')==records(b,'PLAY') and records(new,'TEAM')==records(b,'TEAM'),
         'Roster and payroll must be identical to baseline')
    out_dir.mkdir(parents=True,exist_ok=False)
    filename='DemandBonus2.fra' if safer_bonus else 'DemandPilot.fra'
    (out_dir/filename).write_bytes(new)
    receipt={'baseline':base_path.name,'baseline_sha256':sha(b),'candidate':filename,
             'candidate_sha256':sha(new),'changed_sadp_rows':15,'global_offer_limit_usd':CEILING,
             'cap_usd':301200000,'stage':'offline readback verified; in-game seeks quotes and actual signings'}
    (out_dir/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
    audit=[dict(position=BANDS[r['PDRP']][0],tier=r['SRRI'],old_SIDO=r['SIDO'],old_SBID=r['SBID'],
                old_SMAD=r['SMAD'],new_SIDO=t['SIDO'],new_SBID=t['SBID'],new_SMAD=t['SMAD'])
           for r,t in zip(tables,expected,strict=True) if r!=t]
    for name,rows in (('bands.csv',audit),('roster_benchmarks.csv',report_market(b))):
        with (out_dir/name).open('x',newline='',encoding='utf-8') as f:
            writer=csv.DictWriter(f,fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    need((out_dir/filename).read_bytes()==new and base_path.read_bytes()==b,'Disk readback failed')
    print(json.dumps(receipt,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('baseline',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('--safer-bonus',action='store_true')
    a=p.parse_args()
    stage(a.baseline,a.out,a.safer_bonus)
