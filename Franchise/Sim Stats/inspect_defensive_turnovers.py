"""Offline Quick Sim pressure and takeaway branch checks. Writes no files."""

from fractions import Fraction as F
import struct
import inspect_defensive_strategy as m
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_EBP, UC_X86_REG_EDI, UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP

def shift(t,n,tier,d,cap):
    r=m.adjust_threshold(t,n,tier,d)
    return t+max(-cap,min(cap,r-t))

def fumble(gain,security):
    return F(85,100)*F(9+8*max(0,-gain),256)*F(256-security,256)

def native_boundary_checks():
    """Check emitted x86 comparisons, with stats and RNG calls isolated."""
    cpu = m.machine()
    actor = m.CONTEXT
    security = 91 * 255 // 99 * 2 // 3
    cpu.mem_write(actor, struct.pack("<IIBx22h", 1, 0, 1, *([91 * 255 // 99] * 22)))
    cpu.mem_write(0x6F2840, b"\xC3")  # Stats sink.
    cpu.mem_write(m.GAME + 0x4A78, m.words(2))
    counter = m.CONTEXT + 0x100
    # Return the two supplied draws in order, using an isolated scratch cursor.
    cpu.mem_write(0x698620, b"\xA1" + m.words(counter) + b"\x8d\x50\x04\x89\x15"
                  + m.words(counter) + b"\x8b\x00\xc3")
    stop, miss = 0x40554B, 0x4056A9
    count = 0
    for yards in range(2, 13):
        g = 9 + 8 * yards
        for contact_draw, security_draw, expected in (
            (g - 1, security, stop), (g, security, miss), (g - 1, security - 1, miss)
        ):
            cpu.mem_write(counter, m.words(counter + 4, contact_draw, security_draw))
            cpu.mem_write(m.STACK + 0x14, struct.pack("<iIi", -yards, 0, actor))
            cpu.mem_write(m.STACK + 0x20, m.words(0))
            for reg, value in ((UC_X86_REG_ESI, m.GAME), (UC_X86_REG_ESP, m.STACK),
                               (UC_X86_REG_EBP, actor), (UC_X86_REG_EBX, 0)):
                cpu.reg_write(reg, value)
            # Both terminal addresses are breakpoint exits, before any stat.
            exits = {stop, miss}

            def finish(machine, address, _size, _):
                if address in exits:
                    machine.emu_stop()

            from unicorn import UC_HOOK_CODE
            handle = cpu.hook_add(UC_HOOK_CODE, finish, begin=stop, end=miss)
            cpu.emu_start(0x405448, 0, count=1000)
            cpu.hook_del(handle)
            assert cpu.reg_read(UC_X86_REG_EIP) == expected, (yards, contact_draw, security_draw)
            count += 1

    # Validate which edge is INT vs the unmodified deflection entry.
    for threshold in (0, 10, 24, 256):
        for draw in {max(0, threshold - 1), min(255, threshold)}:
            cpu.reg_write(UC_X86_REG_EAX, draw)
            cpu.reg_write(UC_X86_REG_EDI, threshold)
            cpu.emu_start(0x409DF7, 0, count=2)
            assert cpu.reg_read(UC_X86_REG_EIP) == (0x409DFF if draw < threshold else 0x409F1D)
            count += 1
    print(f"{count} isolated native fumble/INT branch-edge checks passed")


def screen():
    print("matchup tier variant pressure sack scramble throwaway completion other_inc INT fumble lost takeaway")
    for name, B, C, I, S in [('weak',240,97,10,32),('strong',224,81,24,74)]:
        qret=(91*255//99)*2//3
        wrret=75*255//99
        loose_complete=fumble(8,wrret)
        loose_scramble=fumble(3,qret)
        for a in m.TIERS:
            for variant in ('pressure','plus_int','plus_both'):
                p=F(shift(256-B,256,a,8,8),256)
                c=F(C,100); s=F(S,256); r=F(100,256)
                i=F(shift(I,256,a,8,2) if variant!='pressure' else I,256)
                sec=256-(shift(256-qret,256,a,32,2) if variant=='plus_both' else 256-qret)
                loose_sack=sum((fumble(-yards,sec) for yards in range(2,13)),F())/11
                sack=p*s
                scramble=p*(1-s)*r
                throwaway=p*(1-s)*(1-r)
                complete=(1-p)*c
                interception=(1-p)*(1-c)*i
                incomplete=(1-p)*(1-c)*(1-i)
                assert sum((sack,scramble,throwaway,complete,interception,incomplete))==1
                loose=sack*loose_sack+scramble*loose_scramble+complete*loose_complete
                lost=loose*F(55,100)
                take=interception+lost
                print(name,a,variant,*(f'{float(100*x):.3f}' for x in (p,sack,scramble,throwaway,complete,incomplete,interception,loose,lost,take)))


if __name__ == '__main__':
    native_boundary_checks()
    screen()
