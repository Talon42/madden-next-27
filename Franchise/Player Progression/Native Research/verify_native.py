"""Offline isolated instruction tests, no Windows calls, game process, game files written or saves."""

import sys, random, collections

sys.path.insert(0, "Evidence Data/emulator")
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import (
    UC_X86_REG_EAX as A,
    UC_X86_REG_ECX as C,
    UC_X86_REG_EDX as D,
    UC_X86_REG_ESP as SP,
    UC_X86_REG_EIP as IP,
    UC_X86_REG_FPCW as CW,
)
from replay import (
    b,
    struct,
    f,
    fl,
    ph,
    pl,
    pw,
    py,
    pt,
    porc,
    DEV,
    AGE,
    OVR,
    PT,
    GROUP,
    situation,
    game,
    annual,
    tier,
    overall,
    points,
    clip,
    floor,
)

m = Uc(UC_ARCH_X86, UC_MODE_32)
m.mem_map(0x400000, 0xD00000)
m.mem_write(0x400000, b[0x400000:])
m.reg_write(CW, 0x37F)
# Substitute only the imported CRT floor in isolated memory. Positive argument.
from unicorn import UC_HOOK_CODE


def floor_import(uc, addr, size, context):
    sp = uc.reg_read(SP)
    value = struct.unpack("<d", uc.mem_read(sp + 4, 8))[0]
    uc.mem_write(sp + 4, struct.pack("<d", floor(value)))


m.mem_write(0x492294, bytes.fromhex("dd442404c3"))
m.hook_add(UC_HOOK_CODE, floor_import, begin=0x492294, end=0x492294)
stack = 0x1080000
row = 0xF00000
team = 0xF01000
state = 0xF02000


def put(a, *nums):
    m.mem_write(a, b"".join(struct.pack("<I", x & 0xFFFFFFFF) for x in nums))


def get(a):
    return struct.unpack("<i", m.mem_read(a, 4))[0]


def run(a, *args, end=0x1070000):
    put(stack, 0x1070000, *args)
    m.reg_write(SP, stack)
    try:
        m.emu_start(a, end, count=5000)
    except Exception:
        print(hex(m.reg_read(IP)))
        raise
    assert m.reg_read(IP) == end, hex(m.reg_read(IP))
    return m.reg_read(A)


put(0xE44BEC, state, team)
put(0xE43898, 0xF03000)
for (g,), p in ph.items():
    m.mem_write(0xF03000 + g * 2, bytes([p["PCIY"], p["PCPY"]]))
put(0xE44BE0, 0xF04000, 0xF05000, 0xF07000)
for (g, q, p), r in pl.items():
    m.mem_write(
        0xF04000 + ((g * 6 + q) * 3 + p) * 8,
        struct.pack("<4h", *[r[k] for k in ["PL1P", "PL2P", "PL3P", "PLSP"]]),
    )
for (g, l, q), r in pw.items():
    m.mem_write(
        0xF05000 + ((g * 5 + l) * 6 + q) * 11, bytes(r[k] if r[k] < 16 else r[k] + 224 for k in DEV)
    )
for (g, q, x), r in py.items():
    m.mem_write(0xF07000 + ((g * 6 + q) * 18 + x) * 9, bytes(r[k] for k in AGE))
for g, weights in enumerate(pt):
    base = 0xF10000 + g * 0x4000
    put(0xE44B98 + 4 * g, base)
    for (s, p, i), val in weights.items():
        m.mem_write(base + (s * 6 + p) * b[0x8D8EF5 + 8 * g] + i, bytes([val % 256]))
rng = random.Random(731)
R = rng.randrange


def load(names, values, start=0):
    for i, k in enumerate(names):
        put(row + start + 16 * i, values[k])


def check(label, y, z):
    counts[label] += 1
    if y != z:
        errors[label] += 1
        if errors[label] < 2:
            print("Mismatch", label, y, z)


counts = collections.Counter()
errors = collections.Counter()
for pos, g in enumerate(GROUP):
    p = porc[pos,]
    assert [fl(p[k]) for k in ["PRDH", "PRDL", *OVR]] == [
        f(0xE42300 + pos * 80 + i * 4) for i in range(19)
    ]
    for j in range(240):
        r = {k: R(0, 100) for k in sorted(set(OVR.values()) | set(AGE.values()))}
        v = R(45, 100)
        a = R(21, 42)
        x = max(0, a - R(20, 25))
        put(row, *[r[k] for k in OVR.values()])
        check("OVR", run(0x70A750, pos, row, 1), overall(pos, r))
        put(row + 16, pos)
        put(row + 48, a)
        put(row + 64, x)
        put(row + 80, v)
        load(AGE.values(), r, 0x70)
        load(list(DEV.values())[:-1], r, 0x100)
        run(0x76BD80, row, 0, row + 0x500, end=0x76BF74)
        out = annual(pos, v, a, x, r)
        check(
            "annual",
            [get(row + i * 16) for i in [2, 3, 4, 5, *range(7, 16)]],
            [out["PCPH"], a + 1, x + 1, overall(pos, out), *[out[k] for k in AGE.values()]],
        )
        opp = {k: R(70, 100) for k in "TRQB TRRB TWRR TROL TRDL TRLB TRDB".split()}
        m.mem_write(team + 0x78 + 5, bytes(opp.values()))
        m.reg_write(C, 1)
        m.reg_write(D, g)
        sit = situation(g, opp)
        check("situation", run(0x768730), sit)
        put(team, 7)
        put(row + 16, 7)
        put(row + 32, pos)
        put(team + 0x2C + 4 * g, sit)
        put(team + 0x70, 39)
        period = j % 6
        week = R(21)
        phase = R(3)
        put(state, 0, week, 0, 0, period)
        side = team + (120 if 8 <= g <= 14 else 0)
        score = R(50)
        put(side + 4, score)
        ts = dict(ts1d=R(40), tsrt=R(6), tsPt=R(6), tsor=R(250), tsra=R(1, 50), tsoy=R(550))
        put(
            side + 16,
            ts["ts1d"],
            ts["tsrt"],
            ts["tsPt"],
            ts["tsor"] // 100,
            ts["tsra"],
            (ts["tsor"] * 100 + 50) // ts["tsra"] // 100,
            ts["tsoy"],
        )
        fs = (
            "grkt grky grpt grpy gatd gaya gaat gacm gain gutd guya guat gufu gctd gcya gcca gcdr"
            if g <= 4
            else "gosa"
            if g <= 7
            else "grkt grky grpt grpy gdta gdtl gdpd glff glfr glft glsk glsa glbl gsit gsin"
            if g <= 14
            else "gkea gkem gktb gkma gkmc gkmd gkme gkaa gkac gkad gkae gpya gpat gpbl gppt"
        ).split()
        stats = {
            k: R(
                300
                if k.endswith(("ya", "ky", "py"))
                else 40
                if k in ("gaat", "gacm", "guat")
                else 9
            )
            for k in fs
        }
        load(fs, stats, 0x1E0)
        pts = points(g, period, sit, stats, ts, score)
        put(row + 0x1D0, 1)
        put(row + 0x30, phase)
        put(row + 0x80, v)
        put(row + 0x50, 31)
        put(row + 0x60, 0)
        put(row + 0x70, 0)
        put(team + 0x74, 0)
        run(0x769D20, row, 0, row + 0x500)
        check(
            "state",
            [get(row + x) for x in [0x50, 0x60, 0x70]],
            list(game(pos, v, phase, week, 31, 0, 0, True, pts, False, 0)[:3]),
        )
        check("score " + PT[g], get(row + 0x60), pts)
        pts = get(row + 0x60)
        # exercise award and clipping separately with controlled running total
        count = R(1, 7)
        target = R(-4, 44)
        put(team + 0x74, count * 256 + 1)
        put(row + 0x50, 31)
        put(row + 0x60, target * count - pts)
        put(row + 0x70, count - 1)
        load(DEV.values(), r, 0xB0)
        load("PSTR PAGI PSPD PACC PTHP PKPR PJMP".split(), r, 0x160)
        level, delta = game(
            pos, v, phase, week, 31, target * count - pts, count - 1, True, pts, True, count
        )[3:]
        if level == 3:
            run(0x769D20, row, 0, row + 0x500)
            check("neutral", get(row + 0x80), v)
        if level != 3:
            run(0x769D20, row, 0, row + 0x500, end=0x769FF1)
            updated = {k: clip(r[k] + delta.get(k, 0)) for k in r}
            check(
                "award",
                [get(row + i * 16) for i in range(11, 22)] + [m.reg_read(A)],
                [updated[k] for k in DEV.values()] + [overall(pos, updated)],
            )
print(counts, errors)
assert not errors


# Build original query descriptors, stopping before the database call.
for start, mode in [(0x76BFA0, 0)] + [(0x76A0C0, j) for j in range(4)]:
    run(start, mode, end=0x6B7CD0)
    sp = m.reg_read(SP)
    p = get(sp + 20)
    if start == 0x76BFA0:
        fields = [
            "PGID",
            "PPOS",
            "PCPH",
            "PAGE",
            "PYRP",
            "POVR",
            "PTEN",
            *AGE.values(),
            *list(DEV.values())[:-1],
        ]
    else:
        stats = [
            "grkt grky grpt grpy gatd gaya gaat gacm gain gutd guya guat gufu gctd gcya gcca gcdr",
            "gosa",
            "grkt grky grpt grpy gdta gdtl gdpd glff glfr glft glsk glsa glbl gsit gsin",
            "gkea gkem gktb gkma gkmc gkmd gkme gkaa gkac gkad gkae gpya gpat gpbl gppt",
        ][mode]
        fields = (
            "PGID TGID PPOS PCPH PYRP PLPL PPSP PPGA POVR PTEN PMOR".split()
            + list(DEV.values())
            + list(AGE.values())[:7]
            + ["ggmP"]
            + stats.split()
        )
    for i, k in enumerate(fields):
        assert bytes(m.mem_read(p + 16 * i + 8, 4)) == k.encode(), (i, k)
        if k.startswith("P"):
            assert bytes(m.mem_read(p + 16 * i + 4, 4)) == b"PLAY"
# No appearance, plus boundaries and missing games. Stop before secondary effects.
for pos, g in enumerate(GROUP):
    for v in [59, 60, 69, 70, 75, 76, 81, 82, 89, 90]:
        for phase in range(3):
            a = pl[g, tier(v), phase]
            put(row + 16, 7)
            put(row + 32, pos)
            put(row + 48, phase)
            put(row + 0x80, v)
            put(row + 0x1D0, 0)
            put(team + 0x74, 4 * 256 + 1)
            put(state, 0, 4, 0, 0, 1)
            for k in ["PLSP", "PL1P", "PL2P", "PL3P"]:
                for total in [a[k] * 3 - 2 * a["PLSP"] + j for j in [-1, 0, 1]]:
                    put(row + 0x50, 25)
                    put(row + 0x60, total)
                    put(row + 0x70, 2)
                    load(DEV.values(), dict.fromkeys(DEV.values(), 50), 0xB0)
                    expected = game(pos, v, phase, 4, 25, total, 2, False, 0, True, 4)
                    run(
                        0x769D20,
                        row,
                        0,
                        row + 0x500,
                        end=0x769FF1 if expected[3] != 3 else 0x1070000,
                    )
                    check(
                        "cutoffs",
                        [get(row + 16 * i) for i in [5, 6, 7, *range(11, 22)]],
                        [*expected[:3], *[50 + expected[4].get(k, 0) for k in DEV.values()]],
                    )
print("Descriptor sets: 5. Boundary tests:", counts["cutoffs"], "errors:", errors)
assert not errors
