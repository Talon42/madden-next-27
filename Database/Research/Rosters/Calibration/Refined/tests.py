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

# Team context changes only PIMP. Signed, previous-FA, brand-new unsigned
# rookie and unresolved veteran rows take their respective paths.
q=minimal.iloc[:5].copy().assign(PPOS=0,TargetTGID=[1,1,1009,1009,1009],
                                ExistingPIMP=['','',126,'',''],GeneratedRookie=[0,0,0,1,0])
team=calc(q)
assert team.drop(columns='converted_PIMP').equals(calc(q.drop(columns='TargetTGID')))
from importance import native_room
assert team.converted_PIMP.iloc[:2].tolist()==native_room((0,v) for v in team.converted_POVR.iloc[:2])
assert team.converted_PIMP.iloc[2:4].tolist()==[126,0]
assert pd.isna(team.converted_PIMP.iloc[4])
assert calc(q.iloc[::-1]).iloc[::-1].reset_index(drop=True).equals(team)
for invalid in [32.5, 35, '', np.nan]:
 try:calc(q.assign(TargetTGID=invalid))
 except ValueError:pass
 else:raise AssertionError('Invalid destination affiliation accepted')
print('PASS automatic PIMP, FA preservation/rookie/unresolved, integer affiliations and no impact to underlying traits')

# Same identity with never-seen Madden IDs; real data joins by NFL profile,
# while a genuinely new player receives the documented no-history fallback.
known=x.iloc[:2].copy()
known['PGID']=[800001,800002]
known['TGID']=[1,2]
known['PPOS']=0
known['PFNA']=['Matcher','New']
known['PLNA']=['Quarterback','Rookie']
known['PAGE']=[25,21]
known['PHGT']=[75,74]
known['PYRP']=[3,0]
players=[dict(gsis_id='00-0000001',display_name='Matcher Quarterback',last_name='Quarterback',
              position='QB',birth_date='2001-03-01',height='75',rookie_season='2023')]
h={'00-0000001':dict(weighted_expected=6.,weighted_episodes=1.,chances=24,years_mask=3)}
z,_=convert(known, injury_inputs=(h,players,[],2026))
plain=calc(known)
assert z.drop(columns=[c for c in z if c.startswith('injury_') or c=='converted_PINJ']).equals(plain.drop(columns='converted_PINJ'))
assert z.injury_identity_basis.tolist()==['matched-name+profile','unmatched-profile']
assert z.injury_starter_basis.tolist()==['final-ovr-fallback']*2
assert z.injury_fallback.tolist()==['','no_verified_identity']
assert z.injury_measured_games.tolist()==[24,0]
assert z.injury_evidence_adjustment.iloc[0]>0 and z.injury_evidence_adjustment.iloc[1]==0
assert z.equals(convert(known.assign(PGID=[800101,800102]),injury_inputs=(h,players,[],2026))[0])
print('PASS automatic new-ID injury match, unknown-player fallback, and PINJ-only output')
