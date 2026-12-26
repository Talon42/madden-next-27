"""Prepare a photo-backed portrait pack plan and isolated paired database candidate.
Never modifies canonical CSVs, installed game, installer, or stock artwork.
"""
from pathlib import Path
from collections import defaultdict,Counter
from hashlib import sha256
from urllib.parse import urlsplit
from io import StringIO
import argparse,csv,json,re,sys
from PIL import Image
HERE=Path(__file__).resolve().parent; MODS=HERE.parents[1]; ROOT=MODS.parent
ART=MODS/'Artwork/Roster/Portraits'; LOCAL=ART/'Local'; WORK=HERE/'Build Output'; DB=MODS/'Database'; STAGE=DB/'Build Data/Staged/data0'
START=1916;LIMIT=8191
PINS={'DB_TEMPLATES.dat':'7d2b9efe18f95af67108bfb67d66ad333d308645c834b00fd8ff155c57e3e85a','DB_TEAMS.dat':'f3b1d6cee358f1e25c15a00d98db16e1448385b2fadb8daa04f9f1a3bc7dbe44'}
sys.path.insert(0,str(DB/'Tools'))
import table_codec as codec
from db_reader import archive_layout,directory,read_table,active_records
from fetch_portraits import inspect
from portrait_archive import parse,STOCK_SHA
from portrait_paths import resolve_artifact, PROVENANCE, RETIRED

def need(ok,msg):
    if not ok:raise ValueError(msg)
def H(p):return sha256(resolve_artifact(p).read_bytes()).hexdigest()
def byteshash(b):return sha256(b).hexdigest()
def inside(path,root):
    p=Path(path).resolve();allowed=p.is_relative_to(root.resolve()) or (root.resolve()==ART.resolve() and (p.is_relative_to(PROVENANCE.resolve()) or p.is_relative_to(RETIRED.resolve())));need(allowed,f'Outside authorized directory: {p}');return p

def load(p):
    with resolve_artifact(p).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def js(p):return json.loads(resolve_artifact(p).read_text(encoding='utf-8-sig'))
def serial(x):return json.dumps(x,indent=2,ensure_ascii=True)+'\n'
def index(rows,key):
    d={}
    for x in rows:
        k=x[key];need(k not in d and k not in {None,''},f'Duplicate or missing {key}: {k}');d[k]=x
    return d

def url_identity(url):
    u=urlsplit(url);need(u.scheme=='https' and not u.username and not u.password and u.hostname in {'static.www.nfl.com','static.nfl.com','media.nfl.com','a.espncdn.com'},f'Invalid source URL {url}')
    if u.hostname=='a.espncdn.com':return ('espn',u.path.rsplit('/',1)[-1].split('.')[0])
    return ('nfl',u.path.rsplit('/',1)[-1].split('.')[0])
def allowed_assets(row):
    a={url_identity(row[k])for k in ('nflverse_url','nfl_url')if row.get(k)}
    if row.get('espn_id'):a.add(('espn',row['espn_id']))
    return a

def validate_registry(path):
    need(path.is_relative_to(HERE), 'Registry must be owned by portrait pipeline')
    rows=load(path);ids=index(rows,'portrait_id');index(rows,'pgid');index(rows,'identity_key')
    for i,x in ids.items():need(i==str(int(i)) and 0<int(i)<=LIMIT and x['status']=='matched',f'Invalid proposed identity {i}')
    allrows=load(DB/'TEMPLATES.PLAY.csv'); modern=lambda p:1<=int(p['TGID'])<=32 or int(p['TGID'])==1009
    curr=index([x for x in allrows if modern(x)],'PGID');need(set(curr)=={x['pgid'] for x in rows},'Current NFL/FA registry incomplete or stale')
    histids={int(x['PSXP']) for x in allrows if not modern(x) and int(x['PSXP'])};oldids=Counter(int(x['PSXP'])for x in curr.values() if int(x['PSXP']));allold=histids|set(oldids)
    mirror={};member={};spec=js(DB/'_tables.json')['tables'];
    for f in sorted(DB.glob('TEAMS.*.PLAY.csv')):
        n=int(spec[f.name].split('.')[-2]);
        for x in load(f):need(x['PGID'] not in mirror,f'Duplicate mirror PGID {x["PGID"]}');mirror[x['PGID']]=x;member[x['PGID']]=n
    need(set(mirror)==set(curr),'Mirror identity population differs')
    keys=('PGID','POID','PFNA','PLNA','TGID','PPOS','PSXP')
    for x in rows:
        p=curr[x['pgid']];q=mirror[x['pgid']];need(all(p[k]==q[k]for k in keys),f'League/team mismatch {x["pgid"]}');need((x['poid'],x['tgid'],x['name'],x['position'],x['original_portrait_id'])==(p['POID'],p['TGID'],p['PFNA']+' '+p['PLNA'],p['PPOS'],p['PSXP']),f'Stale registry: {x["pgid"]}')
        i=int(x['portrait_id']);old=int(p['PSXP']);need(i not in histids,f'New ID collides historical row: {i}')
        if i<START:need(i==old and oldids[i]==1,f'Unsafe existing slot {i}')
        else:need(i not in allold,f'Append ID collides existing PLAY: {i}')
    return ids,member

def build_plan(registry,pairs,subset=False):
    registry=inside(registry,HERE);ids,member=validate_registry(registry);seen=set();ready={};held={};pixels={};sources=[]
    for triple in pairs:
        manifest,download,normalize=map(Path,triple); manifest=manifest.resolve();need(manifest.is_relative_to(HERE)or manifest.is_relative_to(ART),'Manifest outside project portrait dirs');download=inside(download,ART);normalize=inside(normalize,ART)
        src=index(load(manifest),'portrait_id');d=js(download);n=js(normalize);need(d['input_sha256']==H(manifest) and n['source_receipt_sha256']==H(download),'Receipt hash binding failed');drows=index(d['photos'],'portrait_id');nrows=index(n['photos'],'portrait_id');need(set(drows)==set(nrows)==set(src),'Download/normalized manifest identity mismatch or partial receipt');need(not seen.intersection(src),'Duplicate ID across acquisition batches');seen.update(src)
        need(n['canvas'] in [[192,192],[256,256]],'Unsupported normalized canvas')
        for i,m in src.items():
            need(i in ids,f'Identity not in authoritative registry: {i}');base=ids[i];need(all(m.get(k)==base.get(k)for k in ('pgid','poid','tgid','name','position','gsis_id','original_portrait_id')),f'Acquisition identity conflict: {i}');allowed=allowed_assets(m);need(allowed and allowed.issubset(allowed_assets(base)),f'Unverified acquisition URL: {i}')
            dr=drows[i];nr=nrows[i];need(dr.get('gsis_id','')==base.get('gsis_id',''),f'Acquisition GSIS mismatch: {i}');selected=dr.get('selected')
            if not selected:
                need(nr['status']!='ready',f'Missing download claims normalized ready: {i}');held[i]='download unavailable';continue
            need(url_identity(selected['url']) in allowed and url_identity(selected['final_url']) in allowed,f'Asset identity changed during download: {i}');file=selected['cache_file'];need(re.fullmatch(r'[0-9a-f]{64}\.image',file) is not None,f'Invalid cache name: {i}');f=inside(LOCAL/'Download Cache'/file,ART);data=resolve_artifact(f).read_bytes();need(byteshash(data)==selected['sha256'],f'Cached file hash drift: {i}');size,pixel=inspect(data);need(list(size)==[selected['width'],selected['height']] and pixel==selected['pixel_sha256'],f'Cached image pixel receipt mismatch: {i}');need(pixel not in pixels,f'Identical downloaded pixels across players {pixels.get(pixel)} and {i}');pixels[pixel]=i
            if nr['status']!='ready':held[i]='normalization withheld: '+nr['status'];continue
            need(nr['file']==i+'.png',f'Normalized filename mismatch: {i}');png=inside(normalize.parent/nr['file'],ART);need(H(png)==nr['sha256'],f'Normalized file hash drift: {i}')
            with Image.open(resolve_artifact(png)) as im:
                need(list(im.size)==n['canvas'] and im.mode=='RGBA',f'Invalid normalized image: {i}');alpha=im.getchannel('A');need(alpha.getextrema()[0]==0 and alpha.getbbox() is not None,f'Opaque/blank normalized image: {i}')
            ready[i]={'png':str(png),'sha256':nr['sha256'],'pixel_sha256':pixel,'pgid':base['pgid'],'original_portrait_id':int(base['original_portrait_id']),'team_member':member[base['pgid']]}
        sources.append({'manifest':str(manifest),'manifest_sha256':H(manifest),'download_receipt':str(download),'download_sha256':H(download),'normalized_receipt':str(normalize),'normalized_sha256':H(normalize)})
    need(subset or seen==set(ids),'Full plan requires every registry identity to be attempted once')
    need(ready,'No acquired/normalized photos to pack');replace={i:v['png']for i,v in ready.items()if int(i)<START};append={i:v['png']for i,v in ready.items()if int(i)>=START};maxid=max([int(i)for i in append]or[START-1]);reserved_missing=sorted(set(range(START,maxid+1))-{int(i)for i in append});
    return {'registry':str(registry),'registry_sha256':H(registry),'inputs':sources,'allow_subset':subset,'replace':replace,'append':append,'reserved_missing':reserved_missing,'validated':ready,'held':held,'unattempted':sorted(set(ids)-seen,key=int),'assignments':{i:v for i,v in ready.items()if v['original_portrait_id']!=int(i)}}

def edit_archive(base,changes_by_member):
    out=base;expected=[]
    for member,changes in sorted(changes_by_member.items()):
        src=codec.export_csv(out,member,'PLAY');r=csv.DictReader(StringIO(src));rows=list(r)
        # Native export includes only occupied rows; locate exact PGID without relying on order.
        for pgid,(old,new) in changes.items():
            match=[v for v in rows if v['PGID']==pgid];need(len(match)==1 and int(match[0]['PSXP'])==old,f'Native original field mismatch {pgid}');match[0]['PSXP']=str(new)
        s=StringIO(newline='');w=csv.DictWriter(s,fieldnames=r.fieldnames,lineterminator='\r\n');w.writeheader();w.writerows(rows);before=out;out,diff=codec.import_csv(out,member,'PLAY',s.getvalue());need(len(diff)==len(changes) and all(v.column=='PSXP' for v in diff),'Native import changed unrelated fields')
        a=codec.read(before,member,'PLAY');b=codec.read(out,member,'PLAY');need(a.columns==b.columns and len(a.rows)==len(b.rows),'Native schema or row count changed');actual=[(str(x['PGID']),k,x[k],y[k])for x,y in zip(a.rows,b.rows)for k in a.columns if x[k]!=y[k]];need(set(actual)=={(g,'PSXP',o,n)for g,(o,n)in changes.items()},'Independent logical readback diff failed');expected.extend({'member':member,'pgid':g,'field':'PSXP','before':o,'after':n}for g,(o,n)in changes.items()); rev=csv.DictReader(StringIO(codec.export_csv(out,member,'PLAY'))); revrows=list(rev); [v.update(PSXP=str(changes[v['PGID']][0])) for v in revrows if v['PGID'] in changes]; rs=StringIO(newline=''); rw=csv.DictWriter(rs,fieldnames=rev.fieldnames,lineterminator='\r\n'); rw.writeheader();rw.writerows(revrows); need(codec.import_csv(out,member,'PLAY',rs.getvalue())[0]==before,'Reverse import does not recover exact parent bytes')
    before_members=archive_layout(base)[1];after_members=archive_layout(out)[1];need(before_members==after_members,'Archive member/layout changed');observed={i for i,(_,p,n)in enumerate(before_members) if base[p:p+n]!=out[p:p+n]};need(observed==set(changes_by_member),'Unintended member modified');return out,expected



def native_rows(blob,member):
    _,start,size=archive_layout(blob)[1][member];db=blob[start:start+size]
    table=next((read_table(db,s,e)for name,s,e in directory(db)[1]if name=='PLAY'),None);need(table is not None,'PLAY missing')
    fields=('PGID','POID','PFNA','PLNA','TGID','PPOS','PSXP')
    return index([dict(v,PGID=str(v['PGID']))for v in active_records(db,table,fields,'PLAY')],'PGID')


def verify_native_pair(data,proposal):
    ids,mirror_members=validate_registry(Path(proposal['registry']));template=native_rows(data['DB_TEMPLATES.dat'],5);original=native_rows((STAGE/'DB_TEMPLATES.dat').read_bytes(),5)
    need(set(template)==set(original),'Template population changed')
    active={x['pgid'] for x in ids.values()}; historical=set(template)-active
    need(all(template[g]==original[g]for g in historical),'Historical or fictional PLAY identity changed')
    mirrors={}
    for member in sorted(set(mirror_members.values())):
        m=native_rows(data['DB_TEAMS.dat'],member);need(not set(m).intersection(mirrors),'Duplicate native mirror PGID');mirrors.update(m)
    need(set(mirrors)==active,'Native team/free-agent population mismatch')
    for i,x in ids.items():
        g=x['pgid'];target=int(i)if i in proposal['assignments']else int(x['original_portrait_id']);p=template[g];q=mirrors[g];before=original[g];need(p==q,f'Candidate native mirror mismatch {g}');need(p['PSXP']==target and all(p[k]==before[k]for k in p if k!='PSXP'),f'Candidate native identity/PSXP mismatch {g}')
    need(codec.read(data['DB_TEMPLATES.dat'],8,'SMRC')==codec.read((STAGE/'DB_TEMPLATES.dat').read_bytes(),8,'SMRC'),'SMRC changed');return {'template_rows':len(template),'real_player_rows_verified':len(active),'native_mirrors_verified':len(mirrors),'historical_rows_unchanged':len(historical),'new_assignments':len(proposal['assignments']),'other_identity_fields_unchanged':True}





def record_holder_protection(registry):
    """SMRC MRID 15-20 are team records: MRHD is a team-logo selector there.
    Other nonzero MRHD values are logical PSXP IDs; preserve mismatched stock slots.
    """
    rows=load(DB/'TEMPLATES.SMRC.csv');byid={int(x['portrait_id']):x for x in load(registry)};norm=lambda name:re.sub(r'[^a-z0-9]','',name.lower())
    protected=set();collisions={}
    for row in rows:
        if int(row['MRID']) in range(15,21) or not int(row['MRHD']):continue
        i=int(row['MRHD']);holder=re.sub(r'\s*\([A-Z]+\)\s*$','',row['MRHN']);person=byid.get(i)
        if person and norm(person['name'])==norm(holder):continue
        protected.add(i)
        if person:collisions[i]=person['name']
    return protected,collisions


def historical_safe_plan(parent_path,registry):
    parent_path=inside(parent_path,WORK);s=js(parent_path);registry=inside(registry,HERE);ids,_=validate_registry(registry)
    oldreg=Path(s['registry']);protected,collisions=record_holder_protection(oldreg);oldrows=load(oldreg);expected={str(i):max(map(int,s['validated']))+1+n for n,i in enumerate(sorted(collisions))};need(len(expected)>0,'No historical record collisions to migrate');newrows=load(registry)
    for x in oldrows:
        i=x['portrait_id']
        if i in expected:x['portrait_id']=str(expected[i]);x['reason']='append: protects historical SMRC record portrait'
    need(oldrows==newrows,'Historical-safe registry is not exact approved record-slot reassignment')
    for a,j in expected.items():
        b=str(j);v=s['validated'].pop(a);need(s['replace'].pop(a)==v['png'],'Historical slot was not a retained portrait');s['validated'][b]=v;s['append'][b]=v['png'];s['assignments'][b]=v
    s['registry']=str(registry);s['registry_sha256']=H(registry);s['historical_preservation_reassignments']=expected;s['parent_plan']=str(parent_path);s['parent_plan_sha256']=H(parent_path)
    protected_after,collisions_after=record_holder_protection(registry);need(not collisions_after and protected==protected_after,'Historical record slot protection failed')
    return s

def verify_packed_mapping(proposal,plan_path,archive,report,stock):
    """Native cache converts logical PLAY.PSXP to raw archive member PSXP+1.
    The stock cache also clamps to raw 1910 until a verified runtime fix is active.
    """
    r=js(report);need(r['plan_sha256']==H(plan_path) and r['candidate_sha256']==H(archive),'Pack report not bound to exact plan/archive');need(r.get('id_offset',r.get('logical_to_raw_offset'))==1 and all(r[k]==1 for k in ('id_offset','logical_to_raw_offset') if k in r),'Portrait archive must use verified native PSXP+1 mapping; ordinal-only report rejected')
    logical_replace=set(map(int,proposal['replace']));logical_append=set(map(int,proposal['append']));need(set(r['replacements'])==logical_replace and set(r['appends'])==logical_append and set(r.get('reserved_missing',[]))==set(proposal['reserved_missing']),'Packed logical ID sets differ')
    raw_replace={i+1 for i in logical_replace};raw_append={i+1 for i in logical_append}
    if 'logical_to_raw' in r:need(r['logical_to_raw']=={str(i):i+1 for i in logical_replace|logical_append},'Packed native ID map differs from PSXP+1')
    else:need('raw_replacements' in r and 'raw_appends' in r,'Explicit native resource mapping missing')
    if 'raw_replacements' in r:need(set(r['raw_replacements'])==raw_replace and set(r['raw_appends'])==raw_append,'Packed raw IDs do not equal logical PSXP+1')
    original=resolve_artifact(stock).read_bytes();need(byteshash(original)==STOCK_SHA and r['parent_sha256']==STOCK_SHA,'Unrecognized stock portrait archive');h0,before=parse(original);h1,after=parse(resolve_artifact(archive).read_bytes());need(h0[:14]==h1[:14] and r['output_count']==len(after),'Wrong native archive header/count');
    end=max(raw_append,default=len(before)-1)+1;need(len(after)==end,'Packed member count inconsistent with raw PSXP+1')
    reserved=set(range(len(before),len(after)))-raw_append;need(set(r.get('raw_reserved_missing',r.get('unreferenced_raw_padding',[])))==reserved,'Wrong raw reserved gap IDs');need(all(after[i]==before[1]for i in reserved),'Reserved gap must be exact stock blank member1, never player art')
    need(all(after[i]==v for i,v in enumerate(before)if i not in raw_replace),'Unrelated original stock member differs');need(0 not in raw_replace and 1 not in raw_replace,'Stock sentinel and logical-zero blank must remain protected')
    hist={int(x['PSXP'])+1 for x in load(DB/'TEMPLATES.PLAY.csv')if not (1<=int(x['TGID'])<=32 or int(x['TGID'])==1009)};need(not hist.intersection(raw_replace|raw_append|reserved),'Historical/fictional PLAY references collide with raw member changes or reserved gaps');record_ids,record_conflicts=record_holder_protection(Path(proposal['registry']));need(not record_conflicts,'Historic SMRC player portraits conflict with current replacements');need(not {i+1 for i in record_ids}.intersection(raw_replace|raw_append|reserved),'Historical SMRC stock slots altered')
    approved=set(map(int,proposal['validated']));need(approved==logical_replace|logical_append,'Packed IDs differ from validated set');digests=set()
    for i in approved:
        member=after[i+1];digest=byteshash(member.decoded());need(digest==r['packed_member_sha256'][str(i)] and digest not in digests,f'Wrong or duplicate packed native payload {i} -> {i+1}');digests.add(digest)
    return {'id_offset':1,'logical_validated':len(approved),'raw_validated':len(digests),'raw_reserved_missing':sorted(reserved),'raw_count':len(after),'historical_raw_references_protected':len(hist),'historical_record_raw_references_protected':len(record_ids),'untouched_stock_members':len(before)-len(raw_replace),'runtime_requirement':'Native portrait cache raw index clamp must admit at least '+str(max((i+1 for i in approved),default=1))+'; stock clamp 1910 is insufficient for appended IDs.'}

def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='mode',required=True);plan=sub.add_parser('plan');plan.add_argument('--registry',type=Path,default=HERE/'Research Inputs/Identity Provenance/Complete Portrait Matches.csv');plan.add_argument('--pair',action='append',nargs=3,required=True,metavar=('MANIFEST','DOWNLOAD','NORMALIZED'));plan.add_argument('--output',type=Path,required=True);plan.add_argument('--allow-subset',action='store_true');protect=sub.add_parser('protect-records');protect.add_argument('--parent-plan',required=True,type=Path);protect.add_argument('--registry-output',required=True,type=Path);protect.add_argument('--output',required=True,type=Path);build=sub.add_parser('build');build.add_argument('--plan',required=True,type=Path);build.add_argument('--archive',required=True,type=Path);build.add_argument('--report',required=True,type=Path);build.add_argument('--stock',required=True,type=Path);build.add_argument('--output',required=True,type=Path);args=p.parse_args()
    if args.mode=='plan':
        out=inside(args.output,WORK);need(not out.exists(),'Output already exists');proposal=build_plan(args.registry,args.pair,args.allow_subset);out.parent.mkdir(parents=True,exist_ok=True);out.write_text(serial(proposal),encoding='utf8');print('Validated',len(proposal['validated']),'held',len(proposal['held']),'assignments',len(proposal['assignments']),'unassigned reserved slots',len(proposal['reserved_missing']),'plan',H(out));return
    if args.mode=='protect-records':
        parent=inside(args.parent_plan,WORK);s=js(parent);registry=inside(args.registry_output,HERE);out=inside(args.output,WORK);need(not registry.exists() and not out.exists(),'Outputs already exist');source=Path(s['registry']);_,collisions=record_holder_protection(source);rows=load(source);expected={str(i):max(map(int,s['validated']))+1+n for n,i in enumerate(sorted(collisions))};need(expected,'No historical record collisions');need(max(expected.values())<=LIMIT,'New historical preservation assignments exceed native PSXP capacity')
        for x in rows:
            i=x['portrait_id']
            if i in expected:x['portrait_id']=str(expected[i]);x['reason']='append: protects historical SMRC record portrait'
        registry.parent.mkdir(parents=True,exist_ok=True)
        with registry.open('x',encoding='utf8',newline='')as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
        safe=historical_safe_plan(parent,registry);out.parent.mkdir(parents=True,exist_ok=True);out.write_text(serial(safe),encoding='utf8');print('Protected',len(expected),'historical record slots; plan:',H(out),'registry:',H(registry));return
    path=inside(args.plan,WORK);s=js(path);pairs=[(x['manifest'],x['download_receipt'],x['normalized_receipt'])for x in s['inputs']]
    if 'parent_plan' in s:parent=inside(s['parent_plan'],WORK);original=js(parent);need(H(parent)==s['parent_plan_sha256'] and original==build_plan(Path(original['registry']),pairs,original['allow_subset']),'Historical parent plan differs from acquisition validation');need(s==historical_safe_plan(parent,Path(s['registry'])),'Historical-preservation plan differs from recomputed mapping')
    else:need(s==build_plan(Path(s['registry']),pairs,s['allow_subset']),'Plan differs from recomputed receipt validation')
    archive=inside(args.archive,ART);report=inside(args.report,WORK);mapping=verify_packed_mapping(s,path,archive,report,inside(args.stock,ROOT));
    t=defaultdict(dict);u=defaultdict(dict)
    for i,x in s['assignments'].items():g=x['pgid'];old=x['original_portrait_id'];t[5][g]=(old,int(i));u[x['team_member']][g]=(old,int(i))
    out=inside(args.output,WORK);need(not out.exists(),'Output already exists');data={};receipts={};
    for name,changes in [('DB_TEMPLATES.dat',t),('DB_TEAMS.dat',u)]:
        base=(STAGE/name).read_bytes();need(byteshash(base)==PINS[name],f'Locked source database drift: {name}');candidate,diff=edit_archive(base,changes);data[name]=candidate;receipts[name]={'source_sha256':byteshash(base),'candidate_sha256':byteshash(candidate),'changes':diff}
    need(len(receipts['DB_TEMPLATES.dat']['changes'])==len(receipts['DB_TEAMS.dat']['changes'])==len(s['assignments']),'Mirror edit counts differ');verification=verify_native_pair(data,s);out.mkdir(parents=True);[ (out/name).write_bytes(blob) for name,blob in data.items() ];(out/'Receipt.json').write_text(serial({'plan_sha256':H(path),'archive_sha256':H(archive),'pack_report_sha256':H(report),'validated':len(s['validated']),'held':len(s['held']),'native_readback':verification,'native_archive_mapping':mapping,'archives':receipts}));print('Isolated database candidate:',len(s['assignments']),'mirrored PSXP edits only')
if __name__=='__main__':main()







