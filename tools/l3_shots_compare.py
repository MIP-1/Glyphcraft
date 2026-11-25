#!/usr/bin/env python3
"""Compare two gate screenshot sets pixel by pixel (L3 closeout).

The L3 round is not allowed to change a single pixel, so every screenshot of the
final gate set is compared with the committed L2 set. Each pair is classified by
where the difference lands:

  identical   byte-for-byte equal
  canvas      a wide/tall region: the image or video stage (frame timing)
  localized   anything smaller, which must be opened and identified by hand

The tool deliberately does not guess that a small diff is a harmless readout
(`67ms` -> `191ms`); a localized diff is a "look at this" flag, and the reviewer
records what it is. See docs/evidence/l3/screenshot-review.md.

Usage:
  python tools/l3_shots_compare.py --ref docs/evidence/l2 --cur docs/evidence/l3 \
      --json docs/evidence/l3/shot-compare.json \
      --md docs/evidence/l3/shot-compare.md
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageChops


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def compare(ref: Path, cur: Path) -> dict:
    a = Image.open(ref).convert("RGB")
    b = Image.open(cur).convert("RGB")
    row = {
        "file": cur.name,
        "ref_sha": digest(ref),
        "cur_sha": digest(cur),
        "size": f"{b.width}x{b.height}",
    }
    if a.size != b.size:
        row.update(kind="size-mismatch", ref_size=f"{a.width}x{a.height}",
                   diff_pixels=-1, bbox=None, max_delta=None)
        return row
    diff = ImageChops.difference(a, b)
    bbox = diff.getbbox()
    if bbox is None:
        row.update(kind="identical", diff_pixels=0, bbox=None, max_delta=0)
        return row
    mask = diff.convert("L").point(lambda v: 255 if v else 0)
    count = mask.histogram()[255]
    max_delta = max(channel.getextrema()[1] for channel in diff.split())
    x0, y0, x1, y1 = bbox
    w, h = b.width, b.height
    wide = (x1 - x0) >= 0.35 * w and (y1 - y0) >= 0.35 * h
    row.update(
        kind="canvas" if wide else "localized",
        diff_pixels=count,
        bbox=[x0, y0, x1, y1],
        bbox_wh=[x1 - x0, y1 - y0],
        area_pct=round(100.0 * count / (w * h), 4),
        max_delta=max_delta,
    )
    return row


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", type=Path, required=True)
    ap.add_argument("--cur", type=Path, required=True)
    ap.add_argument("--json", type=Path)
    ap.add_argument("--md", type=Path)
    args = ap.parse_args()

    cur_files = sorted(p for p in args.cur.glob("*.png"))
    rows, missing = [], []
    for cur in cur_files:
        ref = args.ref / cur.name
        if not ref.exists():
            missing.append(cur.name)
            continue
        rows.append(compare(ref, cur))

    counts: dict[str, int] = {}
    for row in rows:
        counts[row["kind"]] = counts.get(row["kind"], 0) + 1
    summary = {
        "ref": str(args.ref),
        "cur": str(args.cur),
        "files": len(rows),
        "missing_in_ref": missing,
        "kinds": counts,
        "rows": rows,
    }
    print(json.dumps({k: summary[k] for k in ("files", "missing_in_ref", "kinds")},
                     indent=2))
    if args.json:
        args.json.write_text(json.dumps(summary, indent=2) + "\n")
    if args.md:
        lines = [
            "| file | kind | diff px | bbox (x0,y0,x1,y1) | area % | max delta |",
            "|---|---|---|---|---|---|",
        ]
        for row in rows:
            cells = [row["file"], row["kind"], str(row["diff_pixels"]),
                     str(row.get("bbox")), str(row.get("area_pct")),
                     str(row.get("max_delta"))]
            lines.append("| " + " | ".join(cells) + " |")
        args.md.write_text("\n".join(lines) + "\n")
    return 0 if not missing else 1


if __name__ == "__main__":
    raise SystemExit(main())
