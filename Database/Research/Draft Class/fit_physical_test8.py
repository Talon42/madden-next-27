"""Screen and reproduce DT physical recipe trial after Test7; no game/stage writes."""
from pathlib import Path
from collections import defaultdict
import argparse, csv, hashlib, io, json, os, struct, sys
import numpy as np

ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
OUT=HERE/'Research Outputs'
PARENT=OUT/'DraftDurabilityTest7.db'
PIN='4999e3dd6e8c40d01e3ed5de625df08a642e2b23a7a519ca6ea027e1020fe04d'
RUNS=('Run-20261222-163314-27458','Run-20261222-181240-14173')
G=(0,1,2,3,4,5,6,7,6,5,8,8,9,10,11,10,12,13,14,15,16)
SLOTS='PSTR PAGI PSPD PACC PAWR PCTH PCAR PTHP PTHA PKPR PKAC PBTK PTAK PPBK PRBK PINJ PSTA PTGH PJMP PKRT'.split()
# Entries define exact transforms to existing endpoints; no changes to weights,
# correlated archetype selectors, durability, quotas or acceptance bounds.
DT1={30:1,31:5,32:2}
DT2={30:2,31:5,32:2}
DT3={30:3,31:6,32:3}
# SS optional sensitivity: shift weak/mid ACC, no expansion at upper tail.
# Source exact consecutive ACC bins [67,76],[77,86],[87,96],[97,99].
SSACC=((74,81),(82,88),(89,96),(97,99))
CASES={
 'control':{}, 'dt1':{9:DT1},'dt2':{9:DT2},'dt3':{9:DT3},
 'dt2_ss':{9:DT2,14:{33:SSACC,35:3}},
}
def sha(b):return hashlib.sha256(b).hexdigest()
sys.path[:0]=[str(ROOT/'Rosters'),str(ROOT/'Database/Tools')]
from db_reader import directory,read_table,active_records,u32
from table_codec import read,export_csv,import_csv
os.chdir(ROOT/'Franchise/Player Progression/Native Research')
sys.path.insert(0,os.getcwd())
import joint_talent as J
assert sha(json.dumps(sorted(J.PORC.items()),sort_keys=True,separators=(',',':')).encode())=='68746832ab5ca75a157cce3ff1037181b7fcf843d16b86dc171ff8821af19aed'

def bounds(pair, spec):
 a,b=pair
 if isinstance(spec,int): return min(99,a+spec), min(99,b+spec)
 raise ValueError('Explicit row tuple expected')
def modify(rows,case):
 rows=[dict(r) for r in rows]
 for g,slots in CASES[case].items():
  for slot,spec in slots.items():
   rr=sorted((r for r in rows if int(r['PDRP'])==g and int(r['SPAI'])==slot),key=lambda r:int(r['SAOR']))
   assert rr
   if isinstance(spec,tuple):
    assert tuple((int(r['SPAM']),int(r['SPAA'])) for r in rr)==((67,76),(77,86),(87,96),(97,99))
    new=spec
   else:new=[bounds((int(r['SPAM']),int(r['SPAA'])),spec) for r in rr]
   for r,(a,b) in zip(rr,new):
    assert 0<=a<=b<=99
    r['SPAM'],r['SPAA']=a,b
 return rows

def sample(rows,g,N,u,w):
 a=np.zeros((N,len(J.ATTR)),np.int16)
 for i,slot in enumerate(range(30,50)):
  rr=sorted((r for r in rows if int(r['PDRP'])==g and int(r['SPAI'])==slot),key=lambda r:int(r['SAOR']))
  m=np.array([int(r['SPAM']) for r in rr]); M=np.array([int(r['SPAA']) for r in rr]); c=np.cumsum([int(r['SPAP']) for r in rr])
  ix=np.minimum(len(rr)-1,np.searchsorted(c,u[:,i],side='left'))
  a[:,J.A[SLOTS[i]]]=m[ix]+np.floor((M[ix]-m[ix]+1)*w[:,i]).astype(int)
 return a
def stats(ov):
 return {'n':len(ov),'mean':round(float(np.mean(ov)),3),'p10/p50/p90':np.quantile(ov,[.1,.5,.9]).round(2).tolist(),
 'pct75/80/85+':[round(float(np.mean(ov>=i))*100,3) for i in (75,80,85)]}
def summarize(source,allrows):
 q={g:0. for g in range(17)}
 for r in read(source,None,'DRPB').rows:q[G[r['PPOS']]]+=struct.unpack('<f',struct.pack('<I',r['PPER']))[0]
 assert abs(sum(q.values())-100)<.001
 N=100000;rng=np.random.default_rng(20261222)
 result={k:{'groups':{}} for k in CASES}
 weighted={k:np.zeros(4) for k in CASES}
 for g in range(17):
  if g==2:continue
  u=rng.integers(1,10001,(N,20));w=rng.random((N,20))
  for k,rows in allrows.items():
   a=sample(rows,g,N,u,w); ov=J.overall_np(np.full(N,G.index(g)),a);keep=(ov>=40)&(ov<=85)
   if k=='control':base=a.copy();baseline=ov.copy()
   elif g not in CASES[k]:assert np.array_equal(base,a) and np.array_equal(baseline,ov)
   z=stats(ov[keep]);z['accept_pct']=round(100*np.mean(keep),3)
   z['accepted_physical']={x:[round(float(a[keep,J.A[x]].mean()),2),*np.quantile(a[keep,J.A[x]],[.1,.5,.9]).round(2).tolist()] for x in ('PSTR','PAGI','PSPD','PACC','PCTH')}
   z['over85_raw']=round(100*np.mean(ov>85),3)
   weighted[k]+=q[g]/100*np.array([z['mean'],*z['pct75/80/85+']])
   if g in (9,14):
    result[k]['groups']['DT' if g==9 else 'SS']=z
 for k,v in weighted.items():
  result[k]['weighted_accepted_mean/75/80/85+']=v.round(3).tolist()
 return result

def load(path):
 raw=path.read_bytes();i=raw.index(b'DB\0\x08');b=raw[i:i+u32(raw,i+8)]
 t=next(read_table(b,s,e) for k,s,e in directory(b)[1] if k=='PLAY')
 f=['TGID','PPOS','PYRP','POVR']+list(J.ATTR)
 return [r for r in active_records(b,t,f,'PLAY') if r['TGID']<32 and r['PPOS']<19]
def attr_shift(pos,attr,x,case):
 spec=CASES[case].get(G[pos],{}).get(30+SLOTS.index(attr)) if attr in SLOTS else None
 if spec is None:return x
 if isinstance(spec,int): return min(99,x+spec)
 # Actual archived ACC may be aged; approximate monotone endpoint map,
 # extrapolate low values by first-bin offset; this is NOT live replay.
 return int(round(np.interp(x,[0,67,76,77,86,87,96,97,99],[7,74,81,82,88,89,96,97,99])))
def fixed_roster():
 out={}
 for run in RUNS:
  d={k:defaultdict(list) for k in CASES}
  for y in range(2027,2041):
   rows=load(ROOT.parent/'FranchiseSim'/run/f'Reg{y}.fra')
   pos=np.array([x['PPOS'] for x in rows]);gen=np.array([x['PYRP']<y-2026 for x in rows]);e=np.array([x['PYRP'] for x in rows]);old=np.array([x['POVR'] for x in rows])
   a=np.array([[x[k] for k in J.ATTR] for x in rows],dtype=np.int16);base=J.overall_np(pos,a)
   for k in CASES:
    z=a.copy()
    for i,p in enumerate(pos):
     if not gen[i] or G[p] not in CASES[k]:continue
     for attr in SLOTS:
      z[i,J.A[attr]]=attr_shift(p,attr,z[i,J.A[attr]],k)
    ov=np.clip(old+J.overall_np(pos,z)-base,12,99)
    if y>=2036:
     counts=lambda mask:[int(sum(mask)),*[int(sum(mask & (ov>=n))) for n in (80,85,90,95,99)]]
     for pn in (12,18):d[k][str(pn)+'_late'].append(counts(pos==pn))
     d[k]['all_late'].append(counts(pos<19))
    m=gen&(e>=4)&(e<=7)&((y-2026-e)>=1)&((y-2026-e)<=7)
    # seven complete cohorts, equal-class estimate derived from raw per-cohort lists
    for c in range(1,8):
     for pn in (12,18):
      d[k][f'{pn}_mature_{c}'].extend(ov[m&(pos==pn)&(y-2026-e==c)].tolist())
     d[k][f'all_mature_{c}'].extend(ov[m&(y-2026-e==c)].tolist())
  out[run]={}
  for k,v in d.items():
   sums={t:np.mean(vals,axis=0).round(3).tolist() for t,vals in v.items() if t.endswith('_late')}
   for p in ('12','18','all'):
    cohorts=[np.array(v[f'{p}_mature_{c}']) for c in range(1,8) if v[f'{p}_mature_{c}']]
    sums[p+'_mature_pct80/85/90/95']=np.mean([[100*np.mean(z>=n) for n in (80,85,90,95)] for z in cohorts],axis=0).round(3).tolist()
   out[run][k]=sums
 return out

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--screen-only',action='store_true');a=ap.parse_args()
 source=PARENT.read_bytes();assert sha(source)==PIN
 reader=csv.DictReader(io.StringIO(export_csv(source,None,'SPAD')));fields=reader.fieldnames;rows=list(reader)
 allrows={k:modify(rows,k) for k in CASES}
 result=summarize(source,allrows);sensitivity=fixed_roster()
 print(json.dumps({'native_draw':result,'fixed_roster':sensitivity},indent=2))
 if a.screen_only:return
 # Selected moderate DT-only candidate; SS remains a separate diagnostic.
 name='dt2';out=io.StringIO(newline='');wr=csv.DictWriter(out,fieldnames=fields,lineterminator='\r\n');wr.writeheader();wr.writerows(allrows[name])
 final,changes=import_csv(source,None,'SPAD',out.getvalue());assert directory(source)==directory(final) and len(source)==len(final)
 for tag,s,e in directory(source)[1]:
  if tag!='SPAD':assert source[s+4:e+4]==final[s+4:e+4],tag
 before=read(source,None,'SPAD').rows;after=read(final,None,'SPAD').rows
 assert len(before)==len(after)==6067
 changed=[]
 for i,(x,y) in enumerate(zip(before,after)):
  if x==y:continue
  assert x['PDRP']==9 and x['SPAI'] in DT2
  assert all(x[k]==y[k] for k in x if k not in ('SPAM','SPAA'))
  changed.append(i)
 assert len(changed)==12
 assert abs(result[name]['weighted_accepted_mean/75/80/85+'][0]-result['control']['weighted_accepted_mean/75/80/85+'][0])<.25
 meta={'source':PIN,'candidate':sha(final),'changed_bytes':sum(x!=y for x,y in zip(source,final)),'rows_changed':len(changed),'cells_changed':len(changes),'selected':name,'native_draw':result,'fixed_roster':sensitivity}
 p=OUT/'DraftPhysicalTest8.db';j=OUT/'DraftPhysicalTest8.json'
 assert not p.exists() or p.read_bytes()==final
 assert not j.exists() or json.loads(j.read_text())==meta
 if not p.exists():p.write_bytes(final)
 if not j.exists():j.write_text(json.dumps(meta,indent=2),encoding='ascii')
 assert sha(p.read_bytes())==meta['candidate']
 print('CANDIDATE',json.dumps({k:v for k,v in meta.items() if k not in ('native_draw','fixed_roster')}))
if __name__=='__main__':main()
