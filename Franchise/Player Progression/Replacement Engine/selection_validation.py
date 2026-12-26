"""Validate the corrected feedback model, including post-selection market outcomes.

Conditional forecasts use the actual source entrant supply and room size, with
held-out market and donor data. These are not predictions of native draft RNG.
"""
from pathlib import Path
import argparse,json
import numpy as np
import feedback_league as L
import career_backtest as B
M=L.M;F=L.F
def actual_groups(x):
    # Use the post-season market state (aged OVR and next opening age).
    club=x[:,M.ENDTEAM]<32
    age=np.digitize(x[:,M.ENDAGE]+1,[24,27,30,33])
    ovr=np.digitize(x[:,M.AGED],[60,70,80,85,90,95])
    cohort=np.where(club,np.where(x[:,M.ENDTERM]<=1,1,2),3)
    role=np.minimum(3,x[:,M.ENDDEP])
    keys=np.column_stack((x[:,F.POS],age,ovr,cohort,role))
    for key in np.unique(keys,axis=0):
        q=x[np.all(keys==key,axis=1)]
        n=len(q);selected=q[:,F.NSTATE]==1;avail=q[:,F.NSTATE]>=0
        yield dict(pos=int(key[0]),age_band=int(key[1]),ovr_band=int(key[2]),cohort=int(key[3]),role=int(key[4]),
            n=n,selected_club=int(selected.sum()),selected_available=int(avail.sum()),
            selected_fa=int((avail&~selected).sum()),exited=int((~avail).sum()))
GROUPS={
    'all veterans':lambda g:g['cohort']>0,
    'expiring club veterans':lambda g:g['cohort']==1,
    'under-contract club veterans':lambda g:g['cohort']==2,
    'unsigned veterans':lambda g:g['cohort']==3,
    'QB age30+ OVR80+':lambda g:g['cohort'] in (1,2) and g['pos']==0 and g['age_band']>=3 and g['ovr_band']>=3,
    'DE OVR80+':lambda g:g['cohort'] in (1,2) and g['pos'] in (10,11) and g['ovr_band']>=3,
    'MLB OVR80+':lambda g:g['cohort'] in (1,2) and g['pos']==14 and g['ovr_band']>=3,
    'position-player age30+ OVR90+':lambda g:g['cohort'] in (1,2) and g['pos']<19 and g['pos']!=2 and g['age_band']>=3 and g['ovr_band']>=5,
}
def summary(groups,actual=False):
    groups=list(groups);out={}
    for label,condition in GROUPS.items():
        q=[g for g in groups if condition(g)]
        n=sum(g['n'] for g in q)
        if not n:continue
        out[label]={'n':n,'club':sum(g['selected_club'] for g in q)/n,'available':sum(g['selected_available'] for g in q)/n,
            'fa':sum(g['selected_fa'] for g in q)/n,'exit':sum(g['exited'] for g in q)/n}
        if not actual:
            out[label]['fitted_club']=sum(g['expected_club'] for g in q)/n
            out[label]['fitted_available']=sum(g['expected_available'] for g in q)/n
    return out
def role_validation(test,weights):
    # Held-out rooms are already isolated to one archive.
    n=match=rank=0
    for r in F.rooms(test[:,:M.LEG]):
        a=r[r[:,F.DEP]==0]
        if len(a)!=1 or len(r)<2:continue
        n+=1;ov=r[:,F.OV];idx=np.argmax(ov);g=int(a[0,F.G])
        match+=int(a[0,F.OV]==ov.max())
        order=np.lexsort((-(F.role_features(r)@weights[g]),-ov))
        rank+=int(r[order[0],F.UID]==a[0,F.UID])
    return {'valid_rooms':n,'starter_among_max_ovr':match/n if n else None,'ovr_then_role_exact':rank/n if n else None}
def unit_tests():
    uid=np.asarray([2,99,100001,200001],dtype=np.int32)
    v=L.stable_uniform(1101,7,uid,439)
    assert np.array_equal(v[::-1],L.stable_uniform(1101,7,uid[::-1],439))
    assert np.array_equal(v[[0,2]],L.stable_uniform(1101,7,uid[[0,2]],439))
    assert len(np.unique(v))==len(v) and np.all((0<=v)&(v<1))
    assert not np.array_equal(v,L.stable_uniform(1101,8,uid,439))
    r=np.zeros((2,M.LEG),dtype=np.int32);r[:,F.TG]=[0,1009]
    for k in (F.GP,F.GS,F.NSTATE,F.INJ):r[:,k]=5
    r[:,F.DEP]=1;r[:,F.OV]=80;r[:,F.P_OV]=78
    L.clear_unsigned_season(r)
    assert np.all(r[0,[F.GP,F.GS,F.NSTATE,F.INJ]]==5)
    assert np.all(r[1,[F.GP,F.GS,F.NSTATE,F.INJ]]==0) and r[1,F.DEP]==9 and r[1,F.P_OV]==80
    # Two donor populations: identical preseason OVR but different Week1 OVR;
    # selecting 82 OVR must use Week1 index 2 and preserve post state tuple.
    d=np.zeros((80,19));d[:40,2]=72;d[40:,2]=82
    d[:,3]=1;d[:,9]=26;d[:,14]=75;d[:40,4]=1.;d[40:,4]=2.;d[40:,12]=3;d[40:,13]=1;d[40:,18]=-2
    p=L.AgePools(d,0.)[0,0,82,1]
    assert len(p)==40 and np.all(p[:,0]==2.) and np.all(p[:,5:7]==[3,1]) and np.all(p[:,7]==-2)
    print('SYNTHETIC PASS: player-stable workload, unsigned history reset, equivalent donor rating checkpoint and joint postseason fields',flush=True)
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--holds',type=int,nargs='+',default=[7,6,5]);ap.add_argument('--seeds',type=int,nargs='+',default=[1101,1102])
    ap.add_argument('--age-weights',type=float,nargs='+',default=[0.,1.]);ap.add_argument('--output',type=Path);ap.add_argument('--unit-only',action='store_true')
    args=ap.parse_args();unit_tests()
    if args.unit_only:return
    if args.output and (not args.output.is_absolute() or not args.output.is_relative_to(M.ROOT)):ap.error('Output must be under Madden 05')
    with np.load(M.FOLDER/'Replacement Engine/Evidence Data/modern-career-transitions.npz') as f:
        assert list(f['runs'])==[z[2] for z in M.RUNS]
        x=f['trans'];roster=f['roster']
    records=[]
    for h in args.holds:
        B.lib_for(M.RUNS[h][1]);test=x[x[:,M.RUN]==h];obs=B.observed(h,roster)
        # Source pairing: entire archive held out, same cal, same source, same seeds as earlier tests.
        mdl=L.model(h)
        role=role_validation(test,mdl[1])
        actual=summary(actual_groups(test[test[:,M.Y2]>=2036]),True)
        print('ROLE',h,role,'ACTUAL MARKET',json.dumps(actual),flush=True)
        for weight in args.age_weights:
            for seed in args.seeds:
                diagnostics=[]
                a=L.simulate(h,seed,M.RUNS[h][1],True,age_weight=weight,diagnostics=diagnostics)
                assert len(diagnostics)==14 and [z['year'] for z in diagnostics]==list(range(2027,2041))
                for z in diagnostics:
                    assert z['selected_club']<=z['selected_available']<=z['n']
                    assert z['exited']+z['selected_available']==z['n']
                    assert z['selected_fa']+z['selected_club']==z['selected_available']
                groups=[g for z in diagnostics if z['year']>=2036 for g in z['groups']]
                pred=summary(groups)
                errors={k:abs(v['club']-actual[k]['club']) for k,v in pred.items() if k in actual}
                result={'hold':h,'seed':seed,'weight':weight,**B.metrics(a,obs),'role':role,
                    'market_pred':pred,'market_actual':actual,'market_club_rate_errors':errors,
                    'forced_club':sum(z['forced_club'] for z in diagnostics),
                    'forced_pool':sum(z['forced_pool'] for z in diagnostics),
                    'trimmed_pool':sum(z['trimmed_pool'] for z in diagnostics),'pool_shortfall':sum(z.get('pool_shortfall',0) for z in diagnostics)}
                records.append(result)
                print('VALIDATED',h,seed,weight,'errors',errors,'forced',result['forced_club'],'audit',result['summ'][:5],flush=True)
                if args.output:args.output.write_text(json.dumps(records,indent=2))
        L.model.cache_clear()
if __name__=='__main__':main()
