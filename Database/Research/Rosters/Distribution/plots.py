import pandas as pd,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from pathlib import Path
from reader import R; from derived import POSITIONS as P
def read(n):return pd.read_csv(n+'.csv')
a=read('players').query('population=="active"')
b=read('ratings').query('population=="active" and kind=="band"')
labs=b.Overall.unique()
blue='#245883';teal='#05857a';orange='#d66935';ink='#192d42'
pal=['#592055','#90365d','#cb5350','#e89746','#edc86c','#78c2ab','#27928e','#2c6987','#465479','#acb5c4']
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'text.color':ink,'axes.titleweight':'bold','axes.titlecolor':ink,'figure.facecolor':'white','axes.edgecolor':'#c3cbd1'})
Path('figures').mkdir(exist_ok=True)
def done(n):
 plt.savefig('figures/'+n+'.png',dpi=155,bbox_inches='tight');plt.close()
f,ax=plt.subplots(figsize=(12,4))
for k,col,name in zip(['POVR','recalc','central'],[orange,blue,teal],['Stored','Recalculated','Preferred']):
 h=np.bincount(a[k],minlength=100)
 if k!='POVR':ax.bar(np.arange(100)+(.21 if k=='central' else -.21),h,width=.41,color=col,alpha=.48)
 ax.plot(np.convolve(h,[.25,.5,.25],'same'),label=name,color=col,lw=2)
ax.set(xlim=(a[['POVR','recalc','central']].min().min()-1,100),xlabel='Overall',ylabel='Players',title='Installed clubs   /   1,759 players     •     Integer counts and three-point smoothing');ax.legend()
done('ratings')
def rings(names,file,cols):
 f,axs=plt.subplots(int(np.ceil(len(names)/cols)),cols,figsize=(cols*3.35,np.ceil(len(names)/cols)*3.25+1),squeeze=False)
 for ax,p in zip(axs.flat,names):
  h=b[b.position==p]
  for k,r in [('actual',1),('target',.72)]:ax.pie(h[k],colors=pal,startangle=90,radius=r,wedgeprops=dict(width=.25,edgecolor='white',linewidth=.6))
  ax.text(0,0,p+'\n'+str(h.target.sum()),ha='center',va='center',weight='bold')
  ax.set_title('90+    %d  →  %d'%(h.actual.iloc[:3].sum(),h.target.iloc[:3].sum()),fontsize=10)
 f.suptitle('Recalculated outer ring   /   Preferred inner ring',weight='bold')
 f.legend(handles=[Patch(color=c,label=l) for c,l in zip(pal,labs)],ncol=5,loc='lower center',fontsize=9)
 f.subplots_adjust(top=.88 if len(names)<3 else .955,bottom=.17 if len(names)<3 else .055)
 done(file)
rings(P,'positions',3)
f,axs=plt.subplots(1,2,figsize=(10,5))
for ax,k in zip(axs,['actual','target']):
 x=b[b.position=='ALL'][k]
 ax.pie(x,colors=pal,startangle=90,wedgeprops=dict(width=.36,edgecolor='white'),autopct=lambda x:f'{x:.1f}%' if x>4 else '',pctdistance=1.16)
 ax.text(0,0,('Recalculated' if k=='actual' else 'Preferred')+'\n%d at 90+'%x.iloc[:3].sum(),ha='center',va='center',weight='bold')
f.legend(handles=[Patch(color=c,label=l) for c,l in zip(pal,labs)],ncol=5,loc='lower center')
done('tiers')
f,axs=plt.subplots(1,2,figsize=(14,9),layout='constrained')
for ax,k in zip(axs,['actual','target']):
 x=b.pivot(index='position',columns='Overall',values=k).loc[P,labs].values
 ax.imshow(x,vmin=0,vmax=42,cmap='Blues',aspect='auto')
 ax.set(xticks=range(10),xticklabels=labs,yticks=range(21),yticklabels=P,title='Recalculated' if k=='actual' else 'Preferred')
 for (i,j),v in np.ndenumerate(x):ax.text(j,i,str(v),ha='center',va='center',color='white' if v>=26 else ink,fontsize=9)
done('heatmap')
s=read('salary').query('scenario=="central" and Overall>=60')
f,axs=plt.subplots(7,3,figsize=(12,15),layout='constrained')
for ax,p in zip(axs.flat,P):
 for k,col in zip(['installed','VetMid'],[blue,orange]):
  x=s[(s.position==p)&(s.curve==k)]
  ax.plot(x.Overall,x.cap_pct,color=col,label=k)
 ax.set_title(p);ax.set_ylim(bottom=0);ax.grid(alpha=.18)
axs[0,0].legend(fontsize=8)
f.suptitle('Veteran asks   /   % of base cap by Overall     •     Independent vertical scales',weight='bold')
done('curves')
x=read('shares').set_index('group').T
ax=x.plot.barh(stacked=True,figsize=(11,4),color=plt.cm.tab20(np.arange(12)),width=.68)
ax.legend(ncol=6,loc='upper center',bbox_to_anchor=(.5,-.22))
ax.set(title='Player cap charges   /   NFL 2026, modeled 2055 and opening roster',xlabel='% of aggregate base cap')
done('payroll')
x=read('teams_model')
f,axs=plt.subplots(2,2,figsize=(12,7),layout='constrained')
for row,cv in zip(axs,['installed','VetMid']):
 for ax,key in zip(row,['use_pct','room_M']):
  for sc,col in zip(['recalc','central'],[blue,teal]):
   for y,ls in [(2027,'-'),(2055,'--')]:
    z=x[(x.curve==cv)&(x.scenario==sc)&(x.year==y)][key]
    ax.plot(range(1,33),sorted(z if key=='use_pct' else z/1.06**(y-2026)),color=col,ls=ls,label=sc+' '+str(y))
  ax.axhline(100 if key=='use_pct' else 0,color=orange,lw=1)
  ax.set(title=cv+'   /   '+('Utilization (%)' if key=='use_pct' else 'Room ($M at 2026 cap)'),xlabel='Club rank, sorted independently')
axs[0,0].legend(fontsize=8)
done('teams')
z=read('drift')
f,axs=plt.subplots(2,1,figsize=(11,6),layout='constrained')
for ax,keys,targets in zip(axs,[['elite','generated90'],['qb90','special90']],[[116,None],[5,10]]):
 for k,c,l in zip(keys,[blue,teal],targets):
  ax.plot(z.year,z[k],label=k,color=c,lw=2.5)
  if l:ax.axhline(l,ls='--',color=c,lw=1)
 ax.set_ylabel('Rostered players');ax.legend();ax.grid(alpha=.2)
axs[0].set_title('Historical 8% career   /   90+ counts     •     Dashed lines show fixed opening targets')
done('drift')
