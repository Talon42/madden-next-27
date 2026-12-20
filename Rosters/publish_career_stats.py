"""Promote a reviewed career-only archive candidate into the closed test game and editable DB seed.
The prior installer stage is deliberately left alone until live franchise acceptance.
Run dry by default; --apply backs up and atomically replaces individual owned files.
"""
import argparse,csv,json,os,shutil,sys,tempfile
from pathlib import Path
from collections import Counter
HERE=Path(__file__).resolve().parent
DB=HERE.parent/'Database'; GAME=HERE.parent.parent/'MaddenNext27'; CAND=HERE/'Working Data/CareerStats/Candidate'
sys.path.insert(0,str(DB/'Tools'))
import database_tables as db
from db_reader import archive_layout,directory,read_table
from finance_template import protected_tables_digest,PROTECTED_SHA256
import field_dictionary as fd
CAREER={'PCDE','PCKI','PCKP','PCNG','PCOF','PCOL'}
DOCS=['_tables.json','_TableIndex.md','_TableDictionary.md']

def members(blob):
    return [blob[o:o+n] for _,o,n in archive_layout(blob)[1]]

def compare(old,new,allowed,capacity_only=None):
    a,b=members(old),members(new)
    db.need(len(a)==len(b),'Archive member count changed')
    for i,(before,after) in enumerate(zip(a,b)):
        if i not in allowed:
            db.need(before==after,f'Unrelated archive member changed: {i}');continue
        da={n:(s,e) for n,s,e in directory(before)[1]}; dt={n:(s,e) for n,s,e in directory(after)[1]}
        db.need(list(da)==list(dt),'Table directory changed')
        for n,(s,e) in da.items():
            ns,ne=dt[n]
            if capacity_only==i:
                x,y=read_table(before,s,e),read_table(after,ns,ne)
                if n=='PCDE':
                    db.need(x.cap==4400 and y.cap==11064 and x.used==y.used==0 and x.fields==y.fields and x.size==y.size==20 and e==s+40+16*len(x.fields) and ne==ns+40+16*len(y.fields),'Unexpected PCDE reserve expansion')
                else:db.need(before[s+4:e+4]==after[ns+4:ne+4],f'Unrelated franchise table changed: {i}/{n}')
                continue
            if n not in CAREER:
                db.need(before[s+4:e+4]==after[ns+4:ne+4],f'Unrelated native table changed: {i}/{n}');continue
            x,y=read_table(before,s,e),read_table(after,ns,ne)
            db.need(x.used==0 and x.fields==y.fields and x.size==y.size,f'Unexpected opening table schema: {i}/{n}')

def swap_bytes(dest, data):
    with tempfile.NamedTemporaryFile(dir=dest.parent,prefix='.career-publish-',delete=False) as f:
        tmp=Path(f.name);f.write(data)
    try:
        db.need(tmp.read_bytes()==data,'Temporary file verification failed');os.replace(tmp,dest)
    finally:tmp.unlink(missing_ok=True)

def main(apply):
    if apply:db.game_closed()
    db.validate_game(GAME)
    old={p:db.read(GAME/p) for p in db.PATHS.values()}
    old_stage=db.json_read(DB/'Build Data/Staged/receipt.json')
    db.need(all(db.digest(b)==old_stage['archives'][p]['resultSha256'] for p,b in old.items()),'Test archives differ from last reviewed stage')
    old_seed,compiled,hashes,changes=db.compile_tables(DB)
    db.need(compiled==old,'Canonical tables differ from live reviewed stage')
    from build_roster import archive,member,rebuild,unpack
    receipt=db.json_read(CAND/'receipt.json')
    db.need(all(db.digest(old[db.PATHS[key]])==receipt['inputs'][Path(db.PATHS[key]).name] for key in ('TEMPLATES','TEAMS')),'Career source archive changed')
    db.need(receipt['coverage']['matched_identities']==2379 and receipt['coverage']['matched_seasons']==9067,'Incomplete reviewed career dataset')
    new=dict(old)
    for key in ('TEMPLATES','TEAMS'):
        p=db.PATHS[key];new[p]=db.read(CAND/Path(p).name)
        db.need(db.digest(new[p])==receipt['outputs'][Path(p).name],'Candidate file differs from verified receipt')
        if key=='TEMPLATES':
            # Historical 30-year run PCDE occupied 4,389 of 4,400 rows.
            # New opening career rows include players who might never record
            # a simulated tackle; reserve one row per possible PLAY identity.
            native=member(new[p],3);t=unpack(native)['PCDE']
            db.need(t.used==0 and t.cap==4400 and t.size==20,'Unexpected PCDE template')
            new[p]=archive(new[p],{3:rebuild(native,{}, {'PCDE':11064})})
        compare(old[p],new[p],{3,9} if key=='TEMPLATES' else {*range(32),228},3 if key=='TEMPLATES' else None)
    db.need(protected_tables_digest(new[db.PATHS['TEMPLATES']])==PROTECTED_SHA256,'Protected wide-finance table bodies changed')
    meta,old_names=db.registry(DB)
    db.need(all(t not in CAREER for _,_,t in old_names.values()),'Career tables already registered')
    # Validate player identity, mirror all common fields, and bound the franchise import counts.
    from table_codec import read as table
    team_ids=set(); main={x['PGID']:x for x in table(new[db.PATHS['TEMPLATES']],5,'PLAY').rows if x['TGID'] in {*range(1,33),1009}}
    totals={t:{x['PGID']:x for x in table(new[db.PATHS['TEMPLATES']],9,t).rows} for t in CAREER}
    for t, rows in totals.items():
        db.need(len(rows)==len(table(new[db.PATHS['TEMPLATES']],9,t).rows) and set(rows)<=main.keys(),f'Invalid template9 {t} identity')
    mirrors={t:set() for t in CAREER}
    for i in [*range(32),228]:
        club={x['PGID'] for x in table(new[db.PATHS['TEAMS']],i,'PLAY').rows};db.need(not (club&team_ids),'Duplicate club identity');team_ids|=club
        for t in CAREER:
            rows=table(new[db.PATHS['TEAMS']],i,t).rows
            for row in rows:
                ident=row['PGID'];db.need(ident in club and ident not in mirrors[t] and ident in totals[t],f'Invalid club career identity {i}/{t}/{ident}');mirrors[t].add(ident)
                db.need(all(totals[t][ident][k]==v for k,v in row.items()),f'Divergent mirrored stats {i}/{t}/{ident}')
    db.need(team_ids==set(main) and all(mirrors[t]==set(totals[t]) for t in CAREER),'Unmatched career mirror records')
    print('Verified opening career records:',{t:len(rows) for t,rows in sorted(totals.items())})
    meta['seed']={p:db.digest(x) for p,x in new.items()}
    added={}
    for t in sorted(CAREER):
        added[f'TEMPLATES.{t}.csv']=f'TEMPLATES.{t}.9.csv'
        for i in [*range(32),228]:added[f'TEAMS.{meta["team_labels"][str(i)]}.{t}.csv']=f'TEAMS.{t}.{i}.csv'
    meta['tables'].update(added)
    fields={(r['table'],r['field']):r['meaning'] for r in csv.DictReader((HERE/'Working Data/Stock/fields.csv').open(encoding='utf-8-sig')) if r['table'] in CAREER}
    with tempfile.TemporaryDirectory(dir=DB/'Build Data',prefix='CareerSeedReview-') as path:
        candidate=Path(path);(candidate/'Build Data').mkdir();db.dump(candidate/'_tables.json',meta);db.write_payload(candidate/'Build Data/Seed',new)
        _,names=db.registry(candidate)
        for n,(p,i,t) in names.items():
            text=db.export_csv(new[p],i,t);(candidate/n).write_bytes(text.encode('utf-8-sig'))
        _,rebuilt,new_hashes,new_changes=db.compile_tables(candidate)
        db.need(rebuilt==new and not new_changes,'Canonical career seed roundtrip failed')
        index=(DB/'_TableIndex.md').read_text(encoding='utf-8-sig').rstrip()+'\n'
        for n in sorted(added,key=lambda n:(names[n][2],names[n][0],names[n][1])):
            p,i,t=names[n];index+=f'| {t} | [{n}]({n}) | {p} | {i} |\n'
        (candidate/'_TableIndex.md').write_text(index,encoding='utf-8')
        dictionary=(DB/'_TableDictionary.md').read_text(encoding='utf-8-sig')
        lines=dictionary.splitlines();line=next(i for i,v in enumerate(lines) if v.startswith('Tables: '));lines[line]+=' · '+' · '.join(f'[{t}](#{t.lower()})' for t in sorted(CAREER));dictionary='\n'.join(lines).rstrip()+'\n'
        _,_,expected=fd.render(candidate)
        for t in sorted(CAREER):
            dictionary+=f'\n## {t}\n\n| Field | Meaning |\n|---|---|\n'
            for a,b in sorted(expected):
                if a==t:dictionary+=f'| `{b}` | {fields.get((a,b),"Unknown")} |\n'
        fd.validate_labels(dictionary,expected);(candidate/'_TableDictionary.md').write_text(dictionary,encoding='utf-8')
        print(f'Candidate verified: {len(names)} editable CSVs ({len(added)} new career tables); stage remains prior version.')
        if not apply:return
        db.game_closed()
        db.need(all(db.read(GAME/p)==b for p,b in old.items()),'Live archives changed during review')
        db.need({p.name:db.digest(db.read(p)) for p in DB.glob('*.csv')}==hashes,'CSV inputs changed during review')
        backup=db.make_backup(DB);targets={}
        for n in [*names,*DOCS]:targets[DB/n]=db.read(candidate/n)
        for p,b in new.items():targets[DB/'Build Data/Seed'/p]=b
        for p,b in new.items():
            if b!=old[p]:targets[GAME/p]=b
        # Keep rollback in the root project; distinguish original live and database paths.
        previous={}
        for dst in targets:
            if dst.exists():
                data=db.read(dst);previous[dst]=data
                rel=Path('Game')/dst.relative_to(GAME) if dst.is_relative_to(GAME) else Path('Database')/dst.relative_to(DB)
                bp=backup/rel;bp.parent.mkdir(parents=True,exist_ok=True);bp.write_bytes(data)
        db.dump(backup/'receipt.json',{'scope':'opening career seed and test game','before':{p:db.digest(x) for p,x in old.items()},'after':meta['seed']})
        changed=[]
        try:
            for dst,data in targets.items():
                db.need(dst.exists()==(dst in previous) and (dst not in previous or db.read(dst)==previous[dst]),f'Concurrent file edit: {dst}');swap_bytes(dst,data);changed.append(dst)
                db.need(db.read(dst)==data,f'Publication verification failed {dst}')
            _,check,check_hashes,check_changes=db.compile_tables(DB)
            db.need(check==new and not check_changes,'Published canonical seed does not roundtrip')
            for p,b in new.items():db.need(db.read(GAME/p)==b,'Published live archive mismatch')
        except Exception:
            for dst in reversed(changed):
                if dst in previous:swap_bytes(dst,previous[dst])
                else:dst.unlink(missing_ok=True)
            raise
        db.finish_backup(backup)
        print('Installed default roster and canonical career seed; installer stage unchanged. Backup:',backup)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--apply',action='store_true');main(p.parse_args().apply)
