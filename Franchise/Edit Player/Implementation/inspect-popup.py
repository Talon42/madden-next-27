"""Read an open Patch 6 Franchise popup from the running game's memory.

Run with 64-bit Windows Python and the mainapp PID while the popup is open.
Only PROCESS_QUERY_INFORMATION and PROCESS_VM_READ are requested.
"""
import ctypes as c
from ctypes import wintypes as w
import struct
import sys


class MemoryRegion(c.Structure):
    _fields_ = [('base', c.c_void_p), ('allocation', c.c_void_p),
                ('allocation_protect', w.DWORD), ('size', c.c_size_t),
                ('state', w.DWORD), ('protect', w.DWORD), ('type', w.DWORD)]


def words(data):
    return struct.unpack('<' + 'I' * (len(data) // 4), data)


def inspect(pid):
    assert c.sizeof(c.c_void_p) == 8, 'Use 64-bit Python to query the x86 process'
    k = c.WinDLL('kernel32', use_last_error=True)
    k.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
    k.OpenProcess.restype = w.HANDLE
    k.ReadProcessMemory.argtypes = [w.HANDLE, c.c_void_p, c.c_void_p,
                                    c.c_size_t, c.POINTER(c.c_size_t)]
    k.ReadProcessMemory.restype = w.BOOL
    k.VirtualQueryEx.argtypes = [w.HANDLE, c.c_void_p, c.POINTER(MemoryRegion), c.c_size_t]
    k.VirtualQueryEx.restype = c.c_size_t
    k.CloseHandle.argtypes = [w.HANDLE]
    process = k.OpenProcess(0x410, False, pid)
    if not process:
        raise c.WinError(c.get_last_error())

    def read(address, size):
        data = c.create_string_buffer(size)
        count = c.c_size_t()
        if k.ReadProcessMemory(process, address, data, size, c.byref(count)) and count.value == size:
            return data.raw
        return None

    def array(root, offset):
        dimensions, length = words(read(root + offset, 8))
        assert dimensions == 1 and length in (11, 12)
        return words(read(root + offset + 8, length * 4))

    try:
        # Native x86 VM signatures, expressed as executable VAs, not scene offsets.
        clamp = bytes.fromhex('8b 00 8b 14 a9 3b c2 7d 04 85 c0 7d 03 8d 42 ff')
        assert read(0x6e5975, len(clamp)) == read(0x6e5ad7, len(clamp)) == clamp
        print('Native indexed read/write clamp signatures matched')
        click_sig = bytes.fromhex('41 10 01 00 00 00 36 10 88 00 00 00 3e 41 10 02 00 00 00 36')
        address = 0
        found = False
        while address < 0x80000000:
            region = MemoryRegion()
            if not k.VirtualQueryEx(process, address, c.byref(region), c.sizeof(region)):
                break
            start = region.base or 0
            address = start + region.size
            if region.state != 0x1000 or region.protect & 0x101:
                continue
            for chunk in range(start, address, 0x100000):
                data = read(chunk, min(0x100000 + len(click_sig), address - chunk))
                if not data:
                    continue
                pos = data.find(click_sig)
                while pos != -1:
                    scene = chunk + pos - 0xac946
                    pos = data.find(click_sig, pos + 1)
                    header = read(scene, 16) if scene > 0 else None
                    if not header:
                        continue
                    objects, table, strings, _ = words(header)
                    if (objects, strings) != (1421, 779):
                        continue
                    # Relocated objects identify the active expanded Franchise scene.
                    root = scene + 0x24be4
                    if read(table, 4) != struct.pack('<I', root):
                        continue
                    count = words(read(root + 0x1d4, 4))[0]
                    if not 0 < count <= 12:
                        continue
                    flags = words(read(scene + 0xac51a, 4))[0]
                    actions = words(read(scene + 0xac556, 4))[0]
                    assert all(read(scene + at, 4) == struct.pack('<I', actions)
                               for at in (0xae330, 0xae359, 0xae444, 0xaef75))
                    eligible = array(root, flags)
                    stored = array(root, actions)
                    # The two native clamp sequences map any invalid index to extent - 1.
                    rows = tuple(stored[min(row, len(stored) - 1)] for row in range(count))
                    print(f'Scene {scene:#x}, flags {flags:#x} extent {len(eligible)}: {eligible}')
                    print(f'List {actions:#x} extent {len(stored)}: {stored}; count {count}')
                    print(f'Rendered ordinals: {rows}')
                    print(f'Click commands: {tuple(ordinal + 1 for ordinal in rows)}')
                    found = True
        if not found:
            raise SystemExit('No active expanded Franchise popup with an action count was found')
    finally:
        k.CloseHandle(process)


if __name__ == '__main__':
    inspect(int(sys.argv[1]))
