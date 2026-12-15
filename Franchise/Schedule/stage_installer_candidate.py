"""Stage a separate Madden franchise candidate; never writes production manifests."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / 'Rosters'))
from db_reader import archive_layout, directory, read_table, need
from build_roster import member
from owfw_canary import extended_week_curve

PINS = {
    'stock-templates': '14506eb0c7d200a49bfbed9e773a63e31f0fac72a9fd2b6ba2fc5214ee63c2ae',
    'controller-templates': '37efb84feef0953bd2d259069bb9b3a96fa25ccc18921b795dd6070630b45aea',
    'franchise-templates': 'fdb1199897ef70058254d53474eb6c5de81e008d22c01fc58fd6a6237f771b02',
    'stock-roster': 'ce550fb2c3eacedae235dafb1c5c605d6dedb455f1daa518c7a4f2e6bbe5b639',
    'franchise-roster': 'cbde0dbf13e6d779ece8c62c8ccdc5af338b5cfc348841d634ce9ea4be5c070d',
    'stock-streamed': 'd6eecc2db3f63626d51679e0e91d4df9c9bccbb159932262e9a964222b3f02ae',
    'franchise-streamed': 'fb0b733cd91cb1c53d79dfac3bfb732a6ac6654f940ded0110c3038180680591',
}


def digest(data):
    return sha256(data).hexdigest()


def pinned(path, role):
    data = path.read_bytes()
    need(digest(data) == PINS[role], f'Unexpected {role}: {path}')
    return data


def changed_members(before, after):
    n = len(archive_layout(before)[1])
    m = len(archive_layout(after)[1])
    need(n <= m, 'Archive member removed')
    return {i for i in range(m) if i >= n or member(before,i) != member(after,i)}


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2)+'\n', encoding='utf-8')


def stage(vanilla, verified, controller_path, dll_path, dest):
    vanilla = vanilla / 'data0'
    verified = verified / 'data0'
    stock = pinned(vanilla/'DB_TEMPLATES.dat','stock-templates')
    controller = pinned(controller_path,'controller-templates')
    combined = pinned(verified/'DB_TEMPLATES.dat','franchise-templates')
    needed = changed_members(stock, controller)
    need(needed == {4}, 'Controller-only archive no longer matches member claims')
    need(changed_members(controller,combined) == {1,2,3,5,9,12},
         'Franchise changes exceed the approved member claims')
    need(all(member(controller,i) == member(combined,i) for i in needed),
         'Combined archive lost the controller changes')
    db = member(combined,3)
    tables = {n:read_table(db,a,b) for n,a,b in directory(db)[1]}
    need(tables['PROR'].cap == 4096 and tables['OTIW'].cap == 704,
         'Missing verified live franchise capacities')
    pinned(vanilla/'DB_TEAMS.dat','stock-roster')
    roster = pinned(verified/'DB_TEAMS.dat','franchise-roster')
    streamed = extended_week_curve(pinned(vanilla/'StreamedData.db','stock-streamed'))
    need(streamed == pinned(verified/'StreamedData.db','franchise-streamed'),
         'Generated weekly tuning differs from the tested file')
    dll = dll_path.read_bytes()
    need(b'MaddenGameplayTickV1\0' in dll and dll_path.name.casefold()=='gameplay.dll',
         'Not a versioned Gameplay.dll')
    need('Franchise2026.enabled'.encode('utf-16-le') in dll and
         'FranchiseProbe.flag'.encode('utf-16-le') not in dll and
         'GameplayProbeBase.dll'.encode('utf-16-le') not in dll and
         'FranchiseOffseasonProbe.flag'.encode('utf-16-le') not in dll,
         'Diagnostic wrapper or non-candidate runtime provided')
    folders = sorted(f.parent for f in REPO.glob('*/mod.json'))
    expected = {'borderless-window','controller-config','gameplay-kickoff'}
    manifests = {f.name:json.loads((f/'mod.json').read_text(encoding='utf-8-sig')) for f in folders}
    need(expected <= {m['id'] for m in manifests.values()}, 'Reaudit production catalog before staging')
    dest.mkdir(parents=False,exist_ok=False)

    def payload(out, manifest, name, file, target, old, data):
        path='Assets/'+file
        p=out/path
        p.parent.mkdir(exist_ok=True)
        p.write_bytes(data)
        h=digest(data)
        manifest['assets'].append(dict(id=name,path=path,sha256=h))
        manifest['operations'].append(dict(type='addFile' if old=='absent' else 'replaceFile',
            target=target,expectedSha256=old,resultSha256=h,asset=name))

    for f in folders:
        m=manifests[f.name]
        out=dest/f.name
        out.mkdir()
        data={}
        for asset in m['assets']:
            source = f/asset['path']
            if m['id']=='gameplay-kickoff' and asset['id']=='gameplay-dll':
                raw=dll
                m['version']='1.4.0'
                h=asset['sha256']=digest(raw)
                op=next(o for o in m['operations'] if o['asset']=='gameplay-dll')
                op['resultSha256']=h
            elif m['id']=='controller-config' and asset['id']=='button-labels':
                continue
            else:
                raw=source.read_bytes()
                need(digest(raw)==asset['sha256'].lower(),f'Asset pin mismatch: {source}')
            data[asset['id']]=raw
            p=out/asset['path']
            p.parent.mkdir(parents=True,exist_ok=True)
            p.write_bytes(raw)
        if m['id']=='controller-config':
            m['version']='1.2.0'
            m['dependencies'].append(dict(id='franchise-2026',version='=1.0.0'))
            m['assets']=[a for a in m['assets'] if a['id'] in data]
            removed=[o for o in m['operations'] if o['target'].lower()=='data0/db_templates.dat']
            need(len(removed)==1 and removed[0]['asset']=='button-labels' and
                 removed[0]['expectedSha256']==PINS['stock-templates'] and
                 removed[0]['resultSha256']==PINS['controller-templates'],
                 'Controller template operation changed')
            m['operations']=[o for o in m['operations'] if o not in removed]
        write_json(out/'mod.json',m)

    out=dest/'Franchise'
    out.mkdir()
    m=dict(schemaVersion=1,id='franchise-2026',name='2026 Franchise data and calendar',
           version='1.0.0',category='Standard',conflicts=[],
           dependencies=[dict(id='gameplay-kickoff',version='=1.4.0')],assets=[],operations=[])
    payload(out,m,'combined-templates','DB_TEMPLATES.dat','data0/DB_TEMPLATES.dat',
            PINS['stock-templates'],combined)
    payload(out,m,'modern-roster','DB_TEAMS.dat','data0/DB_TEAMS.dat',
            PINS['stock-roster'],roster)
    payload(out,m,'weekly-tuning','StreamedData.db','data0/StreamedData.db',
            PINS['stock-streamed'],streamed)
    payload(out,m,'franchise-enable','Franchise2026.enabled','Franchise2026.enabled',
            'absent',b'Madden 05 Franchise 2026\n')
    write_json(out/'mod.json',m)
    owners={}
    for man in [*manifests.values(),m]:
        for o in man['operations']:
            target=o['target'].replace('\\','/').casefold()
            need(target not in owners,f'Duplicate candidate target: {target}')
            owners[target]=man['id']
    write_json(dest/'assembly-receipt.json',
               {'inputPins':PINS,'owners':owners,'outputSha256':{
                'Gameplay.dll':digest(dll),'DB_TEMPLATES.dat':digest(combined),
                'DB_TEAMS.dat':digest(roster),'StreamedData.db':digest(streamed)},
                'DB_TEMPLATES.dat':{'controller-config':[4],'franchise-2026':[1,2,3,5,9,12]}})
    print('Staged',len(owners),'unique installer targets.')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ('vanilla','verified','controller','dll','dest'):
        p.add_argument('--'+arg,required=True,type=Path)
    a=p.parse_args()
    stage(a.vanilla,a.verified,a.controller,a.dll,a.dest)
