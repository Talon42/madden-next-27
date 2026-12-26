"""Empirical season-to-season workloads and correlated QB-room outcomes.
Offline only; no native award, role, market or aging changes. Archive-local
career IDs are namespaced before joining; never use held-out future outcomes.
"""
from collections import defaultdict
import numpy as np

# donor fields: position, depth, Week1 OVR, service bucket, work, grade, stage,
# GP, GS, age, UID, year, post depth, post injury, pre-PS OVR, team, archive,
# opening PINJ, verified Post-minus-Reg PINJ.
DURABILITY=17;INJURY_DELTA=18
OUT=[4,5,6,7,8,12,13,INJURY_DELTA]

class WorkloadPersistence:
    def __init__(self, donors):
        self.d=donors
        self.norm={}
        self.groups=defaultdict(list)
        for i,z in enumerate(donors):
            self.groups[(int(z[0]),int(z[1]))].append(i)
        for key,idx in self.groups.items():
            q=donors[idx]
            for b in range(2,20):
                r=q[(q[:,2]//5)==b]
                if len(r)<30:r=q
                v=r[:,[4,5,8]]
                self.norm[key+(b,)]=(v.mean(0),np.maximum(v.std(0),[.20,.10,1.]))
        self.lag=np.full((len(donors),3),np.nan)
        self.back={}
        # Each donor has an archive-local composite identity.
        idx={(int(z[16]),int(z[10]),int(z[11])):i for i,z in enumerate(donors)}
        assert len(idx)==len(donors)
        for i,z in enumerate(donors):
            j=idx.get((int(z[16]),int(z[10]),int(z[11])-1))
            if j is not None:
                p=donors[j]
                if p[0]==z[0] and p[9]+1==z[9]:
                    self.lag[i]=self.residual(int(p[0]),int(p[1]),int(p[2]),p[[4,5,8]])
                    self.back[i]=j
        self.res=np.asarray([self.residual(int(z[0]),int(z[1]),int(z[2]),z[[4,5,8]]) for z in donors])
        # Empirical serial autocorrelation after removing prior/current role
        # and rating effects. Match the observed persistence rather than
        # assuming every prior-season dimension is equally predictive.
        self.rho={}
        for pos in np.unique(donors[:,0]).astype(int):
            q=(donors[:,0]==pos)&np.isfinite(self.lag[:,0])
            rr=np.asarray([np.corrcoef(self.lag[q,j],self.res[q,j])[0,1] if q.sum()>=50 else 0. for j in range(3)])
            self.rho[pos]=np.clip(np.nan_to_num(rr),0,.65)
    def calibrated_weights(self,idx,prior):
        if prior is None:return np.ones(len(idx))
        rho=self.rho[int(self.d[idx[0],0])]
        # Gaussian marginal likelihood ratio with bounded standardized
        # residuals; preserve every empirical outcome in the donor pool.
        y=self.res[idx];v=1-rho*rho
        logw=np.sum((rho*prior*y-.5*rho*rho*y*y)/v,axis=1)
        return np.exp(np.clip(logw,-4,4))
    def calibrated_pick(self,idx,prior,u):
        c=np.cumsum(self.calibrated_weights(idx,prior))
        return idx[min(len(idx)-1,np.searchsorted(c,u*c[-1],side='right'))]

    def residual(self,pos,dep,ovr,values):
        key=(pos,min(3,dep),max(2,min(19,ovr//5)))
        m,s=self.norm.get(key,(np.zeros(3),np.ones(3)))
        return np.clip((np.asarray(values)-m)/s,-3,3)
    def prior(self,uid,year,pos,history):
        h=history.get(uid)
        return h[2] if h is not None and h[0]==year-1 and h[1]==pos else None
    def pick(self,idx,lag,u):
        if lag is None:return idx[min(len(idx)-1,int(u*len(idx)))]
        valid=np.isfinite(self.lag[idx,0])
        # Keep all current-season matches as candidates; weights tilt toward
        # similar prior residual, preserving surprise breakouts and injuries.
        w=np.ones(len(idx))
        dist=np.mean((self.lag[idx[valid]]-lag)**2,axis=1)
        w[valid]=.20+.80*np.exp(-.5*dist)
        w[~valid]=.45
        c=np.cumsum(w)
        return idx[min(len(idx)-1,np.searchsorted(c,u*c[-1],side='right'))]
    def correlation(self):
        v=np.isfinite(self.lag[:,0]);out={}
        for pos in np.unique(self.d[:,0]).astype(int):
            q=v&(self.d[:,0]==pos)
            if q.sum()>=50:
                out[str(pos)]=[int(q.sum())]+[float(np.corrcoef(self.lag[q,j],self.res[q,j])[0,1]) for j in range(3)]
        return out

class QBRooms:
    def __init__(self,persistence):
        self.p=persistence
        d=persistence.d;groups=defaultdict(list)
        for i in np.flatnonzero(d[:,0]==0):
            z=d[i];groups[(int(z[16]),int(z[11]),int(z[15]))].append(i)
        self.groups={}
        for ids in groups.values():
            idx=np.asarray(ids);r=d[idx]
            # Only start-complete qualifying QB donor rooms; use opening depth order.
            # Do not fabricate starts when a donor had midyear roster turnover.
            if not 2<=len(r)<=5 or r[:,8].sum()!=17 or len(set(r[:,1]))!=len(r) or r[:,1].min()!=0:continue
            idx=idx[np.lexsort((-r[:,2],r[:,1]))];r=d[idx]
            if np.any(r[:,8]>r[:,7]):continue
            self.groups.setdefault(len(idx),[]).append(idx)
        self.groups={n:np.asarray(z) for n,z in self.groups.items()}
        assert all(len(x)>0 for x in self.groups.values())
        self.features={}
        for n,idx in self.groups.items():
            r=d[idx];lag=persistence.lag[idx]
            self.features[n]=(r[:,:,2],r[:,:,9],lag)
    def pick(self,ovr,age,prior,u,calibrated=False,durability=None):
        n=len(ovr)
        if n not in self.groups:return None
        a,b,c=self.features[n];o=np.asarray(ovr);ag=np.asarray(age)
        # Condition on both whole-room relative ability and absolute starter
        # strength. One draw per room, not independent starts per player.
        dist=np.mean(np.abs(a-o),axis=1)+.5*np.mean(np.abs((a[:,0,None]-a)-(o[0]-o)),axis=1)+.35*np.mean(np.abs(b-ag),axis=1)
        if durability is not None:dist+=.10*np.mean(np.abs(self.p.d[self.groups[n],DURABILITY]-np.asarray(durability)),axis=1)
        if prior is not None:
            q=np.asarray(prior)
            valid=np.isfinite(c)&np.isfinite(q)
            diff=np.where(valid,(c-q)**2,0)
            if calibrated:diff*=self.p.rho[0]*3
            dist+=np.sum(diff,axis=(1,2))/np.maximum(1,valid.sum(axis=(1,2)))
        k=min(39,len(dist)-1);cut=max(3.,np.partition(dist,k)[k])
        ids=np.flatnonzero(dist<=cut)
        # Keep near matches and preserve empirical variation.
        weights=np.exp(-(dist[ids]-dist[ids].min())/3)
        cum=np.cumsum(weights)
        chosen=ids[min(len(ids)-1,np.searchsorted(cum,u*cum[-1],side='right'))]
        return self.groups[n][chosen]
