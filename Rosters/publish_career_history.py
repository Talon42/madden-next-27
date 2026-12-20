"""Publish reviewed real season histories and full-width team career schemas.
Dry run unless --apply; do not change the existing installer stage or saves.
"""
import argparse,csv,json,tempfile
from pathlib import Path
from publish_career_stats import DB,GAME,HERE,CAREER,DOCS,db,fd,swap_bytes,members
from build_roster import archive,member,rebuild,unpack
from db_reader import directory,read_table
from finance_template import protected_tables_digest,PROTECTED_SHA256
from table_codec import read as table

CAND=HERE/'Working Data/CareerStats/HistoryCandidate'
SEASON={'PS'+s[2:] for s in CAREER}
STATS=CAREER|SEASON
RESERVES={'PSDE':45000,'PSKI':5000,'PSKP':6500,'PSNG':62000}
OLD_RESERVES={'PSDE':30000,'PSKI':3000,'PSKP':3750,'PSNG':48000}
WIDE={'PCDE':{'cdtl','cdpd','cslR','clbl','clsa'},'PCOF':{'cuyh','ccdr','cu2y'},'PCKI':{'ckfb','ckeb'}}

def key(t,r):
    return (r['PGID'],r['SEYR'],r['sgYY']) if t=='PSNG' else (r['PGID'],r['SEYR']) if t in SEASON else (r['PGID'],)

def tables(blob):return {n:(s,e) for n,s,e in directory(blob)[1]}

def verify(before,after,kind):
    a,b=members(before),members(after);db.need(len(a)==len(b),'Native member count changed')
    for i,(old,new) in enumerate(zip(a,b)):
        if kind=='TEMPLATES' and i==3:
            d,e=tables(old),tables(new);db.need(list(d)==list(e),'Franchise table directory changed')
            for k,(s,z) in d.items():
                x,y=e[k];t=read_table(old,s,z);v=read_table(new,x,y)
                if k in RESERVES:
                    db.need(t.cap==OLD_RESERVES[k] and v.cap==RESERVES[k] and t.used==v.used==0 and t.fields==v.fields and t.size==v.size and z==s+40+16*len(t.fields) and y==x+40+16*len(v.fields),f'Unexpected {k} reserve edit')
                else:db.need(old[s+4:z+4]==new[x+4:y+4],f'Unrelated member3 table changed: {k}')
            continue
        if i not in ({9} if kind=='TEMPLATES' else {*range(32),228}):
            db.need(old==new,f'Unrelated native member {kind}/{i} changed');continue
        d,e=tables(old),tables(new);db.need(list(d)==list(e),'Native table directory changed')
        for k,(s,z) in d.items():
            x,y=e[k]
            if k in SEASON:
                t=read_table(old,s,z);v=read_table(new,x,y);db.need(t.used==0 and t.fields==v.fields and t.size==v.size,f'Unexpected seed seasonal schema {i}/{k}');continue
            if kind=='TEAMS' and k in WIDE:
                t=read_table(old,s,z);v=read_table(new,x,y);db.need(t.used==v.used and set(t.fields)<=set(v.fields) and set(v.fields)-set(t.fields)==WIDE[k],f'Unexpected team career schema {i}/{k}');a1={r['PGID']:r for r in t.records(old,t.fields)};a2={r['PGID']:r for r in v.records(new,v.fields)};db.need(set(a1)==set(a2) and all(all(a2[pid][f]==v for f,v in row.items()) for pid,row in a1.items()),f'Existing career value changed: {i}/{k}');continue
            db.need(old[s+4:z+4]==new[x+4:y+4],f'Unrelated table changed: {kind}/{i}/{k}')

def main(apply):
    if apply:db.game_closed()
    db.validate_game(GAME)
    old={p:db.read(GAME/p) for p in db.PATHS.values()};_,compiled,hashes,_=db.compile_tables(DB);db.need(old==compiled,'Current canonical and test archives differ')
    r=db.json_read(CAND/'receipt.json');new=dict(old)
    for k in ('TEMPLATES','TEAMS'):
        p=db.PATHS[k];filename=Path(p).name;db.need(db.digest(old[p])==r['inputs'][filename],'Candidate source changed');new[p]=db.read(CAND/filename);db.need(db.digest(new[p])==r['outputs'][filename],'Candidate file hash mismatch')
        if k=='TEMPLATES':
            native=member(new[p],3);u=unpack(native);db.need(all(u[t].used==0 and u[t].cap==OLD_RESERVES[t] for t in RESERVES),'Unexpected native stat reserve');new[p]=archive(new[p],{3:rebuild(native,{},RESERVES)})
        verify(old[p],new[p],k)
    T,D=new[db.PATHS['TEMPLATES']],new[db.PATHS['TEAMS']]
    db.need(protected_tables_digest(T)==PROTECTED_SHA256,'Finance guard changed')
    mainplayers={x['PGID'] for x in table(T,5,'PLAY').rows if x['TGID'] in {*range(1,33),1009}}
    totals={};mirrors={t:set() for t in STATS}
    for t in STATS:
        rows=table(T,9,t).rows;totals[t]={key(t,x):x for x in rows};db.need(len(rows)==len(totals[t]) and all(x['PGID'] in mainplayers and (t not in SEASON or 32<=x['SEYR']<=63) for x in rows),f'Invalid historical identity or year {t}')
    for i in [*range(32),228]:
        club={x['PGID'] for x in table(D,i,'PLAY').rows}
        for t in STATS:
            for row in table(D,i,t).rows:
                k=key(t,row);db.need(k in totals[t] and k not in mirrors[t] and k[0] in club and row==totals[t][k],f'Inconsistent history/career mirror {i}/{t}/{k}');mirrors[t].add(k)
    db.need(all(mirrors[t]==totals[t].keys() for t in STATS),'Incomplete historical mirrors')
    print('Validated full career and historical records:',{t:len(x) for t,x in sorted(totals.items())})
    print('Annual reserve:',RESERVES)
    meta,existing=db.registry(DB);db.need(not any(t in SEASON for _,_,t in existing.values()),'Historical CSVs already exist');meta['seed']={p:db.digest(x) for p,x in new.items()}
    added={}
    for t in sorted(SEASON):
        added[f'TEMPLATES.{t}.csv']=f'TEMPLATES.{t}.9.csv'
        for i in [*range(32),228]:added[f'TEAMS.{meta["team_labels"][str(i)]}.{t}.csv']=f'TEAMS.{t}.{i}.csv'
    meta['tables'].update(added)
    fields={(r['table'],r['field']):r['meaning'] for r in csv.DictReader((HERE/'Working Data/Stock/fields.csv').open(encoding='utf-8-sig')) if r['table'] in STATS}
    with tempfile.TemporaryDirectory(dir=DB/'Build Data',prefix='CareerHistoryReview-') as path:
        cand=Path(path);(cand/'Build Data').mkdir();db.dump(cand/'_tables.json',meta);db.write_payload(cand/'Build Data/Seed',new);_,names=db.registry(cand)
        for n,(p,i,t) in names.items():(cand/n).write_bytes(db.export_csv(new[p],i,t).encode('utf-8-sig'))
        _,rebuilt,_,diff=db.compile_tables(cand);db.need(rebuilt==new and not diff,'Editable history seed failed roundtrip')
        index=(DB/'_TableIndex.md').read_text(encoding='utf-8-sig').rstrip()+'\n';dictionary=(DB/'_TableDictionary.md').read_text(encoding='utf-8-sig');lines=dictionary.splitlines();line=next(i for i,v in enumerate(lines) if v.startswith('Tables: '));lines[line]+=' · '+' · '.join(f'[{t}](#{t.lower()})' for t in sorted(SEASON));dictionary='\n'.join(lines).rstrip()+'\n'
        for n in sorted(added,key=lambda n:(names[n][2],names[n][0],names[n][1])):
            p,i,t=names[n];index+=f'| {t} | [{n}]({n}) | {p} | {i} |\n'
        _,_,expected=fd.render(cand)
        for t in sorted(SEASON):
            dictionary+=f'\n## {t}\n\n| Field | Meaning |\n|---|---|\n'
            for a,b in sorted(expected):
                if a==t:dictionary+=f'| `{b}` | {fields.get((a,b),"Unknown")} |\n'
        fd.validate_labels(dictionary,expected);(cand/'_TableIndex.md').write_text(index,encoding='utf-8');(cand/'_TableDictionary.md').write_text(dictionary,encoding='utf-8')
        print(f'Canonical candidate {len(names)} editable tables, all byte-exact; prior stage unchanged.')
        if not apply:return
        db.game_closed();db.need(all(db.read(GAME/p)==b for p,b in old.items()),'Concurrent live change');db.need({p.name:db.digest(db.read(p)) for p in DB.glob('*.csv')}==hashes,'Concurrent CSV edit')
        backup=db.make_backup(DB);targets={DB/n:db.read(cand/n) for n in [*names,*DOCS]};targets.update({DB/'Build Data/Seed'/p:b for p,b in new.items()});targets.update({GAME/p:b for p,b in new.items() if b!=old[p]});previous={}
        for dst in targets:
            if dst.exists():
                data=db.read(dst);previous[dst]=data;rel=Path('Game')/dst.relative_to(GAME) if dst.is_relative_to(GAME) else Path('Database')/dst.relative_to(DB);bp=backup/rel;bp.parent.mkdir(parents=True,exist_ok=True);bp.write_bytes(data)
        db.dump(backup/'receipt.json',{'scope':'career schema + historical rows','before':{p:db.digest(x) for p,x in old.items()},'after':meta['seed']})
        changed=[]
        try:
            for dst,data in targets.items():
                db.need(dst.exists()==(dst in previous) and (dst not in previous or db.read(dst)==previous[dst]),f'Concurrent file edit {dst}');swap_bytes(dst,data);changed.append(dst);db.need(db.read(dst)==data,'Publication readback mismatch')
            _,check,_,diff=db.compile_tables(DB);db.need(check==new and not diff and all(db.read(GAME/p)==b for p,b in new.items()),'Canonical or live verification failed')
        except Exception:
            for dst in reversed(changed):
                if dst in previous:swap_bytes(dst,previous[dst])
                else:dst.unlink(missing_ok=True)
            raise
        db.finish_backup(backup);print('Published native historical stats and full career schema; installer stage unchanged. Backup:',backup)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--apply',action='store_true');main(p.parse_args().apply)
