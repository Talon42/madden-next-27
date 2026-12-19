"""Construct the first 2026 built-in roster test package from local inputs."""
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
from random import Random
from struct import pack_into
import json

from db_reader import archive_layout, directory, read_table, need, crc, free_chain
from distribution import SOURCE, read, write, BASE
from appearance import BUILD
from importance import native_room

ROOT = Path('../Borderless Window/Game/data0')
TARGET = Path('Local/Catalog/Rosters')
CLUBS = [*range(1,33),1009]
STATS = {prefix+suffix for prefix in ('PC','PS') for suffix in ('DE','KI','KP','NG','OF','OL')}
HASHES = {
    'DB_TEMPLATES.dat':'14506eb0c7d200a49bfbed9e773a63e31f0fac72a9fd2b6ba2fc5214ee63c2ae',
    'DB_TEAMS.dat':'ce550fb2c3eacedae235dafb1c5c605d6dedb455f1daa518c7a4f2e6bbe5b639'
}


def unpack(db):
    return {n:read_table(db,s,e) for n,s,e in directory(db)[1]}


def records(db,name):
    _,s,e = next(row for row in directory(db)[1] if row[0]==name)
    table = read_table(db,s,e)
    return list(table.records(db,table.fields))


def encode(t,row):
    value = 0
    for key,(kind,bit,width) in t.fields.items():
        field = row[key]
        if kind==0:
            field = int.from_bytes(field.encode('latin1'),'little')
        need(0<=field<1<<width, f'{key} overflow {field}')
        value |= field<<bit
    return value.to_bytes(t.size,'little')


def rebuild(db,changes,capacities=None):
    end,locations = directory(db)
    out = bytearray(db[:end+4])
    for i,(name,start,stop) in enumerate(locations):
        pos = len(out)-4
        pack_into('<I',out,28+i*8,pos-end)
        if name not in changes and name not in (capacities or {}):
            out.extend(db[start+4:stop+4])
            continue
        t = read_table(db,start,stop)
        need(not free_chain(db,t,name), "Whole-row rebuild requires no deleted slots: "+name)
        rows = changes.get(name,[])
        if name not in changes:
            need(t.used==0,'Expected empty template')
        cap = max(len(rows),(capacities or {}).get(name,t.cap))
        at = start+40+16*len(t.fields)
        sparse = at==stop and not t.used
        need(sparse or at+t.size*t.cap==stop,'Unexpected table trailer '+name)
        out.extend(db[start+4:at])
        pack_into('<HH',out,pos+20,cap,len(rows))
        pack_into('<I',out,pos+36,crc(out[pos+4:pos+36]))
        for row in rows:
            out.extend(encode(t,row))
        if not sparse or rows:
            out.extend(bytes((cap-len(rows))*t.size))
        out.extend(crc(out[pos+40:]).to_bytes(4,'little'))
    pack_into('<I',out,8,len(out))
    pack_into('<I',out,20,crc(out[:20]))
    pack_into('<I',out,end,crc(out[24:end]))
    checked = unpack(out)
    for name,rows in changes.items():
        need(not free_chain(out,checked[name],name),"Rebuilt table has deleted slots: "+name)
        need(name in checked and records(out,name)==rows,'Readback failed '+name)
    return bytes(out)


def archive(data,updates):
    base,entries = archive_layout(data)
    out = bytearray(data[:entries[0][1]])
    for i,(slot,start,length) in enumerate(entries):
        out.extend(bytes((-len(out))%64))
        member = updates.get(i,data[start:start+length])
        pack_into('<II',out,slot,len(out)-base,len(member))
        out.extend(member or bytes(64))
    out.extend(bytes((-len(out))%64))
    pack_into('<I',out,base+4,len(out)-base)
    for i,(_,o,l) in enumerate(archive_layout(out)[1]):
        _,s,n = entries[i]
        need(out[o:o+l]==updates.get(i,data[s:s+n]),'Archive readback')
    return bytes(out)


def member(data,index):
    _,start,size = archive_layout(data)[1][index]
    return data[start:start+size]


def indexed(file, expected_count=2232):
    rows = read(SOURCE/file)
    result = {r['SourcePGID']:r for r in rows}
    need(len(result)==len(rows)==expected_count,file)
    return result


def convert(stock,blocked,expected_count=2232):
    bio = indexed('bio05.csv',expected_count)
    ratings = indexed('ratings05_matched.csv',expected_count)
    bodies = indexed('body05_trial.csv',expected_count)
    looks = json.loads((SOURCE/'appearance.json').read_text(encoding='utf8'))
    gear = defaultdict(list)
    for entry in read(SOURCE/'equipment.csv'):
        gear[entry['PGID']].append(entry['ITAN'].lower())
    available = defaultdict(list)
    for p in stock:
        available[p['TGID']].append(p)
    unused = iter(i for i in range(18000,32767) if i not in blocked)
    players = defaultdict(list)
    crosswalk = []
    lookup = {}
    pool = sorted(read(SOURCE/'candidate_pool.csv'),key=lambda p:(-int(p['POVR']),int(p['PGID'])))
    for p in pool:
        source = p['PGID']
        team = int(p['TGID'])
        pos = int(p['PositionCode'])
        rng = Random('roster2026-'+source)
        slots = available[team]
        previous = ''
        if slots:
            slot = min(slots,key=lambda x:(x['PPOS']!=pos,x['PSXP']==0,-x['POVR']))
            slots.remove(slot)
            previous = slot['PFNA']+' '+slot['PLNA']
            pid,portrait = slot['PGID'],slot['PSXP']
        else:
            pid,portrait = next(unused),0
        donor = min((x for x in stock if x['PPOS']==pos and (team==1009)==(x['TGID']==1009)),
                    key=lambda x:abs(x['POVR']-int(ratings[source]['POVR'])),default=None)
        if donor is None:
            donor = next(x for x in stock if x['PPOS']==pos)
        row = donor.copy()
        for data,keys in [(ratings[source],BASE+['POVR','PIMP']), (bodies[source],BUILD),
                          (bio[source],'PAGE PYRP PHGT PWGT PJEN PYWT PHAN PDRO PDPI'.split())]:
            row.update({k:int(data[k]) for k in keys})
        surname = p['PLNA']
        if len(surname)>12 and surname.split()[-1] in ('Jr','Sr','II','III','IV'):
            surname = surname.rsplit(' ',1)[0]
        row.update(PGID=pid,POID=pid,TGID=team,PPOS=pos,POPS=pos,PSXP=portrait,
                   PFNA=p['PFNA'][:10],PLNA=surname[:12],PCMT=999,PFPB=0,PICN=0,
                   PCPH=0 if row['PYRP']<3 else 2 if row['PAGE']>=31 else 1,
                   PPTI=1015 if not row['PYRP'] else team,PFHO=0,PMOR=90)
        if team==1009:
            for k in 'PCON PCYL PTSA PVTS PVSB PVCO PSBO'.split():
                row[k]=0
        tone = max(0,looks[source][1].get('SKNT',4)-1)
        face = rng.choice([x for x in stock if x['PSKI']==tone])
        for k in ('PSKI','PFEx','PFGE','PHED','PHCL'):
            row[k]=face[k]
        if tone>=2 and row['PHCL'] not in (0,2):
            row['PHCL']=0
        big = 5<=pos<=15
        masks = [11,12,13] if big else [11,13]
        if row['PHLM']==3:
            row['PFMK']=rng.choice(masks)
        else:
            row['PFMK']=rng.choice([2,3,3,8] if big else [0,1,7,8,9,10])
        items = gear[source]
        visor = next((i for i in items if i.startswith('gearvisor_')),'')
        mouth = next((i for i in items if i.startswith('gearmouthpiece_')),'')
        row.update(PVIS=0 if not visor or 'none' in visor else 1 if 'clear' in visor else 2,
                   PMPC=0 if not mouth or 'none' in mouth else 1 if 'white' in mouth else 2 if 'black' in mouth else 3,
                   PEYE=int(any('eyepaint' in i for i in items)),
                   PNEK=int(any('neckroll' in i for i in items)),PTAL=0,PTAR=0)
        players[team].append(row)
        lookup[source]=row
        crosswalk.append(dict(SourcePGID=source,Team=p['Team'],Name=p['Name'],PGID=pid,
                              PFNA=row['PFNA'],PLNA=row['PLNA'],PSXP=portrait,
                              PreviousPlayer=previous))
    need(len(lookup)==expected_count and all(not available[k] for k in CLUBS),'Slot mismatch')
    for team in CLUBS[:-1]:
        club = players.get(team, [])
        for row, score in zip(club, native_room((p["PPOS"], p["POVR"]) for p in club), strict=True):
            row["PIMP"] = score
    return players,lookup,crosswalk

def depth_chart(chart,players,lookup):
    native = {}
    for entry in read(SOURCE/'DCHT.csv'):
        row = lookup.get(entry['PGID'])
        if row and row['TGID']==int(entry['TGID']):
            native[row['PGID'],int(entry['PPOS'] or 0)] = int(entry['DDEP'] or 0)
    used = defaultdict(set)
    result = []
    for entry in sorted(chart,key=lambda e:(e['PPOS'],e['ddep'])):
        pos = entry['PPOS']
        def priority(p):
            rank = native.get((p['PGID'],pos),99) if pos<=20 else 99
            preferred = {21:(1,3,16),22:(1,3,16),23:(7,),24:(0,),25:(0,)}.get(pos,(pos,))
            return rank,p['PPOS'] not in preferred,-p['POVR']
        choice = min((p for p in players if p['PGID'] not in used[pos]),key=priority)
        used[pos].add(choice['PGID'])
        result.append(dict(entry,PGID=choice['PGID']))
    return result


def build(templates,teams):
    main = member(templates,5)
    original = records(main,'PLAY')
    reserved = {r['PGID'] for r in original}
    for i in range(32,len(archive_layout(teams)[1])):
        reserved.update(p['PGID'] for p in records(member(teams,i),'PLAY'))
    players,lookup,crosswalk = convert([p for p in original if p['TGID'] in CLUBS],reserved)
    # This legacy reproducibility builder has no reliable prior FA context in
    # its stock donors. A runtime package must not ship provisional FA IMP.
    if players[1009]:
        context = SOURCE / 'validated_fa_importance.csv'
        need(context.is_file(), 'Opening free agents require validated prior PIMP; use the canonical roster workflow')
        prior_rows = read(context)
        prior = {r['SourcePGID']: int(r['PIMP']) for r in prior_rows}
        expected = {pid for pid, row in lookup.items() if row['TGID'] == 1009}
        need(len(prior) == len(prior_rows) and prior.keys() == expected and
             all(0 <= v <= 127 for v in prior.values()), 'Invalid or incomplete FA importance history')
        for pid, importance in prior.items():
            lookup[pid]['PIMP'] = importance
    updated = {}
    charts = []
    for team in CLUBS:
        index = 228 if team==1009 else team-1
        db = member(teams,index)
        fields = unpack(db)
        changes = {k:[] for k in fields if k in STATS or k=='INJY'}
        changes['PLAY']=players[team]
        if 'DCHT' in fields:
            changes['DCHT']=depth_chart(records(db,'DCHT'),players[team],lookup)
            charts.extend(changes['DCHT'])
        updated[index]=rebuild(db,changes)
    current = [p for group in players.values() for p in group]
    by_id = {p['PGID']:p for p in current}
    all_players = [by_id.get(p['PGID'],p) for p in original]
    all_players.extend(p for p in current if p['PGID'] not in reserved)
    need(len({r['PGID'] for r in all_players})==len(all_players)==11794,'Duplicate IDs')
    retained = [r for r in records(main,'DCHT') if r['TGID'] not in CLUBS]
    for row in charts:
        need(any(p['PGID']==row['PGID'] for p in players[row['TGID']]),'Broken depth link')
    charts.extend(dict(PGID=p['PGID'],TGID=1009,PPOS=p['PPOS'],ddep=0)
                  for p in players[1009])
    replacements = {5:rebuild(main,dict(PLAY=all_players,DCHT=charts+retained,INJY=[]))}
    for index,multiplier in ((1,2),(2,1)):
        replacements[index]=rebuild(member(templates,index),{},dict(PLAY=75*multiplier,INJY=22*multiplier))
    stats = member(templates,9)
    replacements[9]=rebuild(stats,{k:[] for k in unpack(stats) if k in STATS or k=='PICO'})
    write('portrait_slots.csv',crosswalk)
    write('converted_PLAY.csv',current)
    return archive(templates,replacements),archive(teams,updated)


def main():
    inputs = [(ROOT/name).read_bytes() for name in HASHES]
    need([sha256(d).hexdigest() for d in inputs]==list(HASHES.values()),'Unexpected baseline')
    outputs = build(*inputs)
    controller = Path('../../Madden NFL 2005/data0/DB_TEMPLATES.dat')
    if controller.exists():
        base = controller.read_bytes()
        if sha256(base).hexdigest()=='37efb84feef0953bd2d259069bb9b3a96fa25ccc18921b795dd6070630b45aea':
            changed = (1,2,5,9)
            need(all(member(base,i)==member(inputs[0],i) for i in changed),'Controller overlap')
            merged = archive(base,{i:member(outputs[0],i) for i in changed})
            folder = Path('Local/ControllerCombined')
            folder.mkdir(exist_ok=True)
            (folder/'DB_TEMPLATES.dat').write_bytes(merged)
    assets = TARGET/'Local/Assets'
    assets.mkdir(parents=True,exist_ok=True)
    manifest = dict(schemaVersion=1,id='rosters.2026',name='2026 Rosters - First Run',
                    version='0.1.0',category='Standard',conflicts=[dict(id='controller-config',version='*')],
                    assets=[],operations=[])
    for name,data in zip(HASHES,outputs):
        (assets/name).write_bytes(data)
        digest=sha256((assets/name).read_bytes()).hexdigest()
        key=name.split('.')[0].lower().replace('_','-')
        manifest['assets'].append(dict(id=key,path='Local/Assets/'+name,sha256=digest))
        manifest['operations'].append(dict(type='replaceFile',target='data0/'+name,
            expectedSha256=HASHES[name],resultSha256=digest,asset=key))
        print(name,len(data),digest)
    (TARGET/'mod.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf8')


if __name__=='__main__':
    main()
