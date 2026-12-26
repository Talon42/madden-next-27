"""Fit only SPAD durability ranges/weights to Test6 installed opening roster (not rookie sample).
This test output starts with exact pinned stream; no installed files edited.
"""
import sys, csv, io, hashlib, json
from pathlib import Path
from collections import Counter, defaultdict
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
GAME=ROOT.parent/'MaddenNext27'/'data0'
OUT=Path(__file__).resolve().parent/'Research Outputs'
BEFORE=ROOT/'Franchise/Player Progression/Build Output/ReplacementProgressionTrial/Trial44/Before'
sys.path[:0]=[str(ROOT/'Rosters'),str(ROOT/'Database'/'Tools')]
from db_reader import archive_layout, directory, read_table, active_records
from table_codec import export_csv, import_csv, read
HASH=lambda b:hashlib.sha256(b).hexdigest()
source=(BEFORE/'StreamedData.db').read_bytes()
template=(BEFORE/'DB_TEMPLATES.dat').read_bytes()
teams=(GAME/'DB_TEAMS.dat').read_bytes()
assert HASH(source)=='e8786bc0d2028edf79129328e8c6a6ec0bf15d7cfe6824729809a674f996217f'
assert HASH(template)=='512df5159f745fc73dcca27afe593cfbd21f3e5ddc15b75c16f8c7c2eae51120'
assert HASH(teams)=='f3b1d6cee358f1e25c15a00d98db16e1448385b2fadb8daa04f9f1a3bc7dbe44'
FIELDS=['PGID','TGID','PPOS','PINJ','PSTA','PTGH']
GROUP=[0,1,2,3,4,5,6,7,6,5,8,8,9,10,11,10,12,13,14,15,16]
NAMES='QB HB FB WR TE OT OG C DE DT OLB MLB CB FS SS K P'.split()
def roster(archive, member):
 _,s,n=archive_layout(archive)[1][member]
 b=archive[s:s+n]
 t=next(read_table(b,x,y) for k,x,y in directory(b)[1] if k=='PLAY')
 return list(active_records(b,t,FIELDS,'PLAY'))
base=[r for r in roster(template,5) if 1<=r['TGID']<=32]
assert len(base)==1760 and Counter(r['TGID'] for r in base)=={i:55 for i in range(1,33)}
mirror=[r for i in range(32) for r in roster(teams,i)]
key=lambda r:(r['TGID'],r['PGID'])
assert {key(r):r for r in mirror}=={key(r):r for r in base}
assert all(r['PPOS']!=2 for r in base)
# Grouped selector means mirror natural paired positions (OT, OG, DE, OLB).
by=defaultdict(list)
for r in base:
 for slot,k in zip((45,46,47),FIELDS[3:]):by[(GROUP[r['PPOS']],slot)].append(r[k])

def fit(values,k):
 counts=np.bincount(values,minlength=100)
 mn,mx=min(values),max(values); c=counts[mn:mx+1]
 n=len(c); cum=np.r_[0,np.cumsum(c)]
 # Fit adjacent, disjoint, inclusive integer intervals to the empirical CDF.
 # Segment mass is fixed to its sample count; preserve all observed endpoints.
 cost=np.full((n+1,n+1),np.inf)
 for a in range(n):
  for z in range(a+1,n+1):
   m=cum[z]-cum[a]
   if m<=0:continue
   empirical=cum[a+1:z+1]-cum[a]
   approx=m*np.arange(1,z-a+1)/(z-a)
   cost[a,z]=((empirical-approx)**2).sum()
 dp=np.full((k+1,n+1),np.inf); prev=np.full((k+1,n+1),-1);dp[0,0]=0
 for t in range(1,k+1):
  for z in range(t,n+1):
   scores=dp[t-1,:z]+cost[:z,z]
   a=int(np.argmin(scores));dp[t,z]=scores[a];prev[t,z]=a
 assert np.isfinite(dp[k,n])
 cuts=[];z=n
 for t in range(k,0,-1):
  a=prev[t,z];cuts.append((a,z,int(cum[z]-cum[a])));z=a
 assert z==0;cuts.reverse()
 raw=np.array([m for _,_,m in cuts])*10000/len(values);w=np.floor(raw).astype(int)
 remainder=10000-int(w.sum());order=np.argsort(-(raw-w),kind='stable');w[order[:remainder]]+=1
 assert w.sum()==10000 and min(w)>0
 return [(int(a+mn),int(z+mn-1),int(ww)) for (a,z,_),ww in zip(cuts,w)]

def pmf(rows):
 p=np.zeros(100);remain=10000
 for i,(a,z,w) in enumerate(rows):
  m=remain if i==len(rows)-1 else min(remain,w); remain-=m
  p[a:z+1]+=m/(10000*(z-a+1))
 assert np.isclose(p.sum(),1)
 return p

def report(p, q):
 x=np.arange(100);cdf=p.cumsum(); m=float(p@x); sd=float(np.sqrt(p@((x-m)**2)))
 quant=[int(np.searchsorted(cdf,tt)) for tt in [.1,.5,.9]]
 return {'mean':round(m,3),'sd':round(sd,3),'p10/p50/p90':quant,'min':int(x[p>0][0]),'max':int(x[p>0][-1]),'cdf_maxerr_pp':round(float(np.max(np.abs(cdf-q.cumsum())))*100,2),'cdf_wasserstein':round(float(np.abs(cdf-q.cumsum()).sum()),3)}

reader=csv.DictReader(io.StringIO(export_csv(source,None,'SPAD')));rows=list(reader)
idx=defaultdict(list)
for r in rows:
 if int(r['SPAI']) in (45,46,47) and int(r['PDRP'])!=2:idx[int(r['PDRP']),int(r['SPAI'])].append(r)
assert set(idx)==set(by) and len(idx)==48
summary={}; edited=[]
for keyk,rr in sorted(idx.items()):
 g,slot=keyk; rr.sort(key=lambda r:int(r['SAOR']));before=[tuple(map(int,(r['SPAM'],r['SPAA'],r['SPAP']))) for r in rr]
 values=by[keyk]; candidate=fit(values,len(rr)); target=np.bincount(values,minlength=100)/len(values)
 for r,(a,z,w) in zip(rr,candidate):r['SPAM'],r['SPAA'],r['SPAP']=a,z,w
 st={'n':len(values),'target':report(target,target),'old':report(pmf(before),target),'new':report(pmf(candidate),target),'bins_before':before,'bins_after':candidate}
 summary[f'{NAMES[g]}.{FIELDS[slot-42]}']=st
 print(f"{NAMES[g]:3} {FIELDS[slot-42]:4} n={len(values):3} mean {st['old']['mean']:5.1f} -> {st['new']['mean']:5.1f} goal {st['target']['mean']:5.1f} | sd {st['new']['sd']:4.1f}/{st['target']['sd']:4.1f} | p10/50/90 {st['new']['p10/p50/p90']}/{st['target']['p10/p50/p90']} | CDF err {st['new']['cdf_maxerr_pp']:4.1f}pp")
 assert st['new']['cdf_wasserstein']<=st['old']['cdf_wasserstein']+1e-8
 assert st['new']['min']==st['target']['min'] and st['new']['max']==st['target']['max']
 assert abs(st['new']['mean']-st['target']['mean'])<=1.5
 assert abs(st['new']['sd']-st['target']['sd'])<=1.5
out=io.StringIO(newline='');writer=csv.DictWriter(out,fieldnames=reader.fieldnames,lineterminator='\r\n');writer.writeheader();writer.writerows(rows)
final,changes=import_csv(source,None,'SPAD',out.getvalue())
assert directory(source)==directory(final) and len(source)==len(final)
for tag,s,e in directory(source)[1]:
 if tag!='SPAD':assert source[s+4:e+4]==final[s+4:e+4],tag
base_rows=read(source,None,'SPAD').rows;after_rows=read(final,None,'SPAD').rows
assert len(base_rows)==len(after_rows)==6067
for a,b in zip(base_rows,after_rows):
 if a==b:continue
 assert a['SPAI'] in (45,46,47) and a['PDRP']!=2
 assert all(a[k]==b[k] for k in a if k not in ('SPAM','SPAA','SPAP'))
for keyk,rr in idx.items():
 a=[r for r in after_rows if (r['PDRP'],r['SPAI'])==keyk]
 a.sort(key=lambda r:r['SAOR'])
 assert [tuple(map(int,(r['SPAM'],r['SPAA'],r['SPAP']))) for r in a]==[tuple(map(int,(r['SPAM'],r['SPAA'],r['SPAP']))) for r in rr]
# Identical non-durability weighted sampling plus native 17-attribute overall
# calculation => same overall/40-85 acceptance for every correlated draw.
# Verify actual PORC calculation excludes all three durability stats, and test
# all direct native group formulas on paired 20k-per-group draws.
sys.path.insert(0,str(ROOT/'Franchise/Player Progression/Native Research'))
import os
os.chdir(ROOT/'Franchise/Player Progression/Native Research')
import joint_talent as J
assert set(('PINJ','PSTA','PTGH')).isdisjoint(J.R.OVR.values())
rng=np.random.default_rng(123456)
slots='PSTR PAGI PSPD PACC PAWR PCTH PCAR PTHP PTHA PKPR PKAC PBTK PTAK PPBK PRBK PINJ PSTA PTGH PJMP PKRT'.split()
def draw(rr,u):
 p=pmf(rr);return np.minimum(99,np.searchsorted(p.cumsum(),u,side='right'))
for g in range(17):
 if g==2:continue
 arr0=np.zeros((20000,len(J.ATTR)),np.int16);arr1=arr0.copy()
 for slot in range(30,50):
  v=rng.random(20000)
  for src,dst in [(base_rows,arr0),(after_rows,arr1)]:
   records=sorted((r for r in src if r['PDRP']==g and r['SPAI']==slot),key=lambda r:r['SAOR'])
   vals=[(r['SPAM'],r['SPAA'],r['SPAP']) for r in records]
   dst[:,J.A[slots[slot-30]]]=draw(vals,v)
 p=np.full(len(arr0),GROUP.index(g));o0=J.overall_np(p,arr0);o1=J.overall_np(p,arr1)
 assert np.array_equal(o0,o1),g
print('paired 320,000 native OVR scores and acceptance checks identical')
# Save only the test candidate and reproducible fit metadata, no installation.
outpath=OUT/'DraftDurabilityTest7.db';recpath=OUT/'DraftDurabilityTest7.json'
assert not outpath.exists() or outpath.read_bytes()==final
assert not recpath.exists() or json.loads(recpath.read_text())['after']==HASH(final)
if not outpath.exists():outpath.write_bytes(final)
assert outpath.read_bytes()==final
if not recpath.exists():recpath.write_text(json.dumps({'source':HASH(source),'template':HASH(template),'teams':HASH(teams),'after':HASH(final),'fields_changed':len(changes),'groups':summary,'paired_native_ovr':320000},indent=2),encoding='ascii')
print('bytes',len(final),'fields changed',len(changes),'rows',len({c.row for c in changes}),'source',HASH(source),'after',HASH(final), 'path',outpath)

