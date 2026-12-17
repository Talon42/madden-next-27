"""DB v8 reader adapted from Franchise/Schedule/native_probe.py."""
from dataclasses import dataclass
from struct import unpack_from
def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def u32(buf, at):
    return unpack_from("<I", buf, at)[0]


def crc_entry(b):
    v = b << 24
    for _ in range(8):
        v = ((v << 1) ^ (0x04C11DB7 if v & 0x80000000 else 0)) & 0xffffffff
    return v


CRC = tuple(crc_entry(b) for b in range(256))


def crc(buf):
    v = 0xffffffff
    for b in buf:
        v = (((v << 8) & 0xffffffff) ^ CRC[(v >> 24) ^ b])
    return v


@dataclass(frozen=True)
class Table:
    start: int
    end: int
    cap: int
    used: int
    size: int
    fields: dict

    def records(self, db, names):
        at = self.start + 40 + 16 * len(self.fields)
        for off in range(at, at + self.used * self.size, self.size):
            value = int.from_bytes(db[off:off+self.size], "little")
            row = {}
            for name in names:
                kind, bit, width = self.fields[name]
                raw = (value >> bit) & ((1 << width) - 1)
                row[name] = (raw.to_bytes(width // 8, "little").split(b"\0", 1)[0].decode("latin1")
                             if kind == 0 else raw)
            yield row


def free_chain(db, table, label="table", *, status_bit=None):
    """Return free slots in allocator order, or reject inconsistent input."""
    size = table.size
    need(u32(db,table.start+12) == size*8-1, label + ": unknown native row layout")
    need(all(offset+width <= size*8-1 for _,offset,width in table.fields.values()),
         label + ": field overlaps native deletion flag")
    begin = table.start + 40 + 16 * len(table.fields)
    count, head = unpack_from("<HH", db, table.start + 24)
    bit = size * 8 - 1 if status_bit is None else status_bit
    need(count <= table.used and 0 <= bit < size * 8, label + ": invalid free-list metadata")
    native = {i for i in range(table.used)
              if db[begin + i * size + bit // 8] & (1 << (bit % 8))}
    order, visited = [], set()
    while head != 0xFFFF:
        need(head < table.used and head not in visited, label + ": cyclic or out-of-range free link")
        order.append(head)
        visited.add(head)
        head = unpack_from("<H", db, begin + head * size)[0]
    need(len(order) == count and visited == native, label + ": free chain and deleted flags disagree")
    return tuple(order)

def active_records(db, table, names, label="table"):
    """Validate allocation metadata, yielding only live decoded records."""
    free = frozenset(free_chain(db, table, label))
    return (row for i, row in enumerate(table.records(db, names)) if i not in free)


def directory(db):
    need(db[:4] == b"DB\x00\x08" and len(db) >= 28 and u32(db, 8) == len(db),
         "Wrong DB header")
    need(u32(db, 20) == crc(db[:20]), "Wrong DB header CRC")
    end = 24 + u32(db, 16) * 8
    need(24 < end < len(db) - 4 and u32(db, end) == crc(db[24:end]), "Wrong DB directory")
    names = [bytes(db[i:i+4]).decode("ascii") for i in range(24, end, 8)]
    starts = [end + u32(db, i+4) for i in range(24, end, 8)] + [len(db)-4]
    need(len(set(names)) == len(names) and starts[0] >= end, "Duplicate or overlapping tables")
    return end, list(zip(names, starts, starts[1:]))


def read_table(db, start, end):
    need(0 <= start and start + 40 <= end <= len(db)-4, "Wrong table extent")
    size = u32(db, start+8)
    cap, used = unpack_from("<HH", db, start+20)
    count = db[start+28]
    record_start = start + 40 + count * 16
    need(used <= cap and record_start + size * used <= end, "Rows exceed table extent")
    need(u32(db, start+36) == crc(db[start+4:start+36]), "Wrong table header CRC")
    need(u32(db, end) == crc(db[start+40:end]), "Wrong table payload CRC")
    fields = {}
    for off in range(start+40, record_start, 16):
        kind, bit, name, width = unpack_from("<II4sI", db, off)
        key = name.decode("ascii")
        need(key not in fields and bit + width <= size*8, "Invalid DB field")
        fields[key] = (kind, bit, width)
    return Table(start, end, cap, used, size, fields)


def archive_layout(buf):
    need(buf[:4] == b"TERF", "Expected TERF archive")
    hdr = u32(buf, 4)
    data = hdr + u32(buf, hdr+4)
    count = unpack_from("<H", buf, 14)[0]
    need(buf[hdr:hdr+4] == b"DIR1" and buf[data:data+4] == b"DATA"
         and hdr+8+count*8 <= data and data+u32(buf, data+4) == len(buf), "Unexpected TERF layout")
    entries = []
    prev = data + 8
    for i in range(count):
        slot = hdr+8+8*i
        offset, length = unpack_from("<II", buf, slot)
        start = data + offset
        need(start >= prev and start % 64 == 0 and start+length <= len(buf), "Bad TERF member extent")
        prev = start + length
        entries.append((slot, start, length))
    return data, entries
