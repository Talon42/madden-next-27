"""Pack the accepted original matte circle PNG as exact ARGB runs for the shared runtime."""
from pathlib import Path
import argparse,hashlib,itertools
from PIL import Image
p=argparse.ArgumentParser(description=__doc__);p.add_argument('png',type=Path);p.add_argument('out',type=Path);a=p.parse_args();assert hashlib.sha256(a.png.read_bytes()).hexdigest()=='09c82d5e5d7757cff00a6972462c2b4d27466b81956dfe3aefeffd0edb52b15e';im=Image.open(a.png).convert('RGBA');assert im.size==(128,128);b=im.tobytes();assert hashlib.sha256(b).hexdigest()=='68ecf56e2c3590738b238813391ad562db3e7d5da24a91e227d91fb10ab08021'
values=[(aa<<24)|(r<<16)|(g<<8)|bb for r,g,bb,aa in zip(b[0::4],b[1::4],b[2::4],b[3::4])];runs=[]
for x in values:
 if runs and runs[-1][1]==x and runs[-1][0]<65535:runs[-1]=(runs[-1][0]+1,x)
 else:runs.append((1,x))
assert [c for n,c in runs for _ in range(n)]==values;s='#pragma once\nnamespace HeaderMatteData {\nstruct Run{unsigned count,value;};\nconstexpr unsigned Width=128,Height=128;\nconstexpr Run Runs[]={\n'+''.join('    {%d,0x%08xu},\n'%(n,x)for n,x in runs)+'};\n}\n';a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(s);assert hashlib.sha256(a.out.read_bytes()).hexdigest()=='2f578b52d7c7ea194c99b1ba6f0a37d6eafc45d62ce2440b612f1643a1997e8d'
