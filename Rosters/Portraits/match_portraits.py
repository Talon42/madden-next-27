"""Match current NFL/FA PLAY identities to pinned NFLverse headshot references; no game writes."""
from pathlib import Path
import argparse,csv,hashlib,json,re,unicodedata
from collections import Counter,defaultdict
from urllib.parse import urlsplit
from portrait_paths import resolve_artifact
HERE=Path(__file__).resolve().parent; MODS=HERE.parents[1]
BASE=MODS/'Database/TEMPLATES.PLAY.csv'; CROSS=MODS/'Rosters/Working Data/CareerStats/opening_identity_crosswalk.csv'; SOURCES=HERE/'Research Inputs'
START=1916; LIMIT=8191

def rows(p):
    with resolve_artifact(p).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def digest(p):return hashlib.sha256(resolve_artifact(p).read_bytes()).hexdigest()
def norm(s):return re.sub('[^a-z0-9]','',unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower())
def one(seq,key):
    result={}
    for v in seq:
        k=v[key]
        if not k:continue
        if k in result:raise ValueError(f'Duplicate {key}: {k}')
        result[k]=v
    return result

def nflurl(url):
    url=url.strip();u=urlsplit(url)
    if not url:return ''
    if u.scheme!='https' or u.hostname not in {'static.www.nfl.com','static.nfl.com','media.nfl.com'} or u.username or u.password:raise ValueError('Unexpected NFL source URL')
    if re.search(r'placeholder|silhouette|(^|/)default[./]',u.path,re.I):return ''
    return url

def output(path,records):
    with path.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(records[0]));w.writeheader();w.writerows(records)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--start',type=int,default=START);ap.add_argument('--registry',type=Path,help='Previous matched CSV: preserve GSIS IDs across roster changes');ap.add_argument('--output',type=Path,default=HERE/'Research Inputs/Identity Provenance/Portrait Matches.csv');a=ap.parse_args();
    if not a.output.resolve().is_relative_to(HERE):raise ValueError('Output must stay inside Rosters/Portraits')
    inputs=[BASE,CROSS,SOURCES/'players.csv',SOURCES/'roster_2026.csv']; source_receipt=json.loads((SOURCES/'Sources.json').read_text());
    for p in inputs[2:]:
        if digest(p)!=source_receipt[p.name]['sha256']:raise ValueError(f'NFLverse source changed: {p}')
    allp,prior,master,rosters=map(rows,inputs);active=lambda x:1<=int(x['TGID'])<=32 or int(x['TGID'])==1009
    modern=[v for v in allp if active(v)];historical=[v for v in allp if not active(v)];lookup=one(prior,'PGID');one(prior,'GSIS_ID');m=one(master,'gsis_id');one(modern,'PGID');one(modern,'POID')
    roster=defaultdict(list)
    for v in rosters:
        if v['gsis_id']:roster[v['gsis_id']].append(v)
    # Prior confirmed ID crosswalk joins by multiple game identity fields, never by a recycled portrait slot or name alone.
    oldids=Counter(int(v['PSXP']) for v in modern if int(v['PSXP']));historicids={int(v['PSXP']) for v in historical if int(v['PSXP'])};reserved={int(v['PSXP']) for v in allp if int(v['PSXP'])};
    if a.start<=max(reserved,default=0):raise ValueError('Append start overlaps existing PLAY portrait IDs')
    prior_registry=one(rows(a.registry),'gsis_id') if a.registry else {}; registry_ids={int(v['portrait_id']) for v in prior_registry.values() if int(v['portrait_id'])};
    if len(registry_ids)!=len(prior_registry):raise ValueError('Duplicate/zero previous registry portrait IDs')
    result=[];nextid=a.start;used=set();missing=[]
    for v in sorted(modern,key=lambda x:int(x['PGID'])):
        old=int(v['PSXP']);q=lookup.get(v['PGID']); status='matched';reason='';g=''; nfl={}; rr=[]; dob_conflict=False; u1=u2=espn=''; new=0;method='';
        if not q or any(q[k]!=v[k]for k in ['PGID','POID','PFNA','PLNA','TGID']):status='unresolved';reason='no exact current-row identity crosswalk'
        elif not q['GSIS_ID']:status='unresolved';reason='crosswalk unresolved; no verified external identity'
        else:
            g=q['GSIS_ID']; nfl=m.get(g,{});rr=roster[g];method=q['match_method']
            if not nfl:raise ValueError(f'Missing confirmed GSIS {g}')
            if norm(q['nfl_name'])!=norm(nfl['display_name']):raise ValueError(f'Conflicting GSIS master name {g}')
            if q['PFR_ID'] and q['PFR_ID']!=nfl['pfr_id']:raise ValueError(f'Conflicting PFR {g}')
            if q['birth_date'] and q['birth_date']!=nfl['birth_date']:raise ValueError(f'Conflicting master DOB {g}')
            for r in rr:
                if r['espn_id'] and nfl['espn_id'] and r['espn_id']!=nfl['espn_id']:raise ValueError(f'Conflicting roster ESPN {g}')
                if r['birth_date'] and nfl['birth_date'] and r['birth_date']!=nfl['birth_date']:dob_conflict=True
            espn=nfl['espn_id'] or next((r['espn_id']for r in rr if r['espn_id']),'')
            if espn and not espn.isdecimal():raise ValueError(f'Non-numeric ESPN {g}')
            rosterurls=sorted({nflurl(r['headshot_url'])for r in rr if r['headshot_url']}); murl=nflurl(nfl['headshot']);u1=rosterurls[0] if rosterurls else murl;u2=murl if murl!=u1 else next((u for u in rosterurls if u!=u1),'')
            if not u1 and not espn:status='unresolved';reason='no verified photo URL or ESPN ID'
        if status=='matched':
            if g in prior_registry:
                new=int(prior_registry[g]['portrait_id']); reason='prior GSIS registry';
                if new in historicids or (new!=old and new in reserved): raise ValueError(f'Registry conflicts with existing other identity {g}: {new}')
            elif old and oldids[old]==1 and old not in historicids and old not in registry_ids:new=old;reason='preserve uniquely assigned ID'
            else:
                while nextid in reserved|registry_ids|used:nextid+=1
                new=nextid;nextid+=1;reason='append: missing original ID' if old==0 else 'append: original ID shared'
            if not 0<new<=LIMIT or new in used:raise ValueError(f'Invalid/duplicate assigned ID {new}')
            used.add(new)
        if status!='matched':missing.append(v['PGID'])
        result.append(dict(status=status,portrait_id=new,original_portrait_id=old,reason=reason,pgid=v['PGID'],poid=v['POID'],tgid=v['TGID'],name=v['PFNA']+' '+v['PLNA'],position=v['PPOS'],age=v['PAGE'],gsis_id=g,pfr_id=nfl.get('pfr_id',''),nfl_name=nfl.get('display_name',''),nfl_position=nfl.get('position',''),birth_date=nfl.get('birth_date',''),latest_team=nfl.get('latest_team',''),roster_2026_teams='|'.join(sorted({r['team']for r in rr})),roster_2026_dob_conflict=str(dob_conflict),match_method=method,match_evidence=q['evidence'] if q else '',nflverse_url=u1,nfl_url=u2,espn_id=espn))
    matched=[v for v in result if v['status']=='matched'];one(matched,'gsis_id');one(matched,'espn_id');one(matched,'nflverse_url');
    urls={}
    for v in matched:
        for key in ('nflverse_url','nfl_url'):
            u=v[key];
            if u and u in urls and urls[u]!=v['gsis_id']:raise ValueError(f'Photo URL shared across identities: {u}')
            if u:urls[u]=v['gsis_id']
    a.output.parent.mkdir(parents=True,exist_ok=True);output(a.output,matched);output(a.output.with_name('Unresolved Portraits.csv'),[v for v in result if v['status']!='matched']);summary=dict(inputs={str(p.relative_to(MODS)):digest(p) for p in inputs},sources=source_receipt,active=len(modern),matched=len(matched),unresolved=len(missing),assigned=Counter(v['reason']for v in matched),min_added_id=min((int(v['portrait_id'])for v in matched if int(v['portrait_id'])>=a.start),default=0),max_added_id=max((int(v['portrait_id'])for v in matched if int(v['portrait_id'])>=a.start),default=0),nfl_primary=sum(bool(v['nflverse_url'])for v in matched),espn_only=sum(not v['nflverse_url'] and bool(v['espn_id'])for v in matched),roster2026_dob_conflicts=sum(v['roster_2026_dob_conflict']=='True' for v in matched),historic_collision_slots=sorted(set(oldids)&historicids),manifest_sha256=digest(a.output),unresolved_sha256=digest(a.output.with_name('Unresolved Portraits.csv')))
    (a.output.with_name('Portrait Match Receipt.json')).write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary,indent=2))
if __name__=='__main__':main()

