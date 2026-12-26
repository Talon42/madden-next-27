"""Normalize cached portraits against a known original game's alpha template."""
import argparse
import io
import json
import re
from statistics import median
from pathlib import Path

from PIL import Image

from fetch_portraits import LOCAL, atomic, digest, inspect


def normalize(source, stock, size_px, frame=None):
    scale = size_px / stock.width
    # Trim transparent gutters only; do not remove an opaque photo background.
    source = source.convert("RGBA")
    alpha = source.getchannel("A")
    if alpha.getextrema()[0] == 255:
        raise ValueError("opaque source needs a reviewed mask")
    bounds = alpha.point(lambda v: 255 if v >= 16 else 0).getbbox()
    if not bounds:
        raise ValueError("empty portrait")
    source = source.crop(bounds)
    stock = stock.convert("RGBA")
    stock_alpha = stock.getchannel("A")
    frame = frame or stock_alpha.point(lambda v: 255 if v >= 16 else 0).getbbox()
    if not frame or stock_alpha.getextrema()[0] == 255:
        raise ValueError("stock template must be a transparent reference portrait")
    left, top, right, bottom = (round(v * scale) for v in frame)
    factor = min((right-left) / source.width, (bottom-top) / source.height)
    size = max(1, round(source.width * factor)), max(1, round(source.height * factor))
    fitted = source.resize(size, Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (size_px, round(stock.height * scale)))
    canvas.paste(fitted, (left + (right-left-size[0]) // 2, bottom-size[1]))
    return canvas, size, factor > 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path)
    parser.add_argument("stock_reference", type=Path, nargs="+")
    parser.add_argument("--width", type=int, default=256)
    args = parser.parse_args()
    templates = [p.read_bytes() for p in args.stock_reference]
    template = b"".join(bytes.fromhex(digest(data)) for data in templates)
    stocks = [Image.open(io.BytesIO(data)).convert("RGBA") for data in templates]
    stock = stocks[0]
    masks = [image.getchannel("A") for image in stocks]
    boxes = [mask.point(lambda v: 255 if v >= 16 else 0).getbbox() for mask in masks]
    if any(image.size != stock.size for image in stocks) or any(
        not box or mask.getextrema()[0] == 255 for box, mask in zip(boxes, masks)
    ):
        parser.error("stock references must share dimensions and have nonempty transparent portrait masks")
    frame = tuple(round(median(values)) for values in zip(*boxes))
    receipt = json.loads(args.receipt.read_text(encoding="utf-8"))
    if args.width < 2 * stock.width or args.width > 2048:
        parser.error("width must be at least 2x the stock width and at most 2048")
    output = LOCAL / "Normalized" / (digest(args.receipt.read_bytes())[:12] +
                                     "-" + digest(template)[:12] + f"-{args.width}px")
    output.mkdir(parents=True, exist_ok=True)
    results = []
    for item in receipt["photos"]:
        pid = item["portrait_id"]
        selected = item.get("selected")
        if not selected:
            results.append(dict(portrait_id=pid, status="missing"))
            continue
        cache_file = selected["cache_file"]
        if not re.fullmatch(r"[0-9a-f]{64}\.image", cache_file) or not re.fullmatch(r"[0-9]{1,6}", pid):
            raise ValueError("invalid receipt paths")
        data = (LOCAL / "Download Cache" / cache_file).read_bytes()
        if digest(data) != selected["sha256"]:
            raise ValueError(f"cache changed for {pid}")
        inspect(data)
        try:
            with Image.open(io.BytesIO(data)) as source:
                canvas, size, upscaled = normalize(source, stock, args.width, frame)
        except ValueError as exc:
            results.append(dict(portrait_id=pid, status=str(exc)))
            continue
        png = io.BytesIO()
        canvas.save(png, format="PNG")
        # Conversion input names are IDs, not native archive member names.
        name = f"{pid}.png"
        atomic(output / name, png.getvalue())
        results.append(dict(portrait_id=pid, file=name, sha256=digest(png.getvalue()),
                            content_size=size, upscaled=upscaled, status="ready"))
    atomic(output / "receipt.json", (json.dumps({
        "source_receipt_sha256": digest(args.receipt.read_bytes()), "stock_sha256": [digest(data) for data in templates], "stock_alpha_bounds": frame,
        "canvas": [args.width, round(stock.height * args.width / stock.width)],
        "photos": results}, indent=2) + "\n").encode())
    print(f"{sum(row['status'] == 'ready' for row in results)}/{len(results)} normalized: {output}")


if __name__ == "__main__":
    main()
