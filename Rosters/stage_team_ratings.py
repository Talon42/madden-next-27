"""Bake a complete, native default-roster TEAM ratings capture; no direct install."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
from struct import pack_into

from build_roster import member,records,unpack
from current_roster import CURRENT,NAMES,verify_pair,read_pair
from db_reader import crc,need
from stage_salaries import patch_archive

FIELDS='TRQB TRRB TWRR TROL TRDL TRLB TRDB TROF TRDE TRST TROV'.split()
PINNED=('f05b1f336b0f1854625e127866c00d104804ac2cf2827f5c5bbccefa21073135',
        '04297afdcc319c0d15e387a4440054104a5f79c5ad3a7f921e66fe047ab2ca70')
def sha(b):return sha256(b).hexdigest()

def read_capture(log):
    matches=re.findall(r'BuiltinRatings: BEGIN locked 2026 default roster\s*\n(.*?)BuiltinRatings: END 32 clubs',log,re.S)
    need(len(matches)==1,'Expected one complete matching native capture')
    edits={}
    for line in matches[0].strip().splitlines():
        m=re.fullmatch(r'BuiltinRatings: (\d+(?:,\d+){11})',line)
        need(m is not None,'Unexpected line in native capture')
        t,*ratings=map(int,m[1].split(','))
        need(1<=t<=32 and t not in edits and all(0<=v<=99 for v in ratings),'Invalid or duplicate native result')
        edits[t]=dict(zip(FIELDS,ratings))
    need(set(edits)==set(range(1,33)),'Incomplete or duplicate native capture')
    return edits

def update_team(db,edits,require_all=False):
    t=unpack(db)['TEAM']
    rows=records(db,'TEAM')
    start=t.start+40+16*len(t.fields)
    out=bytearray(db)
    seen=set()
    expected=[]
    for i,row in enumerate(rows):
        tid=row['TGID']
        if tid not in edits:
            expected.append(row)
            continue
        need(tid not in seen,'Duplicate team in destination')
        seen.add(tid)
        at=start+i*t.size
        raw=int.from_bytes(db[at:at+t.size],'little')
        value=raw
        allowed=0
        for k,v in edits[tid].items():
            typ,bit,width=t.fields[k]
            need(typ!=0 and 0<=v<1<<width,'Rating field overflow')
            mask=((1<<width)-1)<<bit
            need(not allowed&mask,'Overlapping fields')
            allowed|=mask
            value=(value&~mask)|(v<<bit)
        need(not (raw^value)&~allowed,'Unexpected non-rating bits')
        out[at:at+t.size]=value.to_bytes(t.size,'little')
        expected.append(row|edits[tid])
    need(seen==set(edits),'Missing team in archived member')
    if require_all: need(len(seen)==32,'Missing ratings for a league team')
    pack_into('<I',out,t.end,crc(out[t.start+40:t.end]))
    need(records(out,'TEAM')==expected,'Team field readback failed')
    need(out[:start]==db[:start] and out[start+t.used*t.size:t.end]==db[start+t.used*t.size:t.end]
         and out[t.end+4:]==db[t.end+4:],'Wrote outside TEAM rows and checksum')
    return bytes(out)

def stage(log,out):
    out=out.resolve()
    need(out.parent==CURRENT.parent.resolve() and out.name.startswith('TeamRatingsCandidate-') and not out.exists(),
         'Use a new Rosters/Local/TeamRatingsCandidate-* folder')
    pair=read_pair(CURRENT)
    need(tuple(map(sha,pair))==PINNED,'Current salary roster drifted; regenerate matching baseline')
    reference,players,chart=verify_pair(pair)
    need(reference==(CURRENT/'MaddenNext27.ros').read_bytes(),'Editable roster differs from Current')
    edits=read_capture(log)
    roster=update_team(reference,edits,True)
    result=patch_archive(pair[0],{5:roster}),patch_archive(pair[1],{
        i-1:update_team(member(pair[1],i-1),{i:edits[i]}) for i in edits})
    readback,newplayers,newchart=verify_pair(result)
    need(readback==roster and players==newplayers and chart==newchart,'Player, salary, depth-chart or archive drift')
    report={'before':dict(zip(NAMES,PINNED)),'after':dict(zip(NAMES,map(sha,result))),
            'roster_sha256':sha(roster),'teams':edits,'rating_fields':FIELDS}
    out.mkdir()
    for k,b in zip(NAMES,result):(out/k).write_bytes(b)
    (out/'MaddenNext27.ros').write_bytes(roster)
    (out/'receipt.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print('Chicago:',edits[1],'\nArchive hashes:',report['after'])

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('log',type=Path)
    cli.add_argument('--out',type=Path,required=True)
    a=cli.parse_args()
    raw=a.log.read_bytes()
    stage(raw.decode('utf-16') if raw.startswith((b'\xff\xfe',b'\xfe\xff')) else raw.decode('utf-8-sig'),a.out)
