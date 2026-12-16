"""Isolate the 13-bit bonus in Madden's manual re-sign transaction staging table."""
import argparse
import hashlib
import json
from pathlib import Path
from struct import pack_into
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[2]/'Rosters'))
from build_roster import member,records,unpack
from db_reader import crc,need
from stage_bonus_template import change_empty_template,PIN
from stage_salaries import patch_archive
from stage_team_ratings import update_team

SIGN='dd19595bfddff95add4c0fd94e434ec2a4f62189ca5e7e2629db2b55e87ff99b'
START='3ecf0c35c663cb5f32422db1f141f4709a0796839e02ad0afb79b44c6d4ab98c'
OLD={'PSBO':(3,46,13),'PSIS':(3,59,5)}
NEW={'PSBO':(3,46,14),'PSIS':(3,64,5)}

def sha(data):
    return hashlib.sha256(data).hexdigest()

def extend_staging(data):
    t=unpack(data)['PLRS']
    need((t.size,t.used,t.cap)==(12,0,1) and {k:t.fields[k] for k in OLD}==OLD,'Unexpected re-sign staging table')
    occupancy=0
    for _,start,w in (t.fields|NEW).values():
        m=((1<<w)-1)<<start
        need(not occupancy&m and start+w<=t.size*8,'Re-sign field overlap')
        occupancy|=m
    first=t.start+40
    end=first+len(t.fields)*16
    need(end==t.end or (t.end>=end and not any(data[end:t.end])),'Staging table is not empty')
    out=bytearray(data)
    seen=set()
    for at in range(first,end,16):
        key=data[at+8:at+12].decode('ascii')
        if key not in NEW:continue
        pack_into('<I',out,at+4,NEW[key][1])
        pack_into('<I',out,at+12,NEW[key][2])
        seen.add(key)
    need(seen==NEW.keys(),'Missing staging descriptor')
    pack_into('<I',out,t.end,crc(out[first:t.end]))
    need(out[:first]==data[:first] and out[end:t.end]==data[end:t.end] and out[t.end+4:]==data[t.end+4:],'Unrelated re-sign DB bytes changed')
    need(unpack(out)['PLRS'].fields==t.fields|NEW,'Re-sign field readback differs')
    return bytes(out)

def restore_qb(base,signed):
    original=records(base,'PLAY')
    after=records(signed,'PLAY')
    src_index,src=next((i,p) for i,p in enumerate(original) if p['PGID']==1339 and p['PFNA']=='Lamar')
    dst_index,dst=next((i,p) for i,p in enumerate(after) if p['PGID']==1339 and p['PFNA']=='Lamar')
    a,c=unpack(base)['PLAY'],unpack(signed)['PLAY']
    need(a.fields==c.fields and a.size==c.size and src['TGID']==dst['TGID']==24 and
         (src['PSBO'],src['PCSA'],src['PCYL'],dst['PSBO'],dst['PCSA'])==(7250,4867,2,432,5884),'Unexpected signing fixture')
    # Reuse the entire verified pre-signing player row. All other player
    # rows and the already-incurred penalties from the test cuts stay as saved.
    x=a.start+40+16*len(a.fields)+a.size*src_index
    y=c.start+40+16*len(c.fields)+c.size*dst_index
    out=bytearray(signed)
    out[y:y+c.size]=base[x:x+a.size]
    pack_into('<I',out,c.end,crc(out[c.start+40:c.end]))
    team=next(x for x in records(signed,'TEAM') if x['TGID']==24)
    need(team['TMSA']==21065,'Unexpected Baltimore payroll')
    repaired=update_team(bytes(out),{24:{'TMSA':team['TMSA']+src['PCSA']-dst['PCSA']}})
    expected=after.copy()
    expected[dst_index]=src
    need(records(repaired,'PLAY')==expected,'Unrelated player data changed')
    return repaired

def stage(root,out):
    archive=(root/'data0/DB_TEMPLATES.dat').read_bytes()
    start=(root/'Saves/Saved/WideBonusStart.fra').read_bytes()
    signed=(root/'Saves/Saved/WideSign.fra').read_bytes()
    need((sha(archive),sha(start),sha(signed))==(PIN,START,SIGN),'Unexpected test input or template')
    template=patch_archive(archive,{3:extend_staging(change_empty_template(member(archive,3)))})
    offer=extend_staging(restore_qb(start,signed))
    cap=records(offer,'SLRI')[0]['SCAD']
    ravens=next(t for t in records(offer,'TEAM') if t['TGID']==24)
    need(cap-10000*ravens['TMSA']==100720000,'Test headroom mismatch')
    out.mkdir(parents=True,exist_ok=False)
    for n,blob in [('DB_TEMPLATES.dat',template),('Before-DB_TEMPLATES.dat',archive),('WideOffer.fra',offer)]:
        dest=out/n
        dest.write_bytes(blob)
        need(sha(dest.read_bytes())==sha(blob),'Candidate copy corrupt')
    receipt={'before_sha256':sha(archive),'template_sha256':sha(template),'offer_sha256':sha(offer),
             'scope':'new franchise PLAY and manual re-sign PLRS only; no FA/CPU changes proposed',
             'bal_headroom_usd':cap-10000*ravens['TMSA'],'test':'Compare one above-limit manual extension; never use regular saves'}
    (out/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(receipt,indent=2))

if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('game',type=Path);a.add_argument('out',type=Path)
    p=a.parse_args()
    stage(p.game,p.out)
