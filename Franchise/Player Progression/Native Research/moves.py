from extract import *
def key(r):return tuple(r[k] for k in ('POID','PFNA','PLNA','PHGT','PCOL'))
def status(r):
 if not r:return 'absent'
 return 'club' if r['TGID']<32 else str(r['TGID'])
with gzip.open('Evidence Data/cache.gz') as f,open('Evidence Data/moves.csv','w',newline='',encoding='utf8') as out:
 w=csv.writer(out);w.writerow('run file POID first last height college old new pos age exp stored'.split())
 for run,count in [('base',159),('wide',155)]:
  prev={}
  for i,p in sorted([pickle.load(f) for _ in range(count)],key=lambda x:(x[0][3],x[0][6]%200,x[0][8])):
   cur={key(r):r for r in p if r['TGID'] not in (1010,1011)}
   if prev:
    for k in sorted(prev.keys()|cur.keys()):
     a=prev.get(k);b=cur.get(k)
     if status(a)!=status(b):
      r=b or a
      w.writerow([run,i[1],*k,status(a),status(b),POSITIONS[r['PPOS']],r['PAGE'],r['PYRP'],r['POVR']])
   prev=cur
