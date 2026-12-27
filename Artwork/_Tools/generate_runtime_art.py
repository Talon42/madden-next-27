"""Generate pinned C++ art metadata from local, versioned design inputs; no installed game access."""
from pathlib import Path
from PIL import Image
import argparse,hashlib,itertools,json,re

ROOT=Path(__file__).resolve().parents[1]
PROJECT=ROOT.parent.parent
def digest(b):return hashlib.sha256(b).hexdigest()
def write_header(path,lines,pin):
    path=path.resolve()
    if not path.is_relative_to(PROJECT.resolve()):raise ValueError("Output outside project")
    data=("\r\n".join(lines)+"\r\n").encode("ascii")
    if digest(data)!=pin:raise ValueError("Generated header does not match verified source: "+str(path))
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(data)
    print(path,digest(data))
def logos(output):
    path=ROOT/"Logos/Logo Sampling Fingerprints.json";raw=path.read_bytes()
    if digest(raw)!="43e5acdf2316fa3439e8bf71594bad3660d04ba4379f96cb812b3875f15f08f3":raise ValueError("Fingerprint input changed")
    obj=json.loads(raw);labels=obj["labels"];entries=obj["representations"]
    if len(labels)!=128 or len(entries)!=1488:raise ValueError("Fingerprint bank size")
    lines=["#pragma once","namespace LogoSamplingData {","struct Entry { unsigned short id,w,h; unsigned long long sample; unsigned char sha[32]; };","struct Label { const char* club; const char* kind; unsigned member; };","static constexpr Label Labels[]={"]
    lines += [f'    {{"{a}","{b}",{c}}},' for a,b,c in labels]
    lines += ["};","static constexpr Entry Entries[]={"]
    for i,w,h,s,sha in entries:
        if not 0<=i<len(labels) or not re.fullmatch("[0-9a-f]{16}",s) or not re.fullmatch("[0-9a-f]{64}",sha):raise ValueError("Malformed fingerprint")
        q=",".join("0x"+sha[j:j+2] for j in range(0,64,2))
        lines.append(f"    {{{i},{w},{h},0x{s}ULL,{{{q}}}}},")
    lines += ["};","int Find(unsigned w,unsigned h,unsigned long long sample,const unsigned char* sha) {","    int hit=-1;for(const auto& e:Entries)if(e.w==w&&e.h==h&&e.sample==sample&&!memcmp(e.sha,sha,32)){","        if(hit>=0&&hit!=e.id)return -1;hit=e.id;","    }return hit;","}","int FindRepresentation(unsigned w,unsigned h,unsigned long long sample,const unsigned char* sha) {","    int hit=-1;for(unsigned i=0;i<sizeof(Entries)/sizeof(Entries[0]);++i){const auto& e=Entries[i];if(e.w==w&&e.h==h&&e.sample==sample&&!memcmp(e.sha,sha,32)){","        if(hit>=0&&Entries[hit].id!=e.id)return -1;hit=int(i);","    }}return hit;","}","bool SampleKnown(unsigned w,unsigned h,unsigned long long sample) {","    for(const auto& e:Entries)if(e.w==w&&e.h==h&&e.sample==sample)return true;","    return false;","}","}"]
    write_header(output,lines,"29e23441a6a49f5e0d907f82355cbe422d37331f4039a1729ba4e0e724d98029")
def player_info(output):
    path=ROOT/"UI/Player Info/Assets/Player Info Circle 4x.png"
    if digest(path.read_bytes())!="1f3c74f6b91838d911ece81077bc323232ed49490ac2ef414d2c02e558fa0809":raise ValueError("Player info image changed")
    with Image.open(path) as im:
        if im.mode!="RGBA" or im.size!=(128,128):raise ValueError("Player info must be 128x128 RGBA")
        pixels=[(a<<24)|(r<<16)|(g<<8)|b if a else 0 for r,g,b,a in im.getdata()]
    lines=["#pragma once","namespace PlayerInfoData {","constexpr unsigned Width=128,Height=128;","struct Run{unsigned count; DWORD value;};","constexpr Run Runs[]={"]
    for value,group in itertools.groupby(pixels):lines.append(f"    {{{sum(1 for _ in group)}u,0x{value:08x}u}},")
    lines+=["};","}"]
    write_header(output,lines,"a8266eae98b9d11321c38d866c2b432596a1116189469a6ea74fde7c455d8b91")
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--logos-output",type=Path);p.add_argument("--player-info-output",type=Path)
    a=p.parse_args()
    if not a.logos_output and not a.player_info_output:p.error("Select output(s)")
    if a.logos_output:logos(a.logos_output)
    if a.player_info_output:player_info(a.player_info_output)
if __name__=="__main__":main()
