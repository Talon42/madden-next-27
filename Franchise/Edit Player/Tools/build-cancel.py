from pathlib import Path
import runpy,struct,sys
here=Path(__file__).resolve().parent
output=here.parent/'Build Output'
output.mkdir(parents=True,exist_ok=True)
layout=runpy.run_path(str(here/'build-layout.py'))
v=layout['v']
data=Path(sys.argv[1]).read_bytes()
v['verify'](data)
s=v['member'](v['member'](data,16),7)
branch,target,lit=map(layout.get,['branch','target','lit'])
entry=0x9ce1d
end=0x9cfdc
assert s[entry:end]==s[0x9c8fc:0x9c8fc+end-entry] and s[end-1]==68
assert not any(struct.pack('<I',i) in s for i in range(entry+1,end))
pc=entry+6
exitpc=0xacc7e
assert target(s,0xac9d5)==exitpc
pre=bytearray(s[0xad4d3:0xad521])
for pos,val in [(11,249),(26,251),(33,250)]:
    assert pre[pos:pos+2]==bytes([val,255])
    pre[pos]-=1
assert pre[21:35]==s[0xacc53:0xacc61]
assert pre[-27:]==s[0xad506:0xad521]
code=branch(entry,0x9c8fc)+b'\x41'+lit(12)+b'\x36'+branch(pc+7,pc+19,62)+branch(pc+13,exitpc)+pre
code+=branch(entry+len(code),exitpc)
assert entry+len(code)+25<=end
spans=layout['build'](s,True,entry+len(code))+[(entry,code),(0xac9d5,branch(0xac9d5,pc))]
out=bytearray(s)
for a,b in spans: out[a:a+len(b)]=b
assert len(out)==len(s) and out[0xac946:0xac9d5]==s[0xac946:0xac9d5]
assert target(out,entry)==0x9c8fc and target(out,0xac9d5)==pc
assert target(out,pc+7)==pc+19 and target(out,pc+13)==target(out,entry+len(code)-6)==exitpc
with (output/'Cancel.inc').open('w') as f:
    for group,patches in [(16,spans),(7,layout['build'](s,False))]:
        print('if(group==%d){'%group,file=f)
        for a,b in patches:
            print('{static constexpr unsigned char bytes[]={'+','.join(map(str,b))+'}; std::memcpy(stock+%d,bytes,sizeof bytes);}'%a,file=f)
        print('}',file=f)
print('Cancel route checks passed')
