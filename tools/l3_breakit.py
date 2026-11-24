#!/usr/bin/env python3
"""Ten ways the L3 fixes could still be wrong, driven in both browsers.

Not a gate check: each probe is an independent break-it attempt for S1-S6 plus
untrusted input and the keyboard contract. Run with no other browser work.

    python tools/l3_breakit.py
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "evidence" / os.environ.get("GATE_TASK", "l3")
WORK = Path("/tmp/opencode/l3break")
WORK.mkdir(parents=True, exist_ok=True)
IMAGE = Path("/tmp/glyphcraft_test.png")
rows: list[dict] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    rows.append({"name": name, "ok": bool(ok), "detail": detail})
    print(("PASS " if ok else "FAIL ") + f"{name}: {detail}", flush=True)


def make_image() -> None:
    if IMAGE.exists():
        return
    sys.path.insert(0, str(ROOT))
    from PIL import Image
    im = Image.new("RGB", (900, 600))
    px = im.load()
    for y in range(600):
        for x in range(900):
            px[x, y] = ((x * 7 + y * 3) % 256, (x * 11 + y * 5) % 256, (x * 13 + y * 9) % 256)
    im.save(IMAGE)


def run(name: str, browser) -> None:
    ctx = browser.new_context(viewport={"width": 1280, "height": 900})
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.goto(f"file://{ROOT}/index.html", wait_until="load")
    page.wait_for_timeout(400)

    svg = page.evaluate("""() => {
      const c = document.createElement('canvas'); c.width = 40; c.height = 20;
      const x = c.getContext('2d');
      for (let i = 0; i < 40; i++) { const v = 30 + i * 5; x.fillStyle = `rgb(${v},${v},${v})`; x.fillRect(i, 0, 1, 20); }
      const opts = { offset: 0, ramp: { chars: ['&','<','>','"',"'"] },
        transparentBg: false, bgColor: '#fff"&<', colorMode: 'mono',
        palette: null, monoColor: '#000"&<', depth: 5, preApplied: true,
        autoLevels: false, adj: {} };
      const one = canvasToSvg(c, opts);
      const doc = new DOMParser().parseFromString(one, 'image/svg+xml');
      const err = doc.querySelector('parsererror');
      const texts = [...doc.querySelectorAll('text')].map(t => t.textContent);
      const allowed = new Set(opts.ramp.chars);
      const two = canvasToSvg(c, { ...opts, transparentBg: true });
      const doc2 = new DOMParser().parseFromString(two, 'image/svg+xml');
      return { parse: !err, count: texts.length, bad: texts.filter(t => !allowed.has(t)),
               rect: (doc.querySelector('rect') || {}).getAttribute
                 ? doc.querySelector('rect').getAttribute('fill') : null,
               transparent: !doc2.querySelector('rect') && !doc2.querySelector('parsererror') };
    }""")
    check(f"{name}: SVG special characters stay valid XML", svg["parse"] and svg["count"] > 0
          and not svg["bad"] and svg["rect"] == '#fff"&<' and svg["transparent"], json.dumps(svg))

    timeout = page.evaluate("""async () => {
      const origImage = window.Image, origRevoke = URL.revokeObjectURL;
      const revoked = [];
      URL.revokeObjectURL = (u) => { revoked.push(String(u)); return origRevoke.call(URL, u); };
      window.__gcSourceLoadTimeoutMs = 250;
      window.Image = function () {
        const img = document.createElement('img');
        Object.defineProperty(img, 'src', { get() { return ''; }, set() {} });
        return img;
      };
      loadFile(new File([new Uint8Array(32)], 'hang.png', { type: 'image/png' }));
      await new Promise(r => setTimeout(r, 800));
      const out = { state: document.getElementById('drop-zone').dataset.state,
                    error: (document.querySelector('.drop-error') || {}).textContent || '',
                    revoked: revoked.length };
      window.Image = origImage; URL.revokeObjectURL = origRevoke;
      delete window.__gcSourceLoadTimeoutMs;
      return out;
    }""")
    check(f"{name}: a hung source falls back to the error state",
          timeout["state"] == "error" and timeout["error"] != "" and timeout["revoked"] >= 1,
          json.dumps(timeout))

    claim = page.evaluate("""async () => {
      const save = { v: state.video, t: state.sourceType, w: state.sourceW, h: state.sourceH, f: state.opts.exportFormat };
      const orig = ensureExportSupport;
      state.video = { paused: true }; state.sourceType = 'video';
      state.sourceW = 320; state.sourceH = 240; state.opts.exportFormat = 'webm';
      let calls = 0;
      ensureExportSupport = () => { calls++; return new Promise(r => setTimeout(() => r({ webm: false, mp4: false }), 200)); };
      await Promise.all([exportVideo(), exportVideo()]);
      ensureExportSupport = orig;
      const out = { calls, busy: state.videoExporting };
      state.video = save.v; state.sourceType = save.t; state.sourceW = save.w;
      state.sourceH = save.h; state.opts.exportFormat = save.f;
      return out;
    }""")
    check(f"{name}: a second export click cannot start a second run",
          claim["calls"] == 1 and claim["busy"] is False, json.dumps(claim))

    revoke = page.evaluate("""async () => {
      const origS = ensureExportSupport, origL = loadMuxer, origR = URL.revokeObjectURL;
      const revoked = [];
      URL.revokeObjectURL = (u) => { revoked.push(String(u)); return origR.call(URL, u); };
      ensureExportSupport = async () => ({ webm: true, mp4: false, webmCodec: 'vp8', mp4Codec: '' });
      loadMuxer = async () => { throw new Error('boom'); };
      const u = URL.createObjectURL(new Blob(['x'], { type: 'image/png' }));
      state.pendingRevokeUrl = u;
      await exportStillVideo({ w: 160, h: 120 }, { offset: 0, ramp: { chars: ['#'] },
        transparentBg: true, bgColor: '#000', colorMode: 'mono', palette: null,
        monoColor: '#fff', depth: 4, preApplied: true, autoLevels: false, adj: {} });
      const out = { revoked: revoked.includes(u), pending: state.pendingRevokeUrl };
      ensureExportSupport = origS; loadMuxer = origL; URL.revokeObjectURL = origR;
      return out;
    }""")
    check(f"{name}: a failed still export revokes its replaced source",
          revoke["revoked"] and revoke["pending"] is None, json.dumps(revoke))

    page.evaluate("() => document.getElementById('canvas-area').focus()")
    page.keyboard.press("?")
    page.wait_for_timeout(150)
    page.evaluate("() => { const i = document.querySelector('.panel input[type=number]'); i.focus(); }")
    page.keyboard.press("Escape")
    page.wait_for_timeout(150)
    closed = page.evaluate("""() => ({ open: !!document.querySelector('.modal-backdrop'),
      focus: document.activeElement && document.activeElement.id })""")
    check(f"{name}: Escape closes the shortcuts modal from a form control",
          not closed["open"] and closed["focus"] == "canvas-area", json.dumps(closed))

    page.keyboard.press("?")
    page.wait_for_timeout(150)
    inside = []
    for _ in range(4):
        page.keyboard.press("Tab")
        inside.append(page.evaluate("() => !!document.activeElement.closest('.modal-card')"))
    page.keyboard.press("Shift+Tab")
    inside.append(page.evaluate("() => !!document.activeElement.closest('.modal-card')"))
    page.keyboard.press("Escape")
    page.wait_for_timeout(150)
    check(f"{name}: focus is trapped inside the modal", all(inside) and len(inside) == 5, json.dumps(inside))

    corrupt = page.evaluate("""async () => {
      const bytes = new Uint8Array(64);
      for (let i = 0; i < bytes.length; i++) bytes[i] = (i * 37 + 11) & 255;
      loadFile(new File([bytes], 'broken.png', { type: 'image/png' }));
      await new Promise(r => setTimeout(r, 1200));
      return { state: document.getElementById('drop-zone').dataset.state,
               error: (document.querySelector('.drop-error') || {}).textContent || '' };
    }""")
    page.set_input_files("#file-input", str(IMAGE))
    page.wait_for_timeout(1200)
    recovered = page.evaluate("() => document.querySelector('.canvas-area').classList.contains('has-content')")
    check(f"{name}: a corrupt image reports an error and a good file still loads",
          corrupt["state"] == "error" and corrupt["error"] != "" and recovered, json.dumps({**corrupt, "recovered": recovered}))

    wrong = page.evaluate("""async () => {
      loadFile(new File(['hello'], 'notes.txt', { type: 'text/plain' }));
      await new Promise(r => setTimeout(r, 300));
      return { state: document.getElementById('drop-zone').dataset.state,
               error: (document.querySelector('.drop-error') || {}).textContent || '' };
    }""")
    check(f"{name}: a non-image type is rejected with a message",
          wrong["state"] == "error" and "not supported" in wrong["error"], json.dumps(wrong))

    svg_script = page.evaluate("""async () => {
      const text = '<svg xmlns="http://www.w3.org/2000/svg" width="40" height="40">' +
        '<script>window.__gcPwned = 1;<\/script><rect width="40" height="40" fill="#fff"/></svg>';
      loadFile(new File([text], 'evil.svg', { type: 'image/svg+xml' }));
      await new Promise(r => setTimeout(r, 1200));
      return { pwned: window.__gcPwned, content: document.querySelector('.canvas-area').classList.contains('has-content'),
               state: document.getElementById('drop-zone').dataset.state };
    }""")
    check(f"{name}: an SVG input cannot run script",
          svg_script["pwned"] is None and not errors, json.dumps(svg_script))

    ctx2 = browser.new_context(viewport={"width": 320, "height": 640})
    p320 = ctx2.new_page()
    p320.goto(f"file://{ROOT}/index.html", wait_until="load")
    p320.set_input_files("#file-input", str(IMAGE))
    p320.wait_for_selector(".canvas-area.has-content", timeout=20000)
    p320.wait_for_timeout(700)
    p320.click("#zoom-level")
    p320.wait_for_timeout(300)
    fit = p320.evaluate("""() => {
      const m = document.querySelector('.menubar'), z = document.getElementById('zoom-menu');
      const r = z.getBoundingClientRect();
      const items = [...z.querySelectorAll('.menu-item')].map(e => e.getBoundingClientRect());
      return { sw: m.scrollWidth, cw: m.clientWidth, left: Math.round(r.left), right: Math.round(r.right),
               visible: getComputedStyle(z).visibility === 'visible',
               minLeft: Math.round(Math.min(...items.map(i => i.left))),
               maxRight: Math.round(Math.max(...items.map(i => i.right))) };
    }""")
    check(f"{name}: 320 px zoom menu stays inside the viewport",
          fit["sw"] <= fit["cw"] + 1 and fit["visible"] and fit["minLeft"] >= 0 and fit["maxRight"] <= 320,
          json.dumps(fit))
    ctx2.close()

    check(f"{name}: no console or page errors during the probes", not errors, json.dumps(errors[:4]))
    ctx.close()


def main() -> int:
    make_image()
    with sync_playwright() as p:
        for name in ("chromium", "firefox"):
            run(name, getattr(p, name).launch(headless=True))
    bad = [r for r in rows if not r["ok"]]
    (OUT / "breakit.json").write_text(json.dumps({"rows": rows, "failures": len(bad)}, indent=2) + "\n")
    print(f"BREAKIT {len(rows)} probes, {len(bad)} failure(s)", flush=True)
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
