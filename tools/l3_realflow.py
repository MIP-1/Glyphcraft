#!/usr/bin/env python3
"""L3 real-flow run in Chromium and Firefox.

Drives the app through the owner's normal flow: load image, apply and change a
preset, export a frame, load a video, play, pause, seek, export a video frame,
export WebM and MP4, undo and redo, switch theme, and shrink to a phone width.
Every console error and page error is reported.

    python tools/l3_realflow.py
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "evidence" / os.environ.get("GATE_TASK", "l3")
WORK = Path("/tmp/opencode/l3flow")
WORK.mkdir(parents=True, exist_ok=True)
IMAGE = WORK / "flow-image.png"
VIDEO = WORK / "flow-video.webm"
rows: list[dict] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    rows.append({"name": name, "ok": bool(ok), "detail": detail})
    print(("PASS " if ok else "FAIL ") + f"{name}: {detail}", flush=True)


def magic(path: Path) -> str:
    head = path.read_bytes()[:16]
    if head.startswith(b"\x89PNG"):
        return "png"
    if head.startswith(b"\x1aE\xdf\xa3"):
        return "webm"
    if head[4:8] == b"ftyp":
        return "mp4"
    return "other:" + head[:8].hex()


def fixtures() -> None:
    if not IMAGE.exists():
        subprocess.run([sys.executable, "-c", f"""
from PIL import Image
im = Image.new('RGB', (900, 600))
px = im.load()
for y in range(600):
    for x in range(900):
        px[x, y] = ((x * 7 + y * 3) % 256, (x * 11 + y * 5) % 256, (x * 13 + y * 9) % 256)
im.save('{IMAGE}')
"""], check=True)
    if not VIDEO.exists():
        subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i",
                        "testsrc=size=320x240:rate=24:duration=2",
                        "-c:v", "libvpx-vp9", "-b:v", "200k", str(VIDEO)],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def save_download(page, action: str, path: Path, timeout: int = 240000):
    with page.expect_download(timeout=timeout) as dl:
        page.evaluate(action)
    dl.value.save_as(str(path))
    return path.exists() and path.stat().st_size > 0


def run(browser_name: str, browser) -> None:
    ctx = browser.new_context(viewport={"width": 1280, "height": 900}, accept_downloads=True)
    page = ctx.new_page()
    errors, warnings = [], []
    page.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
    page.on("console", lambda m: (errors if m.type == "error" else warnings).append(m.text) if m.type in ("error", "warning") else None)
    page.goto(f"file://{ROOT}/index.html", wait_until="load")
    page.wait_for_timeout(600)

    check(f"{browser_name}: empty state", page.is_visible("#drop-zone")
          and page.inner_text("#status-bar") == "No image loaded", page.inner_text("#status-bar"))

    page.set_input_files("#file-input", str(IMAGE))
    page.wait_for_selector(".canvas-area.has-content", timeout=20000)
    page.wait_for_timeout(800)
    status = page.inner_text("#status-bar")
    check(f"{browser_name}: image loads at native size", "900×600" in status, status)

    snap = "() => ({ mode: state.opts.mode, colorMode: state.opts.colorMode, mono: state.opts.monoColor, bg: state.opts.bgColor, effects: state.opts.effects.filter(e => e.enabled).map(e => e.id) })"
    page.click('.preset-btn[data-preset="terminal"]')
    page.wait_for_timeout(500)
    first = page.evaluate(snap)
    page.click('.preset-btn[data-preset="newsprint"]')
    page.wait_for_timeout(500)
    second = page.evaluate(snap)
    check(f"{browser_name}: presets apply and change", bool(first.get("effects")) and first != second,
          json.dumps({"first": first, "second": second}))

    frame = WORK / f"{browser_name}-image.png"
    ok = save_download(page, "() => exportImage()", frame)
    check(f"{browser_name}: export image downloads PNG", ok and magic(frame) == "png",
          f"{frame.name} {magic(frame) if frame.exists() else 'missing'} {frame.stat().st_size if frame.exists() else 0} B")

    # undo / redo across the preset change
    page.evaluate("() => undo()")
    page.wait_for_timeout(400)
    undone = page.evaluate(snap)
    page.evaluate("() => redo()")
    page.wait_for_timeout(400)
    redone = page.evaluate(snap)
    check(f"{browser_name}: undo and redo restore the preset", undone != second and redone == second,
          json.dumps({"undone": undone, "redone": redone}))

    page.set_input_files("#file-input", str(VIDEO))
    page.wait_for_timeout(1500)
    vstatus = page.inner_text("#status-bar")
    video_ok = "320×240" in vstatus
    check(f"{browser_name}: video loads at native size", video_ok, vstatus)

    page.evaluate("() => { state.video.play().catch(() => {}); }")
    page.wait_for_timeout(700)
    playing = page.evaluate("() => ({ paused: state.video.paused, t: state.video.currentTime })")
    page.evaluate("() => state.video.pause()")
    page.wait_for_timeout(300)
    paused = page.evaluate("() => state.video.paused")
    page.evaluate("() => { state.video.currentTime = 1.0; }")
    page.wait_for_timeout(900)
    seeked = page.evaluate("() => state.video.currentTime")
    check(f"{browser_name}: play, pause and seek work",
          (not playing["paused"]) and playing["t"] > 0 and paused and abs(seeked - 1.0) < 0.25,
          json.dumps({"playing": playing, "paused": paused, "seeked": round(seeked, 3)}))

    page.click('.preset-btn[data-preset="cyber"]')
    page.wait_for_timeout(600)
    still = WORK / f"{browser_name}-video-frame.png"
    ok = save_download(page, "() => exportFrame()", still)
    check(f"{browser_name}: export video frame downloads PNG", ok and magic(still) == "png",
          f"{still.name} {magic(still) if still.exists() else 'missing'}")

    support = page.evaluate("() => state.exportSupport")
    webm = WORK / f"{browser_name}-video.webm"
    page.evaluate("() => { state.opts.exportFormat = 'webm'; syncExportControls(); }")
    ok = save_download(page, "() => exportVideo()", webm)
    check(f"{browser_name}: export video WebM",
          ok and magic(webm) == "webm", f"{webm.name} {magic(webm) if webm.exists() else 'missing'} {webm.stat().st_size if webm.exists() else 0} B")

    mp4 = WORK / f"{browser_name}-video.mp4"
    mp4_support = bool(support and support.get("mp4"))
    if mp4_support:
        page.evaluate("() => { state.opts.exportFormat = 'mp4'; syncExportControls(); }")
        ok = save_download(page, "() => exportVideo()", mp4)
        check(f"{browser_name}: export video MP4", ok and magic(mp4) == "mp4",
              f"{mp4.name} {magic(mp4) if mp4.exists() else 'missing'}")
    else:
        check(f"{browser_name}: export video MP4", True,
              "not offered by this build: " + str((support or {}).get("mp4Reason")))

    theme_before = page.evaluate("() => document.documentElement.dataset.theme")
    page.click("#theme-toggle")
    page.wait_for_timeout(300)
    theme_mid = page.evaluate("() => document.documentElement.dataset.theme")
    page.click("#theme-toggle")
    page.wait_for_timeout(300)
    theme_after = page.evaluate("() => document.documentElement.dataset.theme")
    check(f"{browser_name}: theme switch both ways", theme_mid != theme_before and theme_after == theme_before,
          json.dumps([theme_before, theme_mid, theme_after]))

    page.set_viewport_size({"width": 360, "height": 740})
    page.wait_for_timeout(600)
    mobile = page.evaluate("""() => ({
      overflow: document.documentElement.scrollWidth - innerWidth,
      sheet: getComputedStyle(document.getElementById('panel')).position,
      menu: getComputedStyle(document.getElementById('mobile-menu-btn')).display
    })""")
    check(f"{browser_name}: 360 px mobile layout", mobile["overflow"] <= 1
          and mobile["menu"] != "none", json.dumps(mobile))

    check(f"{browser_name}: no console or page errors", not errors,
          json.dumps((errors + warnings)[:4]))
    ctx.close()


def main() -> int:
    fixtures()
    with sync_playwright() as p:
        for name in ("chromium", "firefox"):
            run(name, getattr(p, name).launch(headless=True))
    bad = [r for r in rows if not r["ok"]]
    out = OUT / "realflow.json"
    out.write_text(json.dumps({"rows": rows, "failures": len(bad)}, indent=2) + "\n")
    print(f"REALFLOW {len(rows)} checks, {len(bad)} failure(s) -> {out}", flush=True)
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
