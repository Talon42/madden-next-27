"""Build and resolve hash-pinned installer archive deltas without touching the game."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path, PurePosixPath
import re
import stat
import struct
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
STOCK = {
    "data0/DB_TEMPLATES.dat": "14506eb0c7d200a49bfbed9e773a63e31f0fac72a9fd2b6ba2fc5214ee63c2ae",
    "data0/DB_TEAMS.dat": "ce550fb2c3eacedae235dafb1c5c605d6dedb455f1daa518c7a4f2e6bbe5b639",
    "data0/StreamedData.db": "d6eecc2db3f63626d51679e0e91d4df9c9bccbb159932262e9a964222b3f02ae",
}
CTRL = "ae5ec7707efd3580fd31768ea3118bec7ba6a64426ab1d9916dcf659b628a2f0"
def need(ok, msg):
    if not ok:
        raise ValueError(msg)

def read(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))

def write(p, data):
    p.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

def digest(data):
    return hashlib.sha256(data).hexdigest()

def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

def hash_pin(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None

def under(base, relative):
    need(isinstance(relative, str) and relative == str(PurePosixPath(relative)), f"Noncanonical path: {relative}")
    parts = relative.split("/")
    need(all(p and p not in {".", ".."} and not any(c in p for c in "\\:") for p in parts), f"Invalid path: {relative}")
    p = base
    for part in parts:
        p = p / part
        if p.exists():
            need(not (p.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT), f"Linked path: {p}")
    return p

def pinned(p, expected):
    raw = p.read_bytes()
    need(hash_pin(expected) and digest(raw) == expected, f"Restage or restore the verified file: {p}")
    return raw

def verify_delta(original, delta, expected):
    magic, size, count = struct.unpack_from("<8sQI", delta)
    need(magic == b"M05DLTA1" and size == len(expected), "Invalid database delta header")
    cursor, decoded = 20, bytearray()
    for _ in range(count):
        tag, length = struct.unpack_from("<BQ", delta, cursor)
        cursor += 9
        need(length > 0 and len(decoded) + length <= size, "Invalid database delta run")
        if tag == 0:
            offset, = struct.unpack_from("<Q", delta, cursor)
            cursor += 8
            need(offset + length <= len(original), "Database delta copied beyond baseline")
            decoded.extend(original[offset:offset+length])
        elif tag == 1:
            need(cursor + length <= len(delta), "Truncated database delta literal")
            decoded.extend(delta[cursor:cursor+length])
            cursor += length
        else:
            raise ValueError("Unknown database delta operation")
    need(cursor == len(delta) and decoded == expected, "Database delta failed independent readback")

def validate_controller_member(controller, after):
    """Keep the exact controller member, allowing only verified PLAB labels.
    Rebuild its expected bytes using the native table codec rather than
    excluding any opaque range from the controller guard.
    """
    import csv
    from io import StringIO
    sys.path.insert(0, str(REPO/"Database"/"Tools"))
    from table_codec import read as read_table, export_csv, import_csv
    from build_roster import member
    stock = read_table(controller, 4, "PLAB")
    candidate = read_table(after, 4, "PLAB")
    need(candidate == read_table(after, 9, "PLAB"), "Named playbook banks disagree")
    need(len(stock.rows) == len(candidate.rows) == 44 and stock.columns == candidate.columns,
         "Unexpected named playbook bank layout")
    records = list(csv.DictReader(StringIO(export_csv(controller, 4, "PLAB"))))
    for index, (old, new) in enumerate(zip(stock.rows, candidate.rows)):
        need(all(old[k] == new[k] for k in old if k != "BNAM"), "Playbook assignment/order changed")
        if old["BNAM"] != new["BNAM"]:
            name = new["BNAM"]
            need(old["BOFF"] == 1 and 0 <= old["BGID"] < 32 and name.isascii() and
                 0 < len(name) <= 20 and "\0" not in name, "Invalid team playbook name change")
            records[index]["BNAM"] = name
    out = StringIO(newline="")
    writer = csv.DictWriter(out, fieldnames=records[0].keys(), lineterminator="\r\n")
    writer.writeheader()
    writer.writerows(records)
    expected, _ = import_csv(controller, 4, "PLAB", out.getvalue())
    need(member(after, 4) == member(expected, 4),
         "Staged database lost the current Controller Config member 4; stop before packaging")


def make_payload(out, receipt):
    seed = read(receipt)
    need(seed["schema"] == 1 and set(seed["files"]) == set(STOCK), "Invalid Database archive receipt")
    need(seed["csvs"] and all(hash_pin(h) for h in seed["csvs"].values()), "Invalid Database CSV receipt")
    encoder = load(HERE/"Tools"/"Make-BinaryDelta.py", "madden_delta")
    labels = load(REPO/"Controller Config"/"Tools"/"Make-PlayCallLabels.py", "madden_labels")
    sys.path.insert(0, str(REPO/"Rosters"))
    from build_roster import member
    archives = {}
    for target, baseline_hash in STOCK.items():
        before = pinned(under(REPO/"Borderless Window"/"Game", target), baseline_hash)
        after = pinned(under(out, target), seed["files"][target]["sha256"])
        if target.endswith("DB_TEMPLATES.dat"):
            sys.path.insert(0, str(REPO/"Database"/"Tools"))
            from template_capacity import award_slots, CAPACITY
            need(award_slots(after) == CAPACITY, "Expected enlarged AWPL; rerun Database staging")
            controller = labels.build(before, physical_xidi=True)
            need(digest(controller) == CTRL, "Stock controller reconstruction changed")
            validate_controller_member(controller, after)
        asset = PurePosixPath(target).name + ".bdelta"
        payload = under(out, asset)
        with payload.open("xb") as f:
            encoder.encode(before, after, f)
        encoded = payload.read_bytes()
        verify_delta(before, encoded, after)
        archives[target] = dict(asset=asset, expectedSha256=baseline_hash, resultSha256=digest(after),
                                assetSha256=digest(encoded))
    final = dict(schemaVersion=1, tables=seed["csvs"], archives=archives, awplCapacity=CAPACITY)
    finance = seed.get("finance")
    if finance is not None:
        need(set(finance) == {"templateSha256","gameplaySha256"} and
             all(hash_pin(h) for h in finance.values()), "Invalid finance pair")
        need(finance["templateSha256"] == archives["data0/DB_TEMPLATES.dat"]["resultSha256"],
             "Finance runtime requires the paired template")
        pinned(under(out, "Gameplay.Finance.dll"), finance["gameplaySha256"])
        final["finance"] = finance
    temporary = receipt.with_name("receipt.converting.json")
    write(temporary, final)
    temporary.replace(receipt)

def retained_package(path):
    need(not (path.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT), f"Linked manifest: {path}")
    return read(path)

def compose_controller_art(mods, package):
    from controller_art import CATALOG_BASELINE
    need("controller-config" in mods,"Controller artwork requires the approved Controller Config package")
    folder,manifest,copies=mods["controller-config"]
    _,art,art_bytes=package
    art_assets={a["id"]:a for a in art["assets"]}
    owner_assets={a["id"]:a for a in manifest["assets"]}
    for change in art["operations"]:
        key=change["target"]
        prior=[o for o in manifest["operations"] if o.get("target")==key]
        need(key in CATALOG_BASELINE and len(prior)==1,f"Unrecognized controller artwork target: {key}")
        expected=CATALOG_BASELINE[key]
        op=prior[0]
        need((op["type"],op["expectedSha256"],op["resultSha256"])==expected,
             f"Controller archive has a different approved baseline: {key}")
        need((change["type"],change["expectedSha256"])==expected[:2],f"Invalid controller artwork operation: {key}")
        old=owner_assets[op["asset"]]
        source=art_assets[change["asset"]]
        need(sum(o.get("asset")==old["id"] for o in manifest["operations"])==1,
             f"Controller artwork asset is shared: {old['id']}")
        copies[old["path"]]=art_bytes[source["path"]]
        old["sha256"]=source["sha256"]
        op["resultSha256"]=change["resultSha256"]
    major,minor,_=map(int,manifest["version"].split("."))
    revision=int(art["version"].rsplit(".",1)[1])
    manifest["version"]=f"{major}.{minor+1}.{revision}"
    mods["controller-config"]=(folder,manifest,copies)


def configure_gameplay_ini(gameplay, copies, runtime, combined):
    """Keep legacy INI only for runtimes that actually require it."""
    config, = [o for o in gameplay["operations"] if o["target"].casefold() == "gameplay.ini"]
    if "Compiled gameplay rules; no INI required".encode("utf-16le") in runtime:
        asset, = [a for a in gameplay["assets"] if a["id"] == config["asset"]]
        need(not any(o is not config and o.get("asset") == asset["id"] for o in gameplay["operations"]),
             "Gameplay settings asset unexpectedly shared")
        gameplay["operations"].remove(config)
        gameplay["assets"].remove(asset)
        del copies[asset["path"]]
        gameplay["version"] = "1.8.2" if combined else "1.7.7"
    elif combined:
        config["target"] = "MaddenMods.ini"


def resolve(catalog, stage, csv_root, dest, artwork_root=None):
    receipt = read(under(stage, "receipt.json"))
    need(receipt["schemaVersion"] == 1 and set(receipt["archives"]) == set(STOCK), "Invalid Database installer receipt")
    sys.path.insert(0, str(REPO/"Database"/"Tools"))
    from template_capacity import award_slots, CAPACITY
    need(receipt.get("awplCapacity") == CAPACITY, "AWPL stage missing or stale; rerun Database staging")
    templates = "data0/DB_TEMPLATES.dat"
    decoded = pinned(under(stage, templates), receipt["archives"][templates]["resultSha256"])
    need(award_slots(decoded) == CAPACITY, "Staged AWPL capacity does not match its receipt")
    finance = receipt.get("finance")
    runtime = None
    if finance is not None:
        need(set(finance) == {"templateSha256","gameplaySha256"} and
             all(hash_pin(h) for h in finance.values()) and finance["templateSha256"] == digest(decoded),
             "Invalid finance template/runtime pair; restage Database")
        runtime = pinned(under(stage, "Gameplay.Finance.dll"), finance["gameplaySha256"])
    tables = receipt["tables"]
    need(bool(tables), "No staged Database tables; run _Stage Installer.cmd")
    actual_csvs = {p.name for p in csv_root.glob("*.csv") if p.is_file()}
    need(actual_csvs == set(tables), "Database CSV list changed; run _Stage Installer.cmd again")
    for name, h in tables.items():
        pinned(under(csv_root, name), h)
    assets = []
    operations = []
    payloads = {}
    old = {k.casefold(): v for k, v in STOCK.items()}
    for i, (target, a) in enumerate(sorted(receipt["archives"].items())):
        need(a["expectedSha256"] == STOCK[target] and hash_pin(a["resultSha256"]), f"Invalid baseline or output pin: {target}")
        asset = f"database-delta-{i}"
        name = f"Local/Assets/{asset}.bdelta"
        payloads[name] = pinned(under(stage, a["asset"]), a["assetSha256"])
        assets.append(dict(id=asset, path=name, sha256=a["assetSha256"]))
        operations.append(dict(type="binaryDelta", target=target, asset=asset, expectedSha256=STOCK[target],
                               resultSha256=a["resultSha256"]))
    mods = {}
    has_known_owner = False
    franchise_versions = None
    replaced_targets = {}
    for folder in sorted(catalog.iterdir()):
        if not folder.is_dir() or not (folder/"mod.json").is_file():
            continue
        manifest = retained_package(under(catalog, folder.name + "/mod.json"))
        mid = manifest["id"]
        need(mid not in mods and mid != "database-tables", f"Duplicate database package or mod ID: {mid}")
        kept = []
        removed = set()
        for op in manifest["operations"]:
            key = op.get("target", "").replace("\\", "/").casefold()
            if key not in old:
                kept.append(op)
                continue
            need(mid in {"controller-config", "franchise-2026"} and op["type"] in {"binaryDelta", "replaceFile"}
                 and op["expectedSha256"].lower() == old[key], f"Unexpected owner or write chain for {key}: {mid}")
            if mid == "controller-config":
                need(key == "data0/db_templates.dat" and op["resultSha256"].lower() == CTRL,
                     "Unrecognized Controller Config archive operation; restage after reconciling its table bytes")
            need(key not in replaced_targets, f"Multiple existing owners for {key}: {replaced_targets.get(key)} and {mid}")
            replaced_targets[key] = mid
            removed.add(op["asset"])
        need(len(removed) == len(manifest["operations"])-len(kept), f"Repeated database writes: {mid}")
        kept_ids = {o.get("asset") for o in kept}
        manifest["assets"] = [a for a in manifest.get("assets", []) if a["id"] not in removed or a["id"] in kept_ids]
        copies = {a["path"]: pinned(under(folder, a["path"]), a["sha256"].lower()) for a in manifest["assets"]}
        manifest["operations"] = kept
        if mid == "franchise-2026":
            has_known_owner = True
            major, minor, revision = map(int, manifest["version"].split("."))
            version = f"{major}.{minor}.{revision + 1}"
            franchise_versions = (manifest["version"], version)
            manifest["version"] = version
            need(not ({a["id"] for a in manifest["assets"]} & {a["id"] for a in assets}), "Database asset ID collision")
            manifest["assets"].extend(assets)
            manifest["operations"].extend(operations)
            copies.update(payloads)
        need(manifest["operations"], f"Cannot preserve an empty package: {mid}")
        mods[mid] = (folder.name, manifest, copies)
    if not has_known_owner:
        mods["database-tables"] = ("DatabaseTables", dict(schemaVersion=1, id="database-tables",
              name="Madden database tables", version="1.0.1", category="Standard", assets=assets,
              operations=operations, dependencies=[], conflicts=[]), payloads)
    if franchise_versions and "controller-config" in mods:
        prior, updated = franchise_versions
        # The paired controller archive member was verified at stage time.
        # Preserve its exact dependency on the combined Franchise payload.
        for dependency in mods["controller-config"][1].get("dependencies", []):
            if dependency["id"] == "franchise-2026" and dependency["version"] == f"={prior}":
                dependency["version"] = f"={updated}"
    if finance is not None:
        need("gameplay-kickoff" in mods and "franchise-2026" in mods,
             "Finance requires the Gameplay and Franchise packages")
        _, gameplay, gameplay_copies = mods["gameplay-kickoff"]
        need(gameplay["version"] == "1.7.0","Rebase the finance pair onto the current Gameplay package")
        target, = [o for o in gameplay["operations"] if o["target"].casefold() == "gameplay.dll"]
        asset, = [a for a in gameplay["assets"] if a["id"] == target["asset"]]
        need(target["type"] == "addFile" and target["resultSha256"] == asset["sha256"],
             "Unexpected Gameplay.dll ownership")
        old = gameplay["version"]
        # Only elect the installer-composed bundle when the pinned Gameplay
        # binary can read it; preserved catalogs must keep their old markers.
        bundled = "MaddenMods.NEXT".encode("utf-16le") in runtime
        unified = all(s.encode("utf-16le") in runtime for s in ("team-rating-trial", "franchise-edit-player"))
        modern_tendencies = "franchise-tendency".encode("utf-16le") in runtime
        player_stats_year = b"player stats card year legacy=" in runtime
        career_grid_year = b"player career grid base year legacy=" in runtime
        player_awards = "Owner Mode history and Player Information historical awards enabled".encode("utf-16le") in runtime
        billions_display = "Owner annual cash arithmetic and shared finance display use wide dollars and billions".encode("utf-16le") in runtime
        gameplay["version"] = ("1.7.6" if bundled and unified and modern_tendencies and player_stats_year and career_grid_year and player_awards and billions_display
                               else "1.7.5" if bundled and unified and modern_tendencies and player_stats_year and career_grid_year and player_awards
                               else "1.7.4" if bundled and unified and modern_tendencies and player_stats_year
                               else "1.7.3" if bundled and unified else ("1.7.2" if bundled else "1.7.1"))
        combined = b"MaddenModsLaunchV1\0" in runtime
        if combined:
            need(gameplay["version"] == "1.7.6", "Combined runtime lacks staged release features")
            need("borderless-window" in mods, "Combined runtime requires display package")
            _, display, display_copies = mods["borderless-window"]
            need(display["version"] == "1.4.0", "Unexpected combined display baseline")
            display_op, = [o for o in display["operations"] if o["target"].casefold() == "d3d9.dll"]
            display_asset, = [a for a in display["assets"] if a["id"] == display_op["asset"]]
            need(display_op["type"] == "addFile" and display_op["resultSha256"] == display_asset["sha256"],
                 "Unexpected D3D9 proxy ownership")
            del display_copies[display_asset["path"]]
            display_asset["path"] = "Local/Assets/MaddenMods.dll"
            display_asset["sha256"] = display_op["resultSha256"] = finance["gameplaySha256"]
            display_op["target"] = "MaddenMods.dll"
            display_copies[display_asset["path"]] = runtime
            unified_log = "see unified mod log".encode("utf-16le") in runtime
            display["version"] = "1.4.2" if unified_log else "1.4.1"
            gameplay["operations"].remove(target)
            gameplay["assets"].remove(asset)
            del gameplay_copies[asset["path"]]
            gameplay["version"] = "1.8.1" if unified_log else "1.8.0"
        else:
            asset["sha256"] = target["resultSha256"] = finance["gameplaySha256"]
            gameplay_copies[asset["path"]] = runtime
        configure_gameplay_ini(gameplay, gameplay_copies, runtime, combined)
        for _, manifest, _ in mods.values():
            for dependency in manifest.get("dependencies", []):
                if dependency["id"] == "gameplay-kickoff" and dependency["version"] == f"={old}":
                    dependency["version"] = "=" + gameplay["version"]
    artwork = artwork_root if artwork_root is not None else REPO / "Artwork"
    resolver = REPO / "Artwork" / "_Tools" / "artwork_pipeline.py"
    if resolver.is_file():
        sys.path.insert(0, str(resolver.parent))
        from artwork_pipeline import catalog_packages
        # Derive dependency evidence only from the final resolved catalog operations,
        # never from loose live files or an earlier runtime manifest. The install
        # receipt is reserved/generated after applying the verified final plan.
        required={"data0/db_templates.dat","data0/db_teams.dat","data0/streameddata.db","maddenmods.dll"}
        resolved={};owners={};runtime_owner={}
        for mid,(_,manifest,_) in mods.items():
            for op in manifest["operations"]:
                for write_op in op.get("targets",[]) if op["type"]=="script" else [op]:
                    key=write_op["target"].replace("\\","/").casefold()
                    if key in required:
                        need(key not in resolved,f"Ambiguous portrait prerequisite: {key}")
                        resolved[key]=write_op.get("resultSha256")
                        owners[mid]=manifest["version"]
                        if key=="maddenmods.dll":
                            runtime_owner[mid]=manifest["version"]
        prerequisites={
            "database":{"data0/DB_TEMPLATES.dat":resolved.get("data0/db_templates.dat"),
                        "data0/DB_TEAMS.dat":resolved.get("data0/db_teams.dat")},
            "fullDatabase":{"data0/DB_TEMPLATES.dat":resolved.get("data0/db_templates.dat"),
                            "data0/DB_TEAMS.dat":resolved.get("data0/db_teams.dat"),
                            "data0/StreamedData.db":resolved.get("data0/streameddata.db")},
            "runtimeSha256":resolved.get("maddenmods.dll"),
            "runtimeOwner":runtime_owner,
            "owners":owners}
        incoming = catalog_packages(artwork,prerequisites)
        claimed = {}
        for mid, (_, manifest, _) in mods.items():
            for op in manifest["operations"]:
                writes = op.get("targets", []) if op["type"] == "script" else [op]
                for write_op in writes:
                    claimed[write_op["target"].replace("\\", "/").casefold()] = mid
        if "controller-artwork" in incoming:
            package=incoming.pop("controller-artwork")
            for op in package[1]["operations"]:
                need(claimed.get(op["target"].casefold())=="controller-config",
                     f"Controller artwork target has another writer: {op['target']}")
            compose_controller_art(mods,package)
        for mid,(folder,manifest,assets) in incoming.items():
            need(mid not in mods,f"Artwork package already exists: {mid}")
            for op in manifest["operations"]:
                key=op["target"].casefold()
                need(key not in claimed,f"Artwork archive conflict: {mid} and {claimed.get(key)} both write {op['target']}")
                claimed[key]=mid
            mods[mid]=(folder,manifest,assets)
    need(len({x[0].casefold() for x in mods.values()}) == len(mods), "Catalog folder collision")
    dest.mkdir(parents=True, exist_ok=False)
    for folder, manifest, copies in mods.values():
        target = dest / folder
        target.mkdir()
        for name, content in copies.items():
            out = under(target, name)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(content)
        write(target/"mod.json", manifest)
    print(f"Resolved {len(mods)} packages and {len(operations)} single-owner database archives")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--receipt", type=Path)
    parser.add_argument("--catalog", type=Path)
    parser.add_argument("--stage", type=Path)
    parser.add_argument("--csv-root", type=Path)
    a = parser.parse_args()
    if a.receipt and not any((a.catalog, a.stage, a.csv_root)):
        make_payload(a.output, a.receipt)
    elif not a.receipt and all((a.catalog, a.stage, a.csv_root)):
        resolve(a.catalog, a.stage, a.csv_root, a.output)
    else:
        parser.error("Specify --receipt for staging or --catalog, --stage and --csv-root for resolving")
if __name__ == "__main__":
    main()
