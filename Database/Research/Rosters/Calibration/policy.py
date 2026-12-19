"""Allowed legacy skill adjustments, independent of distribution targets."""
import numpy as np
OL=['LT','LG','C','RG','RT']
def rule(pos,k):
 if k=='PAWR':return (1,5 if pos in ['K','P'] else 12 if pos=='QB' else 15)
 if k=='PTHA' and pos=='QB':return 2.2,8
 if k=='PKAC' and pos in ['K','P']:return 3,5
 if k=='PCAR' and pos=='HB':return 1.7,9
 if k=='PBTK' and pos=='HB':return 1.5,13
 if k=='PCTH' and pos in ['HB','FB','TE','WR','CB','FS','SS']:return 1.6,14 if pos=='WR' else 10
 if k=='PTAK' and pos in ['LE','RE','DT','LOLB','MLB','ROLB','CB','FS','SS']:return 1.6,14 if pos in ['LE','RE'] else 12 if pos=='DT' else 10
 if k in ['PRBK','PPBK'] and pos in OL+['TE','FB']:return 1.6,10
 return None
def prior(ath,positions,P,old,modern):
 pre=ath.copy()
 info={}
 for i,pos in enumerate(P):
  for k in (['PRBK'] if pos in OL else {'HB':['PCAR'],'WR':['PAWR'],'TE':['PCTH']}.get(pos,[])):
   m=modern.loc[modern.PPOS==i,k].median()
   d=m-old.loc[old.PPOS==i,k].median()
   if abs(d)<5:continue
   ix=positions==i
   x=ath.loc[ix,k].astype(float)
   amount=np.clip(.3*d,-4,4)
   pre.loc[ix,k]=np.rint(x-amount*np.exp(-.5*((x-m)/16)**2)).clip(0,99).astype(int)
   info[pos,k]=(m,amount)
 return pre,info
