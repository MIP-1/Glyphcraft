#!/usr/bin/env python3
"""L2 measurement harness: idle cost, per-frame cost, message compression,
history compression.

Nothing here changes the app. It reuses the L0 harness in tools/l0_measure.py
so the numbers are comparable with docs/evidence/l0 and docs/evidence/l1.

usage:
  GATE_TASK=l2 python tools/l2_measure.py --part idle
  GATE_TASK=l2 python tools/l2_measure.py --part frames
  GATE_TASK=l2 python tools/l2_measure.py --part messages
  GATE_TASK=l2 python tools/l2_measure.py --part history
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import l0_measure as m  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

EVIDENCE = m.EVIDENCE


def meta() -> dict:
    load = Path("/proc/loadavg").read_text().split()[:3]
    return {"utc_offset": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            "load": load}


# ---------------------------------------------------------------------------
# idle and background cost
# ---------------------------------------------------------------------------

def part_idle() -> dict:
    m.make_fixtures()
    out = {"meta": meta(), "windows": {}, "errors": []}
    with m.Server() as srv, sync_playwright() as p:
        browser, ctx, page, errors = m.new_page(
            p, "chromium", light=True, viewport=(1440, 1000))
        m.open_app(page, srv)
        cdp = ctx.new_cdp_session(page)
        cdp.send("Performance.enable")

        m.load_image(page, m.FIXTURE_IMAGE)
        m.set_effects(page, m.LIGHT)
        page.wait_for_timeout(1500)
        out["windows"]["image_idle_10s"] = m.run_window(page, 10.0, cdp)
        out["windows"]["image_idle_10s"]["visibility"] = page.evaluate(
            "() => document.visibilityState")
        print("[idle] image:", out["windows"]["image_idle_10s"]["renders"],
              "renders", flush=True)
        out["windows"]["image_idle_60s"] = m.run_window(page, 60.0, cdp)
        print("[idle] image 60s:", out["windows"]["image_idle_60s"]["renders"],
              "renders", flush=True)

        m.load_video(page, m.WORK / "src-1280x720.webm")
        m.set_effects(page, m.LIGHT)
        page.evaluate("() => { state.video.pause(); stopVideoLoop(); }")
        page.wait_for_timeout(1200)
        out["windows"]["video_paused_10s"] = m.run_window(page, 10.0, cdp)
        print("[idle] paused video:", out["windows"]["video_paused_10s"]["renders"],
              "renders", flush=True)

        # Background tab: a second page in the same context is brought forward.
        other = ctx.new_page()
        other.goto(srv.url + "/index.html", wait_until="load")
        other.bring_to_front()
        page.wait_for_timeout(600)
        out["windows"]["background_paused_6s"] = m.run_window(page, 6.0, cdp)
        out["windows"]["background_paused_6s"]["visibility"] = page.evaluate(
            "() => document.visibilityState")
        print("[idle] background:", out["windows"]["background_paused_6s"],
              flush=True)
        other.close()

        out["errors"] = errors[:10]
        browser.close()
    return out


# ---------------------------------------------------------------------------
# per-frame cost, light stack
# ---------------------------------------------------------------------------

FRAME_JS = """(n) => {
  window.__l0Reset();
  const t0 = performance.now();
  for (let i = 0; i < n; i++) render();
  const total = performance.now() - t0;
  const P = window.__l0;
  return {
    renders: P.renders, total_ms: +total.toFixed(2),
    render_ms: P.renderMs.slice(),
    canvases: P.canvases,
    getImageData: P.getImageData,
    putImageData: P.putImageData,
    drawImage: P.drawImage,
    heap_mb: performance.memory
      ? +(performance.memory.usedJSHeapSize / 1e6).toFixed(2) : null,
  };
}"""


def part_frames() -> dict:
    m.make_fixtures()
    out = {"meta": meta(), "cases": {}, "errors": []}
    with m.Server() as srv, sync_playwright() as p:
        browser, ctx, page, errors = m.new_page(
            p, "chromium", light=True, viewport=(1440, 1000))
        m.open_app(page, srv)
        m.load_image(page, m.FIXTURE_IMAGE, )
        for size_name, (w, h) in m.SIZES.items():
            path = m.WORK / f"src-{w}x{h}.webm"
            m.load_video(page, path)
            m.seek_paused(page, 2.0)
            for label, ids in (("none", []), ("light2", m.LIGHT), ("heavy7", m.HEAVY)):
                m.set_effects(page, ids)
                page.wait_for_timeout(600)
                data = page.evaluate(FRAME_JS, 5)
                data["effects"] = ids
                data["size"] = size_name
                data["median_render_ms"] = round(sorted(data["render_ms"])[len(data["render_ms"]) // 2], 2) if data["render_ms"] else None
                for key in ("getImageData", "putImageData", "drawImage"):
                    if data["renders"]:
                        data[key]["per_render"] = round(data[key]["n"] / data["renders"], 3)
                out["cases"][f"{size_name}-{label}"] = data
                print(f"[frames] {size_name} {label}: median "
                      f"{data['median_render_ms']}ms over {data['renders']} renders "
                      f"getImageData/render {data['getImageData'].get('per_render')}",
                      flush=True)
        out["errors"] = errors[:10]
        browser.close()
    return out


# ---------------------------------------------------------------------------
# worker message: structured clone vs transfer vs gzip round trip
# ---------------------------------------------------------------------------

MSG_JS = r"""
async (payload_bytes) => {
  const src = `self.onmessage = async (e) => {
    const d = e.data;
    if (d.mode === "clone") self.postMessage({ buf: d.buf });
    else if (d.mode === "transfer") self.postMessage({ buf: d.buf }, [d.buf]);
    else {
      const ds = new DecompressionStream("gzip");
      const raw = await new Response(new Blob([d.buf]).stream().pipeThrough(ds)).arrayBuffer();
      self.postMessage({ buf: raw }, [raw]);
    }
  };`;
  const url = URL.createObjectURL(new Blob([src], { type: "text/javascript" }));
  const w = new Worker(url);
  const once = () => new Promise(r => w.addEventListener("message", r, { once: true }));
  const gzip = async (bytes) => {
    const cs = new CompressionStream("gzip");
    const out = await new Response(new Blob([bytes]).stream().pipeThrough(cs)).arrayBuffer();
    return out;
  };
  const med = (a) => a.slice().sort((x, y) => x - y)[Math.floor(a.length / 2)];
  const mk = () => {
    const u = new Uint8Array(payload_bytes);
    for (let i = 0; i < u.length; i += 97) u[i] = (i * 31) & 255;
    return u;
  };

  // warm up
  { const u = mk(); const p = once(); w.postMessage({ mode: "transfer", buf: u.buffer }, [u.buffer]);
    await p; }

  const res = {};
  for (const mode of ["clone", "transfer"]) {
    const times = [];
    const bufs = Array.from({ length: 7 }, mk);
    for (let i = 0; i < 7; i++) {
      const t0 = performance.now();
      const p = once();
      w.postMessage({ mode, buf: bufs[i].buffer },
                    mode === "transfer" ? [bufs[i].buffer] : []);
      await p;
      times.push(performance.now() - t0);
    }
    res[mode] = { median_ms: +med(times).toFixed(3), times: times.map(v => +v.toFixed(3)) };
  }

  {
    const times = [];
    const gzTimes = [];
    for (let i = 0; i < 7; i++) {
      const u = mk();
      const t0 = performance.now();
      const gz = await gzip(u);
      const gzMs = performance.now() - t0;
      const p = once();
      w.postMessage({ mode: "gzip", buf: gz }, [gz]);
      await p;
      times.push(performance.now() - t0);
      gzTimes.push(gzMs);
    }
    res.gzip = { median_ms: +med(times).toFixed(3), gzip_median_ms: +med(gzTimes).toFixed(3),
                 times: times.map(v => +v.toFixed(3)) };
  }

  // byte identity through compress -> worker -> decompress
  {
    const u = mk();
    const gz = await gzip(u);
    const p = once();
    w.postMessage({ mode: "gzip", buf: gz }, [gz]);
    const got = new Uint8Array((await p).data.buf);
    let same = got.length === u.length;
    for (let i = 0; same && i < u.length; i++) same = got[i] === u[i];
    res.roundtrip_identical = same;
  }
  w.terminate();
  URL.revokeObjectURL(url);
  return res;
}"""


def part_messages() -> dict:
    out = {"meta": meta(), "payloads": {}, "errors": []}
    with m.Server() as srv, sync_playwright() as p:
        browser, ctx, page, errors = m.new_page(
            p, "chromium", light=True, viewport=(1440, 1000))
        m.open_app(page, srv)
        for name, size in (("opts", 2552), ("frame720", 1280 * 720 * 4)):
            data = page.evaluate(MSG_JS, size)
            data["bytes"] = size
            out["payloads"][name] = data
            print(f"[messages] {name} {size}B:", json.dumps(data), flush=True)
        out["errors"] = errors[:10]
        browser.close()
    return out


# ---------------------------------------------------------------------------
# history compression
# ---------------------------------------------------------------------------

HIST_JS = r"""
async () => {
  const gzip = async (bytes) => {
    const cs = new CompressionStream("gzip");
    return await new Response(new Blob([bytes]).stream().pipeThrough(cs)).arrayBuffer();
  };
  const med = (a) => a.slice().sort((x, y) => x - y)[Math.floor(a.length / 2)];
  const state60 = [];
  for (let i = 0; i < 60; i++) {
    state.opts.adj.brightness = (i % 20) - 10;
    pushHistory("l2-" + i);
    await new Promise(r => setTimeout(r, 8));
  }
  const snaps = state.history.undo.slice();
  const json = JSON.stringify(snaps);
  const raw = new TextEncoder().encode(json);
  const bytes = snaps.reduce((n, s) => n + s.length, 0);
  const gzTimes = [];
  const unTimes = [];
  let gzBytes = 0;
  let identical = true;
  for (let i = 0; i < 5; i++) {
    let t0 = performance.now();
    const gz = await gzip(raw);
    gzTimes.push(performance.now() - t0);
    gzBytes = gz.byteLength;
    t0 = performance.now();
    const back = await new Response(new Blob([gz]).stream()
      .pipeThrough(new DecompressionStream("gzip"))).arrayBuffer();
    unTimes.push(performance.now() - t0);
    const text = new TextDecoder().decode(back);
    if (text !== json) identical = false;
  }
  return {
    undo_entries: snaps.length,
    json_bytes: raw.length,
    history_text_bytes: bytes,
    heap_mb: performance.memory
      ? +(performance.memory.usedJSHeapSize / 1e6).toFixed(2) : null,
    gzip_bytes: gzBytes,
    gzip_median_ms: +med(gzTimes).toFixed(2),
    gunzip_median_ms: +med(unTimes).toFixed(2),
    roundtrip_identical: identical,
  };
}"""


def part_history() -> dict:
    out = {"meta": meta(), "errors": []}
    with m.Server() as srv, sync_playwright() as p:
        browser, ctx, page, errors = m.new_page(
            p, "chromium", light=True, viewport=(1440, 1000))
        m.open_app(page, srv)
        m.load_image(page, m.FIXTURE_IMAGE)
        page.wait_for_timeout(600)
        out["history"] = page.evaluate(HIST_JS)
        print("[history]", json.dumps(out["history"]), flush=True)
        out["errors"] = errors[:10]
        browser.close()
    return out


# ---------------------------------------------------------------------------

def main() -> int:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", required=True,
                    choices=["idle", "frames", "messages", "history"])
    args = ap.parse_args()
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    if args.part == "idle":
        data = part_idle()
    elif args.part == "frames":
        data = part_frames()
    elif args.part == "messages":
        data = part_messages()
    else:
        data = part_history()
    out = EVIDENCE / f"{args.part}-runtime.json"
    out.write_text(json.dumps(data, indent=2), encoding="utf-8")
    print(f"wrote {out.relative_to(m.ROOT)}", flush=True)
    return 0


if __name__ == "__main__":
    started = time.time()
    code = main()
    print(f"done in {time.time() - started:.1f}s", flush=True)
    sys.exit(code)
