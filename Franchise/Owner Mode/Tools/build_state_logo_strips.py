
"""Build local-only logo strips from the selected save and installed EA thumbnails."""
import argparse, collections, struct, sys
from pathlib import Path
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[3]/'Database/Tools'))
from table_codec import read
p=argparse.ArgumentParser()
p.add_argument('game',type=Path)
p.add_argument('save',type=Path)
p.add_argument('output',type=Path)
a=p.parse_args()
blob=a.save.read_bytes()
city={r['CYID']:r for r in read(blob,None,'CITY').rows}
stad={r['SGID']:r for r in read(blob,None,'STAD').rows}
# The stock count uses stadium city, CYOM=1 and TTYP!=16. Restrict the
# prototype to the base 32 club slots and reject unexpected team IDs.
teams=[r for r in read(blob,None,'TEAM').rows if 1<=r['TOID']<=32]
assert len(teams)==32 and {r['TGID'] for r in teams}==set(range(32))
ids=dict(zip('CHI CIN BUF DEN CLE TB ARI SD KC IND DAL MIA PHI ATL SF NYG JAX NYJ DET GB CAR NE OAK STL BAL WAS NO SEA PIT MIN TEN HOU'.split(),range(32)))
states=collections.defaultdict(list)
for r in teams:
    c=city[stad[r['SGID']]['CYID']]
    assert r['TTYP']!=16 and c['CYOM']==1
    states[c['CYST']].append(ids[r['TSNA']])
assert states['Nevada']==[22] and set(states['California'])=={7,14,23}
raw=bytearray(struct.pack('<4sI',b'OSL2',len(states)))
for state, members in sorted(states.items()):
    name=state.encode('ascii')
    assert len(name)<16 and 1<=len(members)<=4
    strip=Image.new('RGBA',(128,32),(0,0,0,0))
    for i, idx in enumerate(members):
        with Image.open(a.game/f'EASO/madden/images/logos/logo{idx}.jpg') as logo:
            logo=logo.convert('RGBA')
            # Remove only near-white pixels connected to the thumbnail edge.
            # Internal white lettering and outlines are retained.
            w,h=logo.size
            px=logo.load()
            edge=[(x,y) for x in range(w) for y in (0,h-1)]
            edge += [(x,y) for y in range(h) for x in (0,w-1)]
            seen=set()
            while edge:
                x,y=edge.pop()
                if (x,y) in seen or not (0<=x<w and 0<=y<h):
                    continue
                seen.add((x,y))
                r,g,b,_=px[x,y]
                if min(r,g,b)<225 or max(r,g,b)-min(r,g,b)>24:
                    continue
                px[x,y]=(0,0,0,0)
                edge.extend(((x-1,y),(x+1,y),(x,y-1),(x,y+1)))
            assert 0<sum(p[3]==0 for p in logo.get_flattened_data())<w*h
            logo.thumbnail((28,28),Image.Resampling.LANCZOS)
            strip.paste(logo,(i*32+(32-logo.width)//2,(32-logo.height)//2))
    raw+=struct.pack('<16sI',name,len(members))
    raw+=strip.tobytes('raw','BGRA')
assert len(raw)==8+16404*len(states)
with a.output.open('xb') as f:f.write(raw)
print(f'{len(states)} states; all 32 club thumbnails mapped')
