"""Fetch identity-vetted portraits into a local cache; never edits a game."""
import argparse
import csv
import hashlib
import io
import json
import re
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from threading import Lock
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, HTTPRedirectHandler, build_opener

from PIL import Image

HOSTS = {"static.www.nfl.com", "static.nfl.com", "media.nfl.com",
         "a.espncdn.com"}
MAX_BYTES = 8 * 1024 * 1024
Image.MAX_IMAGE_PIXELS = 16_000_000
ROOT = Path(__file__).resolve().parents[2]
from portrait_paths import PROVENANCE
LOCAL = PROVENANCE


def allowed(url):
    p = urlsplit(url)
    return (p.scheme == "https" and p.hostname in HOSTS and not p.username
            and not p.password and p.port in (443, None))


class Redirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not allowed(newurl):
            raise ValueError("untrusted redirect")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def candidates(row):
    espn = row.get("espn_id", "").strip()
    fallback = f"https://a.espncdn.com/i/headshots/nfl/players/full/{espn}.png" if espn.isdecimal() else ""
    seen = set()
    for provider, url in (("nflverse", row.get("nflverse_url", "")),
                          ("nfl", row.get("nfl_url", "")), ("espn", fallback)):
        url = url.strip()
        if url and url not in seen:
            seen.add(url)
            yield provider, url


def digest(data):
    return hashlib.sha256(data).hexdigest()


def inspect(data):
    with Image.open(io.BytesIO(data)) as raw:
        if raw.format not in {"PNG", "JPEG", "WEBP"} or getattr(raw, "is_animated", False):
            raise ValueError("unsupported image")
        if min(raw.size) < 64 or raw.width * raw.height > Image.MAX_IMAGE_PIXELS:
            raise ValueError("invalid image size")
        rgba = raw.convert("RGBA")
        if rgba.getchannel("A").getbbox() is None or all(
            lo == hi for lo, hi in rgba.getextrema()
        ):
            raise ValueError("blank image")
        return raw.size, digest(str(raw.size).encode() + rgba.tobytes())


def atomic(path, data):
    partial = path.with_suffix(path.suffix + ".partial")
    partial.write_bytes(data)
    partial.replace(path)


def acquisition_url(url, width):
    parts = urlsplit(url)
    if parts.hostname == "static.www.nfl.com":
        prefixes = ("/image/upload/f_auto,q_auto/league/",
                    "/image/upload/t_player_profile_landscape/t_lazy/f_auto/league/")
        for prefix in prefixes:
            if parts.path.startswith(prefix):
                sizing = f",c_limit,w_{width}" if width else ""
                return url.replace(prefix, f"/image/upload/f_auto,q_auto{sizing}/league/", 1)
    return url


class Throttle:
    def __init__(self, rate):
        self.rate = rate
        self.lock = Lock()
        self.next = 0.0

    def wait(self):
        while True:
            with self.lock:
                now = time.monotonic()
                if now >= self.next:
                    self.next = now + 1 / self.rate
                    return
                delay = self.next - now
            time.sleep(min(delay, 0.25))

    def slow(self, seconds):
        with self.lock:
            self.rate = max(0.5, self.rate / 2)
            self.next = max(self.next, time.monotonic() + seconds)
            print(f"CDN backoff: {seconds}s, {self.rate:.2f} requests/s", flush=True)


def acquire(url, cache, opener, offline, delay, throttle=None):
    if not allowed(url):
        raise ValueError("untrusted URL")
    if re.search(r"placeholder|default[-_ ]?(player|headshot)|silhouette|(^|/)default[./]", urlsplit(url).path, re.I):
        raise ValueError("placeholder URL")
    key = digest(url.encode())
    asset = cache / (key + ".image")
    info = cache / (key + ".json")
    if asset.is_file() and info.is_file():
        receipt = json.loads(info.read_text(encoding="utf-8"))
        data = asset.read_bytes()
        if receipt.get("url") == url and receipt.get("sha256") == digest(data):
            return data, receipt["final_url"]
    if offline:
        raise ValueError("not cached")
    for attempt in range(3):
        if throttle:
            throttle.wait()
        else:
            time.sleep(delay)
        try:
            with opener.open(Request(url, headers={"User-Agent": "MaddenNEXT27-PortraitResearch/1.0"}), timeout=15) as response:
                if not response.headers.get_content_type().startswith("image/"):
                    raise ValueError("non-image content")
                data = response.read(MAX_BYTES + 1)
                if len(data) > MAX_BYTES:
                    raise ValueError("image exceeds byte limit")
                final = response.geturl()
                inspect(data)
            atomic(asset, data)
            atomic(info, json.dumps({"url": url, "final_url": final,
                                      "sha256": digest(data)}).encode())
            return data, final
        except HTTPError as exc:
            if exc.code not in {429, 500, 502, 503, 504}:
                raise
            retry = exc.headers.get("Retry-After", "")
            wait = int(retry) if retry.isdecimal() else max(2, 2 ** attempt)
            if throttle:
                throttle.slow(wait)
            if attempt == 2:
                raise
            if not throttle:
                time.sleep(wait)
        except TimeoutError:
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--ids", nargs="+", help="exact logical portrait IDs to acquire")
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--delay", type=float, default=0.15)
    parser.add_argument("--reject-hash", action="append", default=[])
    parser.add_argument("--nfl-width", type=int, default=1024, choices=(0, 512, 1024, 1536),
                        help="cap NFL Cloudinary width; use 0 for upstream original")
    parser.add_argument("--label", help="separate local receipt label for named samples")
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--rate", type=float, default=8)
    args = parser.parse_args()
    if not 1 <= args.workers <= 50 or not 0.5 <= args.rate <= 10:
        parser.error("workers 1-50; request start rate 0.5-10/sec")
    if args.label and not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]{0,31}", args.label):
        parser.error("label must be up to 32 ASCII letters, digits or hyphens")
    if args.delay < 0.1 or (args.limit is not None and args.limit < 1):
        parser.error("use delay >= 0.1 and a positive limit")
    with args.manifest.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    ids = [row.get("portrait_id", "").strip() for row in rows]
    if any(not re.fullmatch(r"[0-9]{1,6}", value) or int(value) == 0 for value in ids):
        parser.error("each portrait_id must be 1-6 digits and nonzero")
    if len(set(map(int, ids))) != len(ids):
        parser.error("duplicate numeric portrait_id")
    if args.ids and args.limit is not None:
        parser.error("use either --ids or --limit")
    if args.ids and (len(set(args.ids)) != len(args.ids) or not set(args.ids).issubset(ids)):
        parser.error("unknown or duplicate requested portrait ID")
    work = [(pid,row) for pid,row in zip(ids,rows) if not args.ids or pid in args.ids][:args.limit]
    cache = LOCAL / "Download Cache"
    cache.mkdir(parents=True, exist_ok=True)
    throttle = Throttle(args.rate) if args.workers > 1 else None
    selected = {}
    options = {pid: iter(candidates(row)) for pid, row in work}
    failures = {pid: [] for pid, _ in work}
    blocked = {value.lower() for value in args.reject_hash}
    def select(pid):
            opener = build_opener(Redirect())
            for provider, url in options[pid]:
                try:
                    request_url = acquisition_url(url, args.nfl_width)
                    data, final = acquire(request_url, cache, opener, args.offline, args.delay, throttle)
                    (w, h), pixels = inspect(data)
                    sha = digest(data)
                    if pixels in blocked or sha in blocked:
                        raise ValueError("placeholder or cross-player identical image")
                    selected[pid] = dict(provider=provider, url=url, request_url=request_url, final_url=final,
                                         width=w, height=h, sha256=sha, pixel_sha256=pixels,
                                         cache_file=(digest(request_url.encode()) + ".image"))
                    break
                except (OSError, ValueError, Image.DecompressionBombError) as exc:
                    failures[pid].append({"provider": provider, "url": url, "reason": str(exc)})
            else:
                options[pid] = None
    while True:
        pending = [pid for pid, choices in options.items() if pid not in selected and choices is not None]
        if not pending:
            break
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            for i, _ in enumerate(pool.map(select, pending), 1):
                if i % 100 == 0:
                    print(f"Checked {i}/{len(pending)} candidates", flush=True)
        duplicates = {key for key, count in Counter(
            item["pixel_sha256"] for item in selected.values()).items() if count > 1}
        blocked.update(duplicates)
        for pid, item in list(selected.items()):
            if item["pixel_sha256"] in duplicates:
                failures[pid].append({**item, "reason": "cross-player identical image"})
                del selected[pid]
    receipt = {"input_sha256": digest(args.manifest.read_bytes()),
               "photos": [{"portrait_id": pid, "name": row.get("full_name") or row.get("player_name") or row.get("name", ""),
                           "gsis_id": row.get("gsis_id", ""), "selected": selected.get(pid),
                           "failures": failures[pid]} for pid, row in work]}
    destination = LOCAL / (f"{args.label}-downloads.json" if args.label else
                           "sample-downloads.json" if args.limit or args.ids else
                           "verified-downloads.json" if args.offline else "downloads.json")
    atomic(destination, (json.dumps(receipt, indent=2) + "\n").encode())
    print(f"{len(selected)}/{len(work)} portraits validated; report: {destination}")


if __name__ == "__main__":
    main()
