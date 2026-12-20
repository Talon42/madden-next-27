"""Extract the pinned research snapshot, or validate and extract a new RL5 upload."""
import argparse, csv, json, zlib, hashlib
from pathlib import Path


parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--upload',type=Path)
parser.add_argument('--out',type=Path)
args=parser.parse_args()
PROJECT = Path(__file__).resolve().parents[1]
out=args.out or Path('Working Data/M27')
if args.upload and not args.out:
    parser.error('--upload requires a new --out directory')
if args.upload and (not out.resolve().is_relative_to(PROJECT.parent.resolve()) or out.exists()):
    parser.error('--out must be a new directory under the project root')
raw=(args.upload or out/'ROSTER-Official').read_bytes()
if not args.upload and hashlib.sha256(raw).hexdigest()!='74156b370de1dd7f421747b015b8a5fd93cf71906b15c0d09bbcd9ebef930264':
    raise ValueError('Expected the reviewed RL5 snapshot')
if raw[:8]!=b'FBCHUNKS' or not raw[46:74].startswith(b'Madden-27-RL5-'):
    raise ValueError('Unsupported Madden 27 RL5 upload header')

class Reader:
    def __init__(self,data):
        self.data=data
        self.i=0

    def take(self,n):
        if n<0 or self.i+n>len(self.data): raise ValueError((self.i,n))
        self.i+=n
        return self.data[self.i-n:self.i]

    def number(self):
        first=self.take(1)[0]
        v=first&63
        shift=6
        c=first
        while c&128:
            c=self.take(1)[0]
            v|=(c&127)<<shift
            shift+=7
        return -v if first&64 else v

    def key(self):
        v=int.from_bytes(self.take(3),'big')
        return ''.join(chr(32+((v>>i)&63)) for i in (18,12,6,0))

    def record(self):
        row={}
        while self.data[self.i]:
            k=self.key()
            t=self.take(1)[0]
            if k in row: raise ValueError(('duplicate',k))
            if t==0: value=self.number()
            elif t==1: value=self.take(self.number()).rstrip(b'\0').decode('utf8')
            elif t==4:
                if self.take(1)!=b'\x03': raise ValueError(k)
                value=[self.record() for _ in range(self.number())]
            elif t==10: value=self.take(4).hex()
            elif t==3: value=self.record()
            else: raise ValueError((k,t,self.i))
            row[k]=value
        self.take(1)
        return row

r=Reader(zlib.decompress(raw[74:]))
r.take(16)
blobs={}
for _ in range(r.number()):
    idx=r.number()
    u=Reader(zlib.decompress(r.take(r.number()),31))
    if idx in blobs: raise ValueError(idx)
    u.take(8); sub=u.record(); u.take(5); blobs[idx]=[sub,u.record()]
    if u.i!=len(u.data):raise ValueError((idx,u.i,len(u.data)))
if r.record()!={'TREF':1497451600} or r.take(1)!=b'\0':
    raise ValueError('Unexpected end of appearance records')
tables={}
while r.i<len(r.data):
    name=r.key()
    header=r.take(2)
    count=r.number()
    print(name,count)
    if header!=b'\x04\x03' or name in tables:raise ValueError(name)
    tables[name]=[r.record() for _ in range(count)]



def write(name,rows):
    with (out/(name+'.csv')).open('w',newline='',encoding='utf-8-sig') as f:
        keys=list(dict.fromkeys(k for row in rows for k in row))
        w=csv.DictWriter(f,fieldnames=keys)
        w.writeheader()
        w.writerows(rows)

players=tables['PLAY']
ids={p['PGID'] for p in players}
teams={t['TGID']:t['TSNA'] for t in tables['TEAM']}
if len(ids)!=len(players) or (not args.upload and len(ids)!=3148) or ids!=set(blobs) or any(v[1]['CNID']!=k for k,v in blobs.items()):
    raise ValueError('Appearance link mismatch')
for name in ('DCHT','INJY','PLCT','PRSN'):
    if any(row['PGID'] not in ids for row in tables[name]):raise ValueError(name)
if args.upload:
    eligible=[p for p in players if p['TGID'] in (*range(1,33),1009) and 0<=p.get('PPOS',0)<=20]
    if {p['TGID'] for p in eligible}!={*range(1,33),1009}:
        raise ValueError('Expected a complete 32-club RL5 roster and FA pool')
    out.mkdir(parents=True,exist_ok=False)
    write('eligible_PLAY',eligible)
    write('DCHT',tables['DCHT'])
    (out/'intake_receipt.json').write_text(json.dumps({
        'sourceSha256':hashlib.sha256(raw).hexdigest(),
        'eligible':len(eligible),'excludedHistoricalOrUnsupported':len(players)-len(eligible)
    },indent=2)+'\n',encoding='utf-8')
    raise SystemExit(0)

for name,rows in tables.items():
    write(name,rows)
(out/'appearance.json').write_text(json.dumps(blobs,indent=1),encoding='utf8')
write('players',[dict(Team=teams[p['TGID']],Name=p['PFNA']+' '+p['PLNA'],PositionCode=p.get('PPOS',0),
    Overall=p['POVR'],Age=p['PAGE'],PlayerID=p['PGID'],**p) for p in players])
write('equipment',[dict(PGID=k,Loadout=i,**item) for k,(_,v) in blobs.items()
    for i,loadout in enumerate(v.get('LOUT',[])) for item in loadout.get('PINS',[])])
with open('Working Data/Stock/fields.csv',encoding='utf-8-sig') as f:
    old={x['field']:x for x in csv.DictReader(f) if x['table']=='PLAY'}
new=set().union(*players)
print('PLAY codes',len(new),len(new&old.keys()),len(old.keys()-new))
rows=[]
for k in sorted(new|old.keys()):
    vals=[x[k] for x in players if k in x]
    target=old.get(k,{})
    review={
        'PSXP':'Rebuild portrait references','PCOL':'Map college IDs','PCMT':'Map audio IDs',
        'PPOS':'Missing likely QB. Code 21 has no standard 05 position.',
        'PGID':'Allocate target IDs and remap all links','POID':'Check target identity and bit limit',
        'PTHA':'Review alongside PTAS, PTAM and PTAD','POVR':'Check 05 position weights',
        'TGID':'Check team identity and free agents','PIMP':'Check scale and role',
        'PFNA':'Check encoded length','PLNA':'Check encoded length'}
    if k in 'PTSA PSBO PVTS PVSB PVCO PCYL'.split(): review[k]='Reconcile with PLCT and 05 salary scale'
    rows.append(dict(Code=k,Review=review.get(k,''),Comparison='05 only' if not vals else 'Same code' if target else '27 only',
        Meaning05=target.get('meaning',''),Evidence05=target.get('evidence',''),
        Present27=len(vals),Min27=min(vals,default=''),Max27=max(vals,default=''),
        Bits05=target.get('bits',''),Min05=target.get('decodedMin',''),Max05=target.get('decodedMax','')))
write('PLAY_comparison',rows)
write('team_counts',[dict(TGID=k,Team=v,Players=sum(p['TGID']==k for p in players)) for k,v in teams.items()])
