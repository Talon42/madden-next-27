"""Standalone research tool. Read-only with respect to Madden and its saves."""
import argparse
from collections import Counter, defaultdict
import ctypes
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "Rosters"))
from db_reader import active_records, directory, need, read_table

FIELDS = {
    "SEAI": "SEYR SSYE SEST SEWT SEWN",
    "MOIN": "MCSA MPSA",
    "MOPT": "MNSE",
    "SCHD": "SEWT SEWN GHTG GATG GSTA GHSC GASC",
    "TEAM": "TGID LGID TTYP TMSA TCP0 TCP1",
    "PLAY": "TGID PCSA",
    "SLRI": "SCAD",
}

def sha(data):
    return hashlib.sha256(data).hexdigest()

def league_teams(rows):
    # CPU relocation changes TTYP from 0 to 5 without changing the league
    # slot. The Pro Bowl and special teams are not franchise clubs.
    teams = [row for row in rows if row["LGID"] == 0 and row["TTYP"] in (0, 5)]
    need(len(teams) == 32 and {row["TGID"] for row in teams} == set(range(32)),
         "Expected 32 unique active franchise slots")
    return teams


def inspect(data, expected=None):
    tabs = {k: read_table(data, a, b) for k, a, b in directory(data)[1]}
    rows = {k: list(active_records(data, tabs[k], col.split(), k)) for k, col in FIELDS.items()}
    for k in ("SEAI", "MOIN", "MOPT", "SLRI"):
        need(len(rows[k]) == 1, f"Expected one {k} row")
    s, m = rows["SEAI"][0], rows["MOIN"][0]
    year = s["SEYR"]
    need(expected is None or year == expected, f"Expected raw year {expected}, found {year}")
    need(rows["MOPT"][0]["MNSE"] == 30 and 0 <= year < 30, "Unexpected career limit or year")
    need((s["SEST"], s["SEWT"], s["SEWN"], m["MCSA"]) == (9, 0, 0, 7),
         f"Not preseason week 1: {s}, {m}")
    teams = league_teams(rows["TEAM"])
    ids = {r["TGID"] for r in teams}
    need(len(teams) == len(ids) == 32, "Expected 32 unique league teams")
    games = rows["SCHD"]
    need(len(games) == 48, "Expected 48 preseason games")
    weeks = defaultdict(list)
    for g in games:
        need((g["SEWT"], g["GSTA"], g["GHSC"], g["GASC"]) == (0, 1, 0, 0),
             "Found a non-preseason or non-opening game")
        weeks[g["SEWN"]].extend((g["GHTG"], g["GATG"]))
    need(set(weeks) == {0, 1, 2} and all(Counter(v) == Counter(ids) for v in weeks.values()),
         "Schedule has missing or duplicated teams")
    # Include the finance layouts even when only a subset of fields is read here.
    critical = ("PLAY", "TEAM", "SLRI", "OWMI", "OTIS", "FAPL", "PSTA", "SIOF",
                "PLRS", "RFPL", "RFST", "DROS")
    formats = {k: (tabs[k].size, tabs[k].fields) for k in critical if k in tabs}
    sums = Counter()
    for p in rows["PLAY"]:
        sums[p["TGID"]] += p["PCSA"]
    cap = rows["SLRI"][0]["SCAD"]
    ledger = [{"team": r["TGID"], "payroll_10k": r["TMSA"],
               "cap_room_usd": cap - 10_000 * r["TMSA"],
               "next_penalty_10k": r["TCP1"],
               "payroll_residual_10k": r["TMSA"] - sums[r["TGID"]] - r["TCP0"]}
              for r in teams]
    return {"year": year, "season_index": s["SSYE"], "layout": sha(json.dumps(formats, sort_keys=True).encode()),
            "cap_usd": cap, "ledger": ledger}

def stable_read(path):
    need(not path.is_symlink() and path.is_file(), f"Missing or linked file: {path}")
    if os.name == "nt":
        import msvcrt
        from ctypes import wintypes
        api = ctypes.WinDLL("kernel32", use_last_error=True)
        op = api.CreateFileW
        op.argtypes = (wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID,
                       wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE)
        op.restype = wintypes.HANDLE
        h = op(str(path), 0x80000000, 1, None, 3, 0x80, None)  # FILE_SHARE_READ only
        if h == ctypes.c_void_p(-1).value:
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            fd = msvcrt.open_osfhandle(h, os.O_RDONLY | os.O_BINARY)
        except Exception:
            api.CloseHandle.argtypes = (wintypes.HANDLE,)
            api.CloseHandle(h)
            raise
        with os.fdopen(fd, "rb") as f:
            return f.read()
    before = path.stat()
    data = path.read_bytes()
    after = path.stat()
    need((before.st_ino, before.st_size, before.st_mtime_ns) ==
         (after.st_ino, after.st_size, after.st_mtime_ns), "File changed while reading")
    return data

def publish(dest, data):
    # Use an atomic same-volume publication that refuses existing destinations.
    fd, tmp = tempfile.mkstemp(prefix=".pending-", dir=dest.parent)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        need(sha(Path(tmp).read_bytes()) == sha(data), "Archive readback differs")
        if os.name == 'nt':
            os.rename(tmp, dest)  # Windows rename does not replace an existing file.
        else:
            os.link(tmp, dest)
    finally:
        Path(tmp).unlink(missing_ok=True)

def record(path, obj):
    publish(path, (json.dumps(obj, indent=2, sort_keys=True) + "\n").encode())

def jsonread(path):
    return json.loads(path.read_text(encoding="utf-8"))

def file_pins(game, names):
    out = {}
    for name in names:
        hits = [p for p in game.glob("*/" + name) if p.is_file()]
        if (game / name).is_file():
            hits.append(game / name)
        need(len(hits) <= 1, "Ambiguous build input: " + name)
        if hits:
            out[hits[0].relative_to(game).as_posix()] = sha(stable_read(hits[0]))
    return out


def build_pins(game):
    out = file_pins(game, ("mainapp.exe", "Gameplay.dll", "DB_TEMPLATES.dat",
                         "DB_TEAMS.dat", "StreamedData.db", "Gameplay.ini", "d3d9.dll",
                         "MaddenMods.NEXT", "Franchise2026.enabled"))
    need(any(k.endswith("DB_TEMPLATES.dat") for k in out) and "mainapp.exe" in out,
         "Could not locate exe and template in test installation")
    return out

def runtime_pins(game):
    # Kept separate so older journals retain exactly their original pin set.
    return file_pins(game, ("MaddenMods.dll", "MaddenMods.ini", "MaddenNext27.exe",
                           "MaddenDisplay.ini", "madden05-build.json", "version.json"))


def source_revision(repo):
    def git(*args):
        return subprocess.run(
            ["git", "--no-optional-locks", "-C", str(repo), *args],
            check=True, capture_output=True, encoding="utf-8", errors="replace", timeout=3
        ).stdout
    try:
        commit = git("rev-parse", "--verify", "HEAD").strip()
        changes = git("status", "--porcelain=v1", "--untracked-files=normal").splitlines()
    except (OSError, subprocess.SubprocessError):
        # Source metadata is useful context, not a substitute for installed pins.
        return {"commit": None, "changes": None}
    return {"commit": commit, "changes": changes}


def archive_directory(run, cfg, create=False):
    if not cfg.get("franchise_sim_storage"):
        return run
    game = Path(cfg["game"])
    saves = game / "Saves"
    need(saves.is_dir() and saves.resolve() == saves, "Invalid or redirected game Saves folder")
    need(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,47}", run.name) is not None,
         "Use a simple unique run folder name (letters, numbers, underscores, or dashes)")
    external = game.parent / "FranchiseSim"
    legacy = saves / "FranchiseSim"
    if "archive_root" in cfg:
        root = Path(cfg["archive_root"])
        need(root == external, "Pinned FranchiseSim archive root changed")
    elif create:
        root = external
    else:
        # Old manifests did not pin the root. Permit the original archive
        # or a manually moved archive, but never silently choose duplicates.
        matches = [p for p in (legacy, external) if (p / run.name).is_dir()]
        need(len(matches) == 1, "Missing or ambiguous legacy FranchiseSim run folder")
        root = matches[0]
    need(root.resolve() == root, "FranchiseSim archive folder was redirected")
    output = root / run.name
    need(output.resolve() == output, "FranchiseSim run folder was redirected")
    if create:
        root.mkdir(exist_ok=True)
        output.mkdir(exist_ok=False)
    need(output.is_dir() and output.resolve() == output, "Missing or redirected FranchiseSim run folder")
    return output


def opening_paths(run, year, cfg):
    if not cfg.get("franchise_sim_storage"):
        return paths(run, year, cfg["display_base"])
    archive = archive_directory(run, cfg)
    stem = f'Pre{cfg["display_base"]+year}'
    return archive / (stem + ".fra"), archive / (stem + ".json")


def paths(run, year, first):
    name = f"Y{year+1:02}_{first+year}_PRE_W01"
    return run / (name + ".fra"), run / (name + ".json")

def commit(run, year, cfg, data, snapshot):
    save, receipt = opening_paths(run, year, cfg)
    digest = sha(data)
    if save.exists():
        need(sha(stable_read(save)) == digest, "Conflicting archive exists; nothing overwritten")
    else:
        publish(save, data)
    if receipt.exists():
        need(jsonread(receipt)["sha256"] == digest, "Conflicting receipt")
    else:
        record(receipt, {"sha256": digest, "file": save.name, **snapshot})
    return save

def history(run, cfg):
    entries = []
    for y in range(30):
        save, receipt = opening_paths(run, y, cfg)
        if not receipt.exists():
            need(not any(opening_paths(run, z, cfg)[1].exists()
                         for z in range(y+1, 30)), "Gap in journal")
            break
        r = jsonread(receipt)
        need((r["year"], r["file"], r["layout"]) == (y, save.name, cfg["layout"])
             and sha(stable_read(save)) == r["sha256"], "Journal or archive mismatch")
        entries.append(r)
    need(not entries or entries[0]["sha256"] == cfg["seed_sha256"], "Wrong starting checkpoint")
    return entries

def start(args):
    game, run, seed = (Path(v).resolve() for v in (args.game, args.run, args.seed))
    need(not run.is_relative_to(game) and seed.suffix.lower() == ".fra",
         "Archives must be outside the game install and seed must be a .fra")
    save_dir = game / "Saves" / "Saved"
    need(save_dir.is_dir() and save_dir.resolve() == save_dir, "Invalid Saved directory")
    slot = args.slot
    need(re.fullmatch(r"Sim[A-Za-z0-9]{3,9}", slot) is not None, "Use a unique Sim-prefixed slot")
    need(not any(q.name.casefold() == (slot + ".fra").casefold() for q in save_dir.iterdir()),
         "Slot already exists; choose a new name")
    data = stable_read(seed)
    s = inspect(data, 0)
    cfg = {"game": str(game), "slot": slot, "display_base": args.display_base,
           "layout": s["layout"], "pins": build_pins(game), "seed_sha256": sha(data)}
    if getattr(args, "franchise_sim_storage", False):
        cfg["franchise_sim_storage"] = True
        cfg["archive_root"] = str(game.parent / "FranchiseSim")
        archive_directory(run, cfg, create=True)
    run.mkdir(parents=True, exist_ok=False)
    record(run / "run.json", cfg)
    print(commit(run, 0, cfg, data, s))
    print(f"Madden slot reserved for this run: {slot}. Save As to that slot; do not switch careers.")

def capture(run, expected_hash=None):
    run = Path(run).resolve()
    cfg = jsonread(run / "run.json")
    game = Path(cfg["game"])
    need(build_pins(game) == cfg["pins"], "Test build changed; refusing to mix snapshots")
    entries = history(run, cfg)
    if len(entries) == 30:
        return "complete", "30 verified opening checkpoints; no further rollover requested."
    year = len(entries)
    # Recover a published save whose receipt was interrupted without relying on today's slot.
    pending, _ = opening_paths(run, year, cfg)
    slot = game / "Saves" / "Saved" / (cfg["slot"] + ".fra")
    need(slot.parent.resolve() == slot.parent, "Saved directory redirected")
    if pending.exists():
        data = stable_read(pending)
    else:
        if not slot.is_file():
            return "wait", "Waiting for the designated Madden save slot."
        try:
            data = stable_read(slot)
        except OSError as e:
            if getattr(e, "winerror", None) in (32, 33):
                return "wait", "Waiting for Madden to close the save writer."
            raise
        if entries and sha(data) == entries[-1]["sha256"]:
            return "wait", "Waiting for the next annual save."
    if year == 0:
        need(sha(data) == cfg["seed_sha256"], "Interrupted starting checkpoint needs original seed")
    need(expected_hash is None or sha(data) == expected_hash, "Slot changed during capture")
    snapshot = inspect(data, year)
    need(snapshot["layout"] == cfg["layout"], "Save layout changed")
    out = commit(run, year, cfg, data, snapshot)
    return ("complete" if year == 29 else "saved"), str(out)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="mode", required=True)
    v = sub.add_parser("validate")
    v.add_argument("save")
    v.add_argument("--year", type=int)
    st = sub.add_parser("start")
    for k in ("game", "seed", "run", "slot"):
        st.add_argument("--" + k, required=True)
    st.add_argument("--display-base", type=int, default=2026)
    st.set_defaults(franchise_sim_storage=True)
    for mode in ("capture", "watch", "verify"):
        parser = sub.add_parser(mode)
        parser.add_argument("run")
    a = p.parse_args()
    try:
        if a.mode == "validate":
            print(json.dumps(inspect(stable_read(Path(a.save)), a.year), indent=2))
        elif a.mode == "start":
            start(a)
        elif a.mode == "verify":
            run = Path(a.run).resolve()
            cfg = jsonread(run / "run.json")
            print(f"{len(history(run, cfg))}/30 consecutive archive hashes verified; in-game reload is separate.")
        else:
            prior = None
            while True:
                state, msg = capture(a.run)
                if msg != prior:
                    print(msg, flush=True)
                    prior = msg
                if a.mode == "capture" or state == "complete":
                    break
                time.sleep(2)
    except KeyboardInterrupt:
        print("Stopped without touching Madden.")
    except (OSError, ValueError, KeyError, TypeError, IndexError) as e:
        p.exit(2, f"Paused: {e}\n")

if __name__ == "__main__":
    main()
