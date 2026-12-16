"""Build non-destructive 14-bit PLAY.PSBO test saves from pinned 2026 fixtures."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack_into, unpack_from
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'Rosters'))
from build_roster import records, unpack
from db_reader import crc, need, u32

OLD_BONUS, NEW_BONUS = (746, 13), (746, 14)
OLD_MIRROR, NEW_MIRROR = (759, 4), (1080, 4)
FIXTURES = {
    'DemandBonus2.fra': ('5c0455958b369f963cabc4cf56462d34d989a14847b9d802f9ecf58bacb80710', 'WideBonusStart.fra', False),
    'BonusY2.fra': ('92f03b6926df0ca331c7d67ae0ad90dbf2808b82c6dd4200af274da1bc5a2e73', 'WideBonusLove.fra', True),
}


def sha(b):
    return sha256(b).hexdigest()


def mask(bit, width):
    return ((1 << width) - 1) << bit


def get(word, bit, width):
    return (word >> bit) & ((1 << width) - 1)


def modify(data, forward, corrected_id=None, bonus=None):
    t = unpack(data)['PLAY']
    need((t.size, t.cap)==(136,11064), 'Unexpected franchise row layout')
    current_b, target_b = (OLD_BONUS, NEW_BONUS) if forward else (NEW_BONUS, OLD_BONUS)
    current_v, target_v = (OLD_MIRROR, NEW_MIRROR) if forward else (NEW_MIRROR, OLD_MIRROR)
    need(t.fields['PSBO']==(3,*current_b) and t.fields['PVCO']==(3,*current_v), 'Field layout drift')
    immutable = 0
    for key, (_, bit, width) in t.fields.items():
        if key not in {'PSBO', 'PVCO'}:
            immutable |= mask(bit,width)
    allowable = mask(*current_b)|mask(*current_v)|mask(*target_b)|mask(*target_v)
    need(not (immutable & allowable), 'Target overlaps another field')
    out=bytearray(data)
    changed_descriptors=set()
    for at in range(t.start+40,t.start+40+len(t.fields)*16,16):
        name=bytes(data[at+8:at+12])
        if name in {b'PSBO', b'PVCO'}:
            bit,w=target_b if name==b'PSBO' else target_v
            pack_into('<I',out,at+4,bit)
            pack_into('<I',out,at+12,w)
            changed_descriptors.add(name)
    need(changed_descriptors=={b'PSBO',b'PVCO'}, 'Missing field descriptors')
    pos=t.start+40+16*len(t.fields)
    need(pos+t.cap*t.size<=t.end, 'Expected full reserve rows')
    _, pid_offset, pid_width=t.fields['PGID']
    n=0
    for i in range(t.cap):
        at=pos+i*t.size
        word=int.from_bytes(data[at:at+t.size],'little')
        if forward:
            need(not word & mask(*NEW_MIRROR), 'Relocation destination contains nonzero padding')
        current=get(word,*current_b)
        if i<t.used and corrected_id is not None and get(word,pid_offset,pid_width)==corrected_id:
            current=bonus
            n+=1
        need(0<=current<1<<target_b[1], 'New bonus is not representable')
        value=(word & ~allowable)|(current<<target_b[0])|(get(word,*current_v)<<target_v[0])
        need(not (word^value)&~allowable, 'Unexpected row modification')
        out[at:at+t.size]=value.to_bytes(t.size,'little')
    need(n==int(corrected_id is not None), 'Expected exactly one matching live player row')
    pack_into('<I',out,t.end,crc(out[t.start+40:t.end]))
    need(out[:t.start+40]==data[:t.start+40] and out[pos+t.cap*t.size:t.end]==data[pos+t.cap*t.size:t.end]
         and out[t.end+4:]==data[t.end+4:], 'Changes outside PLAY descriptor, rows or checksum')
    return bytes(out)


def stage(source_root,out):
    need(not out.exists(),'Choose fresh output directory')
    fixtures=[]
    for name,(pin,newname,repair) in FIXTURES.items():
        original=(source_root/name).read_bytes()
        need(sha(original)==pin,'Unexpected source: '+name)
        original_players=records(original,'PLAY')
        corrected=None
        good=modify(original,True)
        need(modify(good,False)==original,'Width change cannot round-trip exactly')
        if repair:
            matches=[p for p in original_players if p['PFNA']=='Jordan' and p['PLNA']=='Love' and p['TGID']==19]
            need(len(matches)==1,'Expected exact Green Bay player')
            p=matches[0]
            carry=3750
            need((p['PGID'],p['PCON'],p['PCYL'],p['PTSA'],p['PSBO'],p['PVSB'])==(1049,4,4,25300,60,8252)
                 and sum(p[f'PSB{i}'] for i in range(7))==p['PVSB']+carry,'Love no longer matches the checked renewal')
            corrected=p['PGID']
            good=modify(original,True,corrected,p['PVSB'])
            need(modify(good,False,corrected,p['PSBO'])==original,'Wrap repair cannot round-trip exactly')
        expected=[x|{'PSBO':8252} if x['PGID']==corrected else x for x in original_players]
        t=unpack(good)['PLAY']
        need(records(good,'PLAY')==expected and t.fields['PSBO']==(3,*NEW_BONUS)
             and t.fields['PVCO']==(3,*NEW_MIRROR) and u32(good,t.end)==crc(good[t.start+40:t.end]),'Schema or data readback mismatch')
        fixtures.append((newname,good,dict(source=name,original_sha256=pin,fixture=newname,
                      sha256=sha(good),before_psbo_raw=60 if repair else None,after_psbo_raw=8252 if repair else None)))
    out.mkdir(parents=True)
    for n,b,r in fixtures:
        (out/n).write_bytes(b)
        need(sha((out/n).read_bytes())==r['sha256'],'Disk readback mismatch')
    result=dict(storage_bits=14,max_new_bonus_usd=163830000,
                moved_pvco_bit_offset=1080,unchanged_row_size=136,
                verification='Offline validated; native load, resave and transactions not yet verified',
                saves=[r for _,_,r in fixtures])
    (out/'receipt.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('source_root',type=Path)
    ap.add_argument('output_dir',type=Path)
    args=ap.parse_args()
    stage(args.source_root,args.output_dir)
