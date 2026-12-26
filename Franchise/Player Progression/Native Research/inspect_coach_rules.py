"""Read-only inspection of the native played-game decision script resource."""
import hashlib
import struct
from native import b, stock, directory, read_table, active_records
from pathlib import Path
import sys
from collections import Counter


def member(index):
    archive = (stock/'GAMEDATA.dat').read_bytes()
    assert hashlib.sha256(archive).hexdigest() == '17b53274d0ac18a31be6282fa8412a4eef9c11d89123e6a4b59b8d6ea97cd8e6'
    directory_offset = struct.unpack_from('<I', archive, 4)[0]
    comp = directory_offset + struct.unpack_from('<I', archive, directory_offset+4)[0]
    data = comp + struct.unpack_from('<I', archive, comp+4)[0]
    assert archive[directory_offset:directory_offset+4] == b'DIR1'
    assert archive[comp:comp+4] == b'COMP' and archive[data:data+4] == b'DATA'
    offset, length = struct.unpack_from('<II', archive, directory_offset+8+8*index)
    codec, expanded = struct.unpack_from('<II', archive, comp+8+8*index)
    raw = archive[data+offset:data+offset+length]
    return codec, expanded, raw


def rules():
    codec, expanded, output = member(0x44)
    assert (codec, expanded, len(output)) == (0, 29994, 29994)
    assert hashlib.sha256(output).hexdigest() == '87600834575d0b457039ba509fa4110caef77bc229a84c2af3e94983b8d4daa6'
    return output


def decode_playbook(index):
    """Emulate the native LZH1 decoder in isolated memory for PBAI/PBPL/PLYL."""
    sys.path.insert(0, str(Path(__file__).parent / "Evidence Data/emulator"))
    from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
    from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_EIP, UC_X86_REG_ESP

    codec, expanded, raw = member(index)
    assert codec == 5 and expanded <= 0x100000 and len(raw) <= 0xFF000
    machine = Uc(UC_ARCH_X86, UC_MODE_32)
    machine.mem_map(0x400000, 0xA60000)
    machine.mem_write(0x400000, b[0x400000:])
    machine.mem_map(0x1000000, 0x400000)
    source, result = 0x1001000, 0x1100000
    machine.mem_write(source, raw)
    def words(*values):
        return struct.pack("<"+"I"*len(values), *values)
    machine.mem_write(0x1000100, words(source, len(raw), 0, 0, 0, 0, 1))
    machine.mem_write(0x1000200, words(result, expanded, 0, 0, 0, 0, 0))
    heap = 0x1300000

    def mock(machine, address, size, user):
        nonlocal heap
        sp = machine.reg_read(UC_X86_REG_ESP)
        ret = struct.unpack("<I", machine.mem_read(sp, 4))[0]
        value = 0
        if address == 0x69B890:  # allocation, in zeroed isolated memory
            length = struct.unpack("<I", machine.mem_read(sp+8, 4))[0]
            value = heap
            heap += (length+0xFFF) & ~0xFFF
            assert heap < 0x13FF000
        machine.reg_write(UC_X86_REG_EAX, value)
        machine.reg_write(UC_X86_REG_ESP, sp+4)
        machine.reg_write(UC_X86_REG_EIP, ret)

    # Native locks, allocation and free are mocked. The decoder is real x86.
    for address in (0x6B2B50, 0x6B2B60, 0x69B890, 0x69B8B0, 0x6B2AC0):
        machine.hook_add(UC_HOOK_CODE, mock, begin=address, end=address)

    def run(address, *args):
        sp = 0x13FF000
        machine.mem_write(sp, words(0x1000000, *args))
        machine.reg_write(UC_X86_REG_ESP, sp)
        machine.emu_start(address, 0x1000000, count=20000000)
        assert machine.reg_read(UC_X86_REG_EIP) == 0x1000000

    run(0x803CA0, 0x1000100, 0x1000200)
    run(0x802490, 0x1000100, 0x1000200, 0)
    assert struct.unpack("<I", machine.mem_read(0x1000208, 4))[0] == expanded
    output = bytes(machine.mem_read(result, expanded))
    directory(output)  # independent DB8 extent validation
    return output


def table(data, tag):
    _, start, end = next(row for row in directory(data)[1] if row[0] == tag)
    descriptor = read_table(data, start, end)
    return list(active_records(data, descriptor, descriptor.fields, tag))


def group_inventory(first=8, last=45):
    groups = (0, 1, 7, 8, 10, 11, 12, 34, 35, 37, 40)
    types = {group: Counter() for group in groups}
    names = {group: Counter() for group in groups}
    for index in range(first, last+1):
        data = decode_playbook(index)
        plays = {row["PBPL"]: row for row in table(data, "PBPL")}
        library = {row["PLYL"]: row for row in table(data, "PLYL")}
        for row in table(data, "PBAI"):
            group, weight = row["AIGR"], row["prct"]
            if group not in groups or weight <= 0:
                continue
            play = plays[row["PBPL"]]
            types[group][library[play["PLYL"]]["PLYT"]] += 1
            names[group][play["name"]] += 1
    for group in groups:
        print(hex(group), dict(types[group]), names[group].most_common(8))


def operand(data, pos):
    value = data[pos]
    if value & 0xC0 == 0x80:
        return f"v{value & 0x7F}", pos+1
    value = (value << 8) | data[pos+1]
    if value & 0x2000:
        value -= 0x4000
    return str(value), pos+2


def short(data, pos):
    return struct.unpack_from(">h", data, pos)[0]


def disassemble(data, start, end, conditions=()):
    """Decode structured instructions and their enclosed branches by byte offset."""
    pos = start
    while pos < end:
        at = pos
        op, n = data[pos] >> 4, data[pos] & 15
        pos += 1
        if op == 0:
            yield at, pos, "end", conditions
        elif op == 1:
            target = at+short(data, pos)
            pos += 2
            tests = []
            for _ in range(n):
                left, pos = operand(data, pos)
                comparator = ("=", "=", "<", ">", "<=", ">=", "!=")[data[pos]]
                right, pos = operand(data, pos+1)
                tests.append(f"{left}{comparator}{right}")
            test = " & ".join(tests)
            assert pos <= target <= end, (hex(at), hex(target), hex(pos), hex(end))
            yield at, target, "if " + test, conditions
            yield from disassemble(data, pos, target, conditions+(test,))
            pos = target
        elif op == 2:
            selector, pos = operand(data, pos)
            pos += 4  # two relative nesting-pointers
            yield at, pos, "switch " + selector, conditions
            for _ in range(n):
                case = pos
                pos += 1  # case marker
                if data[pos] & 0xC0 in (0x40, 0xC0):
                    value = f"callback({data[pos]:#x})"
                    pos += 1
                else:
                    value, pos = operand(data, pos)
                target = case+short(data, pos)
                pos += 2
                assert pos <= target <= end, (hex(case), hex(target), hex(pos), hex(end))
                test = f"{selector}={value}"
                yield case, target, "case " + test, conditions
                yield from disassemble(data, pos, target, conditions+(test,))
                pos = target
        elif op == 3:
            yield at, pos, f"return type 4, {n}", conditions
        elif op == 4:
            yield at, pos+1, f"select category {data[pos]:#x}", conditions
            pos += 1
        elif op == 5:
            value = struct.unpack_from("<H", data, pos)[0]
            yield at, pos+2, f"select play {value:#x}", conditions
            pos += 2
        elif op == 6:
            if data[pos] & 0xC0 in (0x40, 0xC0):
                value = f"callback({data[pos]:#x})"
                pos += 1
            else:
                value, pos = operand(data, pos)
            yield at, pos+2, f"operand {value}", conditions
            pos += 2
        elif op == 7:
            yield at, pos+2, f"sound {struct.unpack_from('<H', data, pos)[0]:#x}", conditions
            pos += 2
        else:
            raise ValueError((hex(at), hex(data[at])))
    assert pos == end, (hex(pos), hex(end))


def verify_examples():
    """Run the native VM with synthetic, fixed contexts and both aggression sweeps."""
    sys.path.insert(0, str(Path(__file__).parent / "Evidence Data/emulator"))
    from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
    from unicorn.x86_const import UC_X86_REG_ESP, UC_X86_REG_EIP

    machine = Uc(UC_ARCH_X86, UC_MODE_32)
    machine.mem_map(0x400000, 0xA60000)
    machine.mem_write(0x400000, b[0x400000:])
    machine.mem_map(0x1000000, 0x100000)
    data = rules()
    machine.mem_write(0x1001000, data)
    # The VM's optional playbook-query callback is mocked false. The six
    # selected cases use direct comparisons and a category return.
    machine.mem_write(0x1000100, b"\x31\xc0\xc3")
    entry = struct.unpack_from(">I", data)[0]
    sliders = (0, 25, 50, 75, 100)
    cases = [
        ("PAT -2, Q1", {2:-2, 3:6, 4:2, 5:2, 6:1, 7:300, 9:1000, 10:51, 17:1},
         (0, 0, 37, 37, 37)),
        ("PAT -1, Q4 final minute", {2:-1, 3:6, 4:2, 5:2, 6:4, 7:40, 9:40, 10:51, 17:1},
         (0, 0, 0, 37, 37)),
        ("PAT +15, Q4", {2:15, 3:6, 4:2, 5:2, 6:4, 7:40, 9:40, 10:51, 17:1},
         (0, 0, 37, 37, 37)),
        ("Q1, fourth and 2, F35", {2:0, 3:4, 4:2, 5:35, 6:1, 7:500, 8:500, 9:1500, 10:10, 38:95},
         (0, 0, 0, 1, 1)),
        ("Q2, fourth and 5, F25", {2:0, 3:4, 4:5, 5:25, 6:2, 7:220, 8:220, 9:1000, 10:80, 38:95},
         (0, 0, 0, 0, 12)),
        ("Q4 tie, first and 10, F75", {2:0, 3:1, 4:10, 5:75, 6:4, 7:80, 8:80, 9:80, 10:50, 38:95},
         (6, 6, 6, 6, 10)),
    ]
    print("Native VM category sequence for COTA", sliders)
    for name, fields, expected in cases:
        for defensive in sliders:
            observed = []
            for offensive in sliders:
                context = [0]*64
                for index, value in fields.items():
                    context[index] = value
                context[29], context[30] = offensive, defensive
                machine.mem_write(0x1010000, struct.pack("<64h", *context))
                sp = 0x10FF000
                machine.mem_write(sp, struct.pack("<4I", 0x1000000, 0x1001000+entry,
                                                   0x1010000, 0x1000100))
                machine.reg_write(UC_X86_REG_ESP, sp)
                machine.emu_start(0x5180B0, 0x1000000, count=100000)
                assert machine.reg_read(UC_X86_REG_EIP) == 0x1000000
                assert struct.unpack("<h", machine.mem_read(0x1010052, 2))[0] == 1
                observed.append(struct.unpack("<h", machine.mem_read(0x1010056, 2))[0])
            assert tuple(observed) == expected, (name, defensive, observed)
        print(name, " ".join(f"{value:02X}" for value in expected))
    print("150 native VM runs passed; all five CDTA values matched in each case.")


if __name__ == "__main__":
    data = rules()
    offsets = struct.unpack_from(">10I", data)
    print("Rule entry offsets:", offsets)
    for index, (start, end) in enumerate(zip(offsets, offsets[1:]+(len(data),))):
        instructions = list(disassemble(data, start, end))
        print("Entry", index, len(instructions))
        for at, target, instruction, context in instructions:
            if "v29" in instruction or "v30" in instruction:
                print(f"  {at:04x}-{target:04x}: {instruction} | {' / '.join(context)}")
                for inner, _, action, guards in instructions:
                    if at < inner < target and action.startswith(("select", "return")):
                        print(f"    {inner:04x} {action} | {' / '.join(guards[len(context)+1:])}")
