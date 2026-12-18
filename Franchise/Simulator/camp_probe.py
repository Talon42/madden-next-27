"""One-shot Madden camp menu test. It never starts a simulation or writes a game save."""
import argparse
import ctypes as C
from ctypes import wintypes as W
import os
from pathlib import Path
import sys
import time

from PIL import Image, ImageChops, ImageGrab, ImageStat

import simulator as sim
import finance_checkpoints as finance

SIZE = (2048, 1152)
# Fixed visuals in the supplied 16:9 camp screen: title, drill icons and button.
REGIONS = ((92,102,674,140), (483,495,1412,588), (1470,657,1877,687))
MAX_MAE = (13, 11, 10)
BUTTON = (1674, 670)
SLOT = "CampProbe"
OUTPUT = "CampProbePre"


def matches(observed, reference):
    if observed.size != reference.size or observed.size != SIZE:
        return False, ()
    observed, reference = observed.convert("RGB"), reference.convert("RGB")
    scores = tuple(round(sum(ImageStat.Stat(
        ImageChops.difference(observed.crop(box), reference.crop(box))).mean) / 3, 2)
        for box in REGIONS)
    return all(x <= limit for x, limit in zip(scores, MAX_MAE)), scores


def normalized(image):
    w, h = image.size
    sim.need(w >= 1024 and h >= 576 and abs(w / h - 16 / 9) < .012,
             f"Madden presentation client is {w}×{h}; expected the verified 16:9 layout")
    return image.convert("RGB").resize(SIZE, Image.Resampling.BILINEAR)


class BeforePress(ValueError):
    """Transient target validation failure; no button input was attempted."""


class Window:
    def __init__(self, game):
        sim.need(os.name == "nt", "Live camp probe is Windows-only")
        self.u = C.WinDLL("user32", use_last_error=True)
        self.k = C.WinDLL("kernel32", use_last_error=True)
        def sig(lib, name, args, ret):
            f = getattr(lib, name)
            f.argtypes, f.restype = args, ret
        sig(self.u, "SetProcessDpiAwarenessContext", [C.c_void_p], W.BOOL)
        self.u.SetProcessDpiAwarenessContext(C.c_void_p(-4))
        sig(self.u, "GetForegroundWindow", [], W.HWND)
        self.enum_proc = C.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)
        sig(self.u, "EnumWindows", [self.enum_proc, W.LPARAM], W.BOOL)
        sig(self.u, "GetClassNameW", [W.HWND, W.LPWSTR, C.c_int], C.c_int)
        sig(self.u, "GetWindow", [W.HWND, W.UINT], W.HWND)
        sig(self.u, "GetWindowThreadProcessId", [W.HWND, C.POINTER(W.DWORD)], W.DWORD)
        sig(self.u, "GetClientRect", [W.HWND, C.POINTER(W.RECT)], W.BOOL)
        sig(self.u, "ClientToScreen", [W.HWND, C.POINTER(W.POINT)], W.BOOL)
        sig(self.u, "WindowFromPoint", [W.POINT], W.HWND)
        sig(self.u, "IsWindowVisible", [W.HWND], W.BOOL)
        sig(self.u, "IsIconic", [W.HWND], W.BOOL)
        sig(self.u, "PostMessageW", [W.HWND, W.UINT, W.WPARAM, W.LPARAM], W.BOOL)
        sig(self.k, "OpenProcess", [W.DWORD, W.BOOL, W.DWORD], W.HANDLE)
        sig(self.k, "QueryFullProcessImageNameW", [W.HANDLE, W.DWORD, W.LPWSTR,
                                                C.POINTER(W.DWORD)], W.BOOL)
        sig(self.k, "CloseHandle", [W.HANDLE], W.BOOL)
        self.adv = C.WinDLL("advapi32", use_last_error=True)
        sig(self.adv, "OpenProcessToken", [W.HANDLE, W.DWORD, C.POINTER(W.HANDLE)], W.BOOL)
        sig(self.adv, "GetTokenInformation", [W.HANDLE, W.DWORD, W.LPVOID, W.DWORD, C.POINTER(W.DWORD)], W.BOOL)
        sig(self.adv, "GetSidSubAuthorityCount", [W.LPVOID], C.POINTER(W.BYTE))
        sig(self.adv, "GetSidSubAuthority", [W.LPVOID, W.DWORD], C.POINTER(W.DWORD))
        self.expected = (game / "mainapp.exe").resolve()

    def integrity(self, pid):
        proc = self.k.OpenProcess(0x1000, False, pid)
        if not proc:
            raise C.WinError(C.get_last_error())
        token = W.HANDLE()
        try:
            if not self.adv.OpenProcessToken(proc, 8, C.byref(token)):
                raise C.WinError(C.get_last_error())
            size = W.DWORD()
            self.adv.GetTokenInformation(token, 25, None, 0, C.byref(size))
            sim.need(size.value > 0, "Cannot read the Windows permission level")
            buf = C.create_string_buffer(size.value)
            if not self.adv.GetTokenInformation(token, 25, buf, size, C.byref(size)):
                raise C.WinError(C.get_last_error())
            sid = C.cast(buf, C.POINTER(C.c_void_p))[0]
            n = self.adv.GetSidSubAuthorityCount(sid)[0]
            return self.adv.GetSidSubAuthority(sid, n - 1)[0]
        finally:
            if token:
                self.k.CloseHandle(token)
            self.k.CloseHandle(proc)

    def presentation_window(self, owner, owner_pid):
        # In Native Host mode the focusable DirectInput owner is not the
        # window that presents Madden. Resolve its visible, owned host only.
        candidates = []
        @self.enum_proc
        def visit(hwnd, _):
            if self.u.GetWindow(hwnd, 4) == owner and self.u.IsWindowVisible(hwnd):
                name = C.create_unicode_buffer(128)
                self.u.GetClassNameW(hwnd, name, len(name))
                pid = W.DWORD()
                self.u.GetWindowThreadProcessId(hwnd, C.byref(pid))
                if name.value == "Madden05NativePresentation" and pid.value == owner_pid:
                    candidates.append(hwnd)
            return True
        sim.need(self.u.EnumWindows(visit, 0), "Could not identify Madden's presentation window")
        sim.need(len(candidates) <= 1, "Ambiguous Madden presentation window")
        return candidates[0] if candidates else owner

    def current(self):
        hwnd = self.u.GetForegroundWindow()
        if not hwnd or not self.u.IsWindowVisible(hwnd) or self.u.IsIconic(hwnd):
            return None
        pid = W.DWORD()
        self.u.GetWindowThreadProcessId(hwnd, C.byref(pid))
        proc = self.k.OpenProcess(0x1000, False, pid.value)
        if not proc:
            return None
        try:
            buf = C.create_unicode_buffer(32768)
            n = W.DWORD(len(buf))
            if not self.k.QueryFullProcessImageNameW(proc, 0, buf, C.byref(n)):
                return None
            if Path(buf.value).resolve() != self.expected:
                return None
        finally:
            self.k.CloseHandle(proc)
        hwnd = self.presentation_window(hwnd, pid.value)
        rect, origin = W.RECT(), W.POINT()
        if not (self.u.GetClientRect(hwnd, C.byref(rect))
                and self.u.ClientToScreen(hwnd, C.byref(origin))):
            return None
        return hwnd, pid.value, (origin.x, origin.y, origin.x + rect.right, origin.y + rect.bottom)

    def sample(self, target):
        sim.need(self.current() == target, "Madden focus or geometry changed")
        raw = ImageGrab.grab(bbox=target[2], all_screens=True)
        sim.need(self.current() == target, "Madden focus or geometry changed during the screen check")
        return normalized(raw)

    def click_target(self, target, button=BUTTON):
        hwnd, _, (l, t, r, b) = target
        x, y = round(button[0] * (r-l) / SIZE[0]), round(button[1] * (b-t) / SIZE[1])
        sim.need(self.current() == target, "Madden is no longer the focused game")
        hit = self.u.WindowFromPoint(W.POINT(l+x, t+y))
        name = C.create_unicode_buffer(128)
        if hit:
            self.u.GetClassNameW(hit, name, len(name))
        sim.need(hit == hwnd, f"No click: button hit test resolved to {name.value or 'no window'}, not Madden")
        return hwnd, x, y

    def send(self, target, checked, button=BUTTON):
        try:
            sim.need(self.click_target(target, button) == checked, "Madden click target changed")
            hwnd, x, y = checked
            param = x | y << 16
            # Madden tracks hover independently of the press/release messages.
            if not self.u.PostMessageW(hwnd, 0x200, 0, param):
                raise C.WinError(C.get_last_error())
            time.sleep(.15)
            sim.need(self.click_target(target, button) == checked, "Madden changed before the press")
        except ValueError as exc:
            raise BeforePress(str(exc)) from exc
        # Failure here is ambiguous: never retry any part of a press/release.
        for kind, state in ((0x201, 1), (0x202, 0)):
            if not self.u.PostMessageW(hwnd, kind, state, param):
                raise C.WinError(C.get_last_error())

def armed_check(game, run, click, retry=False):
    cfg = sim.jsonread(run / "probe.json")
    saved = game / "Saves" / "Saved"
    sim.need(saved.resolve() == saved, "Saved directory was redirected")
    seed = sim.stable_read(saved / (SLOT + ".fra"))
    sim.need(sim.sha(seed) == cfg["seed_sha256"], "CampProbe no longer matches the archived seed")
    sim.need(sim.build_pins(game) == cfg["pins"], "The game build changed")
    sim.need(not (saved / (OUTPUT + ".fra")).exists(), "Remove the previous result from the test plan first")
    evidence = sim.stable_read(run / "camp-reference.png")
    sim.need(sim.sha(evidence) == cfg["image_sha256"], "Camp reference changed")
    from io import BytesIO
    ref = normalized(Image.open(BytesIO(evidence)))
    w = Window(game)
    print(f"Within 25 seconds, switch to Madden with {SLOT} already loaded at Training Camp. "
          "Leave the mouse clear of the button. No settings, menus or saves will be opened.", flush=True)
    last, good = None, 0
    deadline = time.monotonic() + 25
    while time.monotonic() < deadline:
        target = w.current()
        if target is None:
            last, good = None, 0
        else:
            ok, scores = matches(w.sample(target), ref)
            good = good + 1 if target == last and ok else int(ok)
            last = target
            if good >= 3:
                checked = w.click_target(target)
                if click:
                    level = w.integrity(target[1])
                    own = w.integrity(os.getpid())
                    sim.need(level == own and level < 0x3000,
                             "No click: open Madden and the test from Explorer normally, not as administrator")
                    name = "retry-attempt.json" if retry else "attempt.json"
                    sim.need(not retry or (run / "attempt.json").is_file(), "First attempt is missing")
                    ok_now, _ = matches(w.sample(target), ref)
                    sim.need(ok_now, "Camp changed before the click")
                    sim.record(run / name, {"status": "one menu action armed", "pid": target[1],
                                            "anchor_mean_errors": scores, "client_xy": list(checked[1:])})
                    w.send(target, checked)
                    sim.record(run / ("retry-posted.json" if retry else "posted.json"),
                               {"status": "posted", "client_xy": list(checked[1:])})
                    print(f"Posted one Skip Training Camp action. If preseason appears, Save As {OUTPUT}.")
                else:
                    print(f"Verified camp screen and window at {checked[1:]}; no inputs sent. Anchor errors: {scores}")
                return
        time.sleep(.2)
    raise ValueError("No stable matching Training Camp screen; no click sent")


def verify(game, run):
    cfg = sim.jsonread(run / "probe.json")
    sim.need((run / "attempt.json").is_file(), "No recorded automation attempt")
    sim.need(sim.build_pins(game) == cfg["pins"], "The game build changed")
    saved = game / "Saves" / "Saved"
    before = sim.stable_read(saved / (SLOT + ".fra"))
    sim.need(sim.sha(before) == cfg["seed_sha256"], "CampProbe was modified")
    data = sim.stable_read(saved / (OUTPUT + ".fra"))
    opening = finance.snapshot(data, "opening")
    start = finance.snapshot(before, "training_camp")
    sim.need(opening["year"] == start["year"] and opening["options_raw"] == start["options_raw"],
             "Opening is not from the expected year/settings")
    sim.need(opening["contracts"] == start["contracts"], "Player contracts changed")
    for old, new in zip(start["teams"], opening["teams"]):
        sim.need(all(old[key] == new[key] for key in ("team", "payroll_usd", "current_penalty_usd", "next_penalty_usd")),
                 "Camp skip changed team payroll or penalties")
    sim.publish(run / (OUTPUT + ".fra"), data)
    sim.record(run / (OUTPUT + ".json"), opening)
    print(f"Verified same-year preseason opening, 48 unplayed games, {len(opening['review_flags'])} finance review flags.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("dry-run", "click-once", "retry-once", "verify"))
    p.add_argument("--game", type=Path, required=True)
    p.add_argument("--run", type=Path, required=True)
    a = p.parse_args()
    try:
        game, run = a.game.resolve(), a.run.resolve()
        sim.need(not run.is_relative_to(game), "Use a run folder outside the game")
        if a.mode == "verify":
            verify(game, run)
        else:
            armed_check(game, run, a.mode != "dry-run", a.mode == "retry-once")
    except (OSError, ValueError, KeyError) as e:
        p.exit(2, f"Paused: {e}\n")


if __name__ == "__main__":
    main()
