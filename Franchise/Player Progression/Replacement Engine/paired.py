from careers import *
out=[]
for arm in arms:
 d,a=data(arm)
 r=dict(np.load(TMP/(arm+'-rates.npz')))
 p=d[:,2];active=np.ones(len(p))
 active[(p>=5)&(p<=18)]*=.5
 active[(p>=5)&(p<=18)&(d[:,7]!=0)]=0
 active[p>=19]/=3
 c=np.minimum(1,r['c'][:,:3]/4)*active[:,None]
 for j in range(2):
  score=c*np.clip(r['s'][:,:3,j],-2,2)
  for low,high in [(82,89),(90,94),(95,99)]:
   mask=(d[:,8]>=low)&(d[:,8]<=high)
   o=d[mask,8,None];s=score[mask];h=np.clip((100-o)/10,.5,1)
   for name,coef in [('sym',h),('openLoss',np.where(s<0,1,h)),('none',1),('steep',np.where(s<0,1,np.clip((100-o)/12,0,1)))]:
    amount=s*coef
    out.append([arm,'B'+str(j+1),low,high,name,len(s),np.count_nonzero(c[mask].sum(1)==0),*np.round([np.maximum(0,amount).sum()/len(s),np.minimum(0,amount).sum()/len(s),amount.sum()/len(s)],6)])
write('paired_taper','archive signal from_OVR to_OVR rule players no_support expected_positive expected_negative expected_net',out)
