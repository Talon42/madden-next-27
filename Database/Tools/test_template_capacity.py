"""Native Fantasy Draft reserve checks against the pinned editable seed."""
import unittest
from pathlib import Path
from struct import pack_into
from template_capacity import expand_fantasy_draft, FANTASY_CAPACITY
from table_codec import archive_layout, directory, read_table, crc

ROOT = Path(__file__).resolve().parents[1]
SEED = ROOT / "Build Data/Seed/data0/DB_TEMPLATES.dat"


@unittest.skipUnless(SEED.is_file(), "Native template not available")
class FantasyCapacityTest(unittest.TestCase):
    def test_exact_scope_and_idempotence(self):
        before = SEED.read_bytes()
        after = expand_fantasy_draft(before)
        self.assertEqual(archive_layout(before), archive_layout(after))
        _, a, n = archive_layout(after)[1][3]
        db = after[a:a + n]
        s, e = next((s, e) for k, s, e in directory(db)[1] if k == "FDPL")
        t = read_table(db, s, e)
        self.assertEqual((t.cap, t.used, t.size), (FANTASY_CAPACITY, 0, 36))
        changed = {i for i, (x, y) in enumerate(zip(before, after, strict=True)) if x != y}
        self.assertLessEqual(changed, set(range(a+s+20, a+s+22)) | set(range(a+s+36, a+s+40)))
        self.assertEqual(expand_fantasy_draft(after), after)

    def test_unexpected_capacity_rejected(self):
        data = bytearray(SEED.read_bytes())
        _, a, n = archive_layout(data)[1][3]
        db = data[a:a+n]
        s, e = next((s, e) for k, s, e in directory(db)[1] if k == "FDPL")
        pack_into("<H", data, a+s+20, 2199)
        pack_into("<I", data, a+s+36, crc(data[a+s+4:a+s+36]))
        with self.assertRaisesRegex(ValueError, "Unexpected FDPL"):
            expand_fantasy_draft(bytes(data))


if __name__ == "__main__":
    unittest.main()
