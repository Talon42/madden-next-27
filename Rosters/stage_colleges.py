"""Stage the 2026 college correction against the hash-reviewed Current roster."""
import argparse
from collections import defaultdict
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import re
import unicodedata

from build_roster import member, rebuild, records, unpack
from current_roster import CURRENT, CLUBS, FA, NAMES, check, verify_pair
from stage_salaries import patch_db, patch_archive
from db_reader import directory, need

ID_URL = ('https://raw.githubusercontent.com/Kingston5390/madden27-roster-builder/'
          '60d591891eb094fa16708d18e6a4add4aa4381e4/lib/colleges.json')
MODERN_SHA = '7bf57b0035d7b484b85afabb4ba8cc818617281915e00ad1a927bf9ebbf2f477'
LOOKUP_SHA = '010632aeb1d354b4fc12c0019565860d3da6a7f7ae01f5b431c016f66bf0cc28'
STREAMED_SHA = 'c0440ce6f225697dad4527e515282e5e071a3b10b06b129b82bc6701a88b1b7e'
# Madden 05 uses a different ID space. Explicit aliases represent the same school
# (including its former name). Unrepresented schools get fresh IDs, not lookalikes.
ALIASES = {
    6:5, 7:6, 8:7, 10:9, 13:12, 21:20, 22:21, 28:27, 34:58, 43:42,
    55:121, 58:57, 59:54, 60:59, 61:60, 69:68, 86:85, 88:87, 92:91,
    93:92, 94:93, 102:101, 117:116, 119:118, 120:119, 122:135,
    129:128, 134:133, 136:176, 159:158, 163:162, 164:163, 166:165,
    178:177, 179:178, 180:179, 181:180, 186:185, 189:188, 211:210,
    221:220, 229:228, 233:232, 237:236, 244:243, 245:244, 246:245,
    247:246, 252:251, 257:256, 263:262, 273:273, 274:274, 283:33,
    325:30, 332:204, 353:181,
}
# IDs not covered by the pinned modern lookup. Resolved from the league's
# player profiles/rosters and verified against the actual players on each ID.
KNOWN = {
    12: ('Arkansas-Pine Bluff', 11), 56: ('Eastern Illinois', 55),
    57: ('Eastern Kentucky', 56), 74: ('Grand Valley State', 73),
    132: ('Murray State', 131), 135: ('North Carolina A&T', 134),
    138: ('Northern Illinois', 137), 265: ('No College', 264),
    271: ('Wayne State', 271), 377: ('Humboldt State', None),
    378: ('Colorado State-Pueblo', None), 382: ('West Alabama', None),
    434: ('Stetson', None), 491: ('Houston Christian', None),
}
SHORT = {
    "Saint John's (MN)":"St. John's (MN)", 'North Dakota State':'N. Dakota St.', 'South Dakota':'South Dakota',
    'Florida Atlantic':'Florida Atlantic', 'Florida International':'Florida Intl.',
    'Central Arkansas':'Central Arkansas', 'Lenoir Rhyne':'Lenoir-Rhyne',
    'British Columbia':'British Columbia', 'Southern Arkansas':'Southern Ark.',
    'Northwest Missouri State':'NW Missouri St.', 'Minnesota St Moorhead':'Minn. St Moorhd',
    'Wisconsin Whitewater':'WI Whitewater', 'Fayetteville State':'Fayetteville St.',
    'Colorado State-Pueblo':'Colo. St-Pueblo', 'Houston Christian':'Houston Chr.',
    'Albany State':'Albany State', 'Fort Valley State':'Fort Valley St.',
    'SE Louisiana':'SE Louisiana', 'Missouri Western':'Missouri Western',
}
def digest(blob):
    return sha256(blob).hexdigest()

def norm(word):
    return re.sub(r'[^a-z0-9]', '', unicodedata.normalize('NFKD', word.casefold()))

def encoded_name(player):
    first,last=player['PFNA'],player['PLNA']
    if len(last)>12 and last.split()[-1] in ('Jr','Sr','II','III','IV'):
        last=last.rsplit(' ',1)[0]
    return first[:10],last[:12]

def stage(install, lookup_path, out):
    pair, ref, clean=check(install, CURRENT)
    need(clean, 'Current contains unmerged roster edits')
    _, groups, charts=verify_pair(pair)
    data=install/'data0'
    source=(CURRENT.parent/'M27'/'PLAY.csv').read_bytes()
    lookup_raw=lookup_path.read_bytes()
    stream=(data/'StreamedData.db').read_bytes()
    need(digest(source)==MODERN_SHA and digest(lookup_raw)==LOOKUP_SHA and digest(stream)==STREAMED_SHA,
         'Expected roster export, college lookup, or StreamedData hash differs')
    lookup={int(i):v[0] for i,v in json.loads(lookup_raw).items()}
    lookup.update({i:v[0] for i,v in KNOWN.items()})
    legacy=records(stream,'COLL')
    colnames={c['COID']:c['CONA'] for c in legacy}
    old_by_name={norm(n):i for i,n in colnames.items()}
    modern=defaultdict(list)
    for p in csv.DictReader(StringIO(source.decode('utf-8-sig'))):
        modern[encoded_name(p)].append(p)
    matches={}
    sources=set()
    for team in [*sorted(CLUBS),FA]:
        for p in groups[team]:
            found=modern[p['PFNA'],p['PLNA']]
            if len(found)>1:
                found=[x for x in found if x['PAGE']==str(p['PAGE']) and x['PHGT']==str(p['PHGT'])]
            need(len(found)==1 and found[0]['PGID'] not in sources and found[0]['PCOL'],
                 f'Unresolved/duplicate identity: {p["PGID"]} {p["PFNA"]} {p["PLNA"]}')
            matches[p['PGID']]=p,found[0]
            sources.add(found[0]['PGID'])
    maps={}
    added=[]
    for modern_id in sorted({int(x['PCOL']) for _,x in matches.values()}):
        school=lookup[modern_id]
        dest=ALIASES.get(modern_id, KNOWN.get(modern_id, ('',old_by_name.get(norm(school))))[1])
        if dest is None:
            label=SHORT.get(school,school).encode('latin1').decode('latin1')
            need(len(label.encode('latin1'))<=16 and norm(label) not in old_by_name,
                 f'Needs a unique Madden 05 display label: {school}')
            dest=max(colnames)+1
            colnames[dest]=label
            old_by_name[norm(label)]=dest
            added.append(dict(CONA=label,COID=dest,COTI=0))
        need(dest in colnames and dest<512, f'Invalid college: {school} -> {dest}')
        maps[modern_id]=dest
    staged_stream=rebuild(stream,{'COLL':legacy+added})
    # Every other DB table must stay byte-identical, including padding and CRC.
    oldloc={n:stream[s+4:e+4] for n,s,e in directory(stream)[1]}
    newloc={n:staged_stream[s+4:e+4] for n,s,e in directory(staged_stream)[1]}
    need(oldloc.keys()==newloc.keys() and all(oldloc[n]==newloc[n] for n in oldloc if n!='COLL'),
         'Unexpected StreamedData table changes')
    need(records(staged_stream,'COLL')==legacy+added,'College registry readback differs')
    changes=defaultdict(dict)
    report=[]
    for pid,(p,x) in matches.items():
        sid=int(x['PCOL'])
        dest=maps[sid]
        if dest!=p['PCOL']:
            changes[p['TGID']][pid]={'PCOL':dest}
        report.append(dict(PGID=pid,source_PGID=x['PGID'],name=p['PFNA']+' '+p['PLNA'],
            team=p['TGID'],source_PCOL=sid,school=lookup[sid],previous_PCOL=p['PCOL'],
            new_PCOL=dest,display=colnames[dest],added_school=dest>=len(legacy)))
    edits={pid:fields for g in changes.values() for pid,fields in g.items()}
    newref=patch_db(ref,edits,{'PCOL'})
    teams={}
    for team,g in changes.items():
        idx=228 if team==FA else team-1
        teams[idx]=patch_db(member(pair[1],idx),g,{'PCOL'})
    updated=(patch_archive(pair[0],{5:newref}),patch_archive(pair[1],teams))
    readback,new_groups,new_charts=verify_pair(updated)
    need(readback==newref and new_charts==charts,'Roster or depth chart readback failed')
    by_pid={p['PGID']:p for t in [*CLUBS,FA] for p in new_groups[t]}
    need(len(by_pid)==len(report) and all(by_pid[r['PGID']]['PCOL']==r['new_PCOL'] for r in report),
         'College links did not round trip')
    anchors={'Lamar Jackson':'Louisville','Patrick Mahomes':'Texas Tech','Joe Burrow':'LSU',
             'Jaylen Waddle':'Alabama','Josh Allen':'Wyoming','Tyler Shough':'Louisville'}
    need(all(any(r['name']==n and r['display']==c for r in report) for n,c in anchors.items()),
         'Representative school verification failed')
    out.mkdir(exist_ok=False)
    outputs=dict(zip(NAMES,updated)) | {'StreamedData.db':staged_stream,'MaddenNext27.ros':newref}
    for filename,blob in outputs.items():
        (out/filename).write_bytes(blob)
    with (out/'colleges-audit.csv').open('w',newline='',encoding='utf-8-sig') as stream_csv:
        writer=csv.DictWriter(stream_csv,fieldnames=list(report[0]))
        writer.writeheader()
        writer.writerows(report)
    receipt=dict(before={**dict(zip(NAMES,map(digest,pair))),'StreamedData.db':STREAMED_SHA},
        after={n:digest(b) for n,b in outputs.items()}, checked_players=len(report),corrected_players=len(edits),
        new_school_count=len(added),new_schools=added)
    (out/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(receipt,indent=2))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('install',type=Path)
    parser.add_argument('lookup',type=Path)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    stage(args.install,args.lookup,args.out)
