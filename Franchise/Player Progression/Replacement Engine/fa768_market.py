"""FA768 transitional calibration: regularized regime odds offsets from Trial55.
No game changes; Trial65 is a strictly excluded evaluation archive.
"""
import collections as C
import numpy as np
import feedback_league as L
M,F=L.M,L.F
def logit(x):x=np.clip(x,.005,.995);return np.log(x/(1-x))
def prob(x):return 1/(1+np.exp(-np.clip(x,-20,20)))
def strata(p,a,o,club):
    return np.column_stack((p, np.digitize(a,[24,27,30,33]),np.digitize(o,[60,70,80,85,90,95]),club.astype(int)))
def keys(z):
    p,a,o,c=map(int,z);return ((c,), (c,o),(c,o,a),(c,o,a,p))
def counts(z,y):
    out=C.defaultdict(lambda:np.zeros(3))
    for key,code in zip(z,y):
        for k in keys(key):out[k][int(code)]+=1
    return out
class Market:
    def __init__(self,x,ids,prior_strength=50):
        # Look at prior postseason state, not next Week1 state or future ratings.
        s=strata(x[:,F.POS],x[:,M.ENDAGE],x[:,M.AGED],x[:,M.ENDTEAM]<32)
        y=x[:,F.NSTATE]+1 # exit / FA / club
        m=np.isin(x[:,M.RUN],ids)
        assert m.any() and (~m).any()
        self.recent=counts(s[m],y[m]);self.old=counts(s[~m],y[~m]);self.prior_strength=prior_strength;self.cache={}
    def offset(self,z):
        key=tuple(z)
        if key not in self.cache:
            # Smoothed hierarchical baseline; recent odds are partially pooled
            # toward older-rate prior. Recent parent informed by actual counts.
            a=np.array([.1,.3,.6]);b=a.copy()
            for k in keys(z):
                x=self.old[k];v=self.recent[k]
                a=(x+20*a)/(x.sum()+20)
                # use old specific group + recent parent, weighted equally
                q=(a+b)/2
                b=(v+self.prior_strength*q)/(v.sum()+self.prior_strength)
            def conditional(p):return np.array([p[1:].sum(),p[2]/max(.001,p[1:].sum())])
            self.cache[key]=logit(conditional(b))-logit(conditional(a))
        return self.cache[key]
    def adjust(self,s,pr,av):
        shifts=np.asarray([self.offset(z) for z in s]);av=np.maximum(av,pr)
        # Model joint outcome as availability then club conditional on available.
        fa=prob(logit(av)+shifts[:,0]);cl=fa*prob(logit(pr/np.maximum(.005,av))+shifts[:,1])
        return cl,fa
    def __call__(self,prior,aged,pr,av):
        pr=pr.copy();av=av.copy();m=aged[:,F.EXP]>0
        s=strata(prior[m,F.POS],prior[m,F.AGE],aged[m,F.OV],prior[m,F.TG]<32)
        pr[m],av[m]=self.adjust(s,pr[m],av[m]);return pr,av
def fit(cache,cutoff):
    with np.load(cache) as f:x=f['trans']
    ids=[i for i in range(cutoff) if 'FA768' in M.RUNS[i][2]]
    assert ids
    return Market(x[x[:,M.RUN]<cutoff],ids)
