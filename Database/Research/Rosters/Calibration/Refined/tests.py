from converter import *
w,x=source()
def calc(x,version='RL5'):return convert(x,version)[0]
a=calc(x)
assert a.equals(calc(x))
r=x.sample(frac=1,random_state=91)
assert np.array_equal(calc(r).set_axis(r.index).sort_index().values,a.values)
r=x.copy()
for k in ['PGID','SourcePGID','TGID','PFNA','PLNA','POID']:r[k]=0
assert a.equals(calc(r))
minimal=x[DIRECT+['PPOS','PBKT','POVR',*ACCURACY]].copy()
assert a.equals(calc(minimal))
q=minimal.rename(columns={'PPOS':'POS','PBKT':'PBTK','POVR':'OVR'})
q['PTHA']=a.direct_PTHA
assert a.equals(calc(q.drop(columns=list(ACCURACY)),'legacy-flat-v1'))
for b in [minimal.drop(columns='PAWR'),minimal.assign(PSPD=100),minimal.assign(PPOS=21),minimal.assign(PTHP=np.nan),a]:
 try:calc(b)
 except ValueError:pass
 else:raise AssertionError
for value in [0,99]:
 f=minimal.iloc[:3].copy();f[:]=value;f.PPOS=0
 z=calc(f)
 assert z.converted_POVR.between(0,99).all() and z.converted_POVR.nunique()==1
for n in range(3):
 ix=np.arange(len(x))%3!=n
 z=calc(minimal[ix])
 print('two-thirds',n,len(z),'mean absolute drift',abs(z.converted_POVR.values-a.converted_POVR[ix].values).mean())
for v in [-4,0,4]:
 z=calc(minimal.assign(POVR=(minimal.POVR+v).clip(0,99)))
 print('source overall perturbation',v,z.converted_POVR.mean())
print('PASS determinism, permutation, identity, employment, schema, invalid inputs and extremes')
