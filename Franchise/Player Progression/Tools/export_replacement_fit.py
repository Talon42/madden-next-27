'''Generate the frozen B2 quality/expectation model from the System B research training data.'''
import sys
from pathlib import Path
out=Path(sys.argv[1]).resolve()
research=Path(__file__).resolve().parents[1]/'Replacement Engine'
sys.path.insert(0,str(research))
# Only the fit stage: do not regenerate the source research outputs.
source=(research/'signals.py').read_text().split('# save aligned arrays')[0]
exec(compile(source,str(research/'signals.py'),'exec'))
from careers import tech,second
def row(x):return '{'+','.join(format(float(v),'.17g') for v in x)+'}'
fmt=[]
for p in range(21):
 if p not in np.unique(pos):
  fmt.append('{'+','.join(['{0,0,0}','{1,1,1}','{0,0,0}',row([0]*17),row([1]*17),row([0]*17),'0','1','0'])+'}')
  continue
 m=pos==p;t=m&train
 q=Z[t,:3,:,4:7].reshape(-1,3);wt=load[t,:3].ravel()
 mean=wt@q/wt.sum();sd=np.sqrt(wt@((q-mean)**2)/wt.sum());keep=sd>1e-6
 i,h=np.where(m[:,None]&(w>0))
 tr=train[i]&(h<3);X=np.column_stack([controls(i,h),ctx[i,h]])
 mu=X[tr].mean(0);std=X[tr].std(0);std=np.where(std<1e-6,1,std)
 Y=quality[i,h]
 predicted,beta,_=model(X,Y,tr)
 impact=(.45*J.W[p,J.A['PAWR']]+.32*J.W[p,tech[p]]+.23*J.W[p,second[p]])/J.den[p]
 scale=np.clip(.39/impact,.35,1.6)*(1.2 if p==0 else 1.28 if p==16 else .6 if p==14 else 1)
 fmt.append('{'+','.join((row(mean),row(np.where(keep,sd,1)),row(keep),row(mu),row(std),row(beta),format(float(Y[tr].mean()),'.17g'),format(float((Y-predicted)[tr].std()),'.17g'),format(float(scale),'.17g')))+'}')
out.write_text(',\n'.join(fmt)+'\n',encoding='ascii')
print('exported',len(fmt),'native positions',out)
