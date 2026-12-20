"""Apply an externally reviewed, complete opening PINJ candidate to native CSV mirrors.

The default is a read-only, hash-pinned preview. Run the normal test import and
installer stage commands after --apply; --verify independently checks their
binary scope against the normal import backup.
"""
import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import sys

from build_roster import member, unpack
from current_roster import verify_pair
from db_reader import archive_layout, directory
from derived import POSITIONS
from importance import CLUBS, FREE_AGENT
from reset_tendencies import read

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "Database"
GAME = ROOT.parent / "MaddenNext27"
ARCHIVES = ("data0/DB_TEMPLATES.dat", "data0/DB_TEAMS.dat", "data0/StreamedData.db")
STAGE = DB / "Build Data" / "Staged"
STAGE_RECEIPT = STAGE / "receipt.json"
REQUIRED = ("PGID", "position", "old_PINJ", "proposed_PINJ", "source_PINJ")
MIRROR = ("POID", "TGID", "PFNA", "PLNA", "PPOS", "PINJ", "PSTA", "PTGH", "PIMP", "POVR")


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def dumps(path, data):
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(data, stream, indent=2)
        stream.write("\n")


def inventory():
    return {p.relative_to(GAME).as_posix(): (p.stat().st_size, p.stat().st_mtime_ns)
            for p in sorted((GAME / "Saves").rglob("*")) if p.is_file()}


def prepare(path, expected_hash):
    need(path.resolve().is_relative_to(ROOT.parent.resolve()), "Candidate must stay under project root")
    need(sha(path) == expected_hash, "Candidate does not match the reviewed hash")
    incoming = {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        need(all(k in reader.fieldnames for k in REQUIRED), "Missing candidate columns")
        for r in reader:
            pid = r["PGID"]
            need(pid not in incoming and str(int(pid)) == pid, f"Bad or duplicate PGID: {pid}")
            need(all(str(int(r[k])) == r[k] and 0 <= int(r[k]) <= 99
                     for k in REQUIRED[-3:]), f"Invalid PINJ at {pid}")
            incoming[pid] = r
    need(sha(path) == expected_hash, "Candidate changed during read")
    paths = sorted(DB.glob("TEAMS.*.PLAY.csv"))
    main = DB / "TEMPLATES.PLAY.csv"
    need(len(paths) == 33, "Expected all 32 clubs and the FA copy")
    inputs = {p: read(p) for p in [main, *paths]}
    teams, mirror = set(), {}
    for p in paths:
        rows = inputs[p][1]
        ids = {int(r["TGID"]) for r in rows}
        need(len(ids) == 1 and not (ids & teams) and ids <= CLUBS | {FREE_AGENT}, f"Wrong affiliations: {p}")
        teams |= ids
        for row in rows:
            pgid = row["PGID"]
            need(pgid not in mirror, f"Duplicate opening roster player: {pgid}")
            mirror[pgid] = row
    counts = Counter()
    touched = set()
    seen = set()
    for row in inputs[main][1]:
        if int(row["TGID"]) not in teams:
            continue
        pid = row["PGID"]
        native = mirror.get(pid)
        need(pid not in seen and pid in incoming and native is not None and
             all(native[k] == row[k] for k in MIRROR), f"Missing or inconsistent opening player {pid}")
        cand = incoming[pid]
        pos = POSITIONS[int(row["PPOS"])]
        need(cand["old_PINJ"] == row["PINJ"] and cand["position"] in (pos, row["PPOS"]), f"Stale candidate identity/ratings {pid}")
        for k in ("POID", "TGID", "PFNA", "PLNA"):
            need(k not in cand or cand[k] == row[k], f"Candidate {k} differs at PGID {pid}")
        seen.add(pid)
        if row["PINJ"] != cand["proposed_PINJ"]:
            row["PINJ"] = native["PINJ"] = cand["proposed_PINJ"]
            counts["FA" if int(row["TGID"]) == FREE_AGENT else "club"] += 1
            touched.add(int(row["TGID"]))
    need(seen == mirror.keys() == incoming.keys(), "Candidate and opening roster do not cover the same identities")
    changes = {}
    for p, (before, _, encode) in inputs.items():
        after = encode()
        if after != before:
            changes[p] = before, after
    need(len(changes) == len(touched) + 1 and sum(counts.values()) > 0, "No proposed changes or missing mirror updates")
    return changes, incoming, dict(counts), touched


def apply(path, expected_hash, receipt, write):
    changes, candidate, counts, touched = prepare(path, expected_hash)
    prior = load(STAGE_RECEIPT)
    evidence = load(path.with_suffix(".json"))
    need(evidence["archive_baseline"] == {Path(p).name: prior["archives"][p]["resultSha256"] for p in ARCHIVES[:2]},
         "Candidate was not generated from the current opening archives")
    starters = [q for q in candidate.values() if q["starter"] == "True"]
    need(all(q["starter"] in ("True", "False") and q["prior_source"] == "original_madden27" and
             (q["starter"] == "False" or int(q["TGID"]) in CLUBS) for q in candidate.values()),
         "Invalid starter assignments or missing verified source modern INJ")
    need(len(starters) == evidence["cohort"]["starter"]["rows"] and
         79 <= sum(int(q["proposed_PINJ"]) for q in starters) / len(starters) <= 80,
         "Actual club-only starter cohort differs from approved mean")
    need(evidence["cohort"]["all"]["rows"] == len(candidate) and
         evidence["cohort"]["all"]["changed"] == sum(counts.values()) and
         79 <= evidence["cohort"]["starter"]["new"]["mean"] <= 80, "Candidate receipt does not match approved scope")
    need({p.name: sha(p) for p in DB.glob("*.csv")} == prior["tables"],
         "Canonical CSVs already differ from previous verified stage")
    need(all(sha(GAME / p) == prior["archives"][p]["resultSha256"] == sha(STAGE / p) for p in ARCHIVES),
         "Live game, stage and stage receipt do not agree")
    sys.path.insert(0, str(DB / "Tools"))
    from database_tables import game_closed, make_backup, finish_backup
    game_closed()
    print(f"Candidate covers {len(candidate)} players; changed: {counts}; {len(changes)} mirror CSVs.")
    if not write:
        return
    need(receipt.resolve().is_relative_to((DB / "Build Data").resolve()), "Receipt must be under Database/Build Data")
    need(not receipt.exists(), "Refusing to replace existing proof receipt")
    backup = make_backup(DB)
    snapshot = dict(candidate=str(path.resolve()), candidate_sha256=expected_hash, previous_stage=prior,
                    counts=counts, touched=sorted(touched), csvs=sorted(p.name for p in changes),
                    source_backup=str(backup), local_runtime=sha(GAME / "MaddenMods.dll"),
                    local_bundle=sha(GAME / "MaddenMods.NEXT"), saves=inventory())
    written = []
    try:
        for p, (before, _) in changes.items():
            (backup / p.name).write_bytes(before)
        for p, (before, after) in changes.items():
            need(p.read_bytes() == before, f"Concurrent CSV edit: {p}")
            written.append(p)
            p.write_bytes(after)
            need(p.read_bytes() == after, f"CSV readback failed: {p}")
        dumps(receipt, snapshot)
    except Exception:
        for p in written:
            p.write_bytes(changes[p][0])
        raise
    finish_backup(backup)
    print(f"CSV rollback: {backup}")


def verify(receipt, import_backup):
    r = load(receipt)
    old, new = r["previous_stage"], load(STAGE_RECEIPT)
    candidate_path = Path(r["candidate"])
    need(sha(candidate_path) == r["candidate_sha256"], "Candidate changed after apply")
    with candidate_path.open(encoding="utf-8-sig", newline="") as stream:
        target = {int(x["PGID"]): int(x["proposed_PINJ"]) for x in csv.DictReader(stream)}
    need(old["tables"].keys() == new["tables"].keys() and
         {k for k in old["tables"] if old["tables"][k] != new["tables"][k]} == set(r["csvs"]) and
         all(sha(DB / k) == h for k, h in new["tables"].items()), "Unexpected canonical/stage CSV changes")
    need(old["finance"]["gameplaySha256"] == new["finance"]["gameplaySha256"] == sha(STAGE / "Gameplay.Finance.dll") and
         sha(GAME / "MaddenMods.dll") == r["local_runtime"] and sha(GAME / "MaddenMods.NEXT") == r["local_bundle"],
         "Runtime or bundle changed")
    need(old["awplCapacity"] == new["awplCapacity"] == 133 and
         old["archives"][ARCHIVES[2]] == new["archives"][ARCHIVES[2]], "Unrelated stage state changed")
    need({k: tuple(v) for k, v in r["saves"].items()} == inventory(), "Save inventory changed")
    pair = []
    for name, record in new["archives"].items():
        need(sha(GAME / name) == sha(STAGE / name) == record["resultSha256"] and
             sha(STAGE / record["asset"]) == record["assetSha256"], f"Stage/readback mismatch: {name}")
    touched = {228 if t == FREE_AGENT else t - 1 for t in r["touched"]}
    for path, expected_members in zip(ARCHIVES, ({5}, touched)):
        prior = import_backup / path
        need(sha(prior) == old["archives"][path]["resultSha256"], "Wrong import backup")
        a, b = prior.read_bytes(), (GAME / path).read_bytes()
        pair.append(b)
        n = len(archive_layout(a)[1])
        need(len(archive_layout(b)[1]) == n, "Archive layout changed")
        need({i for i in range(n) if member(a, i) != member(b, i)} == expected_members,
             f"Unexpected archive members changed in {path}")
        count = 0
        for i in expected_members:
            left, right = member(a, i), member(b, i)
            need(directory(left) == directory(right), f"Member {i} directory changed")
            for table, s, e in directory(left)[1]:
                if table != "PLAY":
                    need(left[s+4:e+4] == right[s+4:e+4], f"{path}:{i}:{table} changed")
                    continue
                t = unpack(left)["PLAY"]
                _, offset, width = t.fields["PINJ"]
                mask = ((1 << width) - 1) << offset
                first = s + 40 + 16 * len(t.fields)
                need(left[s+4:first] == right[s+4:first], "PLAY header or descriptors changed")
                for j in range(first, e, t.size):
                    delta = int.from_bytes(left[j:j+t.size], "little") ^ int.from_bytes(right[j:j+t.size], "little")
                    need(delta & ~mask == 0, f"{path}:{i} has non-PINJ edits")
                    count += bool(delta)
        need(count == sum(r["counts"].values()), f"{path}: unexpected PINJ change count")
    sys.path.insert(0, str(DB / "Tools"))
    from finance_template import protected_tables_digest, PROTECTED_SHA256
    need(protected_tables_digest(pair[0]) == PROTECTED_SHA256, "Protected finance tables changed")
    _, roster, _ = verify_pair(pair)
    need({p["PGID"]: p["PINJ"] for team, rows in roster.items() if team in CLUBS | {FREE_AGENT} for p in rows} == target, "Opening mirror values differ from approved candidate")
    print(f"PASS: {len(target)} exact target values, PINJ-only bit changes, history/finance/runtime and saves unchanged.")
    print(json.dumps({p: a["resultSha256"] for p, a in new["archives"].items()}, indent=2))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("candidate", type=Path, nargs="?")
    cli.add_argument("--candidate-sha256")
    cli.add_argument("--apply", action="store_true")
    cli.add_argument("--receipt", type=Path, required=True)
    cli.add_argument("--verify", type=Path, metavar="IMPORT_BACKUP")
    args = cli.parse_args()
    if args.verify:
        verify(args.receipt, args.verify)
    elif args.candidate and args.candidate_sha256:
        apply(args.candidate, args.candidate_sha256, args.receipt, args.apply)
    else:
        cli.error("Supply the approved candidate and its SHA-256")
