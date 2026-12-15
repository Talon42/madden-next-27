"""Compare optional distribution adjustments without changing the raw conversion."""
import csv
from bisect import bisect_left, bisect_right
from functools import lru_cache
from ratings import BASE, SOURCE
from derived import overall, importance, POSITIONS

GROUPS = 'QB HB FB WR TE OT IOL IOL IOL OT DE DE DT OLB MLB OLB CB FS SS K P'.split()
PROFILES = {'light': .4, 'balanced': .7, 'strong': .9, 'selective': None}
# Fit league-wide for common scales, otherwise compare like roles.
GLOBAL = {'PAWR', 'PINJ', 'PSTA', 'PTGH'}
FIXED = {'PKPR','PKAC','PTHP','PTHA','PKRT'}
ATHLETIC = {'PSPD','PAGI','PACC','PSTR','PJMP'}


def read(path):
    with path.open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def write(name, rows):
    with (SOURCE / name).open('w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def curve(old, new, value):
    # Interpolate at the midpoint of each tie. Never split identical ratings.
    q = (bisect_left(new, value) + bisect_right(new, value)) / (2*len(new))
    index = max(0, min(len(old)-1, q*len(old)-.5))
    i = int(index)
    return old[i] + (index-i)*(old[min(i+1,len(old)-1)]-old[i])


def experiment():
    stock = read(SOURCE.parent/'Stock/NFL.csv')
    raw = read(SOURCE/'ratings05.csv')
    pool = {r['PGID']:r for r in read(SOURCE/'candidate_pool.csv')}
    depths = {(r['PGID'],r['TGID'],int(r['PPOS'] or 0)):int(r['DDEP'] or 0)
              for r in read(SOURCE/'DCHT.csv')}
    for r in raw:
        r['PPOS'] = pool[r['SourcePGID']]['PositionCode']

    @lru_cache(None)
    def samples(field, group):
        return [sorted(int(r[field]) for r in rows if r['Team']!='FA'
                       and (not group or GROUPS[int(r['PPOS'])]==group))
                for rows in (stock, raw)]

    variants = {'stock':stock,'raw':raw}
    for name, strength in PROFILES.items():
        result = []
        for r in raw:
            pos = int(r['PPOS'])
            player = pool[r['SourcePGID']]
            values = {k:int(r[k]) for k in BASE}
            for k,v in values.items():
                if k in FIXED or pos in (19,20):
                    continue
                group = '' if k in GLOBAL else GROUPS[pos]
                old,new = samples(k,group)
                if name == 'selective':
                    # Preserve exceptional 99s when scarce, including ties.
                    if v == 99 and new.count(99)/len(new) <= .005:
                        continue
                    weight = {'PAWR':.90, 'PINJ':.95, 'PSTA':.6, 'PTGH':.6}.get(k)
                    if weight is None:
                        if group in ('DE','DT','TE'):
                            weight = .90 if k in ATHLETIC else .95
                        else:
                            weight = .30 if k in ATHLETIC else .50
                else:
                    weight = strength * (.65 if k in ATHLETIC else 1)
                target = curve(old,new,v)
                adjusted = round(v + weight*(target-v))
                if name == 'selective':
                    limit = 10
                    adjusted = max(v-limit, min(v+limit, adjusted))
                values[k] = adjusted
            score = overall(pos,values)
            rank = depths.get((r['SourcePGID'],player['TGID'],pos),0)
            result.append(dict(r, **values, POVR=score, PIMP=importance(pos,score,rank)))
        variants[name] = result
        write('trial_'+name+'.csv', result)

    report = []
    for name,rows in variants.items():
        for pos in ['All']+POSITIONS:
            team = [r for r in rows if r['Team']!='FA' and
                    (pos=='All' or POSITIONS[int(r['PPOS'])]==pos)]
            for k in BASE+['POVR','PIMP']:
                scores = sorted(int(r[k]) for r in team)
                n = len(scores)
                row = dict(Profile=name,Position=pos,Field=k,Players=n,
                           Mean=round(sum(scores)/n,2),Distinct=len(set(scores)))
                for q in [10,25,50,75,90,95,99]:
                    row['P'+str(q)] = scores[round((n-1)*q/100)]
                for cut in [90,95,98,99]:
                    count=n-bisect_left(scores,cut)
                    row['AtLeast'+str(cut)]=count
                    row['Pct'+str(cut)]=round(100*count/n,2)
                report.append(row)
                if pos=='All' and k in ('PAWR','PINJ','POVR'):
                    print(name,k,row['P50'],row['AtLeast90'],row['AtLeast95'],row['AtLeast99'])
    write('distribution_trials.csv',report)


if __name__=='__main__':
    experiment()
