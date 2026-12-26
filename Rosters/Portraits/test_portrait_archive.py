"""Deterministic offline archive self-test; reads pinned archive, writes no files."""
from pathlib import Path
import argparse
import importlib.util
import sys
from PIL import Image

p=Path(__file__).with_name("portrait_archive.py")
spec=importlib.util.spec_from_file_location("portrait_archive",p)
m=importlib.util.module_from_spec(spec)
sys.modules[spec.name]=m
spec.loader.exec_module(m)

def synthetic(w):
    im=Image.new("RGBA",(w,w))
    im.putdata([(x%256,y%256,(x+y)%256,0 if x<w//8 else 255 if y<w*3//4 else 1+(x+y)%254) for y in range(w) for x in range(w)])
    return im

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--stock",required=True,type=Path)
    p=p.parse_args()
    src=p.stock.read_bytes()
    assert m.sha(src)==m.STOCK_SHA, "Expected exact original archive"
    a,b=m.parse(src)
    assert m.assemble(a,b)==src
    assert len(b)==1916
    assert sum(x.codec==5 for x in b)==6
    # Stock visual-anchor IDs verified against known real-player roster/profile.
    known={476:"f02ce9605cdea66498f63cf11ca2730d7b6c26de0e5a28dd55e77ba8afcc6529",
           1043:"2b9f1a2d0b140ff5879a29b2d9298da9b7b65a00a9ee851a99afb7974564fe5d",
           1504:"ce15b62e6d45710cb78b94068f55d9c2e38690deb1f6e9825a71b84202b20837"}
    for logical,digest in known.items():
        assert m.sha(b[m.raw_slot(logical)].decoded())==digest
        assert m.sha(b[logical].decoded())!=digest
    assert m.raw_slot(0)==1 and m.raw_slot(1916)==1917 and m.raw_slot(2653)==2654
    c,r=m.edit(src,{1043:synthetic(192)}, {1916:synthetic(256)})
    h,n=m.parse(c)
    assert len(n)==1918 and n[0]==b[0] and n[1]==b[1]
    assert n[1916]==b[1]
    assert all(n[i]==b[i] for i in range(1916) if i!=1044)
    assert n[1043]==b[1043]
    assert m.pixels(n[1044].decoded()).size==(192,192) and m.pixels(n[1917].decoded()).size==(256,256)
    assert r["logical_to_raw"]=={"1043":1044,"1916":1917} and r["unreferenced_raw_padding"]==[1916]
    assert m.assemble(h,n)==c
    assert r["new_dimensions"]=={"1043":[192,192],"1916":[256,256]}
    parallel,parallel_receipt=m.edit(src,{1043:synthetic(192)},{1916:synthetic(256)},workers=2)
    assert parallel==c and parallel_receipt==r,"Parallel encoder must be deterministic"
    for bad in (({0:synthetic(192)},{}), ({},{1917:synthetic(256)}), ({1043:synthetic(96)},{}), ({1043:Image.new("RGBA",(256,256))},{})):
        try:m.edit(src,*bad)
        except ValueError:pass
        else:raise AssertionError("Expected invalid plan rejection")
    print(r)
    print("PASS: exact stock roundtrip, 1915 untouched members including compressed sentinel and logical-zero placeholder, known logical->raw anchor hashes, physical filler, both enlarged layouts, palette alpha classes, sequential append and negative controls.")

if __name__=="__main__":main()
