"""Promote the Xidi-only controller trial to a separate full installer catalog."""
import argparse, hashlib, importlib.util, io, json, struct, sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'Rosters'))
from build_roster import member
from cap_builtin_rosters import changed_members
from current_roster import verify_pair
from graphlib import TopologicalSorter

def module(name,path):
    s=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m
delta=module('delta',ROOT/'Installer_Source/Tools/Make-BinaryDelta.py')
sha=lambda b:hashlib.sha256(b).hexdigest()
def need(ok,s):
    if not ok:raise ValueError(s)
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def write(p,d):p.write_text(json.dumps(d,indent=2)+'\n',encoding='utf-8')
def verify_delta(old,patch):
    magic,total,count=struct.unpack_from('<8sQI',patch)
    need(magic==b'M05DLTA1','Wrong delta magic')
    at=20; result=bytearray()
    for _ in range(count):
        op,n=struct.unpack_from('<BQ',patch,at); at+=9
        if op==0:
            off,=struct.unpack_from('<Q',patch,at);at+=8
            need(off+n<=len(old),'Delta copy exceeds input')
            result+=old[off:off+n]
        elif op==1:
            need(at+n<=len(patch),'Delta literal exceeds patch')
            result+=patch[at:at+n];at+=n
        else:raise ValueError('Bad delta op')
    need(at==len(patch) and len(result)==total,'Wrong delta output size')
    return bytes(result)

PINS={
'Xidi.ini':'a2b56f846dc70bfb150b1ef18c4206691bf8fbe0ec895fd690a8ff8307c467bd',
'data0/DB_TEMPLATES.dat':'145d7f082bc0ec137e83c34c16460e2554334a47dd2e8b652ca97236212be00d',
'data1/STADATA.dat':'60ffb3e8b75baa4b28223dee4d077d7b3bc18d717153f43969a015a90adac0c0',
'MaddenNext27.exe':'2565ef3b55d60a31cacf4873f69eaa48b31c9705c3304af7f0564ee1b226aFC6'.lower(),
}
def stage(prior,installed,stock,dest):
    raw={k:(installed/k).read_bytes() for k in PINS if not k.endswith('.exe')}
    for k,v in raw.items():need(sha(v)==PINS[k],f'Tested input drift: {k}')
    menu='data0/DB_TEMPLATES.dat'
    recv='data1/STADATA.dat'
    base=(prior/'Franchise/Assets/DB_TEMPLATES.dat').read_bytes()
    teams=(prior/'Franchise/Assets/DB_TEAMS.dat').read_bytes()
    need(changed_members(base,raw[menu])=={4},'Combined archive changed outside controller labels')
    need((installed/'data0/DB_TEAMS.dat').read_bytes()==teams,'Installed team roster drift')
    verify_pair((raw[menu],teams))
    orig=(stock/recv).read_bytes()
    need(sha(orig)=='7ca1962d5561f1fd3d98b367da8c633b3e6ca615a6d5ee07828d5e417a073fcb','Wrong receiver baseline')
    stream=io.BytesIO();delta.encode(orig,raw[recv],stream);patch=stream.getvalue()
    need(verify_delta(orig,patch)==raw[recv],'Receiver delta readback failed')
    inputs={}; mods={}; targets={}
    for f in sorted(prior.glob('*/mod.json')):
        m=read(f); ident=m['id']
        need(ident not in mods,f'Duplicate mod: {ident}')
        if ident=='franchise-2026':
            need(m['version']=='1.1.0','Unexpected franchise build')
            m['version']='1.1.1'
        if ident=='controller-config':
            need(m['version']=='1.2.1','Unexpected controller build')
            m['version']='1.3.0'
            [d]=[d for d in m['dependencies'] if d['id']=='franchise-2026']
            need(d['version']=='=1.1.0','Unexpected controller dependency')
            d['version']='=1.1.1'
        for a in m['assets']:
            ak=a['id']; key=a['path']; file=(f.parent/key).resolve()
            need(file.is_relative_to(f.parent.resolve()),'Asset outside its mod')
            content=file.read_bytes()
            need(sha(content)==a['sha256'],f'Inherited payload drift: {file}')
            replacement=None
            if ident=='franchise-2026' and ak=='combined-templates':replacement=(raw[menu],raw[menu],menu)
            if ident=='controller-config' and ak=='receiver-badges':replacement=(patch,raw[recv],recv)
            if ident=='controller-config' and ak=='xidi-config':replacement=(raw['Xidi.ini'],raw['Xidi.ini'],'Xidi.ini')
            if replacement:
                content,after,target=replacement
                [op]=[op for op in m['operations'] if op['asset']==ak and op['target']==target]
                if op['expectedSha256']!='absent':
                    need(sha((stock/target).read_bytes())==op['expectedSha256'],f'Wrong stock {target}')
                a['sha256']=sha(content)
                op['resultSha256']=sha(after)
            inputs[f.parent.name,key]=content
        for op in m['operations']:
            t=op['target'].replace('\\','/').casefold()
            need(t not in targets,f'Duplicate install target: {t}')
            targets[t]=ident
        mods[ident]=(f.parent.name,m)
    need(set(mods)=={'franchise-2026','controller-config','gameplay-kickoff','borderless-window'},'Wrong catalog scope')
    need(targets[menu.lower()]=='franchise-2026' and targets[recv.lower()]=='controller-config','Wrong archive owners')
    need(len(targets)==20,'Catalog dropped install operations')
    order=list(TopologicalSorter({k:{d['id'] for d in m['dependencies']} for k,(_,m) in mods.items()}).static_order())
    for k,(_,m) in mods.items():
        for d in m['dependencies']:
            version=mods[d['id']][1]['version']; rule=d['version']
            if rule.startswith('='):need(version==rule[1:],f'Dependency mismatch: {k}')
            else:
                lo,hi=rule.split()
                key=lambda z:tuple(map(int,z.split('.')))
                need(lo.startswith('>=') and hi.startswith('<') and key(lo[2:])<=key(version)<key(hi[1:]),f'Dependency mismatch: {k}')
    dest.mkdir(exist_ok=False)
    for (folder,p),content in inputs.items():
        out=dest/folder/p;out.parent.mkdir(parents=True,exist_ok=True);out.write_bytes(content)
        need(sha(out.read_bytes())==sha(content),f'Bad staged write: {out}')
    for folder,m in mods.values():write(dest/folder/'mod.json',m)
    write(dest/'assembly-receipt.json',dict(prior=str(prior),tested=PINS,targets=targets,
          order=order,modVersions={k:m['version'] for k,(_,m) in mods.items()},externalMemoryWrites=False))
    print(f'{len(targets)} unique targets verified. Controller 1.3.0 with Franchise 1.1.1; no setup built.')
    return patch

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('prior','installed','stock','dest'):p.add_argument('--'+k,required=True,type=Path)
    a=p.parse_args()
    stage(*(getattr(a,k).resolve() for k in ('prior','installed','stock','dest')))
