from extract import *
from array import array
g=defaultdict(lambda:[array('b') for _ in A])
seen=set();counts=Counter()
for r in csv.reader(open('Evidence Data/deltas.csv',encoding='utf8')):
 if r[0]=='run':continue
 run,y,event=r[:3]
 counts['switch']+=r[9]!=r[10]
 counts['pten']+=r[21]!='0'
 d=list(map(int,r[24:]))
 for a,v in zip(g[run,event],d):a.append(v)
 if run=='wide' and y=='2026':
  typ=event+('raw' if any(d) else 'cache')
  if typ not in seen and (abs(int(r[19]))>=2 or (any(d) and r[19]=='0' and event=='Pre-Reg')):
   print(','.join(r[:24]),[(k,v) for k,v in zip(A,d) if v]);seen.add(typ)
print(counts)
with open('Evidence Data/traits.csv','w',newline='') as f:
 w=csv.writer(f);w.writerow('run event trait n gain loss min p10 median p90 max mean'.split())
 for (run,event),arrays in g.items():
  for k,a in zip(A,arrays):
   l=sorted(a);n=len(l)
   w.writerow([run,event,k,n,sum(v>0 for v in a),sum(v<0 for v in a),l[0],l[n//10],l[n//2],l[n*9//10],l[-1],sum(l)/n])
   if run=='wide' and event=='Post-RFA' and any(a):print(k,min(a),max(a))
