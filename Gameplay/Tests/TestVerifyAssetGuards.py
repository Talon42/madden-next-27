"""Synthetic read-only asset-guard fixtures; all temporary files stay in project Build Output."""
from __future__ import annotations
import hashlib
import importlib.util
from pathlib import Path
import struct
import tempfile
import unittest

P = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("guard", P / "VerifyAssetGuards.py")
g = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)

OLD = b"native sealed archive; controller label old"
NEW = b"native sealed archive; controller label new"
h = lambda x: hashlib.sha256(x).hexdigest()


def immediate_digest(raw):
    d = bytes.fromhex(h(raw))
    # Exact ordered dword values separated by x86 imm32 store prefixes.
    return b"".join(b"\xc7\x44\x24\x10" + d[i:i+4] for i in range(0, 32, 4))


def tiny_coff(api):
    # One x86 .text section, one external crypto import relocation, string table.
    code = b"\xff\x15\0\0\0\0"
    rawoff = 60
    reloc = rawoff + len(code)
    sym = reloc + 10
    header = struct.pack("<HHIIIHH", 0x14c, 1, 0, sym, 1, 0, 0)
    section = struct.pack("<8sIIIIIIHHI", b".text", 0, 0, len(code), rawoff, reloc, 0, 1, 0, 0x60000020)
    symbol = struct.pack("<8sIhHBB", bytes(4) + struct.pack("<I", 4), 0, 0, 0, 2, 0)
    strings = api.encode("ascii") + b"\0"
    return header + section + code + struct.pack("<IIH", 2, 0, 6) + symbol + struct.pack("<I", 4+len(strings)) + strings


class GuardFixtures(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="asset-guard-fixture-", dir=g.ROOT / "Gameplay/Build Output")
        self.dir = Path(self.tmp.name)
        self.archive = self.dir / "Archive.dat"
        self.archive.write_bytes(OLD)
        self.manifest = {"managed_files": {"normal": {"data0/Archive.dat": {
            "path": str(self.archive), "sha256": h(OLD)}}},
            "link_objects": {"synthetic.obj": h(b"dummy")}}
        self.source = P / "VerifyAssetGuards.py"

    def tearDown(self):
        self.tmp.cleanup()

    def checker(self, digest_payload):
        c = g.Checker(self.manifest, "normal")
        c.assets["data0/Archive.dat"] = self.archive
        c.objects["Synthetic.obj"] = (self.dir / "Synthetic.obj", [immediate_digest(digest_payload)], {})
        return c

    def exact(self, c, payload, alternate=None):
        digests = [bytes.fromhex(h(payload))]
        if alternate:
            digests.append(bytes.fromhex(h(alternate)))
        c.check("fixture", lambda: c.exact("fixture", "Synthetic.obj", "data0/Archive.dat", digests, self.source))
        return c.results[-1]

    def test_unrelated_asset_revision_and_refreshed_receipt_still_rejected(self):
        self.assertEqual(self.exact(self.checker(OLD), OLD)["status"], "PASS")
        self.archive.write_bytes(NEW)
        # Receipt now accurately describes the revised file. Embedded pin is still old.
        self.manifest["managed_files"]["normal"]["data0/Archive.dat"]["sha256"] = h(NEW)
        result = self.exact(self.checker(OLD), OLD)
        self.assertEqual(result["status"], "FAIL")
        self.assertEqual(result["expected"], [h(OLD)])
        self.assertEqual(result["actual"], h(NEW))

    def test_exact_new_pin_accepts_new_and_rejects_old(self):
        self.archive.write_bytes(NEW)
        self.assertEqual(self.exact(self.checker(NEW), NEW)["status"], "PASS")
        self.archive.write_bytes(OLD)
        self.assertEqual(self.exact(self.checker(NEW), NEW)["status"], "FAIL")

    def test_updated_source_without_matching_object_fails(self):
        self.archive.write_bytes(NEW)
        r = self.exact(self.checker(OLD), NEW)
        self.assertEqual(r["status"], "FAIL")
        self.assertIn("absent from compiled", r["detail"])

    def test_explicit_dual_pin_requires_both_embedded(self):
        self.archive.write_bytes(NEW)
        c = self.checker(OLD)
        self.assertEqual(self.exact(c, OLD, NEW)["status"], "FAIL")
        c = self.checker(OLD)
        c.objects["Synthetic.obj"][1].append(immediate_digest(NEW))
        self.assertEqual(self.exact(c, OLD, NEW)["status"], "PASS")

    def test_digest_order_and_section_boundary(self):
        d = bytes.fromhex(h(OLD))
        self.assertTrue(g.embedded([d], d))
        self.assertTrue(g.embedded([immediate_digest(OLD)], d))
        self.assertFalse(g.embedded([d[:16], d[16:]], d))
        self.assertFalse(g.embedded([d[4:8] + d[:4] + d[8:]], d))

    def test_unknown_coff_crypto_module_fails_closed(self):
        p = self.dir / "UnknownGuard.obj"
        p.write_bytes(tiny_coff("__imp__CryptCreateHash@20"))
        self.assertEqual(g.coff(p)[1]["CryptCreateHash"], 1)
        self.manifest["link_objects"] = {str(p): g.file_sha(p)}
        c = g.Checker(self.manifest, "normal")
        c.verify()
        self.assertTrue(any(r["status"] == "FAIL" and "unclassified crypto-bearing object" in r["detail"] for r in c.results))

    def test_known_crypto_census_change_fails_closed(self):
        p = self.dir / "GameVersion.obj"
        p.write_bytes(tiny_coff("__imp__CryptCreateHash@20"))
        self.manifest["link_objects"] = {str(p): g.file_sha(p)}
        c = g.Checker(self.manifest, "normal")
        c.verify()
        self.assertTrue(any(r["status"] == "FAIL" and "crypto relocation census changed" in r["detail"] for r in c.results))

    def test_status_component_matching_not_substring(self):
        log = self.dir / "MaddenMods.log"
        valid = """[1] [Gameplay] Executable hash / game build: PASS - US Patch 6
[1] [prospect-pool] ACTIVE: exact 300-prospect native class-count configuration.
[1] [specialist-draft] ACTIVE: CPU ordinary R1-5 excluded; stock fallback HOLD
[1] [super-bowl-history] Super Bowl I-LX: exact paired historical archives and native logo selection verified.
[1] [portrait-bound] compatible masked archive count=2655 native raw max=2654 guarded detour active
[1] [Display] ModernButton: route-bound untextured native renderer hook active.
[2] [Gameplay] owner-cash-trial: FAILED - Stock cash calculation or formatter did not match
"""
        log.write_text(valid, encoding="utf8")
        c = self.checker(OLD)
        c.verify_installed = True
        c.startup(log)
        self.assertFalse(any(r["status"] == "FAIL" for r in c.results))
        self.assertTrue(any(r["status"] == "WARN" and r["feature"].startswith("startup: owner-cash") for r in c.results))
        c.results.clear()
        c.startup(log, require_owner_cash=True)
        self.assertTrue(any(r["status"] == "FAIL" and r["feature"].startswith("startup: owner-cash") for r in c.results))
        log.write_text(valid.replace("[prospect-pool] ACTIVE: exact 300-prospect native class-count configuration.", "[prospect-pool] HOLD: exact 300-pool template and generator binding not activated."), encoding="utf8")
        c.results.clear()
        c.startup(log)
        self.assertTrue(any(r["status"] == "FAIL" and r["feature"] == "startup: 300-prospect draft generation" for r in c.results))
        self.assertTrue(any(r["status"] == "PASS" and r["feature"] == "startup: specialist draft" for r in c.results))

    def test_unmanaged_asset_requires_explicit_root(self):
        c = self.checker(OLD)
        with self.assertRaisesRegex(ValueError, "unmanaged dependency"):
            c.asset("data0/unmanaged.dat")

    def test_receipt_cross_check_and_stale_installed_receipt(self):
        import json
        manifest_path = self.dir / "Object and Pair Manifest.json"
        receipt_path = self.dir / "Test Build.json"
        receipt = {"profile": "Full", "recordKind": "installation", "files": [
            {"path": "data0/Archive.dat", "sha256": h(OLD)}]}
        receipt_path.write_text(json.dumps(receipt), encoding="utf8")
        c = self.checker(OLD)
        c.receipt(manifest_path)
        self.assertEqual(c.results[-1]["status"], "PASS")
        self.manifest["managed_files"]["normal"]["data0/Archive.dat"]["sha256"] = h(NEW)
        with self.assertRaisesRegex(ValueError, "receipt and managed manifest differ"):
            c.receipt(manifest_path)
        self.manifest["managed_files"]["normal"]["data0/Archive.dat"]["sha256"] = h(OLD)
        (self.dir / "madden05-build.json").write_text("old installed receipt", encoding="utf8")
        c.game_root = self.dir
        c.verify_installed = True
        with self.assertRaisesRegex(ValueError, "installed receipt differs"):
            c.receipt(manifest_path)

    def test_receipt_only_manifest_rejected(self):
        m = dict(self.manifest)
        m.pop("link_objects")
        with self.assertRaisesRegex(ValueError, "receipt alone is insufficient"):
            g.Checker(m, "normal")


if __name__ == "__main__":
    unittest.main(verbosity=2)


