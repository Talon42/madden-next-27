"""Strict read-only NPRT001/002/003 wire validation; display tape is never mechanical state."""
from __future__ import annotations
import struct,hashlib,json
from dataclasses import dataclass
from pathlib import Path

V1=b'NPRT001\0';V2=b'NPRT002\0';V3=b'NPRT003\0'
VERSIONS=(V1,V2,V3);DISPLAY=b'NPDISP02'
HEADER=808;STATE=216;DHEADER=40;ROW=36;LIMIT=4096;MINIMUM=1200
MASK=(1<<64)-1
FIELDS=('POVR','PSPD','PSTR','PAWR','PAGI','PACC','PCTH','PCAR','PJMP','PBTK','PTAK','PTHP','PTHA','PPBK','PRBK','PKPR','PKAC','PSTA','PINJ','PTGH')
def fnv(data):
    h=1469598103934665603
    for byte in data:h=((h^byte)*1099511628211)&MASK
    return h

def save_hash(raw):
    x=(fnv(raw)^len(raw))+0x9e3779b97f4a7c15;x&=MASK
    x=((x^(x>>30))*0xbf58476d1ce4e5b9)&MASK
    x=((x^(x>>27))*0x94d049bb133111eb)&MASK
    return x^(x>>31)

def require(test,msg):
    if not test:raise ValueError(msg)

@dataclass(frozen=True)
class DisplayTape:
    year:int
    kind:int
    rows:dict
@dataclass(frozen=True)
class Wire:
    version:bytes
    save_hash:int
    seed:int
    year:int
    aged:int
    stage:int
    count:int
    mechanical_end:int
    display:DisplayTape|None
    @property
    def state_end(self):return self.mechanical_end-8

def parse(raw,expected=None,version=None,hash_fn=fnv):
    require(len(raw)>=HEADER+8,'progression truncated')
    v,h,seed,year,aged,stage,n=struct.unpack_from('<8sQQiiiI',raw)
    require(v in VERSIONS and (version is None or v==version),'progression version')
    require(n<=LIMIT,'mechanical count')
    end=HEADER+n*STATE+8
    require(end<=len(raw),'mechanical block truncated')
    require(expected is None or h==expected,'save binding mismatch')
    require(hash_fn(raw[:end-8])==struct.unpack_from('<Q',raw,end-8)[0],'mechanical checksum')
    if v!=V3:
        require(end==len(raw),'legacy unexpected suffix')
        return Wire(v,h,seed,year,aged,stage,n,end,None)
    require(h and seed,'v3 invalid seed/binding')
    require(len(raw)>=end+DHEADER+8,'display suffix truncated')
    dm,dh,ds,dy,kind,dn,res=struct.unpack_from('<8sQQiIII',raw,end)
    require(dm==DISPLAY and dh==h and ds==seed and not res,'display header/binding')
    empty=(dy==-1 and kind==0 and dn==0)
    require(empty or (0<=dy<30 and kind in (1,2) and MINIMUM<=dn<=LIMIT),'display phase/count')
    finish=end+DHEADER+ROW*dn+8
    require(finish==len(raw),'display strict EOF')
    require(hash_fn(raw[end:finish-8])==struct.unpack_from('<Q',raw,finish-8)[0],'display checksum')
    rows={}
    for off in range(end+DHEADER,finish-8,ROW):
        identity=struct.unpack_from('<4i',raw,off)
        i,p,birth,entry=identity;ratings=raw[off+16:off+36]
        require(0<=i<32768 and 0<=p<65536 and 18<=dy-birth<=60 and 0<=dy-entry<=31,'display identity')
        require(max(ratings)<=99 and identity not in rows,'display rating or duplicate')
        rows[identity]=ratings
    return Wire(v,h,seed,year,aged,stage,n,end,DisplayTape(dy,kind,rows))

def valid(raw,expected=None,version=None,hash_fn=fnv):
    try:parse(raw,expected,version,hash_fn);return True
    except (ValueError,struct.error,OverflowError):return False

def companion_names(save):
    save=Path(save)
    folder=(save.parent.parent/'Progression' if save.parent.name.casefold()=='saved' else save.parent/'Progression')
    return folder/(save.stem+'.progression'),folder/(save.name+'.progression'),save.with_suffix(save.suffix+'.progression')

def archive_companion(save,raw_save=None,version=None):
    """Resolve immutable archive paths, fail on conflicting existing companions."""
    save=Path(save);expected=save_hash(save.read_bytes() if raw_save is None else raw_save)
    entries=[p for p in companion_names(save) if p.is_file()]
    require(save.resolve()==save.absolute() and all(p.resolve()==p.absolute() for p in entries),'redirected save or companion')
    require(entries,'missing companion')
    raws=[p.read_bytes() for p in entries]
    require(all(b==raws[0] for b in raws),'ambiguous companion names')
    parse(raws[0],expected,version)
    return entries[0]


def live_runtime_version(game, requested=None):
    """Explicit request or exact approved runtime pin, never signature heuristics."""
    if isinstance(requested,str):requested=requested.encode("ascii")+b"\0"
    require(requested is None or requested in VERSIONS,"unsupported requested ledger version")
    registry=Path(__file__).resolve().with_name("Runtime Ledger Pins.json")
    if registry.is_file():
        with (Path(game)/"MaddenMods.dll").open("rb") as f:digest=hashlib.file_digest(f,"sha256").hexdigest()
        registered=json.loads(registry.read_text(encoding="utf-8-sig")).get(digest)
        if registered:
            require(isinstance(registered,dict),"invalid runtime ledger registry")
            pinned=registered["version"].encode("ascii")+b"\0"
            receipt=Path(game)/"madden05-build.json"
            require(receipt.is_file(),"missing pinned runtime receipt")
            with receipt.open("rb") as f:actual=hashlib.file_digest(f,"sha256").hexdigest()
            alternate=registered.get("receipt_sha256_alternates",[])
            require(isinstance(alternate,list) and all(isinstance(x,str) and len(x)==64 for x in alternate),"invalid alternate runtime receipts")
            require(actual in [registered["receipt_sha256"],*alternate],"runtime ledger receipt mismatch")
            require(pinned in VERSIONS and (requested is None or requested==pinned),"runtime ledger version mismatch")
            return pinned
    return requested


def resolve_requested_companion(path,save=None):
    """Historical long-name callers may resolve the exact short sibling only
    when the corresponding native save exists. Explicit research fixtures
    outside a Progression folder retain their exact supplied pathname."""
    p=Path(path)
    if save is None and p.parent.name.casefold()=='progression' and p.name.endswith('.progression'):
        name=p.name.removesuffix('.progression')
        if not name.endswith('.fra'):name+='.fra'
        candidate=p.parent.parent/name
        if candidate.is_file():save=candidate
    if save is not None:
        save=Path(save)
        if p.absolute() in tuple(q.absolute() for q in companion_names(save)):
            return archive_companion(save)
    require(p.is_file() and p.resolve()==p.absolute(),'missing or redirected companion')
    return p
