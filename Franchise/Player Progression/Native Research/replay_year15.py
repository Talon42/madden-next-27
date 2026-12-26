from collections import Counter,defaultdict
from pathlib import Path
import statistics as S
from hashlib import sha256
import replay as R
from native import template
import argparse

ap = argparse.ArgumentParser(description="Replay Year 15 progression with frozen game and roster histories.")
ap.add_argument("run", choices=("Run-20261220-142010-26918","Run-20261220-134827-20704"))
args = ap.parse_args()
E = Path("Evidence Data")
D = Path("F:/Madden 05/FranchiseSim") / args.run
base, pin = {
    "Run-20261220-142010-26918": ("ModernProgressionQBCBDraftTrial.db", "3b9517fc131bad77fb56bdcc3536c248d5c17d5caa2751db737ac3097016f867"),
    "Run-20261220-134827-20704": ("ModernProgressionQBRewardsTrial.db", "243df86e47a599b3ff0a8f202a04ca78b54588a14fab881caef7945b4316be99"),
}[args.run]
F=tuple(R.DEV.values())
G=R.GROUP
PI='PDRP PRGR PCPH'; WI='PDRP PLEV PRGR'; TI='PSIT PPRD PSTT'

def from_db(name, digest):
    data=(E/name).read_bytes()
    if sha256(data).hexdigest()!=digest:
        raise ValueError(f"Unexpected SHA256: {name}")
    p=R.idx('PLLO',PI,data)
    w={k:{f:R.signed(z[c],5) for c,f in R.DEV.items()} for k,z in R.idx('PWRA',WI,data).items()}
    pt=[{k:R.signed(z['PSTP'],6) for k,z in R.idx(t,TI,data).items()} for t in R.PT]
    return p,w,pt

configs=[from_db(base,pin),from_db("ModernProgressionBalanceTrial.db","2ca7374bccd72f015aeba2a0fea9216a77fc31026124ba3e335d6ab8e9642298")]
def key(r):return tuple(r[k] for k in 'PGID POID PFNA PLNA PHGT PCOL'.split())
def subset(z):return {f:z[f] for f in F}
def clips(x, ds):return {**x,**{f:R.clip(x[f]+d) for f,d in ds.items()}}
def score(w,th):
    return next((l for l,f in enumerate(('PL3P','PL2P','PL1P')) if w>=th[f]),4 if w<th['PLSP'] else 3)
def sim(z,g,wins,mode):
    p,w,_=configs[mode]; y=z.copy(); levels=[]
    for vals in wins:
        q=R.tier(y['POVR'])
        t=p[g,q,y['PCPH']]
        lev=score(R.div(sum(t['PLSP'] if v is None else v for v in vals),len(vals)),t)
        levels.append(lev)
        if lev!=3:
            y=clips(y,w[g,lev,q]);y['POVR']=R.overall(y['PPOS'],y)
    return y,levels

def read(y):
    pre=(D/f'Reg{y}.fra').read_bytes()
    b=(D/f'Post{y}.fra').read_bytes()
    start={key(x):x for x in R.rows('PLAY',pre) if x['TGID']<32}
    end={key(x):x for x in R.rows('PLAY',b) if x['TGID']<32}
    def ix(tag):
        return {(x['TGID'],x['SEWN'],x.get('PGID')):x for x in R.rows(tag,b) if x['SEWT']==25 and x['SEYR']==y-2026}
    tabs={t:ix(t) for t in ('BOFF','BOLN','BDEF','BKIC','BKPR','BTES')}
    sch=R.rows('SCHD',b); tm={x['TGID']:x for x in R.rows('TEAM',b) if x['TGID']<32}
    playoff={x[k] for x in sch if x['SEWT'] in (50,75,100,125) and x['GSTA'] in (2,3,4) for k in ('GHTG','GATG')}
    games=defaultdict(list)
    for x in sch:
        if x['SEWT']!=25 or x['GSTA'] not in (2,3,4):continue
        for h,a,hs,as_ in [('GHTG','GATG','GHSC','GASC'),('GATG','GHTG','GASC','GHSC')]:
            games[x[h]].append((x['SEWN'],x[a],x[hs],x[as_]))
    pror={x['PGID']:x for x in R.rows('PROR',b)}
    cases=[]
    for k,x in start.items():
        z=end.get(k);pos=x['PPOS'];tg=x['TGID'];pg=x['PGID']; g=G[pos]
        if not z or any(x[f]!=z[f] for f in ('TGID','PPOS','PCPH','PAGE','PYRP')):continue
        table=tabs['BOFF' if g<=4 else 'BOLN' if g<=7 else 'BDEF' if g<=14 else 'BKIC']
        parts=[[[],[],[]] for _ in configs]
        for wk,opp,ours,theirs in sorted(games[tg]):
            w=0 if wk<5 else 1 if wk<11 else 2
            v=table.get((tg,wk,pg))
            if v is None:
                for part in parts:part[w].append(None)
                continue
            vv={**v,**(tabs['BKPR'].get((tg,wk,pg)) or dict(grkt=0,grpt=0,grpy=0,grky=0))}
            for f,bits in [('gaya',12),('guya',11),('gcya',11),('grpy',11),('grky',11),('gpya',11)]:
                if f in vv:vv[f]=R.signed(vv[f],bits)
            own=g<=7 or g>=15
            try:
                sit=R.situation(g,tm[opp]); te=tabs['BTES'][tg if own else opp,wk,None]
                for i,part in enumerate(parts):
                    R.pt=configs[i][2]
                    part[w].append(R.points(g,w+1,sit,vv,te,ours if own else theirs))
            except (KeyError,AssertionError):
                break
        else:
            if not all(parts[0]):continue
            zz,lv=sim(x,g,parts[0],0)
            finalfit=subset(zz)==subset(z)
            pp=pror.get(pg)
            prefit=pp is not None and subset(sim(x,g,parts[0][:2],0)[0])==subset(pp)
            complete=all(v is not None for vv in parts[0] for v in vv)
            cases.append((k,g,parts,lv,finalfit,prefit,tg in playoff,complete))
    return y,start,end,cases

# R.points uses module-global scoring tables. Do not parallelize calls.
rows=[read(y) for y in range(2026,2041)]
def report():
    stats=defaultdict(Counter)
    impact=defaultdict(list)
    shadow={(m,style):{} for m in (1,) for style in ('verified','regular')}
    allstart=rows[-1][1]
    stock={key(x):x for x in R.rows('PLAY',template(5,Path('F:/Madden 05/MaddenNext27/data0'))) if 1<=x['TGID']<=32}
    assert len(stock)==1760 and Counter(x['TGID'] for x in stock.values())==Counter({t:55 for t in range(1,33)})
    for y, start, end, cases in rows:
        for (m,style), carry in shadow.items():
            new={}
            for k,g,parts,lv,fit,pre,playoff,complete in cases:
                x=start[k]; z=end[k]
                delta=carry.get(k,{})
                if delta:
                    pos0, last, prev,_=delta
                    if pos0==x['PPOS'] and last==y-1 and prev==x['PYRP']-1:
                        delta=delta[3]
                    else:delta={}
                if style=='verified' and (playoff or not(fit and pre)):
                    d=delta
                else:
                    prior=clips(x,delta)
                    prior['POVR']=R.clip(x['POVR']+R.overall(x['PPOS'],prior)-R.overall(x['PPOS'],x))
                    pred,_=sim(prior,g,parts[m],m)
                    base,_=sim(x,g,parts[0],0)
                    d={f:pred[f]-base[f] for f in F}
                    d={f:R.clip(z[f]+v)-z[f] for f,v in d.items()}
                if any(d.values()):new[k]=(x['PPOS'],y,x['PYRP'],d)
            # Carry unchanged effect through years without a valid game record,
            # but only for the exact same still-rostered identity and position.
            present={c[0] for c in cases}
            for k,(pos,year,exp,d) in carry.items():
                x=start.get(k)
                if k not in present and x and x['PPOS']==pos and year==y-1 and x['PYRP']==exp+1:
                    new[k]=(pos,y,x['PYRP'],d)
            if y==2040:continue
            shadow[m,style]=new
        for k,g,parts,lv,fit,pre,playoff,complete in cases:
            if playoff:continue
            c=stats[g]; c['n']+=1; c['fit']+=fit; c['pre']+=pre; c['both']+=fit and pre
            if fit and pre:
                a=start[k]; base=sim(a,g,parts[0],0)[0]
                for m in (1,):
                    z=sim(a,g,parts[m],m)[0]
                    impact[g,m].append(R.overall(a['PPOS'],z)-R.overall(a['PPOS'],base))
    print('FIT',dict(stats))
    print('IMPACT',[(g,m,len(v),round(S.mean(v),2)) for (g,m),v in sorted(impact.items())])
    def summarize(v):return (len(v),round(S.mean(v),2),round(S.pstdev(v),2),sum(z>=80 for z in v),sum(z>=90 for z in v))
    for p in [None,*range(21)]:
        seq=lambda d:[(k,r) for k,r in d.items() if p is None or r['PPOS']==p]
        a=seq(stock); b=seq(allstart)
        def projected(c):
            for k,x in b:
                ct=c.get(k)
                if ct and ct[0]==x['PPOS'] and ct[2]+1==x['PYRP']:
                    yield R.clip(x['POVR']+R.overall(x['PPOS'],clips(x,ct[3]))-R.overall(x['PPOS'],x))
                else:yield x['POVR']
        print('DIST','ALL' if p is None else R.POS[p],summarize([x['POVR'] for _,x in a]),summarize([x['POVR'] for _,x in b]),*(summarize(list(projected(c))) for c in shadow.values()))
report()

