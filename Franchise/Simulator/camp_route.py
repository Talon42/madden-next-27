"""Guarded one-pass camp exit. Requires reviewed, full Madden client reference frames."""
import argparse
from dataclasses import dataclass
from io import BytesIO
import os
import sys
from pathlib import Path
import time

from PIL import Image, ImageChops, ImageStat

import camp_probe as probe
import simulator as sim

ORDER = {
    "start": ("camp",),
    "camp": ("preseason-confirm",),
    "preseason-confirm": ("schedule-select",),
    "schedule-select": ("tv-contract", "preseason-ready"),
    "tv-contract": ("preseason-ready",),
    "preseason-ready": (),
}
PRESEASON_ORDER = {
    "start": ("preseason-hub",),
    "preseason-hub": ("simulate-menu",),
    "simulate-menu": ("simulate-entire-preseason",),
    "simulate-entire-preseason": ("advance-to-regular",),
    "advance-to-regular": ("regular-ready",),
    "regular-ready": (),
}

REGULAR_ORDER = {
    "start": ("regular-hub",),
    "regular-hub": ("regular-sim-menu",),
    "regular-sim-menu": ("trade-deadline", "simulate-entire-regular"),
    "trade-deadline": ("simulate-entire-regular",),
    "simulate-entire-regular": ("wild-card",),
    "wild-card": (),
}

POSTSEASON_ORDER = {
    "start": ("wild-card",),
    "wild-card": ("playoff-sim-menu",),
    "playoff-sim-menu": ("simulate-entire-playoffs",),
    "simulate-entire-playoffs": ("super-bowl",),
    "super-bowl": ("super-bowl-sim-menu",),
    "super-bowl-sim-menu": ("pro-bowl",),
    "pro-bowl": ("pro-bowl-sim-menu",),
    "pro-bowl-sim-menu": ("advance-to-owner",),
    "advance-to-owner": (),
}

# Replace the three intermediate stops with the next leg's opening screen.
FULL_ORDER = {
    **ORDER,
    **{k:v for k,v in PRESEASON_ORDER.items() if k != "start"},
    **{k:v for k,v in REGULAR_ORDER.items() if k != "start"},
    **{k:v for k,v in POSTSEASON_ORDER.items() if k != "start"},
}
del FULL_ORDER["preseason-ready"], FULL_ORDER["regular-ready"]
FULL_ORDER["schedule-select"] = ("tv-contract", "preseason-hub")
FULL_ORDER["tv-contract"] = ("preseason-hub",)
FULL_ORDER["advance-to-regular"] = ("regular-hub",)
RESUME_SCHEDULE_ORDER = {k:v for k,v in FULL_ORDER.items() if k not in ("camp", "preseason-confirm")}
RESUME_SCHEDULE_ORDER["start"] = ("schedule-select",)

# The modal can disappear before the native simulation starts. The old
# hub is an allowed wait state only; it never authorizes a second click.
PASSIVE_HUBS = {
    "simulate-entire-preseason": {"preseason-hub"},
    "advance-to-regular": {"preseason-hub"},
    "simulate-entire-regular": {"regular-hub"},
    "simulate-entire-playoffs": {"wild-card"},
    "super-bowl-sim-menu": {"super-bowl"},
    "pro-bowl-sim-menu": {"pro-bowl"},
}

OFFSEASON_ORDER = {
    "start": ("confirm-owner-entry",),
    "confirm-owner-entry": ("owner-relocation", "owner-hub"),
    "owner-relocation": ("owner-hub",),
    "owner-hub": ("training-staff", "coach-vacancies", "confirm-offseason"),
    "training-staff": ("coach-vacancies", "confirm-offseason"),
    "coach-vacancies": ("confirm-offseason",),
    "confirm-offseason": ("offseason-hub",),
    "offseason-hub": ("confirm-start-season",),
    "confirm-start-season": ("next-camp",),
    "next-camp": (),
}
PASSIVE_HUBS.update({
    "training-staff": {"owner-hub"},
    "coach-vacancies": {"owner-hub"},
    "confirm-offseason": {"owner-hub"},
    "confirm-start-season": {"offseason-hub"},
})

YEAR_ORDER = {**FULL_ORDER, **{k:v for k,v in OFFSEASON_ORDER.items() if k != "start"}}
del YEAR_ORDER["advance-to-owner"]
YEAR_ORDER["pro-bowl-sim-menu"] = ("confirm-owner-entry",)
YEAR_ORDER["confirm-start-season"] = ("next-camp",)
FOCUS_GRACE = 30.0


@dataclass(frozen=True)
class Reference:
    image: Image.Image
    anchors: tuple
    button: tuple | None
    glyphs: bool = False

    @staticmethod
    def white_mask(crop):
        rgb = crop.convert("RGB").split()
        return ImageChops.darker(ImageChops.darker(rgb[0], rgb[1]), rgb[2]).point(
            [0] * 168 + [255] * 88
        )

    def errors(self, frame):
        result = []
        for box, _ in self.anchors:
            live, stock = frame.crop(box), self.image.crop(box)
            if not self.glyphs:
                value = sum(ImageStat.Stat(ImageChops.difference(live, stock)).mean) / 3
            else:
                live, stock = self.white_mask(live), self.white_mask(stock)
                union = ImageChops.lighter(live, stock).histogram()[255]
                difference = ImageChops.difference(live, stock).histogram()[255]
                value = 100 * difference / union if union else 100
            result.append(round(value, 2))
        return result

    def matches(self, frame):
        return frame.size == probe.SIZE and all(
            error <= tolerance for error, (_, tolerance) in zip(self.errors(frame), self.anchors)
        )


def load_references(run, order=ORDER):
    stages = tuple(k for k in order if k != "start" and not (order is YEAR_ORDER and k=="next-camp"))
    spec = sim.jsonread(run / "route.json")
    sim.need(set(spec) == set(stages), "Route needs all reviewed screen references")
    refs = {}
    w, h = probe.SIZE
    for stage in stages:
        cfg = spec[stage]
        data = sim.stable_read(run / (stage + ".png"))
        sim.need(sim.sha(data) == cfg["sha256"], f"Reference changed: {stage}")
        im = Image.open(BytesIO(data))
        sim.need(im.size == probe.SIZE, f"{stage}: use an exact normalized full-client frame")
        anchors = []
        for item in cfg["anchors"]:
            box, tol = tuple(item[:4]), item[4]
            x, y, r, b = box
            sim.need(0 <= x < r <= w and 0 <= y < b <= h and 0 < tol <= 18,
                     f"Invalid anchor or tolerance: {stage}")
            anchors.append((box, tol))
        sim.need(len(set(box for box, _ in anchors)) >= 3, f"Need three distinct anchors: {stage}")
        button = cfg["button"]
        if not order[stage]:
            sim.need(button is None, "A terminal screen must not have a button action")
        else:
            x, y = button
            sim.need(any(l <= x < r and t <= y < b for (l, t, r, b), _ in anchors),
                     f"Button must be in a checked anchor: {stage}")
        refs[stage] = Reference(im.convert("RGB"), tuple(anchors), tuple(button) if button else None, cfg.get("glyphs", False))
    return refs


def dark_label_mask(crop):
    """Isolate dark button lettering from its changing gray button fill."""
    gray=crop.convert('L')
    output=[]
    for y in range(gray.height):
        row=list(gray.crop((0,y,gray.width,y+1)).get_flattened_data())
        fill=sorted(row)[len(row)*3//4]
        output.extend(255 if fill>=70 and value<fill-25 else 0 for value in row)
    mask=Image.new('L',gray.size)
    mask.putdata(output)
    return mask


def owner_notice(frame, example):
    """Find one positively identified OK button over the dimmed Owner's Box."""
    if frame.size != probe.SIZE:
        return None
    box = (97, 105, 845, 142)
    header = Reference.white_mask(frame.crop(box))
    # The backdrop title is dimmed; compare using a lower brightness threshold.
    def dim_title(im):
        rgb = im.crop(box).convert("RGB").split()
        return ImageChops.darker(ImageChops.darker(rgb[0], rgb[1]), rgb[2]).point(
            [0] * 76 + [255] * 180)
    a, b = dim_title(frame), dim_title(example)
    total = ImageChops.lighter(a,b).histogram()[255]
    if not total or ImageChops.difference(a,b).histogram()[255] > total * .15 or header.histogram()[255] > total * .12:
        return None
    # Standard controls have a bright horizontal top line, then 30+ rows of
    # grey fill. Detect every centered control, not just a matching OK.
    grey = frame.convert("L")
    candidates = []
    ignore_until = 0
    # The larger centered coach and welcome notices put OK lower than
    # the compact relocation notice; keep the scan inside the modal area.
    for y in range(470, 850):
        if y < ignore_until:
            continue
        row = grey.crop((944,y,1103,y+1)).tobytes()
        if sum(v >= 180 for v in row) < 125:
            continue
        above = ImageStat.Stat(grey.crop((948,y-7,1098,y-3))).mean[0]
        mid = ImageStat.Stat(grey.crop((952,y+9,992,y+24))).mean[0]
        if above > 42 or mid < 75:
            continue
        # Discourage background highlights: the modal field beside the button
        # must be dark and the whole control must follow the native style.
        side = ImageStat.Stat(grey.crop((742,y+8,814,y+26))).mean[0]
        if side > 35:
            continue
        candidates.append(y)
        ignore_until = y+28
    if len(candidates) != 1:
        return None
    y = candidates[0]
    ref = dark_label_mask(example.crop((983,631,1062,660)))
    # Match the lettering, not the highlighted fill. The backdrop and single
    # contained control keep this generic only within Owner's Box.
    def lettering_error(crop):
        live=dark_label_mask(crop)
        union=ImageChops.lighter(live,ref).histogram()[255]
        return ImageChops.difference(live,ref).histogram()[255]/union if union else 1
    error = min(lettering_error(frame.crop((983+dx,y+3+dy,1062+dx,y+32+dy)))
                for dx in (-2,-1,0,1,2) for dy in (-2,-1,0,1,2))
    if error > .23:
        return None
    # Fingerprint the text, not the backdrop or hover styling. A visually
    # identical prompt is not clicked again unless an intervening screen is seen.
    body = grey.crop((590,max(311,y-228),1458,y-12))
    return (1024,y+19), sim.sha(Reference.white_mask(body).tobytes())


def next_stage(stage, hits, order=ORDER):
    if len(hits) > 1:
        raise ValueError("More than one screen reference matched; no click sent")
    if not hits or hits[0] == stage or hits[0] in PASSIVE_HUBS.get(stage, ()):
        return None
    sim.need(hits[0] in order[stage], f"Unexpected screen after {stage}: {hits[0]}")
    return hits[0]


def current_matches(refs, frame, stage, order):
    hits = [name for name, ref in refs.items() if ref.matches(frame)]
    if order is YEAR_ORDER and stage == "confirm-start-season":
        return ["next-camp" if name == "camp" else name for name in hits]
    return hits


def recoverable_stage(stage, hits, order):
    try:
        return len(hits) == 1 and (hits[0] == stage or hits[0] in PASSIVE_HUBS.get(stage, ())
                                   or next_stage(stage, hits, order) is not None)
    except ValueError:
        return False


def absolute_target(target):
    hwnd, pid, rect = target
    return [hwnd, pid, list(rect)]


def make_recovery(game, run, mode, stage, owner, frame, hits, order, reason, serial, notice_history):
    if frame is None or owner is None:
        return
    prefix = f"recovery-{serial + 1:02}"
    data = BytesIO()
    frame.save(data,format="PNG")
    sim.publish(run / f"{prefix}-last-game.png", data.getvalue())
    # Only buttons with a posted receipt may be assumed dispatched.
    # An armed but unconfirmed click must be inspected manually.
    missing = [p.name for p in run.glob("*-armed.json")
               if not (run / (p.name.split("-retry")[0].removesuffix("-armed.json") + "-posted.json")).exists()]
    sim.record(run / f"{prefix}.json", {"stage": stage, "target": absolute_target(owner), "hits": hits,
        "reason": reason, "mode": mode, "notice_history": sorted(notice_history),
        "sha256": sim.sha(data.getvalue()), "missing_post_receipts": missing})
    if missing or not recoverable_stage(stage,hits,order):
        print(f"Last game frame saved as {prefix}-last-game.png. No safe automatic resume is available.", flush=True)
        return
    if any(c in str(path) for path in (Path(sys.executable),Path(__file__).resolve(),game) for c in ('%','\r','\n','"')):
        raise ValueError("Unsafe path for recovery launcher")
    switch = " " + mode if mode else ""
    cmd = (f'@echo off\r\n"{sys.executable}" -B "{Path(__file__).resolve()}" --game "{game}"'
           f' --run "%~dp0."{switch} --recover {serial+1}\r\npause\r\n')
    sim.publish(run / f"Resume Run {serial+1:02}.cmd",cmd.encode("ascii"))
    print(f"Resume Run {serial+1:02}.cmd is ready. It rechecks Madden before sending input.", flush=True)


def run_route(game, run, order=ORDER, slot=probe.SLOT, resume_pid=None, mode="", recovery=0):
    # Same disposable seed, same verified installation, no auto-save.
    cfg = sim.jsonread(run / "probe.json")
    seed = sim.stable_read(game / "Saves" / "Saved" / (slot + ".fra"))
    sim.need(sim.sha(seed) == cfg["seed_sha256"], "The test seed changed")
    sim.need(sim.build_pins(game) == cfg["pins"], "The game build changed")
    refs = load_references(run, order)
    validate_refs(refs)
    w = probe.Window(game)
    # Atomic one-shot guard, even if two terminals start at the same time.
    if not recovery:
        with (run / "route-attempt.lock").open("x", encoding="ascii") as lock:
            lock.write("One attempt; use recovery or a fresh run directory.\n")
        sim.record(run / "route-start.json", {"seed": slot, "pins": cfg["pins"]})
        resume = None
    else:
        prior = sim.jsonread(run / "route-start.json")
        sim.need(prior == {"seed":slot,"pins":cfg["pins"]} and not (run/"route-ready.json").exists(),
                 "Recovery must continue the same unfinished run")
        resume = sim.jsonread(run / f"recovery-{recovery:02}.json")
        snap = sim.stable_read(run / f"recovery-{recovery:02}-last-game.png")
        sim.need(sim.sha(snap)==resume["sha256"] and resume["mode"]==mode and
                 not resume["missing_post_receipts"] and recoverable_stage(resume["stage"],resume["hits"],order),
                 "Recovery does not have a verified checkpoint")
        with (run / f"recovery-{recovery:02}.lock").open("x",encoding="ascii") as lock:
            lock.write("One attempt to resume.\n")
    print(f"Within 25 seconds, focus Madden with {slot} loaded on the expected opening screen. Keep the mouse clear.", flush=True)
    stage, candidate, good, owner = "start", None, 0, None
    guarded_retries = 0
    recent_frame = None
    recent_hits = []
    lost_at = None
    if resume:
        stage = resume["stage"]
    notice_history = set(resume["notice_history"]) if resume else set()
    notice_candidate, notice_good = None, 0

    deadline = time.monotonic() + 25
    while lost_at is not None or time.monotonic() < deadline:
        target = w.current()
        if owner is not None and target != owner:
            candidate, good = None, 0
            if lost_at is None:
                lost_at = time.monotonic()
                print("Madden lost focus. Waiting up to 30 seconds without sending input.", flush=True)
            if time.monotonic() - lost_at >= FOCUS_GRACE:
                make_recovery(game,run,mode,stage,owner,recent_frame,recent_hits,order,
                              "Madden unfocused for 30 seconds",recovery,notice_history)
                raise ValueError("Madden was unfocused for 30 seconds; no more input sent")
            time.sleep(.2)
            continue
        if lost_at is not None:
            deadline += time.monotonic() - lost_at
            lost_at = None
        if target is not None:
            sim.need(resume_pid is None or target[1] == resume_pid,
                     "Resume requires the same Madden process; do not reload or restart")
            if resume is not None:
                sim.need(absolute_target(target)==resume["target"], "Not the same Madden window as the checkpoint")
            try:
                frame = w.sample(target)
            except ValueError:
                if w.current() != target:
                    candidate,good = None,0
                    continue
                raise
            hits = current_matches(refs,frame,stage,order)
            if resume is not None:
                if len(hits)!=1:
                    time.sleep(.2)
                    continue
                same_screen = hits == resume["hits"]
                expected_next = hits[0] in order[stage]
                sim.need((same_screen or expected_next) and recoverable_stage(stage,hits,order),
                         "Screen does not match the checkpoint or its expected successor")
                owner = target
                resume = None
            recent_frame, recent_hits = frame, hits
            if "owner-relocation" in order and stage in ("confirm-owner-entry","owner-relocation"):
                notice = owner_notice(frame, refs["owner-relocation"].image)
                if notice is not None:
                    button, fingerprint = notice
                    notice_good = notice_good + 1 if notice_candidate == notice else 1
                    notice_candidate = notice
                    if notice_good >= 3 and fingerprint not in notice_history:
                        sim.need(len(notice_history) < 24, "Too many Owner Mode notices")
                        level = w.integrity(target[1])
                        sim.need(level == w.integrity(os.getpid()) and level < 0x3000,
                                 "Run Madden and the route without administrator rights")
                        checked = w.click_target(target, button)
                        sim.need(owner_notice(w.sample(target), refs["owner-relocation"].image) == notice,
                                 "Owner notice changed before the click")
                        notice_history.add(fingerprint)
                        w.send(target, checked, button)
                        sim.record(run / f"owner-notice-{len(notice_history):02}-posted.json",
                                   {"pid": target[1], "text_fingerprint": fingerprint, "xy": list(checked[1:])})
                        deadline = time.monotonic() + 20
                    candidate, good = None, 0
                    time.sleep(.2)
                    continue
                notice_candidate, notice_good = None, 0

            try:
                upcoming = next_stage(stage, hits, order)
            except ValueError as exc:
                record_pause(run, stage, order, refs, frame, hits, str(exc))
                raise
            good = good + 1 if upcoming and candidate == (target, upcoming) else int(bool(upcoming))
            candidate = (target, upcoming)
            if good >= 3:
                owner = target
                level = w.integrity(target[1])
                sim.need(level == w.integrity(os.getpid()) and level < 0x3000,
                         "Run Madden and the route normally, not as administrator")
                ref = refs.get(upcoming)
                if ref is None or ref.button is None:
                    sim.record(run / "route-ready.json", {"phase": upcoming, "pid": target[1]})
                    if upcoming == "advance-to-owner":
                        print("Pro Bowl complete. Do not advance yet: choose No and save as CampAutoEnd.")
                    elif upcoming == "next-camp":
                        print("Reached next season Training Camp. Save as CampNextTest without skipping camp.")
                    else:
                        print("Reached the expected hub. Save manually to a new test slot before simming.")
                    return
                checked = w.click_target(target, ref.button)
                sim.need(ref.matches(w.sample(target)), f"{upcoming} changed before the click")
                attempt_suffix = "" if guarded_retries == 0 else f"-retry{guarded_retries}"
                sim.record(run / (upcoming + attempt_suffix + "-armed.json"), {"pid": target[1], "xy": list(checked[1:])})
                try:
                    w.send(target, checked, ref.button)
                except probe.BeforePress as exc:
                    # No button press has been attempted. Wait for three more
                    # fresh matches on the same window, at most twice.
                    guarded_retries += 1
                    sim.record(run / (f"{upcoming}-prepress-{guarded_retries}.json"), {"reason": str(exc)})
                    if guarded_retries >= 3:
                        raise
                    candidate, good = None, 0
                    time.sleep(.35)
                    continue
                sim.record(run / (upcoming + "-posted.json"), {"pid": target[1]})
                guarded_retries = 0
                stage, candidate, good = upcoming, None, 0
                deadline = time.monotonic() + {"simulate-entire-preseason": 90, "simulate-entire-regular": 360, "simulate-entire-playoffs": 120, "super-bowl-sim-menu": 60, "pro-bowl-sim-menu": 60, "confirm-start-season": 360}.get(stage, 20)
        else:
            candidate, good = None, 0
        time.sleep(.2)
    reason = f"Timed out after {stage}; no further input sent"
    if recent_frame is not None:
        record_pause(run, stage, order, refs, recent_frame, recent_hits, reason)
        make_recovery(game,run,mode,stage,owner,recent_frame,recent_hits,order,
                      reason,recovery,notice_history)
    raise ValueError(reason)


def record_pause(run, stage, order, refs, frame, hits, reason):
    payload = BytesIO()
    frame.save(payload, format="PNG")
    suffix = ""
    for n in range(1,101):
        suffix = "" if n == 1 else f"-{n:02}"
        if not (run / f"paused-frame{suffix}.png").exists():
            break
    sim.publish(run / f"paused-frame{suffix}.png", payload.getvalue())
    sim.record(run / f"paused-checks{suffix}.json", {"last_action": stage, "matched": hits, "reason": reason,
        "expected": {name: refs[name].errors(frame) for name in order[stage] if name in refs}})


def validate_refs(refs):
    for stage, ref in refs.items():
        sim.need([name for name, other in refs.items() if other.matches(ref.image)] == [stage],
                 f"Ambiguous reference for {stage}")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--game", type=Path, required=True)
    p.add_argument("--run", type=Path, required=True)
    p.add_argument("--check-refs", action="store_true")
    p.add_argument("--recover", type=int, default=0)
    modes = p.add_mutually_exclusive_group()
    modes.add_argument("--preseason", action="store_true", help="Use the verified CampAutoPre test slot")
    modes.add_argument("--regular", action="store_true", help="Use the verified CampAutoReg test slot")
    modes.add_argument("--camp-to-camp", action="store_true", help="Smoke test a single year with no auto-save")
    modes.add_argument("--offseason", action="store_true", help="Use CampAutoEnd at the owner entry prompt")
    modes.add_argument("--resume-schedule", action="store_true", help="Resume the paused combined route at Schedule Select")
    modes.add_argument("--full-season", action="store_true", help="CampProbe through the end-of-season checkpoint")
    modes.add_argument("--postseason", action="store_true", help="Use the verified CampAutoWC slot")
    a = p.parse_args()
    game, run = a.game.resolve(), a.run.resolve()
    try:
        sim.need(not run.is_relative_to(game), "Keep route evidence outside the game install")
        resume_pid = None
        if a.camp_to_camp:
            order, slot = YEAR_ORDER, probe.SLOT
        elif a.offseason:
            order, slot = OFFSEASON_ORDER, "CampAutoEnd"
        elif a.resume_schedule:
            order, slot = RESUME_SCHEDULE_ORDER, probe.SLOT
            if not a.check_refs:
                old = run.with_name("FullSeasonRoute03")
                paused = sim.jsonread(old / "paused-checks.json")
                sim.need(paused["last_action"] == "preseason-confirm" and
                         not (old / "schedule-select-posted.json").exists() and
                         sim.jsonread(old / "probe.json") == sim.jsonread(run / "probe.json"),
                         "No valid paused route to resume")
                resume_pid = sim.jsonread(old / "preseason-confirm-posted.json")["pid"]
        elif a.full_season:
            order, slot = FULL_ORDER, probe.SLOT
        elif a.postseason:
            order, slot = POSTSEASON_ORDER, "CampAutoWC"
        elif a.regular:
            order, slot = REGULAR_ORDER, "CampAutoReg"
        elif a.preseason:
            order, slot = PRESEASON_ORDER, "CampAutoPre"
        else:
            order, slot = ORDER, probe.SLOT
        if a.check_refs:
            refs = load_references(run, order)
            validate_refs(refs)
            print(f"All {len(refs)} references passed hash and distinctness checks.")
        else:
            mode = next((flag for on,flag in (
                (a.camp_to_camp,"--camp-to-camp"),(a.offseason,"--offseason"),
                (a.resume_schedule,"--resume-schedule"),(a.full_season,"--full-season"),
                (a.postseason,"--postseason"),(a.regular,"--regular"),(a.preseason,"--preseason")) if on),"")
            run_route(game, run, order, slot, resume_pid,mode,a.recover)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        p.exit(2, f"Paused: {exc}\n")


if __name__ == "__main__":
    main()
