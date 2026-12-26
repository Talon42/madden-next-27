"""Plan, clone and verify two-season matched-state franchise experiments.

No game launches, installs, live-save writes or journal repairs are performed here.
The guarded driver invocation is explicit. All research output stays under Build Output.
"""
import argparse
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path
import re
import statistics
import sys

import simulator as sim
import full_simulator as full

ROOT = full.PROJECT
OUT = full.HERE.parent / "Build Output" / "Paired Experiments"
RUNS = full.REFS / "Runs"
ARCHIVE = ROOT / "FranchiseSim"
GROUPS = "QB HB FB WR TE OT OG C OG OT DE DE DT OLB MLB OLB CB FS SS K P".split()
NATURAL = "QB HB FB WR TE LT LG C RG RT LE RE DT LOLB MLB ROLB CB FS SS K P".split()
ATTR = "PSTR PAGI PSPD PACC PAWR PCTH PCAR PTHP PTHA PKPR PKAC PBTK PTAK PPBK PRBK PJMP PKRT PSTA PINJ PTGH".split()
BANDS = (0, 40, 50, 55, 60, 65, 70, 75, 80, 85, 90, 95, 99, 100)
ARM_NAMES = ("parent", "challenger")
SHA = re.compile(r"[a-f0-9]{64}")


def regular_file(path, root=ROOT):
    path = Path(path).absolute()
    sim.need(path.resolve() == path and path.is_relative_to(root.resolve()) and
             path.is_file(), f"Missing, outside project, or redirected file: {path}")
    return path


def in_research(path):
    path = regular_file(path)
    game = ROOT / "MaddenNext27"
    sim.need(not path.is_relative_to(game), "Use immutable research archives, not installed game files")
    return path


def hash_file(path):
    return sim.sha(sim.stable_read(regular_file(path)))


def stable_json(path):
    return json.loads(sim.stable_read(regular_file(path)).decode("utf-8-sig"))


def named_path(parent, name):
    sim.need(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,23}", name) is not None,
             "Use a simple experiment name at most 24 characters")
    p = parent / name
    sim.need(p.resolve() == p and p.is_relative_to(ROOT), "Redirected output path")
    return p


def require_pins(cfg):
    pins = cfg["pins"]
    runtime = cfg["runtime_pins"]
    for required in ("mainapp.exe", "DB_TEMPLATES.dat", "DB_TEAMS.dat", "StreamedData.db"):
        sim.need(sum(Path(k).name == required for k in pins) == 1, f"Missing build pin {required}")
    for required in ("MaddenMods.dll", "MaddenNext27.exe", "madden05-build.json", "MaddenDisplay.ini"):
        sim.need(sum(Path(k).name == required for k in runtime) == 1, f"Missing runtime pin {required}")
    sim.need(all(SHA.fullmatch(str(v)) for v in (*pins.values(), *runtime.values())), "Invalid SHA-256")
    return {"pins": pins, "runtime_pins": runtime}


def native_seed(path, ledger, cfg, journal):
    raw = sim.stable_read(path)
    phase = full.phase(raw)
    year = phase["SEYR"]
    # Only Camp is supported by the ordinary driver's verified startup route.
    ph = tuple(phase[k] for k in ("SEST", "SEWT", "SEWN", "MCSA"))
    match = next((label for label, kind in full.CHECKPOINTS.items()
                  if label not in full.DETAIL_PHASES and full.finance.STAGES[kind] == ph), None)
    sim.need(match in ("Camp", "Reg", "Post"), f"Not an archived Camp/Reg/Post: {phase}")
    name = f"{match}{cfg['display_base']+year}"
    digest = sim.sha(raw)
    opening = year == cfg["first_year"] and match == "Camp" and digest == cfg["seed_sha256"]
    sim.need(opening or journal.get("checkpoint_hashes", {}).get(name) == digest,
             "Seed does not match source run's seed or checkpoint journal")
    facts = full.audit(raw, match, year)
    ledger_raw = sim.stable_read(ledger)
    version = str(cfg.get("progression_ledger_version", "")).encode("ascii") + b"\0"
    sim.need(version in (b"NPRT001\0", b"NPRT002\0", b"NPRT003\0"), "Source run has no pinned replacement-ledger version")
    sim.need(full._valid_progression_ledger(ledger_raw, full._progression_save_hash(raw), version),
             "Ledger is incompatible with the archived native save")
    return {"label": match, "year": year, "phase": phase, "options": facts["options_raw"],
            "sha256": digest, "ledger_sha256": sim.sha(ledger_raw), "ledger_version": cfg["progression_ledger_version"]}


def read_install(path, cfg, bridge):
    data = stable_json(in_research(path))
    p = require_pins(cfg)
    r = p["runtime_pins"]
    expected = {"runtime": r["MaddenMods.dll"], "templates": p["pins"]["data0/DB_TEMPLATES.dat"],
                "db": p["pins"]["data0/StreamedData.db"]}
    for key, value in expected.items():
        sim.need(data.get(key, "").lower() == value, f"{key} disagrees with source run")
    bridge = in_research(bridge)
    digest = hash_file(bridge)
    sim.need(data.get("offline", "").lower() == digest, "Offline bridge hash disagrees with installation record")
    sim.need(isinstance(data["calibration"], int), "Missing integer progression calibration")
    return {"calibration": data["calibration"], "bridge": str(bridge), "offline_sha256": digest,
            "installation": str(path), "installation_sha256": hash_file(path)}


def receipt_runtime_change(parent_path, candidate_path, parent_sha, candidate_sha):
    """Prove candidate receipt preserves every record except the existing DLL's two hash entries."""
    parent=stable_json(in_research(parent_path))
    candidate=stable_json(in_research(candidate_path))
    def masked(data,sha):
        file_rows=[r for r in data["files"] if r["path"].replace("\\","/")=="MaddenMods.dll"]
        assets=[a for m in data["mods"] for a in m.get("assets",[])
                if m["id"]=="borderless-window" and a["id"]=="display-dll"]
        sim.need(len(file_rows)==len(assets)==1,"Receipt missing unique DLL file/asset pin")
        for row in file_rows+assets:
            sim.need(row["sha256"].lower()==sha,"Receipt runtime hash does not agree")
            row["sha256"]="paired-runtime"
        return data
    sim.need(masked(parent,parent_sha)==masked(candidate,candidate_sha),
             "Candidate receipt differs from exact parent outside the authorized runtime hashes")


def create_plan(args):
    folder = named_path(OUT, args.name)
    sim.need(not folder.exists(), "Experiment already exists; choose a new name")
    source = named_path(RUNS, args.source_run) if len(args.source_run) <= 24 else RUNS / args.source_run
    sim.need(source.parent == RUNS and source.resolve() == source and source.is_dir() and
             re.fullmatch(r"Run-[A-Za-z0-9_-]{1,43}", source.name), "Invalid source run")
    cfg_path, state_path = source/"run.json", source/"state.json"
    cfg, journal = stable_json(cfg_path), stable_json(state_path)
    sim.need(journal.get("step") == "complete", "Source run is not complete")
    base = require_pins(cfg)
    seed, ledger = in_research(args.seed), in_research(args.ledger)
    meta = native_seed(seed, ledger, cfg, journal)
    installation = read_install(args.parent_install, cfg, args.parent_bridge)
    if not args.aa:
        sim.need(args.parent_runtime and args.parent_receipt,
                 "A/B requires archived parent runtime and receipt for an independently recoverable comparison")
        parent_runtime=in_research(args.parent_runtime); parent_receipt=in_research(args.parent_receipt)
        sim.need(hash_file(parent_runtime)==base["runtime_pins"]["MaddenMods.dll"] and
                 hash_file(parent_receipt)==base["runtime_pins"]["madden05-build.json"],
                 "Parent restore artifacts do not match source run")
        installation |= {"runtime_artifact":str(parent_runtime),"receipt_artifact":str(parent_receipt)}
        # Explicitly pinned challenger DLL + receipt; no other changes permitted for this study.
        runtime = in_research(args.challenger_runtime)
        receipt = in_research(args.challenger_receipt)
        changed = json.loads(sim.stable_read(receipt).decode("utf-8-sig"))
        sim.need(isinstance(changed, dict), "Challenger receipt must be valid JSON")
        candidate = {"pins": dict(base["pins"]), "runtime_pins": dict(base["runtime_pins"])}
        candidate["runtime_pins"]["MaddenMods.dll"] = hash_file(runtime)
        candidate["runtime_pins"]["madden05-build.json"] = hash_file(receipt)
        sim.need(candidate["runtime_pins"]["MaddenMods.dll"] != base["runtime_pins"]["MaddenMods.dll"],
                 "Runtime is unchanged; use --aa")
        receipt_runtime_change(parent_receipt,receipt,base["runtime_pins"]["MaddenMods.dll"],
                               candidate["runtime_pins"]["MaddenMods.dll"])
        candidate_install = read_install(args.challenger_install, candidate, args.challenger_bridge)
        # In-place replacement of the existing runtime and associated receipt only.
        challenger = candidate | candidate_install | {
            "runtime_artifact": str(runtime), "receipt_artifact": str(receipt)}
    else:
        challenger = base | installation
    sim.need(meta["year"] + 2 <= 30, "Two seasons would cross the franchise limit")
    slug = "".join("ACDEFHJKLMNPRTUV"[int(x,16)] for x in hashlib.sha256((args.name.casefold()+meta["sha256"]).encode()).hexdigest()[:5])
    order = list(ARM_NAMES)
    if int(hashlib.sha256(f"{args.design_seed}|{args.name}|{meta['sha256']}".encode()).hexdigest(),16)%2:
        order.reverse()
    design = {"execution_order": order,"randomization_seed":args.design_seed,
              "primary_outcome":args.primary_outcome,"meaningful_effect":args.meaningful_effect,
              "directionally_improved_offline_paths":args.directional_paths,
              "guardrails":args.guardrails,"independent_pair_budget":6}
    sim.need(args.aa or (args.primary_outcome and args.meaningful_effect is not None and args.meaningful_effect>0
                        and args.guardrails), "Challenger requires predeclared primary outcome, effect and guardrails")
    arms = {}
    for i, arm in enumerate(ARM_NAMES):
        slot = "AA"+slug+("A" if i==0 else "C")
        run = "Run-Pair-"+args.name+"-"+("P" if i == 0 else "C")
        sim.need(not (RUNS/run).exists() and not (ARCHIVE/run).exists(),
                 f"Branch run already exists: {run}")
        live=Path(cfg["game"])/"Saves"
        sim.need(not any((live/directory/(slot+ext)).exists() for directory,ext in
                         (("Saved",".fra"),("Progression",".fra.progression"),("Progression",".progression"))),
                 f"Branch live slot already exists: {slot}")
        arms[arm] = (base | installation if i == 0 else challenger) | {"slot": slot, "run": run}
    return folder, {"schema": 1, "audit_version": "2.8.3", "name": args.name,
                    "mode": "A/A" if args.aa else "parent/challenger",
                    "randomness": "Matched starting bytes; native RNG equivalence is not established.",
                    "launchable": meta["label"] == "Camp", "source_run": source.name,
                    "source_run_sha256": hash_file(cfg_path), "source_state_sha256": hash_file(state_path),
                    "seed_path": str(seed), "ledger_path": str(ledger), "seed": meta,
                    "game": cfg["game"], "display_base": cfg["display_base"],
                    "reference_pin": full.reference_pin(), "design":design, "seasons": 2,
                    "detail": args.detail,"before_market":args.before_market, "finish_offseason": False, "arms": arms}


def branch_files(folder, plan, arm):
    slot = plan["arms"][arm]["slot"] + ".fra"
    return folder/arm/"Saved"/slot, folder/arm/"Progression"/((Path(slot).stem if plan["seed"]["ledger_version"]=="NPRT003" else slot)+".progression")


def validate_pair(folder, plan):
    sim.need(plan["schema"] == 1 and plan["name"] == folder.name and
             plan["seasons"] == 2 and plan["detail"] in ("all","lean") and not plan["finish_offseason"],
             "Invalid experiment manifest")
    sim.need(plan["game"] == str(ROOT/"MaddenNext27"), "Unexpected game installation")
    sim.need(not plan.get("before_market") or plan["detail"]=="lean","BeforeMarket diagnostics require the supported lean route")
    sim.need(plan["launchable"] == (plan["seed"]["label"] == "Camp"), "Inconsistent start phase")
    sim.need(full.reference_pin() == plan["reference_pin"], "Screen references changed since plan")
    source = RUNS/plan["source_run"]
    sim.need(hash_file(source/"run.json") == plan["source_run_sha256"] and
             hash_file(source/"state.json") == plan["source_state_sha256"], "Source journal changed")
    for arm in ARM_NAMES:
        branch = plan["arms"][arm]
        require_pins(branch)
        sim.need(hash_file(in_research(branch["bridge"])) == branch["offline_sha256"] and
                 hash_file(in_research(branch["installation"])) == branch["installation_sha256"],
                 f"{arm} offline model or installation record changed")
        if "runtime_artifact" in branch:
            sim.need(hash_file(in_research(branch["runtime_artifact"]))==branch["runtime_pins"]["MaddenMods.dll"] and
                     hash_file(in_research(branch["receipt_artifact"]))==branch["runtime_pins"]["madden05-build.json"],
                     "Challenger runtime or receipt artifact changed")
        save, ledger = branch_files(folder, plan, arm)
        sim.need(hash_file(save) == plan["seed"]["sha256"] and hash_file(ledger) == plan["seed"]["ledger_sha256"],
                 f"{arm} copied seed or ledger changed")
        sim.need(full._valid_progression_ledger(sim.stable_read(ledger),
                 full._progression_save_hash(sim.stable_read(save)),
                 plan["seed"]["ledger_version"].encode("ascii")+b"\0"), "Invalid branch ledger")
    sim.need(plan["arms"]["parent"]["pins"] == plan["arms"]["challenger"]["pins"], "Database mismatch")
    if plan["mode"]!="A/A":
        a,b=(plan["arms"][arm] for arm in ARM_NAMES)
        receipt_runtime_change(a["receipt_artifact"],b["receipt_artifact"],
                               a["runtime_pins"]["MaddenMods.dll"],b["runtime_pins"]["MaddenMods.dll"])
    changes = {k for k in set(plan["arms"]["parent"]["runtime_pins"]) | set(plan["arms"]["challenger"]["runtime_pins"])
               if plan["arms"]["parent"]["runtime_pins"].get(k) != plan["arms"]["challenger"]["runtime_pins"].get(k)}
    sim.need(changes == (set() if plan["mode"] == "A/A" else {"MaddenMods.dll","madden05-build.json"}),
             "Unexpected runtime changes or mode")
    sim.need(plan["arms"]["parent"]["slot"] != plan["arms"]["challenger"]["slot"] and
             plan["arms"]["parent"]["run"] != plan["arms"]["challenger"]["run"], "Arms must be distinct")
    return plan


def write_plan(folder, plan):
    # Existing destination is rejected, and the plan is published last.
    OUT.mkdir(parents=True, exist_ok=True)
    sim.need(OUT.resolve() == OUT, "Output directory redirected")
    folder.mkdir()
    raw, ledger = sim.stable_read(Path(plan["seed_path"])), sim.stable_read(Path(plan["ledger_path"]))
    sim.need(sim.sha(raw) == plan["seed"]["sha256"] and sim.sha(ledger) == plan["seed"]["ledger_sha256"],
             "Source pair changed while preparing")
    for arm in ARM_NAMES:
        save, comp = branch_files(folder, plan, arm)
        for path, data in ((save, raw), (comp, ledger)):
            path.parent.mkdir(parents=True)
            sim.publish(path, data)
    validate_pair(folder, plan)
    sim.record(folder/"plan.json", plan)


def load_plan(path):
    path = regular_file(path)
    sim.need(path.name == "plan.json" and path.parent.parent == OUT,
             "Use this tool's generated plan.json under Paired Experiments")
    return validate_pair(path.parent, stable_json(path)), path


def guard_live(path, arm, *, fresh):
    plan, path = load_plan(path)
    sim.need(plan["launchable"], "Reg/Post seeds are diagnostic only; load and manually create a common Camp first")
    branch = plan["arms"][arm]
    game = Path(plan["game"])
    sim.need(sim.build_pins(game) == branch["pins"] and sim.runtime_pins(game) == branch["runtime_pins"],
             f"Installed build or receipt does not match the {arm} pins")
    slot = game/"Saves"/"Saved"/(branch["slot"]+".fra")
    ledger = full.progression_path(slot,plan["seed"]["ledger_version"])
    for file in (slot, ledger):
        regular_file(file)
    if fresh:
        sim.need(hash_file(slot) == plan["seed"]["sha256"] and hash_file(ledger) == plan["seed"]["ledger_sha256"],
                 "Live slot is not the exact planned clone; do not save or recreate it")
        sim.need(not (RUNS/branch["run"]).exists() and not (ARCHIVE/branch["run"]).exists(),
                 "Run already exists; use explicit resume")
    else:
        cfg = stable_json(RUNS/branch["run"]/"run.json")
        guard_cfg(cfg, plan, path, arm, resume=True)
    return plan, path


def guard_cfg(cfg, plan, path, arm, resume=False):
    branch = plan["arms"][arm]
    want = {"game": plan["game"], "slot": branch["slot"], "seed_sha256": plan["seed"]["sha256"],
            "first_year": plan["seed"]["year"], "display_base": plan["display_base"],
            "seasons": 2, "detail": plan["detail"], "finish_offseason": False,
            "options": plan["seed"]["options"], "reference_pin": plan["reference_pin"],
            "progression_ledger_version": plan["seed"]["ledger_version"],
            "pins": branch["pins"], "runtime_pins": branch["runtime_pins"]}
    sim.need(all(cfg.get(k) == v for k, v in want.items()), "Run config differs from paired plan")
    sim.need(bool(cfg.get("paired_before_market"))==bool(plan.get("before_market")),"Run market boundary option differs from paired plan")
    token = {"plan_sha256": hash_file(path), "arm": arm, "name": plan["name"]}
    if resume:
        sim.need(cfg.get("paired_experiment") == token, "Run was not started with this paired plan")
        if arm=="challenger" and plan["mode"]=="parent/challenger" and branch.get("calibration") in (70,71):
            seed,comp=branch_files(path.parent,plan,arm)
            gate={k:branch[k] for k in ("calibration","bridge","offline_sha256")}
            gate.update(seed_path=str(seed),ledger_path=str(comp))
            sim.need(cfg.get("paired_parity")==gate,"Prospective resume requires the original exact parity gate")

    return token


def reference_population():
    path = ROOT/"Madden Mods"/"Database"/"Research"/"Rosters"/"Distribution"/"ratings.csv"
    ref = Counter()
    for row in csv.DictReader(path.open()):
        if row["population"] == "active" and row["kind"] == "integer" and row["position"] in NATURAL:
            ref[GROUPS[NATURAL.index(row["position"])]] += int(row["target"])
    sim.need(sum(ref.values()) == 1759, "Unexpected approved reference population")
    return ref


def metrics(raw, label, y):
    facts = full.audit(raw, label, y)
    tables = {k: sim.read_table(raw,a,b) for k,a,b in sim.directory(raw)[1]}
    rows = lambda k, f: list(sim.active_records(raw,tables[k],f.split(),k))
    pl = rows("PLAY","PGID POID PFNA PLNA TGID PPOS POVR PAGE PYRP PCSA "+" ".join(ATTR))
    club = [p for p in pl if p["TGID"] < 32]
    pp = [p for p in club if p["PPOS"] not in (2,19,20)]
    fa = [p for p in pl if p["TGID"] == 1009]
    ref = reference_population()
    cap=facts["rules_raw"]["SCAD"]
    charged=[100*(t["player_charges_usd"]+t["current_penalty_usd"])/cap for t in facts["teams"]]
    out = {"club_players":len(club),"position_mean_ovr":statistics.mean(p["POVR"] for p in pp),
           "position_mean_age":statistics.mean(p["PAGE"] for p in pp),"fa":len(fa),
           "cap_usage_pct":statistics.mean(charged), "cap_median_pct":statistics.median(charged),
           "stored_cap_usage_pct":statistics.mean(100*t["payroll_usd"]/cap for t in facts["teams"]),
           "cap_over_count":sum(x>100 for x in charged),
           "cap_payroll_residuals":sum(t["payroll_residual_usd"] != 0 for t in facts["teams"]),
           "fa_QB":sum(p["PPOS"]==0 for p in fa),"fa_K":sum(p["PPOS"]==19 for p in fa),"fa_P":sum(p["PPOS"]==20 for p in fa)}
    for level in (85,90,95,99):
        elite=[p for p in pp if p["POVR"]>=level]
        out[f"position_{level}plus"] = 1695*len(elite)/len(pp)
        out[f"position_{level}plus_age"] = statistics.mean(p["PAGE"] for p in elite) if elite else None
    for lo,hi in ((50,59),(60,64)):
        count=sum(lo<=p["POVR"]<=hi for p in pp)
        out[f"position_band_{lo}_{hi}_normalized_count"]=1695*count/len(pp)
        out[f"position_band_{lo}_{hi}_pct"]=100*count/len(pp)
    for lo,hi in zip(BANDS,BANDS[1:]):
        out[f"position_band_{lo}_{hi-1}_pct"] = 100*sum(lo<=p["POVR"]<hi for p in pp)/len(pp)
    out["FA_mean_age"]=statistics.mean(p["PAGE"] for p in fa) if fa else None
    for lo,hi in ((0,49),(50,59),(60,64),(65,69),(70,79),(80,89),(90,99)):
        out[f"FA_band_{lo}_{hi}_count"]=sum(lo<=p["POVR"]<=hi for p in fa)
    for g in sorted(set(GROUPS)-{"FB"}):
        free=[p for p in fa if GROUPS[p["PPOS"]]==g]
        out[f"{g}_FA_signable_count"]=len(free)
        out[f"{g}_FA_mean_age"]=statistics.mean(p["PAGE"] for p in free) if free else None
        for lo,hi in ((0,49),(50,59),(60,64),(65,69),(70,79),(80,89),(90,99)):
            out[f"{g}_FA_band_{lo}_{hi}_count"]=sum(lo<=p["POVR"]<=hi for p in free)

        for level in (60,65,70,75,80,85,90):
            out[f"{g}_FA_{level}plus"]=sum(p["POVR"]>=level for p in free)
        q = [p for p in club if GROUPS[p["PPOS"]]==g]
        out[f"{g}_club"] = len(q)
        out[f"{g}_rookie_count"] = sum(p["PYRP"]==0 for p in q)
        for level in (85,90,95,99):
            elite = [p["PAGE"] for p in q if p["POVR"]>=level]
            out[f"{g}_{level}plus_age"] = statistics.mean(elite) if elite else None
            out[f"{g}_{level}plus"] = (sum(p["POVR"]>=level for p in q) if g=="QB" else
                                     ref[g]*sum(p["POVR"]>=level for p in q)/max(1,len(q)))
        out[f"{g}_age"] = statistics.mean(p["PAGE"] for p in q) if q else None
        out[f"{g}_top10_age"] = statistics.mean(p["PAGE"] for p in sorted(q,key=lambda p:(-p["POVR"], p["PGID"]))[:10]) if q else None
    if label == "Post":
        games = [g for g in rows("SCHD","SEWT SEWN GSTA GHSC GASC GHTG GATG") if g["SEWT"]==25]
        sim.need(len(games)==272 and len({(g["SEWN"],g["GHTG"],g["GATG"]) for g in games})==272,
                 "Post regular schedule is not 272 distinct games")
        n = Counter(t for g in games for t in (g["GHTG"],g["GATG"]))
        sim.need(n==Counter({t:17 for t in range(32)}),"Regular schedule team count mismatch")
        out["points_per_team_game"] = sum(g["GHSC"]+g["GASC"] for g in games)/544
        out["regular_games"] = len(games)
        scores = [(g["SEWN"],g["GHTG"],g["GATG"],g["GHSC"],g["GASC"]) for g in games]
        out["schedule_score_sha256"] = sim.sha(json.dumps(sorted(scores)).encode())
    out["player_state_sha256"] = sim.sha(json.dumps(sorted(pl,key=lambda p:(p["PGID"],p["POID"],p["PFNA"],p["PLNA"])),sort_keys=True).encode())
    out["contract_sha256"] = sim.sha(json.dumps(facts["contracts"],sort_keys=True).encode())
    return out


def player_distance(raw_a,raw_b):
    """Exact stable identity and rating differences at one common checkpoint."""
    def players(raw):
        phase=full.phase(raw)["SEYR"]
        ents={k:(a,b) for k,a,b in sim.directory(raw)[1]}
        t=sim.read_table(raw,*ents["PLAY"])
        fields="PGID POID PFNA PLNA PAGE PYRP TGID PPOS POVR PCSA PCON PCYL PSBO".split()+ATTR
        rows=list(sim.active_records(raw,t,fields,"PLAY"))
        result={}
        for q in rows:
            k=(q["PGID"],q["POID"],q["PFNA"],q["PLNA"],phase-q["PAGE"],phase-q["PYRP"])
            sim.need(k not in result,"Duplicate player identity at common checkpoint")
            result[k]=q
        return result
    a,b=players(raw_a),players(raw_b)
    keys=set(a)&set(b)
    compare_keys=("TGID","PPOS","POVR","PCSA","PCON","PCYL","PSBO",*ATTR)
    counts={k:sum(a[i][k]!=b[i][k] for i in keys) for k in compare_keys}
    return {"parent_players":len(a),"challenger_players":len(b),"matched_players":len(keys),
            "parent_only_players":len(set(a)-set(b)),"challenger_only_players":len(set(b)-set(a)),
            "different_by_field":counts,
            "FA_membership_difference":sum((a[i]["TGID"]==1009)!=(b[i]["TGID"]==1009) for i in keys),
            "club_membership_difference":sum((a[i]["TGID"]<32)!=(b[i]["TGID"]<32) for i in keys),
            "any_rating_difference":sum(any(a[i][k]!=b[i][k] for k in ("POVR",*ATTR)) for i in keys)}


def rating_flow(before, after):
    """Annual matched club-to-club observed transitions (not retirement inference)."""
    def extract(raw):
        year=full.phase(raw)["SEYR"]
        entries={k:(a,b) for k,a,b in sim.directory(raw)[1]}
        table=sim.read_table(raw,*entries["PLAY"])
        fields="PGID POID PFNA PLNA PYRP PPOS POVR TGID PAGE".split()
        players={}
        for p in sim.active_records(raw,table,fields,"PLAY"):
            ident=(p["PGID"],p["POID"],p["PFNA"],p["PLNA"])
            if ident in players:
                raise ValueError("Non-unique player identity in rating flow")
            players[ident]=p
        return players
    a,present=extract(before),extract(after)
    max_delta=max(1,full.phase(after)["SEYR"]-full.phase(before)["SEYR"])
    invalid={k for k in a.keys()&present.keys() if not (
        0<=present[k]["PAGE"]-a[k]["PAGE"]<=max_delta and
        0<=present[k]["PYRP"]-a[k]["PYRP"]<=max_delta and
        abs((present[k]["PAGE"]-a[k]["PAGE"])-(present[k]["PYRP"]-a[k]["PYRP"]))<=1)}
    b={k:x for k,x in present.items() if k not in invalid}
    result={"identity_inconsistent_count":len(invalid),"max_allowed_age_experience_delta":max_delta}
    for g in sorted(set(GROUPS)-{"FB"}):
        origin=[(k,x) for k,x in a.items() if GROUPS[x["PPOS"]]==g]
        result[f"{g}_FA_start"]=sum(x["TGID"]==1009 for k,x in origin)
        result[f"{g}_FA_end"]=sum(x["TGID"]==1009 and GROUPS[x["PPOS"]]==g for x in b.values())
        result[f"{g}_club_to_FA"]=sum(x["TGID"]<32 and k in b and b[k]["TGID"]==1009 for k,x in origin)
        result[f"{g}_FA_to_club"]=sum(x["TGID"]==1009 and k in b and b[k]["TGID"]<32 for k,x in origin)
        result[f"{g}_club_or_FA_missing"]=sum((x["TGID"]<32 or x["TGID"]==1009) and k not in present for k,x in origin)
        result[f"{g}_changed_pos"]=sum(k in b and x["PPOS"]!=b[k]["PPOS"] for k,x in origin)
        fa_origin=[(k,x) for k,x in origin if x["TGID"]==1009]
        missing=[x for k,x in fa_origin if k not in present]
        result[f"{g}_FA_missing_identity"]=len(missing)
        result[f"{g}_FA_to_inactive_other"]=sum(k in b and b[k]["TGID"]>=32 and b[k]["TGID"]!=1009 for k,x in fa_origin)
        result[f"{g}_FA_to_TGID1014"]=sum(k in b and b[k]["TGID"]==1014 for k,x in fa_origin)
        result[f"{g}_TGID1015_to_FA"]=sum(x["TGID"]==1015 and k in b and b[k]["TGID"]==1009 for k,x in origin)
        result[f"{g}_inactive_other_to_FA"]=sum(x["TGID"]>=32 and x["TGID"]!=1009 and k in b and b[k]["TGID"]==1009 for k,x in origin)

        result[f"{g}_FA_to_FA"]=sum(k in b and b[k]["TGID"]==1009 for k,x in fa_origin)
        result[f"{g}_club_missing_identity"]=sum(x["TGID"]<32 and k not in present for k,x in origin)
        result[f"{g}_FA_identity_inconsistent"]=sum(k in invalid for k,x in fa_origin)
        result[f"{g}_new_FA_identity"]=sum(k not in a and x["TGID"]==1009 and GROUPS[x["PPOS"]]==g for k,x in b.items())
        result[f"{g}_FA_missing_age_LE25"]=sum(x["PAGE"]<=25 for x in missing)
        result[f"{g}_FA_missing_age_GE30"]=sum(x["PAGE"]>=30 for x in missing)
        for lo,hi in ((0,49),(50,59),(60,64),(65,69),(70,79),(80,89),(90,99)):
            result[f"{g}_FA_missing_band_{lo}_{hi}"]=sum(lo<=x["POVR"]<=hi for x in missing)

        cohort=[(x,b[k]) for k,x in a.items() if k in b and
                x["TGID"]<32 and b[k]["TGID"]<32 and
                GROUPS[x["PPOS"]]==GROUPS[b[k]["PPOS"]]==g]
        for low,high in ((80,85),(85,90),(90,95)):
            den=sum(low<=x["POVR"]<high for x,y in cohort)
            num=sum(low<=x["POVR"]<high<=y["POVR"] for x,y in cohort)
            result[f"{g}_{low}_{high-1}_to{high}_count"]=num
            result[f"{g}_{low}_{high-1}_to{high}_denominator"]=den
            result[f"{g}_{low}_{high-1}_to{high}_pct"]=100*num/den if den else None
        den=sum(x["POVR"]>=90 for x,y in cohort)
        num=sum(x["POVR"]>=90>y["POVR"] for x,y in cohort)
        result[f"{g}_90plus_to_below90_count"]=num
        result[f"{g}_90plus_to_below90_denominator"]=den
        result[f"{g}_90plus_to_below90_pct"]=100*num/den if den else None
    return result


def young_low_cohort(initial, endpoint):
    def extract(raw):
        year=full.phase(raw)["SEYR"]
        entries={k:(a,b) for k,a,b in sim.directory(raw)[1]}
        table=sim.read_table(raw,*entries["PLAY"])
        fields="PGID POID PFNA PLNA PYRP PPOS POVR TGID PAGE".split()
        players={}
        for x in sim.active_records(raw,table,fields,"PLAY"):
            k=(x["PGID"],x["POID"],x["PFNA"],x["PLNA"])
            sim.need(k not in players,"Duplicate identity in fixed cohort")
            players[k]=x
        return players
    before,after=extract(initial),extract(endpoint)
    max_delta=max(1,full.phase(endpoint)["SEYR"]-full.phase(initial)["SEYR"])
    cohort=[(k,x) for k,x in before.items() if x["TGID"]<32 and x["PAGE"]<=25
            and 0<=x["PYRP"]<=3 and 60<=x["POVR"]<=64 and x["PPOS"] not in (2,19,20)]
    result={}
    for g in ("ALL","QB","nonQB"):
        origins=[(k,x) for k,x in cohort if g=="ALL" or (g=="QB")== (x["PPOS"]==0)]
        den=len(origins); cnt=Counter()
        for k,x in origins:
            y=after.get(k)
            if y is None:cnt["missing_identity"]+=1;continue
            if not (0<=y["PAGE"]-x["PAGE"]<=max_delta and 0<=y["PYRP"]-x["PYRP"]<=max_delta and
                    abs((y["PAGE"]-x["PAGE"])-(y["PYRP"]-x["PYRP"]))<=1):
                cnt["identity_inconsistent"]+=1;continue
            if y["TGID"]==1009:cnt["FA"]+=1;continue
            if not y["TGID"]<32:cnt["inactive_other"]+=1;continue
            if GROUPS[y["PPOS"]]!=GROUPS[x["PPOS"]]:cnt["club_changed_group"]+=1;continue
            cnt["same_group_club"]+=1
            if y["POVR"]>=65:cnt["same_group_club65plus"]+=1
            if 65<=y["POVR"]<=69:cnt["same_group_club65_69"]+=1
            if y["POVR"]<60:cnt["same_group_club_below60"]+=1
            if 60<=y["POVR"]<=64:cnt["same_group_club60_64"]+=1
        result[f"{g}_origin_denominator"]=den
        for k in ("missing_identity","identity_inconsistent","FA","inactive_other","club_changed_group","same_group_club",
                  "same_group_club65plus","same_group_club65_69","same_group_club_below60","same_group_club60_64"):
            result[f"{g}_{k}_count"]=cnt[k]
            result[f"{g}_{k}_pct"]=100*cnt[k]/den if den else None
    return result


def read_results(plan, path, arm, partial=False):
    branch = plan["arms"][arm]
    run = RUNS/branch["run"]
    if partial and not (run/"run.json").exists():
        return {},["not started"]
    cfg,state = stable_json(run/"run.json"),stable_json(run/"state.json")
    guard_cfg(cfg,plan,path,arm,resume=True)
    sim.need(partial or state["step"]=="complete","Incomplete paired run")
    if cfg.get("paired_parity") and state["step"]=="complete":
        sim.need(state.get("verified_paired_parity")=={k:v for k,v in state.get("checkpoint_hashes",{}).items() if not k.startswith("BeforeMarket")},
                 "Completed prospective arm is missing exact saved checkpoint parity receipts")

    folder=sim.archive_directory(run,cfg)
    rows_out={}
    # Check every recorded save/ledger, including detailed offseason captures.
    for key,digest in sorted(state.get("checkpoint_hashes",{}).items()):
        m=re.fullmatch(r"(Camp|Pre|Reg|Post|RFA|ReSign|BeforeFA|AfterFA|BeforeMarket)(\d{4})",key)
        sim.need(m is not None,"Unexpected checkpoint label: "+key)
        label,display=m.groups(); y=int(display)-plan["display_base"]
        sim.need(plan["seed"]["year"] <= y < plan["seed"]["year"]+2,"Unexpected checkpoint year")
        save=regular_file(folder/(key+".fra"))
        raw=sim.stable_read(save)
        sim.need(sim.sha(raw)==digest,"Checkpoint hash mismatch: "+key)
        comp=sim.stable_read(regular_file(full.progression_path(save)))
        sim.need(full._valid_progression_ledger(comp,full._progression_save_hash(raw),
                 plan["seed"]["ledger_version"].encode("ascii")+b"\0"),"Checkpoint ledger mismatch")
        data=metrics(raw,label,y)
        initial=sim.stable_read(branch_files(path.parent,plan,arm)[0])
        data |= {"young60_64_fixed_"+k:v for k,v in young_low_cohort(initial,raw).items()}
        rows_out[key]={"save_sha256":digest,"ledger_sha256":sim.sha(comp),"ledger_seed":int.from_bytes(comp[16:24],"little"),"metrics":data,"save_path":str(save)}
    y=plan["seed"]["year"]+plan["display_base"]
    required={f"{tag}{yr}" for yr in (y,y+1) for tag in ("Reg","Post")}
    if plan["detail"]=="all":
        required.update({f"Pre{yr}" for yr in (y,y+1)})
        required.update({f"{tag}{y}" for tag in ("RFA","ReSign","BeforeFA","AfterFA")})
    required.add(f"Camp{y+1}")
    if plan.get("before_market"):
        required.add(f"BeforeMarket{y}")
    sim.need(partial or required <= set(rows_out),"Missing scheduled checkpoint(s): "+str(required-set(rows_out)))
    for a,b in ((f"Reg{y}",f"Reg{y+1}"),(f"Post{y}",f"Camp{y+1}"),
                 (f"Post{y}",f"BeforeMarket{y}"),(f"BeforeMarket{y}",f"Camp{y+1}")):
        if a in rows_out and b in rows_out:
            rows_out[f"Flow{a}_{b}"]={"metrics":rating_flow(
                sim.stable_read(folder/f"{a}.fra"),sim.stable_read(folder/f"{b}.fra"))}
    flags=sorted(p.name for p in run.glob("pause-*.json"))
    if state["step"]!="complete":
        flags += [f"Incomplete: {state['step']} / {state.get('cursor')}"]
    return rows_out, flags


def compare(plan, path, partial=False):
    base,bflags=read_results(plan,path,"parent",partial=partial)
    challenger,cflags=read_results(plan,path,"challenger",partial=partial)
    sim.need(partial or set(base)==set(challenger),"Paired archive labels differ")
    paired={}
    for label in sorted(set(base)&set(challenger)):
        a,b=base[label]["metrics"],challenger[label]["metrics"]
        numeric={k:b[k]-v for k,v in a.items() if isinstance(v,(int,float)) and isinstance(b[k],(int,float))}
        if label.startswith("Flow"):
            paired[label]={"parent":a,"challenger":b,"delta_challenger_minus_parent":numeric}
            continue
        paired[label]={"parent":a,"challenger":b,"delta_challenger_minus_parent":numeric,
                       "native_save_equal":base[label]["save_sha256"]==challenger[label]["save_sha256"],
                       "ledger_equal":base[label]["ledger_sha256"]==challenger[label]["ledger_sha256"],
                       "progression_seed_equal":base[label].get("ledger_seed")==challenger[label].get("ledger_seed"),
                       "contract_equal":a.get("contract_sha256")==b.get("contract_sha256"),
                       "player_state_equal":a["player_state_sha256"]==b["player_state_sha256"],
                       "schedule_score_equal":(a["schedule_score_sha256"]==b["schedule_score_sha256"]
                                                if "schedule_score_sha256" in a else None)}
        if "save_path" in base[label] and "save_path" in challenger[label]:
            raw_a=sim.stable_read(regular_file(base[label]["save_path"]))
            raw_b=sim.stable_read(regular_file(challenger[label]["save_path"]))
            sim.need(sim.sha(raw_a)==base[label]["save_sha256"] and sim.sha(raw_b)==challenger[label]["save_sha256"],
                     "A common checkpoint changed while comparing")
            paired[label]["player_distance"]=player_distance(raw_a,raw_b)
    return {"mode":plan["mode"], "design":plan["design"], "independent_pairs":1, "interpretation":
            "Matched-state observations; A/A measures reproducibility, not an assumed common native RNG. "
            "No statistical inference or full audit pass. Strict live progression parity, annual rollover, "
            "and any manual intervention assessment remain separate mandatory checks.",
            "parent_pause_files":bflags,"challenger_pause_files":cflags,
            "partial":partial, "parent_only":{k:base[k] for k in set(base)-set(challenger)},
            "challenger_only":{k:challenger[k] for k in set(challenger)-set(base)}, "paired":paired}


def driver_command(plan,path,arm,resume=False):
    b=plan["arms"][arm]
    args=[sys.executable,"-B",str(full.HERE/"full_simulator.py"),"--game",plan["game"],
          "--run",str(RUNS/b["run"]),"--paired-plan",str(path),"--paired-arm",arm]
    args+=(["--resume"] if resume else ["--slot",b["slot"],"--seasons","2","--detail",plan["detail"],
            "--stop-before-final-offseason","--base-year",str(plan["display_base"])])
    return "& " + " ".join('"' + a + '"' for a in args)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="cmd",required=True)
    a=sub.add_parser("prepare",help="read-only by default; --write creates disposable branch archives")
    for x in ("name","source-run","seed","ledger","parent-install","parent-bridge"):
        a.add_argument("--"+x,required=True)
    a.add_argument("--aa",action="store_true")
    a.add_argument("--before-market",action="store_true",help="Capture the stable verified pre-market offseason schedule in lean route")
    a.add_argument("--detail",choices=("all","lean"),default="all",help="Predeclare all detailed checkpoints or core Camp/Reg/Post route")
    a.add_argument("--design-seed",type=int,default=20261223)
    a.add_argument("--primary-outcome",help="Specific predeclared outcome, with units/direction")
    a.add_argument("--meaningful-effect",type=float,help="Absolute effect size in outcome units")
    a.add_argument("--directional-paths",type=int,choices=range(13))
    a.add_argument("--guardrails",help="Predeclared guardrails and interpretation")
    for x in ("parent-runtime","parent-receipt","challenger-runtime","challenger-receipt","challenger-install","challenger-bridge"):
        a.add_argument("--"+x)
    a.add_argument("--write",action="store_true")
    for name in ("verify","check-live","compare"):
        a=sub.add_parser(name)
        a.add_argument("plan",type=Path)
        if name=="check-live":
            a.add_argument("--arm",choices=ARM_NAMES,required=True)
            a.add_argument("--resume",action="store_true")
        if name=="compare":
            a.add_argument("--partial",action="store_true",help="Preserve verified common and unmatched checkpoints from incomplete runs")
            a.add_argument("--write",action="store_true")
    args=p.parse_args()
    try:
        if args.cmd=="prepare":
            keys=(args.challenger_runtime,args.challenger_receipt,args.challenger_install,args.challenger_bridge)
            sim.need((args.aa and not any(keys)) or (not args.aa and all(keys)),
                     "Use --aa or supply all four challenger inputs")
            sim.need(not args.before_market or args.detail=="lean","Market boundary diagnostics require --detail lean")
            folder, plan=create_plan(args)
            if args.write:write_plan(folder,plan)
            print(json.dumps({"action":"prepared" if args.write else "dry-run","folder":str(folder),"plan":plan},indent=2))
            if not plan["launchable"]:print("Diagnostic only. Fresh driver startup requires a saved Training Camp.")
        elif args.cmd=="verify":
            plan,path=load_plan(args.plan)
            print("Verified identical archived seed/ledger bytes, source journal and all pins.")
            if not plan["launchable"]:print("Reg/Post diagnostic only; not launchable directly.")
            else:
                for arm in plan["design"]["execution_order"]:
                    print(arm,branch_files(path.parent,plan,arm),driver_command(plan,path,arm))
        elif args.cmd=="check-live":
            plan,path=guard_live(args.plan,args.arm,fresh=not args.resume)
            print("Verified exact installed pins and branch slot. No UI input sent.")
            print(driver_command(plan,path,args.arm,args.resume))
        else:
            plan,path=load_plan(args.plan)
            report=compare(plan,path,partial=args.partial)
            if args.write:
                sim.record(path.parent/("PartialComparison.json" if args.partial else "Comparison.json"),report)
            print(json.dumps(report,indent=2))
    except (OSError,ValueError,KeyError,full.Wait) as exc:
        p.exit(2,str(exc)+"\n")


if __name__=="__main__":
    main()
