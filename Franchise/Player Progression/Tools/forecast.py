"""Run the validated Trial71 offline forecast on paired 15/30-year scenarios."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

PROG = Path(__file__).resolve().parents[1]
ROOT = PROG.parents[2]
ENGINE = PROG / "Replacement Engine"
REFERENCE = PROG / "Build Output/Whole Model Comparison/Fresh Confirmation"
CORPUS_SHA = "d82f7b4ba42782547284ccb8b6df03f4af525b8ad555ef2c2a1e324b79140e52"
BRIDGE_SHA = "76ac2a7927a9e67c66dd3ab26fdc5d4336419586ffe6b45db1f4cfaa0aef7630"
DEFAULT_SEED = 2026122402
PROFILES = {"qb-rooms": "qb_rooms", "complete": "calibrated_joint"}
sys.dont_write_bytecode = True
sys.path.insert(0, str(ENGINE))


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def arguments(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--profile", choices=PROFILES, default="qb-rooms",
                   help="Validated QB-room default, or the frozen Complete comparator")
    p.add_argument("--seed", type=int, default=DEFAULT_SEED)
    p.add_argument("--paths", type=int, default=12)
    p.add_argument("--start-path", type=int, default=0)
    p.add_argument("--output", type=Path, required=True, help="New JSON under F:/Madden 05")
    a = p.parse_args(argv)
    if a.seed < 0 or a.start_path < 0 or a.paths < 1:
        p.error("Provide a non-negative seed and start path, and at least one path")
    a.output = a.output.resolve()
    if not a.output.is_relative_to(ROOT) or not a.output.parent.is_dir() or a.output.exists():
        p.error("Output must be a new file in an existing Madden workspace directory")
    return a


def open_model():
    import numpy as np
    import prospective_validation as v

    corpus_path = REFERENCE / "Corpus.json"
    if digest(corpus_path) != CORPUS_SHA:
        raise ValueError("The validated Trial71 input corpus changed")
    corpus = json.loads(corpus_path.read_text(encoding="utf-8"))
    bridge = PROG / "Build Output/ReplacementProgressionTrial/Prospective Candidates/Trial71/OfflineModel.dll"
    if digest(bridge) != BRIDGE_SHA:
        raise ValueError("The exact Trial71 offline bridge is required")
    for name, expected in corpus["install_pins"].items():
        if digest(ROOT / "MaddenNext27" / name) != expected:
            raise ValueError(f"The Trial71 install pin changed for {name}")
    shape_path = REFERENCE / "Market Shape Rows.npz"
    if digest(shape_path) != corpus["shape_rows_sha256"]:
        raise ValueError("The validated FA768 market shapes changed")
    v.check_pins()
    cutoff = v.register_hold()
    v.B.lib_for(71)
    with np.load(shape_path, allow_pickle=False) as f:
        shapes = {k: f[k] for k in f.files}
    return v, cutoff, corpus, shapes, v.FM.fit(v.CACHE, cutoff)


def scenario(v, corpus, shapes, seed, index):
    seeds = v.seeds(seed, "finalist", index)
    classes = v.DS.make_supply(11, 65, seeds["class"], "block3", v.L,
                                source_mode="exact", include_anchor=True, years=30)
    choice = v.DS.block_draw(corpus["shape_indices"], seeds["shape"], "block3", 30)
    shape = [shapes["11_2026"], *(shapes[f"{h}_{y}"] for h, y in choice)]
    return seeds, classes, choice, shape


def run_path(v, cutoff, corpus, shapes, market, profile, seed, index):
    import numpy as np

    f = v.F
    s, c, choice, shape = scenario(v, corpus, shapes, seed, index)
    repairs, rooms = [], []
    eligible = c[0][c[0][:, f.Y] == 2026]
    selected = v.F.choose
    season = v.L.step
    fa_counts = []

    def choose(*args, **kwargs):
        nonlocal eligible
        result = selected(*args, **kwargs)
        eligible = result[0]
        return result

    def step(*args, **kwargs):
        fa = eligible[eligible[:, f.TG] == 1009]
        fa_counts.append(np.column_stack([
            np.bincount(fa[:, f.POS], weights=fa[:, f.OV]>=rating, minlength=21)
            for rating in (0, 65, 75, 80)
        ]).astype(int).tolist())
        return season(*args, **kwargs)

    v.F.choose, v.L.step = choose, step
    try:
        club = v.L.simulate(-1,index+1,71,False,archive_limit=cutoff,age_weight=1.,
            market_seed=s["market"],workload_seed=s["workload"],progression_seed=s["progression"],
            diagnostics=repairs,workload_mode=PROFILES[profile],draft_supply=c,draft_pool_mode="absolute",
            persist_technical_age=True,seasons=30,market_schedule=shape,workload_diagnostics=rooms,
            market_override=market,restore_fa=True)
    finally:
        v.F.choose, v.L.step = selected, season
    band_edges=[hi for _,hi in v.L.AUDIT_BANDS][:-1]
    stock = []
    for year in range(2026,2056):
        rows = club[club[:,0]==year]
        cells = rows[:,2].astype(int)*12 + np.digitize(rows[:,5],band_edges)
        stock.append(np.bincount(cells,minlength=21*12).reshape(21,12).tolist())
    return {"path":index,"seeds":s,"classes":c[2],"shape_choices":choice,
            "stock":stock,"FA_by_natural_position":fa_counts,"rooms":rooms,
            "audit":v.summarize(club,repairs)}


def main():
    args = arguments()
    v, cutoff, corpus, shapes, market = open_model()
    records = [run_path(v,cutoff,corpus,shapes,market,args.profile,args.seed,i)
               for i in range(args.start_path,args.start_path+args.paths)]
    report={"profile":args.profile,"workload_mode":PROFILES[args.profile],"calibration":71,
            "bridge_sha256":BRIDGE_SHA,"corpus_sha256":CORPUS_SHA,"install_pins":corpus["install_pins"],
            "master_seed":args.seed,"FA_thresholds":[0,65,75,80],"records":records}
    with args.output.open("x",encoding="utf-8") as f:
        json.dump(report,f,allow_nan=False,indent=1,
                  default=lambda x:x.tolist() if hasattr(x,"tolist") else str(x))
    print(f"Saved {len(records)} paired-ready {args.profile} scenarios to {args.output}",flush=True)


if __name__ == "__main__":
    main()
