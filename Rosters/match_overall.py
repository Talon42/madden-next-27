"""Match the PC stock Overall histogram without writing game files."""
import json
from pathlib import Path
from collections import Counter
from derived import POSITIONS, ALIASES, WEIGHTS, overall, importance
from distribution import SOURCE, read, write, BASE, FIXED


def weights(pos):
    return WEIGHTS[ALIASES.get(POSITIONS[pos], POSITIONS[pos])]


def continuous(pos, values):
    base, coeff = weights(pos)
    return base + sum((values[k]-50)/10*w for k,w in coeff.items())


def bound(pos, key, value, direction, radius):
    if key in FIXED:
        return value
    if pos != 0 and key == 'PAWR':
        if value >= 90:
            return value
        return max(0, min(89, value + direction*radius))
    return max(0, min(99, value + direction*radius))


def reachable(pos, values, direction, radius):
    return overall(pos, {k:bound(pos,k,v,direction,radius) for k,v in values.items()})


def adjust(pos, values, target, radius):
    """Take small steps in contributors, preferring less total attribute distortion."""
    start = values.copy()
    direction = 1 if target > overall(pos, values) else -1
    coeff = weights(pos)[1]
    while overall(pos, values) != target:
        def benefit(k):
            # Marginal cost of a squared deviation, with extra protection for
            # speed and for the separately calibrated Awareness distribution.
            cost = 1 + 2*abs(values[k]-start[k])
            return coeff[k] / (cost * {'PAWR':3 if pos else 1.4, 'PSPD':2}.get(k,1))

        options = [k for k in coeff if values[k] != bound(pos,k,start[k],direction,radius)]
        if not options:
            raise ValueError(f'Unreachable target {pos} {target}')
        values[max(options,key=benefit)] += direction
    return values


def quotas(reference, sizes):
    # Nearest whole-player counts, then assign rounding remainders where
    # they cause the least relative error in both pool and combined shares.
    ideals = [{k:n*size/sum(c.values()) for k,n in c.items()}
              for c,size in zip(reference,sizes)]
    combined = reference[0]+reference[1]
    total = {k:n*sum(sizes)/sum(combined.values()) for k,n in combined.items()}
    counts = [Counter({k:round(v) for k,v in row.items()}) for row in ideals]
    for i, size in enumerate(sizes):
        while sum(counts[i].values()) != size:
            step = 1 if sum(counts[i].values()) < size else -1
            def error(k):
                group = abs((counts[i][k]+step)/ideals[i][k]-1)
                both = abs((counts[0][k]+counts[1][k]+step)/total[k]-1)
                return max(group,both), group+both, k
            counts[i][min(ideals[i], key=error)] += step
    return counts


def histogram(rows):
    return Counter(int(r['POVR']) for r in rows)


def assign(movable, slots):
    # Match each required score to a reachable player. Earliest upper bound
    # first is a feasibility test for interval assignments.
    from heapq import heappop, heappush
    radius = 10
    bounds = {pid:(reachable(pos,v,-1,radius),reachable(pos,v,1,radius))
              for _,pid,pos,v,r in movable}
    # Assign earliest upper bounds first, then uncross inverted pairs
    # whenever the higher rated player can accept the higher score.
    ordered = sorted(movable)
    waiting = sorted((bounds[p][0],bounds[p][1],i) for i,(_,p,*_) in enumerate(ordered))
    active = []
    chosen = []
    j = 0
    for score in slots:
        while j<len(waiting) and waiting[j][0]<=score:
            heappush(active,waiting[j][1:])
            j+=1
        if not active or active[0][0] < score:
            raise ValueError(f'No feasible assignment at {score} within ten points')
        chosen.append(heappop(active)[1])
    for i,score in enumerate(slots):
        current=chosen[i]
        lo,hi=bounds[ordered[current][1]]
        best=i
        for j in range(i+1,len(slots)):
            if slots[j]>hi:
                break
            if chosen[j]<chosen[best] and bounds[ordered[chosen[j]][1]][0]<=score:
                best=j
        chosen[i],chosen[best]=chosen[best],current
        yield ordered[chosen[i]],score,radius


def fit():
    stock = read(SOURCE.parent/'Stock/NFL.csv')
    trial = read(SOURCE/'trial_selective.csv')
    players = {r['PGID']:r for r in read(SOURCE/'candidate_pool.csv')}
    ranks = {(r['PGID'],r['TGID'],int(r['PPOS'] or 0)):int(r['DDEP'] or 0)
             for r in read(SOURCE/'DCHT.csv')}
    def split(rows):
        return [[r for r in rows if (r['Team']=='FA')==fa] for fa in (False,True)]
    groups = split(trial)
    targets = quotas(list(map(histogram,split(stock))),list(map(len,groups)))
    converted = {}
    for rows,target in zip(groups,targets):
        movable = []
        for r in rows:
            pid = r['SourcePGID']
            pos = int(r['PPOS'])
            if pos in (19,20):
                target[int(r['POVR'])] -= 1
                converted[pid] = r.copy()
            else:
                values = {k:int(r[k]) for k in BASE}
                movable.append((continuous(pos,values),pid,pos,values,r))
        if min(target.values()) < 0:
            raise ValueError('Fixed specialists exceed target')
        for (_,pid,pos,values,r),score,radius in assign(movable,sorted(target.elements())):
            adjust(pos, values, score, radius)
            depth = ranks.get((pid,players[pid]['TGID'],pos),0)
            converted[pid] = dict(r, **values, POVR=overall(pos,values),
                                  PIMP=importance(pos,score,depth))

    final = [converted[r['SourcePGID']] for r in trial]
    comparison = read(SOURCE/'ratings_comparison.csv')
    for row,player in zip(comparison,final,strict=True):
        if row['SourcePGID'] != player['SourcePGID']:
            raise ValueError('Comparison file does not match the trial')
        for field in BASE+['POVR','PIMP']:
            row['M05_matched_'+field] = player[field]
    write('ratings05_matched.csv',final)
    write('matched_comparison.csv',comparison)
    report = []
    for i,label in enumerate(('Teams','Free agents','Combined')):
        def counts(rows):
            return histogram(rows if i==2 else split(rows)[i])
        old,source,raw,before,after = map(counts,(stock,list(players.values()),
            read(SOURCE/'ratings05.csv'),trial,final))
        for k in range(100):
            expected = old[k]*sum(after.values())/sum(old.values())
            delta = 100*(after[k]/expected-1) if expected else None
            status = ('Empty' if not after[k] else 'Outside') if not expected else (
                'Within 5%' if abs(delta)<=5+1e-8 else 'Within 10%' if abs(delta)<=10+1e-8
                else 'Nearest possible' if abs(expected-after[k])<=.5 else 'Outside')
            report.append(dict(Pool=label,OVR=k,M05_stock=old[k],M27_source=source[k],
                M05_unadjusted=raw[k],M05_selective=before[k],Scaled_target=round(expected,3),
                M05_matched=after[k],Relative_error_pct=round(delta,2) if expected else '',Status=status))
        print(label,Counter(r['Status'] for r in report if r['Pool']==label))
    write('overall_curve.csv',report)
    template = Path('curve.html').read_text(encoding='utf-8-sig')
    (SOURCE/'overall_curve.html').write_text(
        template.replace('/*DATA*/',json.dumps(report)),encoding='utf-8')


if __name__ == '__main__':
    fit()
