"""Resolve roster-relative starter context and NFL identities for INJ conversion."""
from collections import Counter, defaultdict
import csv
from datetime import date
from pathlib import Path
import re
import unicodedata

NFL_PLAYERS = Path(__file__).resolve().parent / "Working Data/CareerStats/players_nflverse.csv"
POSITION = [
    {"QB"}, {"HB", "RB", "FB"}, {"HB", "RB", "FB"}, {"WR", "PR"}, {"TE", "FB"},
    *[{"OT", "OL", "G", "T", "C", "OG", "OC"} for _ in range(5)],
    *[{"DL", "DE", "DT", "NT", "LB", "OLB", "EDGE"} for _ in range(3)],
    *[{"LB", "OLB", "MLB", "ILB", "DE", "DL", "EDGE"} for _ in range(3)],
    *[{"DB", "CB", "SAF", "S", "FS", "SS"} for _ in range(3)], {"K"}, {"P"}]
GSIS = re.compile(r"[0-9]{2}-[0-9]{7}")


def name_key(s):
    s = unicodedata.normalize("NFKD", s.casefold()).encode("ascii", "ignore").decode()
    s = re.sub(r"[.,'-]", "", s)
    s = re.sub(r"\b(jr|sr|ii|iii|iv|v)\s*$", "", s).strip()
    return "".join(c for c in s if c.isalnum())


def csv_rows(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def optional_int(value):
    if value is None or value == "":
        return None
    try:
        number = int(value)
        return number if float(value) == number else None
    except (ValueError,TypeError,OverflowError):
        return None


def profile(source, nfl, opening_year):
    pos = int(source["PPOS"])
    if nfl["position"] not in POSITION[pos]:
        return False
    age, height = (optional_int(source.get(k)) for k in ("PAGE", "PHGT"))
    nfl_height = optional_int(nfl.get("height"))
    try:
        dob = date.fromisoformat(nfl["birth_date"])
        opening = date(opening_year, 9, 8)
        nfl_age = opening.year - dob.year - ((opening.month, opening.day) < (dob.month, dob.day))
    except (TypeError, ValueError):
        nfl_age = None
    evidence = 0
    if age is not None and nfl_age is not None:
        if abs(age - nfl_age) > 2:
            return False
        evidence += 1
    if height is not None and nfl_height is not None:
        if abs(height - nfl_height) > 3:
            return False
        evidence += 1
    rookie_year = optional_int(nfl.get("rookie_season")) or optional_int(nfl.get("draft_year"))
    experience = optional_int(source.get("PYRP"))
    if rookie_year is not None:
        if not 2000 <= rookie_year <= opening_year:
            return False
        if experience is not None and abs(opening_year - rookie_year - experience) > 5:
            return False
    return evidence > 0


def resolve_identities(rows, directory, opening_year):
    known, names = {}, defaultdict(set)
    for nfl in directory:
        sid = nfl.get("gsis_id", "")
        if not GSIS.fullmatch(sid):
            continue
        if sid in known and known[sid] != nfl:
            raise ValueError(f"Conflicting NFL player index: {sid}")
        known[sid] = nfl
        candidates = {nfl["display_name"]}
        candidates.update(f"{nfl.get(k, '')} {nfl['last_name']}" for k in
                          ("first_name","common_first_name","football_name") if nfl.get(k))
        for name in candidates:
            names[name_key(name)].add(sid)
    out = []
    for row in rows:
        explicit = row.get("GSIS_ID") or ""
        if explicit:
            if not GSIS.fullmatch(explicit) or (explicit in known and not profile(row, known[explicit], opening_year)):
                raise ValueError(f"Invalid or incompatible reviewed GSIS_ID on source PGID {row['PGID']}")
            out.append((explicit, "verified-input"))
            continue
        name = name_key(f"{row.get('PFNA','')} {row.get('PLNA','')}")
        candidates = {sid for sid in names[name] if profile(row, known[sid], opening_year)}
        out.append((next(iter(candidates)), "matched-name+profile") if len(candidates) == 1 else
                   ("", "ambiguous-profile" if candidates else "unmatched-profile"))
    duplicates = {id for id,n in Counter(id for id,_ in out if id).items() if n > 1}
    return [("", "duplicate-identity") if sid in duplicates else (sid, info) for sid,info in out]


def real_int(value, field):
    v = optional_int(value)
    if v is None:
        raise ValueError(f"Invalid {field}: {value!r}")
    return v


def infer_starters(rows, depth):
    """One starter per native team-position; use actual rank zero where verified."""
    rooms, depth0 = defaultdict(list), defaultdict(set)
    for p in rows:
        if p["team"] != 1009:
            rooms[p["team"], p["PPOS"]].append(p)
    for r in depth:
        team, pid = real_int(r["TGID"], "depth TGID"), real_int(r["PGID"], "depth PGID")
        if real_int(r["DDEP"] or 0,"DDEP") == 0:
            depth0[team, real_int(r["PPOS"] or 0,"depth PPOS")].add(pid)
    result = {}
    for key, pool in rooms.items():
        candidates = [p for p in pool if p["PGID"] in depth0[key]]
        if len(candidates) == 1:
            starter, = candidates
            method = "verified-depth-zero"
        else:
            starter = max(pool, key=lambda p: (p["final_POVR"], -p["PGID"]))
            method = "final-ovr-fallback"
        result[starter["PGID"]] = method
    return result


def context(rows, final, depth, directory, opening_year=2026):
    if len(rows) != len(final) or not rows:
        raise ValueError("Expected aligned raw and translated roster inputs")
    result = []
    for row, output in zip(rows, final, strict=True):
        pid = real_int(row["PGID"], "source PGID")
        team = real_int(row.get("TargetTGID", row.get("TGID")), "roster affiliation")
        if not 1 <= team <= 32 and team != 1009:
            raise ValueError(f"Expected eligible 32-team/FA roster, not affiliation {team}")
        result.append(dict(PGID=pid, PPOS=int(row["PPOS"]), source_PINJ=int(output["direct_PINJ"]),
                           final_POVR=int(output["converted_POVR"]), team=team))
    if len({p["PGID"] for p in result}) != len(result):
        raise ValueError("Duplicate source PGID in roster")
    starter_method = infer_starters(result, depth)
    if all("OpeningStarter" in p for p in rows):
        labels = [real_int(p["OpeningStarter"], "OpeningStarter") for p in rows]
        if not set(labels) <= {0,1} or any(k and q["team"] == 1009 for k,q in zip(labels,result)):
            raise ValueError("An explicit OpeningStarter label must be 0/1 and cannot select a free agent")
        starter_method = {p["PGID"]: "verified-input" for p,k in zip(result,labels) if k}
    if not starter_method:
        raise ValueError("An opening roster with no eligible starters cannot calibrate injury")
    identities = resolve_identities(rows, directory, opening_year)
    return [dict(p, starter=p["PGID"] in starter_method,
                 starter_basis=starter_method.get(p["PGID"], "not-starter"),
                 GSIS_ID=sid, identity_basis=basis)
            for p,(sid,basis) in zip(result,identities,strict=True)]
