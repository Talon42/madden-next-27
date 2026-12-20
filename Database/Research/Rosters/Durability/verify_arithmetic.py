"""Execute two captured stock routines in isolated x86 memory with mock DB results."""
import csv
import random
import struct
import sys
from native_evidence import HERE, PROGRESSION, b, f

sys.path.insert(0, str(PROGRESSION/'Evidence Data/emulator'))
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_ECX, UC_X86_REG_ESP, UC_X86_REG_FPCW
sys.path.insert(0, str(HERE))
from extract import importance

mem=Uc(UC_ARCH_X86,UC_MODE_32)
mem.mem_map(0x400000,0xd00000)
mem.mem_write(0x400000,b[0x400000:])
mem.reg_write(UC_X86_REG_FPCW,0x37f)
STACK=0x1080000; END=0x1070000
state={}


def put(a,*nums):
    mem.mem_write(a,struct.pack('<'+'I'*len(nums),*(n&0xffffffff for n in nums)))


def get(a):
    return struct.unpack('<I',mem.mem_read(a,4))[0]


def query(uc, address, size, context):
    sp=uc.reg_read(UC_X86_REG_ESP)
    q=get(sp+8)
    if q==0x84d50c:
        put(get(sp+12),state['toughness']); ret=0
    elif q in (0x8599d0,0x859988):
        ix=state['index'].get(q,0)
        if ix==len(state['players']):ret=0x17
        else:
            r=state['players'][ix]; state['index'][q]=ix+1; ret=0
            if q==0x8599d0:
                put(get(sp+20),r['POVR']);put(get(sp+28),r['PPOS'])
            else:
                put(get(sp+20),r['PGID']);put(get(sp+28),r['POVR']);put(get(sp+36),r['PPOS'])
    elif q==0x859958:
        state['output'][get(sp+28)]=get(sp+20);ret=0
    else:raise ValueError(hex(q))
    uc.reg_write(UC_X86_REG_EAX,ret)


def init(uc, address, size, context):
    sp=uc.reg_read(UC_X86_REG_ESP)
    mem.mem_write(get(sp+4), bytes([get(sp+12)&255])*get(sp+8))


mem.mem_write(0x6b5eb0,b'\xc3')
mem.hook_add(UC_HOOK_CODE,query,begin=0x6b5eb0,end=0x6b5eb0)
mem.mem_write(0x69c650,b'\xc3')
mem.hook_add(UC_HOOK_CODE,init,begin=0x69c650,end=0x69c650)


def run(a,*args):
    put(STACK,END,*args)
    mem.reg_write(UC_X86_REG_ESP,STACK)
    mem.emu_start(a,END,count=300000)
    return mem.reg_read(UC_X86_REG_EAX)


def main():
    rng=random.Random(2005); cases=[]
    for ix in range(60):
        p=[dict(PGID=i+1,PPOS=rng.randrange(21),POVR=rng.randrange(100)) for i in range(1+ix)]
        state.update(players=p,index={},output={})
        run(0x70ae00,0x59414c50,0,0,0,0)
        expected=importance(p)
        assert state['output']==expected, (ix,state['output'],expected)
        cases.append(dict(test='IMP cursor',case=ix,n=len(p),mismatches=0))
    n=0
    for typ in (0,35,81):
        for toughness in range(100):
            for duration in range(1,10):
                state['toughness']=toughness
                mem.reg_write(UC_X86_REG_EAX,typ);mem.reg_write(UC_X86_REG_ECX,duration)
                actual=run(0x6f5b60,123)&255
                v=duration-1-max(1,2*toughness*f(0x80e998))
                expected=0 if typ==0 or v<1 else int(v)+1
                assert actual==expected,(typ,toughness,duration,actual,expected)
                n+=1
    cases.append(dict(test='TGH short-duration',case='types 0,35,81 and all TGH 0..99/duration 1..9',n=n,mismatches=0))
    with (HERE/'offline_tests.csv').open('w',newline='',encoding='utf8') as fp:
        w=csv.DictWriter(fp,fieldnames=list(cases[0]));w.writeheader();w.writerows(cases)
    print('IMP replay:',sum(c['n'] for c in cases[:-1]),'ratings; TGH',n,'cases')


if __name__=='__main__':main()
