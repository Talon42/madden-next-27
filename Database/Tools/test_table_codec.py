import csv
import io
import struct
import unittest

from table_codec import crc, export_csv, import_csv, read


def fixture():
    # Header, one directory entry and checksum, one PLAY with two occupied
    # rows and a spare row. Field XRAW includes bits sharing a byte with XVAL.
    cols = [(3, 0, b"PGID", 8), (3, 8, b"XVAL", 6),
            (4, 14, b"XRAW", 2), (0, 16, b"NAME", 32)]
    row0 = b"\x01\xc2AB\0\xdf"
    row1 = b"\x02\x81CD\0\xbf"
    spare = b"\xff" * 7
    start = 36
    db = bytearray(start + 40 + len(cols) * 16 + 21 + 4)
    db[:4] = b"DB\0\x08"
    struct.pack_into("<I", db, 8, len(db))
    struct.pack_into("<I", db, 16, 1)
    struct.pack_into("<I", db, 20, crc(db[:20]))
    struct.pack_into("<4sI", db, 24, b"PLAY", start - 32)
    struct.pack_into("<I", db, 32, crc(db[24:32]))
    struct.pack_into("<II", db, start + 8, 7, 55)
    struct.pack_into("<H", db, start + 26, 65535)
    struct.pack_into("<HH", db, start + 20, 3, 2)
    db[start + 28] = len(cols)
    struct.pack_into("<I", db, start + 36, crc(db[start + 4:start + 36]))
    p = start + 40
    for field in cols:
        struct.pack_into("<II4sI", db, p, *field)
        p += 16
    db[p:-4] = row0 + b"\0" + row1 + b"\0" + spare
    struct.pack_into("<I", db, len(db) - 4, crc(db[start + 40:-4]))
    return bytes(db), p


def wrap(db):
    second = (64 + len(db) + 63) // 64 * 64
    ar = bytearray(second + 12)
    struct.pack_into("<4sI", ar, 0, b"TERF", 16)
    struct.pack_into("<H", ar, 14, 2)
    struct.pack_into("<4sIIIII", ar, 16, b"DIR1", 24,
                     64 - 40, len(db), second - 40, 12)
    struct.pack_into("<4sI", ar, 40, b"DATA", len(ar) - 40)
    ar[64:64 + len(db)] = db
    ar[second:] = b"keep me safe"
    return bytes(ar)


def mutate(text, column, value, row=1):
    inputs = list(csv.reader(io.StringIO(text)))
    inputs[row][inputs[0].index(column)] = value
    out = io.StringIO()
    csv.writer(out).writerows(inputs)
    return out.getvalue()


class CodecTests(unittest.TestCase):
    def setUp(self):
        self.db, self.row_at = fixture()
        self.text = export_csv(self.db, None, "PLAY")

    def test_byte_exact_roundtrip(self):
        self.assertEqual(import_csv(self.db, None, "PLAY", self.text),
                         (self.db, ()))
        ar = wrap(self.db)
        self.assertEqual(import_csv(ar, 0, "PLAY", export_csv(ar, 0, "PLAY")),
                         (ar, ()))

    def test_fixed_bit_edit_and_crc(self):
        ar = wrap(self.db)
        text = export_csv(ar, 0, "PLAY")
        output, changes = import_csv(ar, 0, "PLAY", mutate(text, "XVAL", "63"))
        self.assertEqual(len(changes), 1)
        self.assertEqual((changes[0].row, changes[0].before, changes[0].after), (0, 2, 63))
        self.assertEqual(read(output, 0, "PLAY").rows[0]["XRAW"], 3)
        changed = {i for i, (a, b) in enumerate(zip(ar, output)) if a != b}
        self.assertLessEqual(changed, {64 + self.row_at + 1} | set(range(60 + len(self.db), 64 + len(self.db))))

    def test_strings_preserve_tail_and_quotes(self):
        output, _ = import_csv(self.db, None, "PLAY", mutate(self.text, "NAME", '"'))
        self.assertEqual(output[self.row_at + 2:self.row_at + 6], b'"\0\0\xdf')
        output, _ = import_csv(self.db, None, "PLAY", mutate(self.text, "NAME", "A,\nB"))
        self.assertEqual(read(output, None, "PLAY").rows[0]["NAME"], "A,\nB")

    def test_reject_unsupported_mutations(self):
        for col, val in [("XVAL", "64"), ("XVAL", "-1"), ("XVAL", "2.0"),
                         ("PGID", "3"), ("XRAW", "1"), ("NAME", "longer"),
                         ("NAME", "A\x00B"), ("NAME", "🏈")]:
            with self.subTest(col=col, val=val), self.assertRaises(ValueError):
                import_csv(self.db, None, "PLAY", mutate(self.text, col, val))

    def test_reject_stale_reordered_added_or_removed_rows(self):
        changed, _ = import_csv(self.db, None, "PLAY", mutate(self.text, "XVAL", "3"))
        with self.assertRaisesRegex(ValueError, "identity"):
            import_csv(changed, None, "PLAY", self.text)
        header, a, b = self.text.splitlines()
        for lines in [(header, a), (header, a, b, b), (header, b, a)]:
            with self.assertRaises(ValueError):
                import_csv(self.db, None, "PLAY", "\n".join(lines))

    def test_deleted_slot_is_read_only(self):
        db = bytearray(self.db)
        struct.pack_into("<HH", db, 36 + 24, 1, 1)
        struct.pack_into("<I", db, 36 + 36, crc(db[40:72]))
        db[self.row_at + 7:self.row_at + 9] = b"\xff\xff"
        db[self.row_at + 13] = 0x80
        struct.pack_into("<I", db, len(db) - 4, crc(db[76:-4]))
        text = export_csv(db, None, "PLAY")
        with self.assertRaisesRegex(ValueError, "Deleted native row"):
            import_csv(bytes(db), None, "PLAY", mutate(text, "XVAL", "0", row=2))
        updated, changes = import_csv(bytes(db), None, "PLAY", mutate(text, "XVAL", "3"))
        self.assertEqual(len(changes), 1)
        self.assertEqual(updated[self.row_at+7:self.row_at+14], db[self.row_at+7:self.row_at+14])

    def test_bad_crc_and_archive(self):
        invalid = bytearray(self.db)
        invalid[self.row_at] ^= 1
        with self.assertRaisesRegex(ValueError, "CRC"):
            read(bytes(invalid), None, "PLAY")
        with self.assertRaises(ValueError):
            read(wrap(self.db), 2, "PLAY")


if __name__ == "__main__":
    unittest.main()
