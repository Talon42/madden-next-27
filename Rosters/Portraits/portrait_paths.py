"""Resolve explicitly recorded local portrait artifact relocations; never edit sealed receipts."""
import json
import hashlib
from pathlib import Path
from functools import lru_cache

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[1]
ART=REPO/"Artwork/Roster/Portraits"
PROVENANCE=HERE/"Research Inputs/Asset Provenance"
IDENTITY_PROVENANCE=HERE/"Research Inputs/Identity Provenance"
RETIRED=HERE/"Build Output/Retired Artwork"
BUILD=HERE/"Build Output"
INDEX=PROVENANCE/"Relocation Index.json"
RETIRED_PINS=PROVENANCE/"Retired Artifact Pins.json"
HISTORIC_ROLLBACK=(REPO/"Franchise/Sim Stats/Build Output/Trial76 Native Lever Tests/Execution/Face Framed Portrait Global Calendar Install/Exact Previous Rollback/data0/UIS_LIB_PLAYER_PORT.dat").resolve()
HISTORIC_SHA="4b445300ebd540f8175c3a1dda2d0744e2edc62615872b51d862d8093164b0ca"


@lru_cache(maxsize=4)
def _prefixes(index_mtime):
    index=json.loads(INDEX.read_text(encoding="utf-8"))
    return tuple(((REPO/rec["old"]).resolve(), (REPO/rec["new"]).resolve())
                 for rec in index["relocations"])


@lru_cache(maxsize=4)
def _verify_historic(size, mtime):
    with HISTORIC_ROLLBACK.open("rb") as f:
        if size!=161610876 or hashlib.file_digest(f,"sha256").hexdigest()!=HISTORIC_SHA:
            raise ValueError("Historic rollback pin changed")


@lru_cache(maxsize=4)
def _retired_paths(mtime):
    return frozenset(Path(r["path"]).resolve() for r in json.loads(RETIRED_PINS.read_text(encoding="utf-8")))


def resolve_artifact(path, _visited=()):
    p=Path(path).resolve()
    if RETIRED_PINS.is_file() and p in _retired_paths(RETIRED_PINS.stat().st_mtime_ns):
        raise FileNotFoundError(f"Historical test archive explicitly retired: {p}")
    if p in _visited:
        raise ValueError("Relocation cycle")
    if p==HISTORIC_ROLLBACK and p.is_file():
        st=p.stat()
        _verify_historic(st.st_size,st.st_mtime_ns)
    legacy=ART/"Portrait Replacements"
    if p.is_relative_to(legacy):
        return resolve_artifact(ART/"Replacements"/p.relative_to(legacy),_visited+(p,))
    if p.exists() or not INDEX.is_file():
        return p
    for old,new in _prefixes(INDEX.stat().st_mtime_ns):
        if p==old or p.is_relative_to(old):
            if not(new.is_relative_to(PROVENANCE) or new.is_relative_to(IDENTITY_PROVENANCE) or new.is_relative_to(BUILD) or new == ART/"Portrait IDs.xlsx" or new.is_relative_to(ART/"Replacements") or new.is_relative_to(ART/"Portrait Replacements") or new == HISTORIC_ROLLBACK):
                raise ValueError("Invalid relocation target")
            candidate=(new/p.relative_to(old)).resolve()
            resolved=resolve_artifact(candidate, _visited+(p,))
            if resolved.exists():
                return resolved
    # Historical final image bytes survive only in the editable user folder.
    # The seven historical-record collisions changed logical output names.
    # Callers must still verify the pinned hash; user edits are not hidden.
    if p.parent in (ART/"Local/Face Framing Final",PROVENANCE/"Face Framing Final") and p.suffix.lower()==".png":
        old_id=p.stem
        remap={"381":"2647","397":"2648","476":"2649","949":"2650","1183":"2651","1217":"2652","1504":"2653"}
        if old_id.isdecimal():
            candidate=ART/"Replacements"/(remap.get(old_id,old_id)+".png")
            if candidate.is_file():
                return candidate.resolve()
    return p
