"""Author and verify the scoped matte help/exit 4x background (no lettering).
The shared native FR132 is never replaced; runtime uses exact label bindings.
"""
from pathlib import Path
import math, hashlib
from PIL import Image
HERE=Path(__file__).resolve().parent
N=128; S=8; CENTER=44; RADIUS=34.4; OUTLINE=3.0
EXPECTED='68ecf56e2c3590738b238813391ad562db3e7d5da24a91e227d91fb10ab08021'
def author():
    im=Image.new('RGBA',(N*S,N*S)); pix=im.load()
    for y in range(int((CENTER-RADIUS-1)*S),int((CENTER+RADIUS+1)*S)+1):
        for x in range(int((CENTER-RADIUS-1)*S),int((CENTER+RADIUS+1)*S)+1):
            r=math.hypot((x+.5)/S-CENTER,(y+.5)/S-CENTER)
            if r<=RADIUS:
                c=round(210-12*min(1,max(0,((y+.5)/S-CENTER+RADIUS)/(2*RADIUS))))
                pix[x,y]=(53,56,61,255) if r>=RADIUS-OUTLINE else (c,c,c+1,255)
    im=im.resize((N,N),Image.Resampling.LANCZOS);pix=im.load()
    for y in range(N):
        for x in range(N):
            if math.hypot(x+.5-CENTER,y+.5-CENTER)>RADIUS+1 or pix[x,y][3]<4:
                pix[x,y]=(0,0,0,0)
    return im
if __name__=='__main__':
    im=author();raw=im.tobytes();assert hashlib.sha256(raw).hexdigest()==EXPECTED
    png=Image.open(HERE/'Runtime Inputs/Scoped-Matte-Circle.png').convert('RGBA')
    assert png.tobytes()==raw
    prior=HERE/'Build Output/Matte Circle Research/Scoped-Matte-Circle.rgba'
    if prior.is_file():assert prior.read_bytes()==raw
    assert im.getchannel('A').getbbox()==(9,9,79,79)
    assert im.getchannel('A').point(lambda a:255 if a>=128 else 0).getbbox()==(10,10,78,78)
    print('PASS exact 128px procedural vector raster; native alpha center preserved; 14% smaller')
