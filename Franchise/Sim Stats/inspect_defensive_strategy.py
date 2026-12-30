"""Offline Patch 6 defensive coach checks. Run with python -B; writes nothing."""

from collections import Counter
from itertools import product
import os
from pathlib import Path
import re
import struct
import sys

RESEARCH = Path(__file__).resolve().parents[2] / "Franchise/Player Progression/Native Research"
os.chdir(RESEARCH)  # native.py resolves its verified inputs relative to its directory.
sys.path.insert(0, str(RESEARCH))
sys.path.insert(0, str(RESEARCH / "Evidence Data/emulator"))
from native import b, sql
from inspect_coach_rules import disassemble, rules
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE, UC_HOOK_MEM_READ
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_EIP, UC_X86_REG_ESP, UC_X86_REG_ESI, UC_X86_REG_EBP, UC_X86_REG_EDI, UC_X86_REG_EBX

TIERS = (0, 25, 50, 75, 100)
STOP = 0x1000000
STACK = 0x10FF000
CONTEXT = 0x1010000
GAME = 0x8E6A20
TEAM_SIZE = 0x251C


def words(*values):
    return struct.pack("<" + "I" * len(values), *values)


def machine():
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0x400000, 0xA60000)
    cpu.mem_write(0x400000, b[0x400000:])
    cpu.mem_map(STOP, 0x100000)
    return cpu


def call(cpu, address, *args):
    cpu.mem_write(STACK, words(STOP, *args))
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    cpu.emu_start(address, STOP, count=100000)
    assert cpu.reg_read(UC_X86_REG_EIP) == STOP, hex(address)


def read_word(cpu, address):
    return struct.unpack("<I", cpu.mem_read(address, 4))[0]


def played():
    data = rules()
    starts = struct.unpack_from(">10I", data)
    cpu = machine()
    cpu.mem_write(0x1001000, data)
    query = STOP + 0x100
    # A playbook query can change the selected branch. Exercise false and true.
    seen = []

    def watch(cpu, _access, address, _size, _value, _):
        seen.append((hex(cpu.reg_read(UC_X86_REG_EIP)), hex(address)))

    cpu.hook_add(UC_HOOK_MEM_READ, watch, begin=CONTEXT + 0x3C, end=CONTEXT + 0x3D)
    print("Played rule census (entry, member offset, instructions, COTA, CDTA)")
    for index, (start, end) in enumerate(zip(starts, starts[1:] + (len(data),))):
        instructions = list(disassemble(data, start, end))
        uses = [sum(bool(re.search(r"\bv" + str(slot) + r"\b", op))
                    for _, _, op, _ in instructions) for slot in (29, 30)]
        assert uses[1] == 0
        print(index, f"{start:04X}", len(instructions), *uses)

    cases = product((1, 2, 3, 4, 6), (1, 3, 4), (0, 50, 99), (0, 1))
    count = 0
    coverage = {entry: Counter() for entry in starts[5:]}
    for down, quarter, draw, callback in cases:
        cpu.mem_write(query, b"\xB8" + words(callback) + b"\xC3")
        for entry in starts[5:]:
            outputs = set()
            for tier in TIERS:
                fields = [0] * 64
                for slot, value in {3: down, 4: 2 if down >= 3 else 10, 5: 40,
                                    6: quarter, 7: 40, 8: 110, 9: 300, 10: draw,
                                    17: int(down == 6), 29: 50, 30: tier, 38: 95}.items():
                    fields[slot] = value
                cpu.mem_write(CONTEXT, struct.pack("<64h", *fields))
                call(cpu, 0x5180B0, 0x1001000 + entry, CONTEXT, query)
                outputs.add(bytes(cpu.mem_read(CONTEXT + 0x52, 6)))
                count += 1
            assert len(outputs) == 1, (entry, down, quarter, draw, callback)
            coverage[entry][struct.unpack("<3h", next(iter(outputs)))[0]] += 1
    assert not seen, seen
    print(f"Defense native VM: {count} calls, zero CDTA reads or output differences.")
    print("VM return types by entry:", {hex(k): dict(v) for k, v in coverage.items()})


def quick_sim():
    cpu = machine()
    selector = 0x4076B0
    # Keep native branching, stub only the PRNG and third/fourth-down stat sink.
    cpu.mem_write(0x6F2F70, b"\xC3")
    draw = 0
    read_fields = set()
    unused = []

    def rng(cpu, _address, _size, _):
        sp = cpu.reg_read(UC_X86_REG_ESP)
        bound = read_word(cpu, sp + 8)
        assert 0 < bound <= 256, bound
        cpu.reg_write(UC_X86_REG_EAX, min(draw * bound // 256, bound - 1))
        cpu.reg_write(UC_X86_REG_ESP, sp + 4)
        cpu.reg_write(UC_X86_REG_EIP, read_word(cpu, sp))

    def watch(cpu, _access, address, _size, _value, _):
        field = (address - GAME) % TEAM_SIZE
        read_fields.add(field)
        if field >= 0x58:
            unused.append((hex(cpu.reg_read(UC_X86_REG_EIP)), hex(address)))

    cpu.hook_add(UC_HOOK_CODE, rng, begin=0x698620, end=0x698620)
    for team in (0, 1):
        start = GAME + team * TEAM_SIZE
        cpu.hook_add(UC_HOOK_MEM_READ, watch, begin=start + 0x50, end=start + 0x5F)

    scenarios = [
        ("early first down", 0, 10, 0, 1, 0, 0, 2),
        ("early third and long", 2, 10, 0, 1, 0, 0, 2),
        ("scoring zone", 0, 8, -35, 2, 1, 0, 2),
        ("short fourth down", 3, 3, -30, 3, 1, -4, 2),
        ("PAT after score", 0, 2, -48, 4, 1, -1, 5),
    ]

    def sample(offense, case, mix, aggression, offense_mix=55, offense_risk=75):
        _, down, distance, field, quarter, red_zone, margin, event = case
        defense = 1 - offense
        offsets = {0x4A64: offense, 0x4A68: defense, 0x4A6C: down, 0x4A70: down,
                   0x4A74: 1, 0x4A78: event, 0x4A7C: quarter, 0x4A80: 120,
                   0x4A84: field, 0x4A88: distance, 0x4A8C: 0, 0x4A90: red_zone}
        for team in (0, 1):
            start = team * TEAM_SIZE
            offsets.update({start + 0x50: 256 - scaled(offense_mix),
                            start + 0x54: scaled(offense_risk),
                            start + 0x58: 256 - scaled(mix if team == defense else 50),
                            start + 0x5C: scaled(aggression if team == defense else 50),
                            start + 0x64: 0, start + 0x68: 20 + (margin if team == offense else 0)})
        for offset, value in offsets.items():
            cpu.mem_write(GAME + offset, struct.pack("<i", value))
        cpu.reg_write(UC_X86_REG_ESI, GAME)
        call(cpu, selector)
        return read_word(cpu, GAME + 0x4A78)

    count = 0
    for case in scenarios:
        examples = Counter()
        for offense in (0, 1):
            for draw in range(256):
                expected = sample(offense, case, 50, 50)
                if offense == 0:
                    examples[expected] += 1
                for mix, aggression in product(TIERS, repeat=2):
                    assert sample(offense, case, mix, aggression) == expected
                    count += 1
        print(case[0], dict(sorted(examples.items())))
    draw = 128
    assert sample(0, scenarios[0], 50, 50, offense_mix=0) == 3
    assert sample(0, scenarios[0], 50, 50, offense_mix=100) == 2
    draw = 0
    assert sample(0, scenarios[-1], 50, 50, offense_risk=0) == 5
    assert sample(0, scenarios[-1], 50, 50, offense_risk=100) == 6
    assert read_fields == {0x50, 0x54} and not unused, (read_fields, unused)
    print(f"Quick Sim native selector: {count} comparisons, zero CDTR/CDTA reads or event differences.")


def scaled(value):
    return (255 * value + 99) // 100


def verify_native_conversion():
    cpu = machine()
    for tier in TIERS:
        team = GAME + 0x24
        cpu.mem_write(team + 0x2C, words(tier, tier, tier, tier, 90))
        cpu.reg_write(UC_X86_REG_ESP, STACK)
        cpu.reg_write(UC_X86_REG_ESI, team)
        cpu.reg_write(UC_X86_REG_EBX, team + 0x30)
        cpu.reg_write(UC_X86_REG_EBP, team + 0x34)
        cpu.reg_write(UC_X86_REG_EDI, team + 0x38)
        cpu.emu_start(0x4083C7, 0x408461, count=1000)
        assert cpu.reg_read(UC_X86_REG_EIP) == 0x408461
        weights = struct.unpack("<5I", cpu.mem_read(team + 0x2C, 20))
        weight = scaled(tier)
        assert weights == (256 - weight, weight, 256 - weight, weight, 90)
        print(f"Quick Sim tier {tier:3}: CDTR weight {weights[2]:3}, CDTA value {weights[3]:3}")


def matchup_thresholds():
    """Execute native arithmetic with synthetic actors and a fixed early run draw."""
    cpu = machine()
    hb, qb, wr, defender, blocker = (CONTEXT + 0x100 * i for i in range(1, 6))
    defense_team = GAME + TEAM_SIZE

    def put(address, value):
        cpu.mem_write(address, words(value))

    def actor(address, position, raw_rating):
        traits = [raw_rating * 255 // 99] * 22
        cpu.mem_write(address, struct.pack("<IIBx22h", 0, position, 1, *traits))

    def edi_at(entry, stop):
        cpu.emu_start(entry, stop, count=10000)
        assert cpu.reg_read(UC_X86_REG_EIP) == stop
        return cpu.reg_read(UC_X86_REG_EDI)

    # Blocker, matchup defender, QB lookup and the early run RNG are fixed.
    for target, value in ((0x404CB0, blocker), (0x404A70, defender),
                          (0x407E90, qb), (0x698620, 230)):
        cpu.mem_write(target, b"\xb8" + words(value) + b"\xc3")

    for block_rating in (50, 93):
        for defense in (0, 58, 70, 80, 92, 99):
            for offset, value in ((0x4A64, 0), (0x4A68, 1), (0x4A88, 10),
                                  (0x4A6C, 0), (0x4A84, 0), (0x4A90, 0),
                                  (0x2C, 93)):
                put(GAME + offset, value)
            for offset in (0x28, 0x30, 0x34):
                put(defense_team + offset, defense)

            for address, position, rating in ((hb, 1, 95), (qb, 0, 91), (wr, 3, 85),
                                              (defender, 14, defense), (blocker, 6, block_rating)):
                actor(address, position, rating)
            cpu.mem_write(STACK, words(STOP, GAME, 0, hb))
            cpu.reg_write(UC_X86_REG_ESP, STACK)
            run = edi_at(0x408650, 0x40896E)

            cpu.reg_write(UC_X86_REG_ESP, STACK)
            cpu.reg_write(UC_X86_REG_ESI, GAME)
            cpu.reg_write(UC_X86_REG_EBX, wr)
            cpu.reg_write(UC_X86_REG_EBP, defender)
            for offset, value in ((0x10, qb), (0x14, wr), (0x18, defender), (0x34, 8)):
                put(STACK + offset, value)
            # Add only the documented parent's base and early-field differences.
            completion = edi_at(0x40984A, 0x409A75) + 9 + 4

            cpu.reg_write(UC_X86_REG_ESI, GAME)
            cpu.reg_write(UC_X86_REG_EBX, 91 * 255 // 99)
            pocket = edi_at(0x409461, 0x4094C1) + 6
            yield block_rating, defense, run, completion, pocket


def adjust_threshold(raw, size, tier, divisor):
    """Bounded headroom shift; tier 100 raises the named outcome's probability."""
    if not 0 < raw < size:
        return raw
    strength = tier - 50
    num = abs(strength) * raw * (size - raw)
    den = 50 * divisor * size
    ticks = (2 * num + den) // (2 * den)
    return raw + (ticks if strength >= 0 else -ticks)


def verify_matchups():
    for name, size, divisor, max_ticks in (("run", 256, 16, 4),
                                          ("completion", 100, 16, 2),
                                          ("pressure", 256, 8, 8)):
        for tier in range(101):
            values = [adjust_threshold(raw, size, tier, divisor) for raw in range(-32, size + 33)]
            assert values == sorted(values)
            for raw, shifted in zip(range(-32, size + 33), values):
                assert abs(shifted - raw) <= max_ticks
                assert shifted == raw if tier == 50 or not 0 < raw < size else 0 < shifted < size
                assert shifted + adjust_threshold(raw, size, 100 - tier, divisor) == 2 * raw
        measured = max(adjust_threshold(t, size, 100, divisor) - t for t in range(size + 1))
        assert measured == max_ticks
        print(f"{name}: maximum favorable move {measured}/{size}; strict neutral-gap bound {measured + 1} ticks")

    print("block def | raw normal-run / completion / clean-pocket | favorable 0/25/50/75/100 count")
    rows = list(matchup_thresholds())
    assert [r[2:] for r in rows if r[0] == 50] == [
        (422, 124, 267), (261, 97, 240), (227, 91, 234),
        (200, 87, 230), (166, 81, 224), (147, 78, 222)]
    for block, defense, run, completion, pocket in rows:
        stuff = [min(256, max(0, adjust_threshold(256 - run, 256, tier, 16))) for tier in TIERS]
        miss = [min(100, max(0, adjust_threshold(100 - completion, 100, tier, 16))) for tier in TIERS]
        pressure = [min(256, max(0, adjust_threshold(256 - pocket, 256, tier, 8))) for tier in TIERS]
        print(block, defense, "|", run, completion, pocket, "|", stuff, miss, pressure)
    print("Archived representative clean-pocket thresholds, pressure counts at each tier")
    for clean in (222, 224, 226, 229, 212, 214, 216, 219):
        print(clean, [adjust_threshold(256 - clean, 256, tier, 8) for tier in TIERS])



def main():
    print(sql(0x80A840))
    verify_native_conversion()
    played()
    quick_sim()


if __name__ == "__main__":
    if sys.argv[1:] == ['--matchup']:
        verify_matchups()
    else:
        main()

