"""Stage verified roster as the single franchise archive writer; no installer build."""
import argparse,json
from pathlib import Path
import sys
from hashlib import sha256

REPO=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(REPO/'Rosters'))
import current_roster as roster
from build_roster import member,unpack

FILES=('DB_TEMPLATES.dat','DB_TEAMS.dat')
EXPECTED={
    FILES[0]:'2295ab750ef3305b1b33285b384ef0c48b8e05ebc3884111ac42c830499bac9c',
    FILES[1]:'defce04dacb24e93b4d091215b42a2c4f671ac0f7a75e445ff9b95236528e4f3'}
PRIOR={
    FILES[0]:'fdb1199897ef70058254d53474eb6c5de81e008d22c01fc58fd6a6237f771b02',
    FILES[1]:'cbde0dbf13e6d779ece8c62c8ccdc5af338b5cfc348841d634ce9ea4be5c070d',
    'Gameplay.dll':'fbd52c8cae2a09d888017e1292babbb97baadf417f00acd6552dfc19276c2ec9',
    'StreamedData.db':'fb0b733cd91cb1c53d79dfac3bfb732a6ac6654f940ded0110c3038180680591'}
STOCK={
    FILES[0]:'14506eb0c7d200a49bfbed9e773a63e31f0fac72a9fd2b6ba2fc5214ee63c2ae',
    FILES[1]:'ce550fb2c3eacedae235dafb1c5c605d6dedb455f1daa518c7a4f2e6bbe5b639'}
FLOORS={0:2,1:3,2:0,3:4,4:2,5:4,6:4,7:2,10:4,12:3,13:4,14:2,16:4,17:2,18:2,19:1,20:1}
GROUP={9:5,8:6,11:10,15:13}
VERSIONS={'franchise-2026':('1.0.0','1.1.0'),'controller-config':('1.2.0','1.2.1')}
def digest(data):return sha256(data).hexdigest()
def jread(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def jwrite(p,m):p.write_text(json.dumps(m,indent=2)+'\n',encoding='utf-8')
def need(ok,msg):
    if not ok:raise ValueError(msg)
def verify(install,prior,dest):
    from collections import Counter
    data, _, clean=roster.check(install,roster.CURRENT)
    need(clean and roster.hashes(data)==EXPECTED,'Approved roster or canonical receipt has changed')
    _, teams, charts=roster.verify_pair(data)
    for t in roster.CLUBS:
        raw=Counter(r['PPOS'] for r in teams[t])
        groups=Counter(GROUP.get(r['PPOS'],r['PPOS']) for r in teams[t])
        need(all(groups[p]>=v for p,v in FLOORS.items()) and 2<=raw[13] and 2<=raw[15]
             and raw[19]==raw[20]==1 and len(teams[t])<=55,f'Team minimum/cap failed: {t}')
    countfa=len(teams[roster.FA])
    fa=Counter(p['PPOS'] for p in teams[roster.FA])
    need(countfa==622 and fa[13]==15 and fa[15]==17 and fa[14]==24,'Free agency does not match approved roster')
    need(digest((install/'Gameplay.dll').read_bytes())==PRIOR['Gameplay.dll'],'Installed gameplay is not the known release runtime')
    need(digest((install/'data0'/'StreamedData.db').read_bytes())==PRIOR['StreamedData.db'],'Installed schedule tuning drift')
    original={k:(prior/'Franchise'/'Assets'/k).read_bytes() for k in (*FILES,'StreamedData.db')}
    need(all(digest(v)==PRIOR[k] for k,v in original.items()),'Prior franchise payload drift')
    diffs=[roster.changed_members(original[k],blob) for k,blob in zip(FILES,data)]
    need(diffs[0]=={5} and diffs[1] and diffs[1]<={*range(32),228},'Roster changed unrelated archive members')
    need(member(data[0],4)==member(original[FILES[0]],4),'Controller labels changed')
    live=unpack(member(data[0],3))
    need(live['PROR'].cap==4096 and live['OTIW'].cap==704 and
         live['DCHT'].cap>=sum(map(lambda i:len(charts[i]),roster.CLUBS)),'Missing schedule/franchise capacities')
    mods={}; payloads={}; owners={}
    replacer=dict(zip(FILES,data))
    for f in sorted(prior.glob('*/mod.json')):
        m=jread(f); mid=m['id']
        need(mid not in mods,f'Duplicate mod {mid}')
        if mid in VERSIONS:
            old,new=VERSIONS[mid]; need(m['version']==old,f'Unexpected version of {mid}')
            m['version']=new
        if mid=='controller-config':
            deps=[d for d in m['dependencies'] if d['id']=='franchise-2026']
            need(len(deps)==1 and deps[0]['version']=='=1.0.0','Unexpected controller dependency')
            deps[0]['version']='=1.1.0'
        for a in m['assets']:
            path=(f.parent/a['path']).resolve()
            need(path.is_relative_to(f.parent.resolve()),f'Unsafe asset path {path}')
            raw=path.read_bytes()
            need(digest(raw)==a['sha256'],f'Prior asset drift: {path}')
            if mid=='gameplay-kickoff' and a['id']=='gameplay-dll':
                need(digest(raw)==PRIOR['Gameplay.dll'],'Unknown or debug gameplay DLL')
            if mid=='franchise-2026' and path.name in FILES:
                k=path.name
                need(digest(raw)==PRIOR[k],'Prior roster asset drift')
                ops=[o for o in m['operations'] if o['asset']==a['id']]
                need(len(ops)==1 and ops[0]['target']==f'data0/{k}' and ops[0]['type']=='replaceFile' and
                     ops[0]['expectedSha256']==STOCK[k] and ops[0]['resultSha256']==PRIOR[k],'Unexpected roster operation')
                raw=replacer[k]
                a['sha256']=ops[0]['resultSha256']=digest(raw)
            payloads[f.parent.name,a['path']]=raw
        for op in m['operations']:
            key=op['target'].replace('\\','/').casefold()
            need(key not in owners,f'Duplicate writer {key}')
            owners[key]=mid
        mods[mid]=(f.parent.name,m)
    need(set(mods)=={'franchise-2026','controller-config','borderless-window','gameplay-kickoff'},'Unexpected catalog scope')
    need(all(owners.get(('data0/'+k).lower())=='franchise-2026' for k in FILES),'Missing single writer')
    dest.mkdir(exist_ok=False)
    for (folder,path),value in payloads.items():
        p=dest/folder/path; p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(value)
    for folder,m in mods.values():jwrite(dest/folder/'mod.json',m)
    jwrite(dest/'assembly-receipt.json',dict(stockPins=STOCK,priorPins=PRIOR,rosterPins=EXPECTED,
           membersChanged=dict(zip(FILES,map(sorted,diffs))),owners=owners,freeAgents=countfa,
           verifiedRuntime=PRIOR['Gameplay.dll'],modVersions={mid:m['version'] for mid,(_,m) in mods.items()}))
    print(f'Prepared {len(mods)} mods and {len(owners)} unique install targets; roster verified against the test install.')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--install',required=True,type=Path)
    p.add_argument('--prior',required=True,type=Path)
    p.add_argument('--dest',required=True,type=Path)
    a=p.parse_args()
    verify(a.install.resolve(),a.prior.resolve(),a.dest.resolve())
