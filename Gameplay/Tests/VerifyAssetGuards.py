"""Read-only preflight for the full MaddenMods paired runtime's asset compatibility gates.

Supply the object-and-pair manifest that will actually be linked/installed; a
receipt alone cannot prove code-embedded hash compatibility. No hash is re-pinned.
"""
from __future__ import annotations
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
PROJECT = ROOT.parent
# Exact compiled x86 crypto-call census, reviewed with the five active objects.
# A new object or change in the call census requires explicit inventory review.
# Three counts are CryptCreateHash, CryptHashData, CryptGetHashParam.
SHA_CALLS = {
    "GameVersion.obj": (2, 2, 2),
    "NoFullbackDraft.obj": (1, 1, 1),
    "FranchiseHistory.obj": (1, 1, 1),
    "MappedEditPreview.obj": (4, 6, 5),
    "MaddenDisplay.obj": (2, 2, 2),
}
CRYPTO_APIS = ("CryptCreateHash", "CryptHashData", "CryptGetHashParam")
SHA_RE = re.compile(r"^[0-9a-f]{64}$")
FULL_PROFILE_LIMITATION = (
    "Full paired-runtime inventory only; not Vanilla/Core/custom partial builds. "
    "This verifies exact whole-file, finance-table, and masked portrait guards. "
    "Native code signatures, in-memory scene canaries, decoded logo/texture "
    "fingerprints, feature-flag selection, and actual detour lifetime still "
    "require their native fixture/startup/visual checks. Unknown crypto call "
    "censuses fail instead of being classified automatically."
)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def project_path(path, *, root=PROJECT):
    p = Path(path)
    require(p.is_absolute(), f"absolute project path required: {p}")
    resolved = p.resolve(strict=True)
    require(resolved.is_relative_to(root.resolve()), f"outside project root: {p}")
    require(p == resolved or str(p).casefold() == str(resolved).casefold(),
            f"unexpected redirected path: {p}")
    require(resolved.is_file(), f"not a project file: {p}")
    return resolved


def file_sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def asset_rel(name):
    path = name.replace("\\\\", "/").replace("\\", "/")
    require(path and not path.startswith("/") and ":" not in path
            and all(part not in ("", ".", "..") for part in path.split("/")),
            f"unsafe asset target {name!r}")
    return path


def sha_string(value):
    require(isinstance(value, str) and SHA_RE.fullmatch(value.lower()), f"bad SHA256 {value!r}")
    return value.lower()


def extract_array(source, name, size=32):
    results = re.findall(r"\b" + re.escape(name) + r"\s*(?:\[\s*\])?\s*=\s*\{([^{}]+)\}", source)
    require(len(results) == 1, f"missing/ambiguous guard array {name}")
    require(re.fullmatch(r"\s*(?:0x[0-9a-fA-F]{2}\s*,\s*)*0x[0-9a-fA-F]{2}\s*,?\s*", results[0]), f"unrecognized byte array {name}")
    result = bytes(int(v, 16) for v in re.findall(r"0x([0-9a-fA-F]{2})", results[0]))
    require(size is None or len(result) == size, f"array {name}: wrong length {len(result)}")
    return result


def extract_body(source, name):
    # Known native C++ functions. A different shape is not guessed.
    p = re.search(r"\b" + re.escape(name) + r"\s*\([^;{}]*\)\s*\{", source)
    require(p is not None, f"missing guard function {name}")
    start = p.end()
    depth = 1
    # Function bodies contain brace characters only in syntactic expressions;
    # future body shapes that don't match are rejected by the inventory review.
    for i in range(start, len(source)):
        if source[i] == "{":
            depth += 1
        elif source[i] == "}":
            depth -= 1
            if not depth:
                return source[start:i]
    raise ValueError(f"unterminated guard function {name}")


def read_include(source_path, basename):
    text = source_path.read_text(encoding="utf-8-sig")
    names = [p for p in re.findall(r'^\s*#\s*include\s+"([^"]+)"', text, re.M)
             if Path(p).name == basename]
    require(len(names) == 1, f"{source_path.name}: missing/ambiguous {basename} include")
    p = Path(names[0])
    if not p.is_absolute():
        p = source_path.parent / p
    return project_path(p.resolve())


def number(source, name):
    q = re.findall(r"\b" + re.escape(name) + r"\s*=\s*(\d+)\b", source)
    require(len(q) == 1, f"missing/ambiguous numeric layout constant {name}")
    return int(q[0])


def coff(path):
    """Read standard x86 COFF; inspect only linked code/data, not debug strings."""
    b = path.read_bytes()
    require(len(b) >= 20, f"{path.name}: short COFF")
    machine, count, _, sym, symbols, opt, _ = struct.unpack_from("<HHIIIHH", b)
    require(machine == 0x14C and opt == 0 and 0 < count < 65535
            and 20 + count * 40 <= sym <= len(b)
            and sym + symbols * 18 + 4 <= len(b), f"{path.name}: unsupported/malformed x86 COFF")
    st = b[sym + symbols * 18:]
    require(struct.unpack_from("<I", st)[0] <= len(st), "COFF string table length")

    def cstr(i):
        require(4 <= i < len(st) and b"\0" in st[i:], "bad symbol string offset")
        return st[i:].split(b"\0", 1)[0]

    names = {}
    i = 0
    while i < symbols:
        v = b[sym + 18*i:sym + 18*(i+1)]
        raw = v[:8]
        names[i] = cstr(struct.unpack_from("<I", raw, 4)[0]) if raw[:4] == bytes(4) else raw.rstrip(b"\0")
        i += v[17] + 1
    require(i == symbols, "COFF symbol aux records")
    calls = Counter()
    data = []
    for i in range(count):
        name, _, _, size, off, reloc, _, nr, _, flags = struct.unpack_from("<8sIIIIIIHHI", b, 20 + 40*i)
        name = name.rstrip(b"\0")
        if name.startswith(b"/"):
            name = cstr(int(name[1:]))
        if name.startswith(b".debug") or name == b".chks64":
            continue
        if not flags & 0x60:
            continue
        require(off + size <= len(b) and reloc + 10*nr <= len(b), "COFF section bounds")
        if off and size:
            data.append(b[off:off+size])
        for j in range(nr):
            _, idx, _ = struct.unpack_from("<IIH", b, reloc+10*j)
            require(idx in names, "COFF relocation symbol")
            n = names[idx].decode("ascii", "replace")
            for api in CRYPTO_APIS:
                if api in n:
                    calls[api] += 1
            if any(x in n for x in ("BCrypt", "NCrypt", "CryptHashCertificate")):
                calls["unclassified-crypto"] += 1
    return data, calls


def embedded(data, digest):
    """MSVC may emit 32-byte constants or consecutive imm32 stores.
    Require all eight exact ordered dwords within one linked section.
    """
    chunks = [digest[i:i+4] for i in range(0, len(digest), 4)]
    if len(digest) != 32:
        return any(digest in section for section in data)
    pattern = re.compile(b".{0,20}?".join(re.escape(chunk) for chunk in chunks), re.S)
    return any(digest in section or pattern.search(section) for section in data)


def finance_guard(path, source):
    # Identical native scope: member 3; table body from start+4 to end+4.
    # Read_table adds CRC validation, not a weaker fallback.
    sys.path.insert(0, str(ROOT / "Rosters"))
    from db_reader import archive_layout, directory, read_table
    names = re.search(r'\bnames\s*\{\{([^{}]+)\}\}', source)
    require(names is not None, "finance table inventory missing")
    keys = re.findall(r'"([A-Z0-9]{4})"', names[1])
    require(keys == "DROS FAPL OTIS OWMI PLAY PLRS PSTA RFPL RFST SIOF".split(),
            "finance guarded table inventory changed; review native scope")
    b = path.read_bytes()
    require(16 <= len(b) <= 64*1024*1024, "finance archive length")
    _, offset, size = archive_layout(b)[1][3]
    db = b[offset:offset+size]
    require(db.startswith(b"DB\x00\x08") and struct.unpack_from("<I", db, 8)[0] == len(db),
            "finance DB magic/length")
    spans = {k: (u, v) for k, u, v in directory(db)[1]}
    h = hashlib.sha256()
    for key in keys:
        u, v = spans[key]
        read_table(db, u, v)
        h.update(db[u+4:v+4])
    return h.hexdigest()


def portrait_guard(path, source, scope):
    # Mirror the exact PortraitArchiveGuard fixed native TERF and mask spans.
    # Reject a newly revised scope until the corresponding verifier is reviewed.
    require("base+64,base+36928" in scope and "base+36960,base+37984" in scope
            and "stored!=38012" in scope and "codec!=0" in scope,
            "portrait masked range/codec policy changed; inventory review required")
    n = number(source, "Count")
    prefix_size = number(source, "PrefixBytes")
    data = number(source, "DataOffset")
    data_size = number(source, "DataBytes")
    expected_size = number(source, "ArchiveBytes")
    editable_count = number(source, "EditableCount")
    span_count = number(source, "SpanCount")
    masked_bytes = number(source, "MaskedBytes")
    bitmap = extract_array(source, "EditableBitmap", None)
    require(len(bitmap) * 8 >= n and path.stat().st_size == expected_size
            and data + data_size == expected_size and prefix_size == data + 8,
            "portrait length/bitmap/header")
    raw = bytearray(path.read_bytes())
    u16 = lambda o: struct.unpack_from("<H", raw, o)[0]
    u32 = lambda o: struct.unpack_from("<I", raw, o)[0]
    prefix = hashlib.sha256(raw[:prefix_size]).hexdigest()
    require(raw[:4] == b"TERF" and u32(4) == 16 and u16(14) == n
            and raw[16:20] == b"DIR1" and u32(20) == 21248
            and raw[21264:21268] == b"COMP" and u32(21268) == 21248
            and raw[data:data+4] == b"DATA" and u32(data+4) == data_size,
            "portrait archive native geometry")
    editable = lambda i: bool(bitmap[i >> 3] & 1 << (i & 7))
    require(not any(editable(i) for i in (0, 1, 1916)), "protected portrait slot changed")
    prior = 8
    spans = 0
    masked = 0
    for i in range(n):
        off, stored = struct.unpack_from("<II", raw, 24 + 8*i)
        codec, unpacked = struct.unpack_from("<II", raw, 21272 + 8*i)
        require(prior <= off <= data_size and 0 < stored <= data_size-off, f"portrait slot {i} span")
        prior = off+stored
        if not editable(i):
            continue
        require(codec == 0 and stored == unpacked == 38012, f"portrait slot {i} codec/geometry")
        base = data + off
        for lo, hi in ((64, 36928), (36960, 37984)):
            raw[base+lo:base+hi] = bytes(hi-lo)
            masked += hi-lo
            spans += 1
    require(prior == data_size and spans == span_count == 2*editable_count and masked == masked_bytes,
            "portrait mask extent/count")
    return prefix, hashlib.sha256(raw).hexdigest()


class Checker:
    def __init__(self, manifest, profile, game_root=None, verify_installed=False):
        self.manifest = manifest
        self.profile = profile
        self.game_root = game_root
        self.verify_installed = verify_installed
        self.results = []
        self.objects = {}
        self.assets = {}
        self.cache = {}
        self.managed = manifest.get("managed_files", {}).get(profile)
        require(isinstance(self.managed, dict) and self.managed, "manifest has no managed_files profile")
        require(isinstance(manifest.get("link_objects"), dict) and manifest["link_objects"],
                "missing exact linked-object manifest; receipt alone is insufficient")

    def record(self, status, name, detail, **fields):
        self.results.append(dict(status=status, feature=name, detail=detail, **fields))

    def check(self, feature, fn):
        try:
            fn()
        except (OSError, ValueError, KeyError, IndexError, AttributeError, TypeError, struct.error, AssertionError) as e:
            self.record("FAIL", feature, str(e) or type(e).__name__)

    def digest(self, p):
        key = str(p)
        if key not in self.cache:
            self.cache[key] = file_sha(p)
        return self.cache[key]

    def verify(self):
        names = set()
        bad = Counter()
        for target, values in self.managed.items():
            def inspect_target():
                rel = asset_rel(target)
                require(rel == target, f"noncanonical managed path {target}")
                require(rel.casefold() not in names, f"duplicate managed path {rel}")
                names.add(rel.casefold())
                p = project_path(values["path"])
                expected = sha_string(values["sha256"])
                actual = self.digest(p)
                self.assets[rel] = p  # still inspect functional guard even if receipt is stale
                require(actual == expected, f"managed source SHA mismatch: {rel}: expected {expected}, actual {actual}")
                if self.verify_installed:
                    require(self.game_root is not None, "--verify-installed requires --game-root")
                    installed = project_path((self.game_root / rel).resolve())
                    require(self.digest(installed) == expected, f"installed asset mismatch: {rel}")
            old_count = len(self.results)
            self.check("managed-file receipt", inspect_target)
            if len(self.results) != old_count:
                bad["managed"] += 1
        if not bad["managed"]:
            self.record("PASS", "managed-file receipt", f"{len(self.managed)} exact {self.profile} source hashes" +
                        (" and installed hashes" if self.verify_installed else ""))
        for f, expected in self.manifest["link_objects"].items():
            def inspect_obj():
                p = project_path(f)
                name = p.name
                require(name not in self.objects, f"duplicate linked object basename {name}")
                require(self.digest(p) == sha_string(expected), f"linked object SHA mismatch: {name}")
                data, calls = coff(p)
                self.objects[name] = (p, data, calls)
                if calls or name in SHA_CALLS:
                    require(name in SHA_CALLS, f"unclassified crypto-bearing object {name}: {dict(calls)}")
                    want = dict(zip(CRYPTO_APIS, SHA_CALLS[name]))
                    require(dict(calls) == want,
                            f"{name} crypto relocation census changed: {dict(calls)} vs {want}; review all guards")
            old_count = len(self.results)
            self.check("linked-object provenance", inspect_obj)
            if len(self.results) != old_count:
                bad["objects"] += 1
        if not bad["objects"]:
            self.record("PASS", "linked-object provenance", f"{len(self.objects)} object hashes and 5 known x86 crypto censuses verified")
        missing = set(SHA_CALLS) - set(self.objects)
        if missing:
            self.record("FAIL", "guard inventory", f"required full-runtime objects absent: {sorted(missing)}")
        def dll():
            require(self.digest(self.assets["MaddenMods.dll"]) == sha_string(self.manifest["candidate_dll_sha256"]),
                    "candidate runtime digest differs from managed runtime")
        self.check("paired runtime", dll)

    def source(self, obj, filename, fallback=None):
        p = self.objects[obj][0].parent / filename
        if not p.is_file() and fallback:
            p = ROOT / fallback
        return project_path(p.resolve())

    def asset(self, target):
        rel = asset_rel(target)
        if rel in self.assets:
            return self.assets[rel], "manifest"
        require(self.game_root is not None, f"{rel}: unmanaged dependency; supply explicit --game-root")
        return project_path((self.game_root / rel).resolve()), "explicit unmanaged fallback"

    def embedded(self, obj, digest):
        require(embedded(self.objects[obj][1], digest), f"{obj}: expected digest absent from compiled code/data ({digest.hex()}); rebuild or review source/object binding")

    def exact(self, feature, obj, target, digests, source, size=None):
        p, via = self.asset(target)
        for d in digests:
            self.embedded(obj, d)
        expected = [d.hex() for d in digests]
        actual = self.digest(p)
        ok = actual in expected and (size is None or p.stat().st_size == size)
        self.record("PASS" if ok else "FAIL", feature, f"{target}: {'exact compatible' if ok else 'guard would reject asset'} ({via})",
                    object=obj, source=str(source.relative_to(ROOT)), target=target,
                    expected=expected, actual=actual, expected_size=size, actual_size=p.stat().st_size)

    def known_guards(self):
        def app_finance():
            obj = "GameVersion.obj"
            src = self.source(obj, "GameVersion.cpp", "Gameplay/Runtime/GameVersion.cpp")
            body = src.read_text(encoding="utf8")
            require("mainapp.exe" in extract_body(body, "IsGameExecutable") and "DB_TEMPLATES.dat" in extract_body(body, "HasFinanceTemplate"), "executable/finance asset scope changed")
            self.exact("native executable version", obj, "mainapp.exe", [extract_array(body, "expected")], src)
            f = read_include(src, "FinanceTemplateGuard.h")
            text = f.read_text(encoding="utf8")
            d = extract_array(text, "expected")
            self.embedded(obj, d)
            p, via = self.asset("data0/DB_TEMPLATES.dat")
            actual = finance_guard(p, text)
            self.record("PASS" if actual == d.hex() else "FAIL", "finance template (10 scoped tables)",
                        f"DB_TEMPLATES.dat: {'compatible' if actual == d.hex() else 'guard would reject table bodies'} ({via})",
                        object=obj, source=str(f.relative_to(ROOT)), target="data0/DB_TEMPLATES.dat", expected=[d.hex()], actual=actual)

        def pool():
            obj = "NoFullbackDraft.obj"
            src = self.source(obj, "NoFullbackDraft.cpp")
            f = read_include(src, "ProspectPoolTrial.inl")
            body = extract_body(f.read_text(encoding="utf8"), "Install")
            calls = re.findall(r'\bPin\(L"([^"]+)",\s*(\w+)\)', body)
            require(len(calls) == 2 and {asset_rel(t) for t, _ in calls} == {"data0/DB_TEMPLATES.dat", "data0/StreamedData.db"},
                    "prospect pool asset inventory changed")
            for t, d in calls:
                self.exact("300-prospect draft generation", obj, asset_rel(t), [extract_array(body, d)], f)

        def history():
            obj = "FranchiseHistory.obj"
            src = self.source(obj, "FranchiseHistory.cpp")
            f = read_include(src, "SuperBowlHistoryGuard.h")
            text = f.read_text(encoding="utf8")
            calls = re.findall(r'\bMatchesFile\(L"([^"]+)",\s*(\w+)(?:,\s*(\w+))?\)', extract_body(text, "Install"))
            require(len(calls) == 3 and {asset_rel(t) for t, _, _ in calls} ==
                    {"data0/DB_TEMPLATES.dat", "data0/UIS_LIB_SUPERBOWL_LOGOS.dat", "data0/UIS_LIB_TEAM_LOGOS.dat"},
                    "history asset inventory changed")
            for t, a, b in calls:
                self.exact("historical Super Bowl selector", obj, asset_rel(t),
                           [extract_array(text, n) for n in (a, b) if n], f)

        def mapped():
            obj = "MappedEditPreview.obj"
            src = self.source(obj, "MappedEditPreview.cpp")
            body = src.read_text(encoding="utf8")
            scene = extract_body(body, "VerifiedNativeSceneArchive")
            size = re.search(r"size\.QuadPart\s*==\s*(\d+)", scene)
            require(size and 'UIS_GRP_ALL.dat' in scene, "native scene guard scope changed")
            self.exact("native scene loader", obj, "data0/UIS_GRP_ALL.dat", [extract_array(scene, "expected")], src, int(size[1]))
            portrait_body = extract_body(body, "VerifiedPortraitArchive")
            require("UIS_LIB_PLAYER_PORT.dat" in portrait_body and "VerifyMaskedArchive" in portrait_body, "portrait asset scope changed")
            f = read_include(src, "PortraitBound.h")
            guard = read_include(src, "PortraitArchiveGuard.h")
            text = f.read_text(encoding="utf8")
            prefix = extract_array(text, "PrefixHash")
            masked = extract_array(text, "MaskedHash")
            bitmap = extract_array(text, "EditableBitmap", None)
            for digest in (prefix, masked, bitmap):
                self.embedded(obj, digest)
            p, via = self.asset("data0/UIS_LIB_PLAYER_PORT.dat")
            actual = portrait_guard(p, text, guard.read_text(encoding="utf8"))
            expected = (prefix.hex(), masked.hex())
            self.record("PASS" if actual == expected else "FAIL", "portrait native bound (masked archive)",
                        f"fixed geometry and immutable prefix/payload ({via})", object=obj, source=str(f.relative_to(ROOT)),
                        target="data0/UIS_LIB_PLAYER_PORT.dat", expected=expected, actual=actual)
            meta = self.manifest.get("native_portrait_full_hash_guard")
            if isinstance(meta, dict) and meta.get("sha256"):
                full = bytes.fromhex(sha_string(meta["sha256"]))
                if not embedded(self.objects[obj][1], full):
                    self.record("WARN", "manifest metadata",
                                "portrait full-hash description is stale: actual guard is masked; receipt SHA remains verified")

        def display():
            obj = "MaddenDisplay.obj"
            src = self.source(obj, "MaddenDisplay.cpp")
            f = read_include(src, "ButtonTrialRuntime.h")
            body = extract_body(f.read_text(encoding="utf8"), "ArchivesExact")
            calls = re.findall(r'\bArchiveExact\(L"([^"]+)",\s*(\d+),\s*(\w+)\)', body)
            require(len(calls) == 2 and {asset_rel(t) for t, _, _ in calls} ==
                    {"data0/UIS_GRP_ALL.dat", "data0/UIS_GRP_POPUPS.dat"},
                    "button archive guard inventory changed")
            for t, size, d in calls:
                self.exact("native button scene palette", obj, asset_rel(t), [extract_array(body, d)], f, int(size))

        for label, fn in (("executable/finance inventory", app_finance), ("draft pool inventory", pool),
                          ("Super Bowl inventory", history), ("native UI/portrait inventory", mapped),
                          ("button palette inventory", display)):
            self.check(label, fn)
        self.record("UNPROVEN", "runtime-only guards", FULL_PROFILE_LIMITATION)

    def receipt(self, manifest_path):
        # The existing install receipt remains authoritative; compare its actual
        # file set, rather than replacing it with our guard inventory.
        name = "Test Build.json" if self.profile == "normal" else "Remote Test Build.json"
        p = project_path(manifest_path.parent / name)
        receipt = json.loads(p.read_text(encoding="utf-8-sig"))
        require(receipt.get("profile") == "Full" and receipt.get("recordKind") == "installation",
                "expected full installation receipt")
        entries = receipt["files"]
        exact = {asset_rel(v["path"]): sha_string(v["sha256"]) for v in entries}
        require(len(exact) == len(entries), "duplicate receipt file")
        expected = {k: sha_string(v["sha256"]) for k, v in self.managed.items()}
        require(exact == expected, "candidate installation receipt and managed manifest differ")
        if self.verify_installed:
            actual = project_path(self.game_root / "madden05-build.json")
            require(self.digest(actual) == self.digest(p), "installed receipt differs from exact paired profile")
        self.record("PASS", "installation receipt", f"{name}: exact existing {len(exact)}-file plan" +
                    (" and installed receipt" if self.verify_installed else ""))

    def startup(self, log, require_owner_cash=False):
        # Exact component matches, not substring search for HOLD/FAIL.
        lines = log.read_text(encoding="utf8", errors="replace").splitlines()
        require(self.verify_installed, "startup evidence requires --verify-installed against the same profile")
        for feature, good, bad in (
            ("native executable version", r"\[Gameplay\] Executable hash / game build: PASS - US Patch 6", r"\[Gameplay\] Executable hash / game build: (?!PASS)"),
            ("300-prospect draft generation", r"\[prospect-pool\] ACTIVE: exact 300-prospect", r"\[prospect-pool\] HOLD:"),
            ("specialist draft", r"\[specialist-draft\] ACTIVE:", r"\[specialist-draft\] HOLD exact stock signature"),
            ("historical Super Bowl selector", r"\[super-bowl-history\] Super Bowl I-LX: exact paired", r"\[super-bowl-history\] Super Bowl historical selector not verified"),
            ("portrait native bound", r"\[portrait-bound\] compatible masked archive .* guarded detour active", r"\[portrait-bound\] .*?(?:HOLD|mismatch|failed|not compatible)"),
            ("native button scene palette", r"\[Display\] ModernButton: route-bound untextured native renderer hook active", r"\[Display\] ModernButton: (?:exact scene archive mismatch|native signature mismatch)"),
        ):
            self.record("PASS" if any(re.search(good,l)for l in lines) and not any(re.search(bad,l,re.I)for l in lines) else "FAIL",
                        "startup: "+feature, "matching component-specific activation required; supplied log must be from this launch")
        owner = [line for line in lines if re.search(r'\[Gameplay\] owner-cash-trial:',line)]
        ready = bool(owner and re.search(r'owner-cash-trial: ACTIVE',owner[-1]))
        self.record("PASS" if ready else "FAIL" if require_owner_cash else "WARN", "startup: owner-cash-trial (non-asset diagnostic)",
                    owner[-1] if owner else "no status in supplied log; not an asset SHA guard")
        self.record("UNPROVEN", "startup log provenance", "Installed files were checked; this log has no cryptographic runtime binding. Caller must supply the just-completed launch log.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--profile", choices=["normal", "remote"], default="normal")
    parser.add_argument("--game-root", type=Path, help="explicit root for unmanaged dependencies (mainapp.exe and POPUPS)")
    parser.add_argument("--verify-installed", action="store_true", help="also require exact managed hashes at game root")
    parser.add_argument("--startup-log", type=Path, help="optional freshly captured exact-launch log; requires --verify-installed")
    parser.add_argument("--require-owner-cash", action="store_true", help="make owner-cash startup failure a separate required gate")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        path = project_path(args.manifest.resolve())
        manifest = json.loads(path.read_text(encoding="utf-8-sig"))
        gr = args.game_root.resolve(strict=True) if args.game_root else None
        if gr:
            require(gr.is_dir() and gr.is_relative_to(PROJECT.resolve()), "game root must be under project")
        require(not args.verify_installed or gr, "--verify-installed requires --game-root")
        require(not args.startup_log or args.verify_installed, "--startup-log requires --verify-installed")
        require(not args.require_owner_cash or args.startup_log, "--require-owner-cash requires --startup-log")
        c = Checker(manifest, args.profile, gr, args.verify_installed)
        c.verify()
        c.check("installation receipt", lambda: c.receipt(path))
        c.known_guards()
        if args.startup_log:
            c.check("startup log", lambda: c.startup(project_path(args.startup_log.resolve()), args.require_owner_cash))
        rows = c.results
    except (ValueError, OSError, KeyError, TypeError, struct.error) as e:
        rows = [dict(status="FAIL", feature="preflight", detail=str(e))]
    ok = not any(r["status"] == "FAIL" for r in rows)
    summary = dict(result="PASS" if ok else "FAIL", checks=rows)
    if args.json:
        print(json.dumps(summary, indent=2))
    else:
        for r in rows:
            print(f'{r["status"]}: {r["feature"]}: {r["detail"]}')
            if r["status"] == "FAIL" and "expected" in r:
                print(f'  expected {r["expected"]}; actual {r["actual"]}; object {r.get("object")}')
        print(f'{summary["result"]}: {sum(r["status"]=="FAIL" for r in rows)} required mismatches.')
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())


