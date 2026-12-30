"""Lossless Madden DAT/TERF codec 5. A strict, offline asset codec.

The writer uses an explicitly supplied, verified full stock codebook. It does
not infer a storage codec, change the asset bytes, or decide archive alignment.
The caller owns the archive directory, original codec and compatibility checks.
"""
from dataclasses import dataclass
import zlib

MAX_BLOCK_TOKENS = 16384
MAX_MATCH = 227
MAX_DECODED = 12_000_000


def require(condition, message):
    if not condition:
        raise ValueError(message)


class BitReader:
    def __init__(self, data):
        self.data = data
        self.at = 0

    def peek(self, count):
        i, skip = divmod(self.at, 8)
        size = (skip + count + 7) // 8
        part = self.data[i:i + size]
        return (int.from_bytes(part.ljust(size, b"\0"), "big")
                >> (size * 8 - skip - count)) & ((1 << count) - 1)

    def take(self, count):
        require(0 <= count and self.at + count <= len(self.data) * 8,
                "Truncated codec-5 stream")
        n = self.peek(count)
        self.at += count
        return n


class BitWriter:
    def __init__(self):
        self.n = self.v = 0
        self.out = bytearray()

    def put(self, value, count):
        require(0 <= value < (1 << count), "Invalid bit value")
        self.v = (self.v << count) | value
        self.n += count
        while self.n >= 8:
            self.n -= 8
            self.out.append(self.v >> self.n)
            self.v &= (1 << self.n) - 1

    def finish(self):
        if self.n:
            self.put(0, 8 - self.n)
        return bytes(self.out)


def tree(lengths):
    codes = {}
    code = 0
    for n, symbol in sorted((n, i) for i, n in enumerate(lengths)):
        require(0 <= n <= 15, "Invalid Huffman length")
        if n:
            require(code + (1 << (15 - n)) <= 1 << 15,
                    "Oversubscribed Huffman table")
            codes[symbol] = (code >> (15 - n), n)
            code += 1 << (15 - n)
    require(codes and code == 1 << 15, "Incomplete Huffman table")
    return codes


def read_symbol(reader, table):
    value = reader.peek(15)
    for n in range(1, 16):
        item = table.get((value >> (15 - n), n))
        if item is not None:
            reader.take(n)
            return item
    raise ValueError("Invalid Huffman symbol")


def read_value(reader, symbol, group, base):
    if symbol < 2 * group:
        return symbol + base
    n = symbol // group - 1
    return base + (group + symbol % group) * (1 << n) + reader.take(n)


def ranges(count, group, base):
    result = {}
    for i in range(count):
        if i < 2 * group:
            result[i + base] = (i, 0, 0)
        else:
            n = i // group - 1
            low = base + (group + i % group) * (1 << n)
            for v in range(1 << n):
                result[low + v] = (i, v, n)
    return result


LENGTHS = ranges(27, 4, 3)
LENGTHS[227] = (27, 0, 0)
DISTANCES = ranges(30, 2, 1)


@dataclass(frozen=True)
class Decoded:
    data: bytes
    block_tokens: tuple
    checksum: int
    checksum_bit_offset: int


def decode(blob, expected_size, *, max_size=MAX_DECODED, block_limit=None):
    """Require EOBs, final marker, Adler-32, zero bit padding and exact length."""
    require(0 <= expected_size <= max_size, "Unsupported decoded size")
    reader = BitReader(blob)
    output = bytearray()
    blocks = []
    while True:
        flag = reader.take(1)
        if flag:
            require(blocks and len(output) == expected_size,
                    "Early codec-5 end marker")
            checksum_offset = reader.at
            checksum = reader.take(32)
            require(checksum == zlib.adler32(output) & 0xffffffff,
                    "Codec-5 Adler-32 mismatch")
            padding = len(blob) * 8 - reader.at
            require(0 <= padding < 8 and reader.take(padding) == 0,
                    "Unexpected bytes after codec-5 checksum")
            return Decoded(bytes(output), tuple(blocks), checksum, checksum_offset)
        require(len(output) < expected_size or not blocks,
                "Codec-5 block after decoded end")
        ac = {v: k for k, v in tree([reader.take(4) for _ in range(285)]).items()}
        dc = {v: k for k, v in tree([reader.take(4) for _ in range(30)]).items()}
        tokens = 0
        while True:
            symbol = read_symbol(reader, ac)
            if symbol == 256:
                break
            tokens += 1
            if block_limit is not None:
                require(tokens <= block_limit, "Codec-5 block token limit exceeded")
            if symbol < 256:
                require(len(output) < expected_size, "Codec-5 literal beyond size")
                output.append(symbol)
            else:
                length = MAX_MATCH if symbol == 284 else read_value(reader, symbol - 257, 4, 3)
                distance = read_value(reader, read_symbol(reader, dc), 2, 1)
                require(0 < distance <= len(output) and len(output) + length <= expected_size,
                        "Codec-5 match beyond output bounds")
                # Repeated slice is equivalent to forward-copy for overlapping matches.
                pattern = output[-distance:]
                output.extend((pattern * ((length + distance - 1) // distance))[:length])
        blocks.append(tokens)


def full_codebook(stock_member):
    """Read a full stock codebook; never embed a proprietary stock asset."""
    r = BitReader(stock_member)
    require(r.take(1) == 0, "Expected stock data block")
    lengths = tuple(r.take(4) for _ in range(315))
    require(all(lengths), "Stock codebook lacks required symbols")
    tree(lengths[:285])
    tree(lengths[285:])
    return lengths


def encode(data, codebook, *, max_size=MAX_DECODED):
    """Encode unchanged decoded data with a validated complete stock codebook."""
    require(0 <= len(data) <= max_size, "Unsupported decoded size")
    require(len(codebook) == 315 and all(codebook), "Complete codebook required")
    ac, dc = tree(codebook[:285]), tree(codebook[285:])
    w = BitWriter()
    last = {}
    i = count = 0
    size = len(data)

    def start():
        w.put(0, 1)
        for length in codebook:
            w.put(length, 4)

    def add(at):
        if at + 3 <= size:
            last[data[at:at + 3]] = at

    start()
    while i < size:
        if count == MAX_BLOCK_TOKENS:
            w.put(*ac[256])
            start()
            count = 0
        key = data[i:i + 3]
        prior = last.get(key, -1)
        length = 0
        distance = i - prior
        if prior >= 0 and distance in DISTANCES and len(key) == 3:
            top = min(MAX_MATCH, size - i)
            if data[i:i + top] == data[prior:prior + top]:
                length = top
            else:
                low, high = 3, top
                while low + 1 < high:
                    mid = (low + high) // 2
                    if data[i:i + mid] == data[prior:prior + mid]:
                        low = mid
                    else:
                        high = mid
                length = low
        if length >= 4 and length in LENGTHS:
            symbol, value, bits = LENGTHS[length]
            w.put(*ac[symbol + 257])
            w.put(value, bits)
            symbol, value, bits = DISTANCES[distance]
            w.put(*dc[symbol])
            w.put(value, bits)
            add(i)
            add(i + length - 2)
            add(i + length - 1)
            i += length
        else:
            w.put(*ac[data[i]])
            add(i)
            i += 1
        count += 1
    w.put(*ac[256])
    w.put(1, 1)
    w.put(zlib.adler32(data) & 0xffffffff, 32)
    packed = w.finish()
    require(decode(packed, size, max_size=max_size, block_limit=MAX_BLOCK_TOKENS).data == data,
            "Codec-5 encode/decode parity failure")
    return packed
