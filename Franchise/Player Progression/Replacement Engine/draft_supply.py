"""Prospective observed-rookie class and roster-shape scenarios.

Whole class blocks preserve real trait/archetype correlations, position mix,
draft-team assignments, and class-year tails. Source regimes are explicit.
This is post-draft Week1 signable supply, NOT the full 257-player draft pool,
native drafting, or an endogenous free-agent/contract simulator.
"""
from collections import Counter
import numpy as np

# Trial45-49 share DT Test8; Trial50-54 add upper-QB Test9.
TEST8=tuple(range(2,7))
TEST9=(7,8,9,10,11)

def compatible_sources(anchor,cal,include_anchor=False):
    # Chronological class-supply backtest: older archived classes only.
    # Prospective current-recipe runs can use all completed archives.
    if cal<45:raise ValueError("No compatible Test8-era prior archive")
    ids=[h for h in TEST8 if include_anchor or h<anchor]
    if cal>=50:ids.extend(h for h in TEST9 if include_anchor or h<anchor)
    if not include_anchor:ids=[h for h in ids if h!=anchor]
    if not ids:raise ValueError("No compatible prior supply archives")
    return ids

def qb_upper_map(rows,F,J):
    """Approximate Test8 -> Test9 mapping for observed selected entrants.
    Native accepted draws shift upper intervals only; observed source rows
    are not random raw prospects. Revert mapped OVR >85 to original row
    rather than fabricate a replacement or truncate every skill.
    """
    out=rows.copy()
    q=np.flatnonzero((out[:,F.POS]==0)&(out[:,F.EXP]==0)&(out[:,F.GEN]==1))
    if not len(q):return out,0,0
    old=out[q].copy()
    for name,lo,hi,nlo,nhi in [('PAWR',59,82,61,86),('PTHP',95,99,97,99),('PTHA',80,92,82,96)]:
        k=F.F+J.A[name];v=out[q,k]
        m=(v>=lo)&(v<=hi)
        out[q[m],k]=np.rint(nlo+(v[m]-lo)*(nhi-nlo)/(hi-lo)).astype(np.int32)
    oldcalc=J.overall_np(old[:,F.POS],old[:,F.F:])
    calc=J.overall_np(out[q,F.POS],out[q,F.F:])
    # Retain any measured native-formula residual rather than overwriting it.
    ov=np.clip(old[:,F.OV]+calc-oldcalc,12,99)
    bad=(old[:,F.OV]<=85)&(ov>85)
    out[q,F.OV]=ov;out[q,F.P_OV]=ov
    out[q[bad]]=old[bad]
    return out,int(np.any(out[q,F.F:]!=old[:,F.F:],axis=1).sum()),int(bad.sum())

def block_draw(ids,seed,mode='block3',years=15):
    """Draw independent seasons, contiguous three-year blocks or a whole path.
    Preserve slow franchise-era changes by drawing donor block starts within
    two years of target, clipped to available years. Seed is independent of
    market, workload and native-derived progression streams.
    """
    rng=np.random.default_rng([int(seed),9571])
    if mode not in ('block1','block3','whole'):raise ValueError(mode)
    if years not in (15,30):raise ValueError("Expected 15 or 30 seasons")
    if mode=='whole' and years!=15:raise ValueError("One archived class path cannot span 30 seasons")
    n=1 if mode=='block1' else (3 if mode=='block3' else years-1)
    result=[]
    for t in range(1,years,n):
        length=min(n,years-t)
        h=int(rng.choice(ids))
        # Beyond the evidence horizon, draw mature franchise blocks rather
        # than extrapolating class quality or trying to read unavailable saves.
        if t>14:start=int(rng.integers(5,15-length+1))
        else:start=int(rng.integers(max(1,t-2),min(15-length,t+2)+1))
        result.extend((h,2026+start+j) for j in range(length))
    assert len(result)==years-1
    return result

def make_supply(anchor,cal,seed,mode,L,*,include_anchor=False,choices=None,source_mode="mixed",years=15):
    F=L.F;J=L.J
    allowed=compatible_sources(anchor,cal,include_anchor)
    if source_mode=="exact":
        allowed=[h for h in allowed if (h in TEST9)==(cal>=50)]
        if not allowed:raise ValueError("No exact-recipe donor class available; use the mapped historical supply explicitly")
    elif source_mode!="mixed":raise ValueError("Unknown class source mode")
    if years not in (15,30):raise ValueError("Expected 15 or 30 seasons")
    choices=block_draw(allowed,seed,mode,years) if choices is None else list(choices)
    assert len(choices)==years-1 and all(h in allowed and 2027<=yr<=2040 for h,yr in choices)
    opening,_,original_poids,_=L.load_source(anchor)
    initial=opening[opening[:,F.Y]==2026].copy()
    maxuid=int(initial[:,F.UID].max())
    nextuid=maxuid+1
    pid0=max(10000,int(initial[:,F.PID].max())+1)
    poid0=max(10000,int(original_poids[initial[:,F.UID]].max())+1)
    poids=np.zeros(maxuid+1,dtype=np.int32);poids[initial[:,F.UID]]=original_poids[initial[:,F.UID]]
    identities=[];snapshots=[initial];manifest=[]
    # Prior/current natural-position player supply is an observed archive
    # shape; delta mode can transport the within-archive change rather than
    # abruptly resetting the synthetic free-agent pool at a block boundary.
    counts={(h,yr):np.bincount(L.load_source(h)[0][L.load_source(h)[0][:,F.Y]==yr,F.POS],minlength=21)
            for h in allowed for yr in range(2026,2041)}
    for t,(h,yr) in enumerate(choices,1):
        data=L.load_source(h)[0]
        z=data[data[:,F.Y]==yr].copy()
        assert len(z)>0
        new=(z[:,F.EXP]==0)&(z[:,F.GEN]==1)
        # Existing donor player rows only provide shape/slot counts.
        moved=bad=0
        if cal>=50 and h in TEST8:z,moved,bad=qb_upper_map(z,F,J)
        z[:,F.Y]=2026+t
        z[~new,F.UID]=-1
        q=np.flatnonzero(new);q=q[np.argsort(z[q,F.UID],kind='stable')]
        u=np.arange(nextuid,nextuid+len(q),dtype=np.int32)
        nextuid+=len(q)
        z[q,F.UID]=u;z[q,F.PID]=pid0+u;identities.extend((poid0+u).tolist())
        assert np.all(z[q,F.POS]!=2) and np.all(z[q,F.AGE]>17)
        # Use donor positional and team shape, not future held archive shape.
        entries=z[q]
        club=entries[:,F.TG]<32;qbs=entries[:,F.POS]==0
        manifest.append(dict(year=2026+t,source_archive=h,source_year=yr,entrants=len(entries),
            position_counts=np.bincount(entries[:,F.POS],minlength=21).tolist(),
            club_entrants=int(club.sum()),qb=int(qbs.sum()),
            qb80=int((qbs&(entries[:,F.OV]>=80)).sum()),
            qb80_club=int((qbs&club&(entries[:,F.OV]>=80)).sum()),
            elite80=int(((entries[:,F.POS]<19)&(entries[:,F.OV]>=80)).sum()),
            qb_adjusted=moved,qb_reverted=bad,
            pool_previous=counts[h,yr-1].tolist(),pool_current=counts[h,yr].tolist(),
            pool_low=np.min([counts[i,y] for i in allowed for y in range(max(2027,2026+min(t,14)-2),min(2040,2026+min(t,14)+2)+1)],0).tolist(),
            pool_high=np.max([counts[i,y] for i in allowed for y in range(max(2027,2026+min(t,14)-2),min(2040,2026+min(t,14)+2)+1)],0).tolist()))
        snapshots.append(z)
    poids=np.r_[poids,np.asarray(identities,dtype=np.int32)]
    source=np.vstack(snapshots)
    real=source[(source[:,F.Y]==2026)|((source[:,F.EXP]==0)&(source[:,F.GEN]==1))]
    assert len(np.unique(real[:,F.UID]))==len(real) and len(np.unique(real[:,F.PID]))==len(real)
    assert len(poids)==nextuid
    return source,poids,manifest

def delta_pool(previous,club,manifest):
    """Use observed within-source annual net supply changes, bounded by the
    comparable empirical phase range. Never lower club-slot requirements.
    Candidate shortages still surface from F.choose; never fill with invented
    veteran players. This is a conditional FA-shape challenger, not retirement.
    """
    prev=np.asarray(previous,dtype=int);slots=np.asarray(club,dtype=int)
    target=prev+np.asarray(manifest['pool_current'])-np.asarray(manifest['pool_previous'])
    bounded=np.clip(target,manifest['pool_low'],manifest['pool_high'])
    return np.maximum(slots,bounded)
