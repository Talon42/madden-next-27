"""Catalog appearance evidence and estimate body sliders from comparable stock players."""
import json
from collections import Counter
from hashlib import sha256
from random import Random
from distribution import SOURCE, read, write

BUILD = ('PSBS PMTS PUTS PFTS PMAS PFAS PMHS PFHS PMCS PFCS '
         'PMGS PFGS PQGS PLSS PTPS PTSS PWSS PCHS PQTS').split()
EQUIPMENT = ('PHLM PFMK PVIS PEYE PBRE PMPC PNEK PLHA PRHA TLHA TRHA PLWR PRWR '
             'TLWR TRWR PLEL PREL TLEL TREL PGSL PTSL PLTH PRTH PLSH PRSH PTAL PTAR '
             'PSTM PJER').split()


def fit_build(peers, height, weight, source_id):
    """Blend comparable players and apply one coherent slider deviation."""
    def distance_squared(row):
        return ((3*(int(row['Inches'])-height))**2
                + (int(row['Pounds'])-weight)**2)

    neighbors = sorted(peers, key=lambda r: (distance_squared(r), int(r['PGID'])))[:12]
    weights = [1 / (1 + distance_squared(row)/100) for row in neighbors]
    baseline = {
        key: sum(w*int(row[key]) for row,w in zip(neighbors,weights))/sum(weights)
        for key in BUILD
    }
    seed = sha256(('build-v1:'+source_id).encode()).digest()
    variant = Random(int.from_bytes(seed,'big')).choices(neighbors, weights=weights)[0]
    sliders = {
        key: round(baseline[key] + .65*(int(variant[key])-baseline[key]))
        for key in BUILD
    }
    return baseline, sliders, neighbors, variant


def main():
    stock = read(SOURCE.parent/'Stock/NFL.csv')
    candidates = read(SOURCE/'candidate_pool.csv')
    fields = {r['field']:r for r in read(SOURCE.parent/'Stock/fields.csv') if r['table']=='PLAY'}
    atlas = []
    for key in ['PSKI','PFEx','PFGE','PHCL','PHED','PMUS'] + BUILD + EQUIPMENT:
        row = fields[key]
        observed = Counter(int(p[key]) for p in stock)
        atlas.append(dict(Field=key, Meaning=row['meaning'], Evidence=row['evidence'],
                          ValueGuide=row['guide'], StockValues=' '.join(f'{v}={n}' for v,n in sorted(observed.items())),
                          AuditNote=row['note']))
    write('appearance05_reference.csv',atlas)
    counts = Counter((r['SLOT'],r['ITAN']) for r in read(SOURCE/'equipment.csv'))
    write('equipment27_inventory.csv',[dict(Slot=s,Item=i,Occurrences=n) for (s,i),n in sorted(counts.items())])
    appearance = json.loads((SOURCE/'appearance.json').read_text(encoding='utf8'))
    recipes = []
    for p in candidates:
        height = int(p['PHGT'])
        weight = appearance[p['PGID']][1]['WLBS']
        peers = [r for r in stock if int(r['PPOS'])==int(p['PositionCode'])]
        baseline, sliders, neighbors, variant = fit_build(peers, height, weight, p['PGID'])
        recipes.append(dict(
            SourcePGID=p['PGID'], Name=p['Name'], PositionCode=p['PositionCode'],
            Height=height, Weight=weight, VariationPGID=variant['PGID'],
            NeighborIDs=' '.join(r['PGID'] for r in neighbors),
            **sliders, **{'Baseline_'+k:round(baseline[k], 2) for k in BUILD},
        ))
    write('body05_trial.csv',recipes)


if __name__=='__main__':
    main()
