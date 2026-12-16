"""Stage the production depth-chart or startup-video runtime in an approved catalog."""
import argparse
import hashlib
import json
import shutil
from pathlib import Path, PurePosixPath

def digest(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def read(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))

def write(p, obj):
    p.write_text(json.dumps(obj, indent=2) + "\n", encoding="utf-8")

def asset_path(root, value):
    parts = PurePosixPath(value)
    if not parts.parts or parts.is_absolute() or any(p in (".", "..") or ":" in p or "\\" in p for p in parts.parts):
        raise ValueError(f"Unsafe manifest path: {value}")
    return root.joinpath(*parts.parts)

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source", type=Path, required=True)
    ap.add_argument("--dll", type=Path, required=True)
    ap.add_argument("--dest", type=Path, required=True)
    ap.add_argument("--startup-videos", action="store_true", help="stage both startup skips on the verified 1.2.2.0 catalog")
    args = ap.parse_args()
    expected = {"borderless-window": "1.2.7", "gameplay-kickoff": "1.4.0",
                "franchise-2026": "1.1.1", "controller-config": "1.3.0"}
    if args.startup_videos:
        expected.update({"gameplay-kickoff": "1.5.0", "franchise-2026": "1.1.2", "controller-config": "1.3.1"})
    receipt = read(args.source / "assembly-receipt.json")
    if receipt["modVersions"] != expected or receipt["externalMemoryWrites"]:
        raise ValueError("Unexpected base catalog")
    dll = args.dll.read_bytes()
    if (not dll.startswith(b"MZ") or b"MaddenGameplayTickV1" not in dll or
            "franchise-depth-chart".encode("utf-16le") not in dll or
            any(s.encode("utf-16le") in dll for s in
                ("RosterWeekTrace.log", "Gameplay.roster-trace-original.dll"))):
        raise ValueError("Expected production gameplay DLL, not a trace wrapper")
    marker_name = "SkipStartupVideos.enabled"
    has_startup = "startup-videos".encode("utf-16le") in dll and marker_name.encode("utf-16le") in dll
    if has_startup != args.startup_videos:
        raise ValueError("The requested catalog and startup-video module do not match")
    entries, owners = {}, {}
    for path in sorted(args.source.glob("*/mod.json")):
        m = read(path)
        mod_id = m["id"]
        if mod_id in entries or m["version"] != expected.get(mod_id):
            raise ValueError(f"Unexpected mod or version: {mod_id}")
        entries[mod_id] = (path, m)
        for a in m["assets"]:
            if digest(asset_path(path.parent, a["path"])) != a["sha256"].lower():
                raise ValueError(f"Asset hash mismatch: {mod_id} / {a['id']}")
        for op in m["operations"]:
            target = op["target"].replace("\\", "/").lower()
            if target in owners:
                raise ValueError(f"Conflicting installer target: {target}")
            owners[target] = mod_id
    if set(entries) != set(expected) or owners != receipt["targets"]:
        raise ValueError("Catalog ownership changed")
    newver = dict(expected, **{"gameplay-kickoff": "1.5.0", "franchise-2026": "1.1.2", "controller-config": "1.3.1"})
    if args.startup_videos:
        newver.update({"gameplay-kickoff": "1.6.0", "franchise-2026": "1.1.3", "controller-config": "1.3.2"})
    args.dest.mkdir()
    sha = hashlib.sha256(dll).hexdigest()
    for mod_id, (path, m) in entries.items():
        target = args.dest / path.parent.name
        target.mkdir()
        m["version"] = newver[mod_id]
        if mod_id == "gameplay-kickoff":
            m["name"] = "Gameplay rules and franchise depth charts"
            if args.startup_videos:
                m["name"] += " with optional startup video skip"
            next(a for a in m["assets"] if a["id"] == "gameplay-dll")["sha256"] = sha
            next(op for op in m["operations"] if op["target"] == "Gameplay.dll")["resultSha256"] = sha
        for dep in m["dependencies"]:
            if dep["id"] in newver and dep["version"] == "=" + expected[dep["id"]]:
                dep["version"] = "=" + newver[dep["id"]]
        for a in m["assets"]:
            output = asset_path(target, a["path"])
            output.parent.mkdir(parents=True, exist_ok=True)
            if mod_id == "gameplay-kickoff" and a["id"] == "gameplay-dll":
                output.write_bytes(dll)
            else:
                shutil.copyfile(asset_path(path.parent, a["path"]), output)
            if digest(output) != a["sha256"].lower():
                raise ValueError(f"Staged asset hash mismatch: {output}")
        write(target / "mod.json", m)
    if args.startup_videos:
        source = Path(__file__).resolve().parents[2] / "Startup Videos" / "Installer"
        marker_mod = read(source / "mod.json")
        deps = [{"id": "gameplay-kickoff", "version": "=" + newver["gameplay-kickoff"]}]
        if marker_mod["id"] != "startup-videos" or marker_mod["dependencies"] != deps:
            raise ValueError("Unexpected startup-video manifest dependency")
        destination = args.dest / "Startup Videos"
        destination.mkdir()
        marker_target = marker_name.lower()
        if marker_target in owners or len(marker_mod["operations"]) != 1 or marker_mod["operations"][0]["target"] != marker_name:
            raise ValueError("Unexpected or conflicting marker target")
        for asset in marker_mod["assets"]:
            src = asset_path(source, asset["path"])
            if digest(src) != asset["sha256"].lower():
                raise ValueError("Startup marker hash mismatch")
            dest = asset_path(destination, asset["path"])
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dest)
        write(destination / "mod.json", marker_mod)
        owners[marker_target] = marker_mod["id"]
        newver[marker_mod["id"]] = marker_mod["version"]
        receipt["order"].append(marker_mod["id"])
        receipt["targets"] = owners
        entries[marker_mod["id"]] = None
    receipt["prior"] = str(args.source)
    receipt["modVersions"] = newver
    receipt["tested"]["Gameplay.dll"] = sha
    write(args.dest / "assembly-receipt.json", receipt)
    print(f"Staged {len(entries)} mods; {len(owners)} unique targets. Gameplay.dll SHA256 {sha}")

if __name__ == "__main__":
    main()
