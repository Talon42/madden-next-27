"""Build fixed-size in-memory popup layout patches from pinned stock bytes."""
from pathlib import Path
import struct,runpy,sys
here=Path(__file__).resolve().parent
v=runpy.run_path(str(here/'verify-menu-routes.py'))
lit=v['literal']
def branch(at,to,op=64):
    return b'\x10'+struct.pack('<i',to-at-6)+bytes([op])
def target(b,p):
    return p+6+struct.unpack_from('<i',b,p+1)[0]
def build(s,franchise,default_guard=None):
    assert v['sha256'](s).hexdigest()==v['SHARED']
    # Share the same store and block exit among all label loads.
    start,end=0xae0d0,0xae1a1
    # Default stock branch skips the store; only the new ordinal 11
    # should acquire EDIT. Other values retain stock fallback semantics.
    exact=start
    tail=exact+12*12
    buf=bytearray(s)
    for i in range(11):
        pc=0xae041+13*i
        assert target(s,pc+7)==0xae0d6+19*i
        assert s[0xae0d6+19*i:0xae0d6+19*i+13]==lit(262+i)+b'\x6f'+s[0xae19a:end]
        buf[pc+7:pc+13]=branch(pc+7,exact+12*(i+1),62)
    if franchise:
        assert target(s,start)==end
        assert default_guard is not None
        buf[start:start+12]=branch(start,default_guard)+b'\x44'*6
    for i in range(11):
        p=exact+12*(i+1)
        buf[p:p+12]=lit(262+i)+b'\x6f'+branch(p+6,tail)
    buf[tail:tail+6]=branch(tail,0xae19a)
    space=tail+6
    if franchise:
        assert target(s,0xac500)==0xac57f
        # Supply Edit as a normal eligible action before the native filter loop.
        # Let the native filter construct the list once, with ordinals 0
        # through 11. build-flow.py also expands both dimensioned arrays:
        # the native VM clamps index 11 of an eleven-element array to 10.
        flag=s[0xac392:0xac3a9]
        assert flag==lit(10)+bytes.fromhex('65 01 00 00 00')+lit(1)+bytes.fromhex('60 68 01 00 00 f4 ff 42')
        reset=s[0xac4dd:0xac4e9]
        assert reset==lit(0)+bytes.fromhex('56 d4 01 00 00 f6 ff')
        extra=lit(11)+flag[5:]+reset
        extra+=branch(space+len(extra),0xac4e9)
        assert space+len(extra)<=0xae19a
        buf[0xac4dd:0xac4e3]=branch(0xac4dd,space)
        assert s[0xac4fa:0xac500]==lit(11)+b'\x35'
        buf[0xac4fa:0xac4ff]=lit(12)
        buf[space:0xae19a]=extra+b'\x44'*(0xae19a-space-len(extra))
        # The loop is otherwise unchanged: each enabled ordinal has one
        # insertion and one count increment. The normal exit is unmodified.
        assert target(buf,0xac4dd)==space
        assert target(buf,space+len(extra)-6)==0xac4e9
        assert buf[0xac500:0xac57f]==s[0xac500:0xac57f]
        # The twelve-command top menu already initializes Edit independently.
        # The stock top enable dispatcher lets command 12 reach its safe exit.
        assert target(s,0xaa501)==0xaa635 and s[0xaa635:0xaa637]==b'\x42\x44'
        for i in range(11):
            p=target(buf,0xae048+i*13)
            assert buf[p:p+6]==lit(262+i)+b'\x6f'
            assert target(buf,p+6)==tail
        assert target(buf,start)==default_guard
        g=default_guard
        guarded=b'\x41'+lit(11)+b'\x36'+branch(g+7,end,63)+lit(279)+b'\x6f'+branch(g+19,tail)
        buf[g:g+len(guarded)]=guarded
        assert target(buf,g+7)==end and target(buf,g+19)==tail
        spans=[(0xac4dd,0xac4e3),(0xac4fa,0xac4ff),(0xae041,0xae19a),(g,g+len(guarded))]
    else:
        # Replace only the standalone index 8 flag with false.
        a=0xac497
        assert s[a:a+24]==lit(8)+bytes.fromhex('65 01 00 00 00 10 fa ff ff ff 1a 60 68 01 00 00 f4 ff 42')
        buf[0xac4a1:0xac4a7]=branch(0xac4a1,space)
        buf[space:space+11]=lit(0)+branch(space+5,0xac4a7)
        assert target(buf,0xac4a1)==space and target(buf,space+5)==0xac4a7
        spans=[(0xac4a1,0xac4a7),(0xae041,0xae19a)]
    assert len(buf)==len(s)
    return [(a,buf[a:b]) for a,b in spans]
if __name__=='__main__':
    data=Path(sys.argv[1]).read_bytes()
    v['verify'](data)
    s=v['member'](v['member'](data,16),7)
    with (here/'Layout.inc').open('w') as f:
        for mode in [False]:
            print('if(group==%d){'%(16 if mode else 7),file=f)
            for a,b in build(s,mode):
                print('{static constexpr unsigned char bytes[]={'+','.join(map(str,b))+'}; std::memcpy(stock+%d,bytes,sizeof bytes);}'%a,file=f)
            print('}',file=f)
