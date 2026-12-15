"""Export verified player bio values and flag identities requiring review."""
import json
from distribution import SOURCE, read, write

FIELDS = ('PAGE','PYRP','PHGT','PWGT','PJEN','PYWT','PHAN','PDRO','PDPI')


def project(expected_count=2232):
    appearance = json.loads((SOURCE/'appearance.json').read_text(encoding='utf8'))
    rows = []
    for player in read(SOURCE/'candidate_pool.csv'):
        modern = appearance[player['PGID']][1]
        height, weight = int(player['PHGT']), modern['WLBS']
        height_conflict = height != modern['HINC']
        if player['PWGT'] and weight != 160+int(player['PWGT']):
            raise ValueError(f"Conflicting weights for {player['Name']}")
        round_pick = (int(player['PDRO']),int(player['PDPI']))
        if round_pick == (63,511):
            round_pick = (15,63)
        values = dict(PAGE=int(player['PAGE']), PYRP=int(player['PYRP'] or 0),
                      PHGT=height, PWGT=weight-160, PJEN=int(player['PJEN'] or 0),
                      PYWT=int(player['PYWT'] or 0), PHAN=int(player['PHAN'] or 0),
                      PDRO=round_pick[0], PDPI=round_pick[1])
        widths = (6,5,7,8,7,5,1,4,6)
        if any(not 0<=values[k]<2**bits for k,bits in zip(FIELDS,widths,strict=True)):
            raise ValueError(f"Cannot encode bio for {player['Name']}")
        notes = [f"Appearance height {modern['HINC']} differs from PLAY height"] if height_conflict else []
        for key, width in [('PFNA',11),('PLNA',13)]:
            if len(player[key].encode('latin1'))>=width:
                notes.append(key+' needs shortening for NUL termination')
        if not player['PWGT']:
            notes.append('Source weight defaults to 160 lb')
        rows.append(dict(SourcePGID=player['PGID'],Team=player['Team'],Name=player['Name'],
                         SourcePFNA=player['PFNA'],SourcePLNA=player['PLNA'],
                         PositionCode=player['PositionCode'],HeightInches=height,WeightPounds=weight,
                         **values,Review='; '.join(notes)))
    assert len(rows)==expected_count and len({r['SourcePGID'] for r in rows})==len(rows)
    write('bio05.csv',rows)
    print(len(rows),sum('shortening' in r['Review'] for r in rows))


if __name__=='__main__':
    project()
