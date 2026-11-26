# Glyphcraft

Glyphcraft turns images and videos into glyph art in the browser. Drop in a
photo or a clip, tune the ramp, dithering, palette and effects, then export a
still (PNG / JPG / WebP / SVG / TXT) or a real MP4 / WebM clip.

Everything runs locally. There is no install and no server side: plain HTML,
CSS and four classic scripts loaded in order (`engine.js` → `effects.js` →
`reorder.js` → `app.js`), plus `render-worker.js`, which `app.js` starts when
the browser supports it. Git keeps the readable sources; `npm run build`
writes an optional minified `dist/` for publishing.

## Status — 2026-11-25

**Current status:** the owner's video-fix round is **in progress** on `main`.
V0 (`V0-pass`) reproduced the real video defects and registered G22; V1
(`V1-pass`) fixes the unstable/pixelated frames so every played, paused or
seeked frame renders at the full preview size, with parity in Chromium and
Firefox; V2 (`V2-pass`) replaces the broken capture export with a real
frame-by-frame MP4/WebM export at the chosen size. V3–V5 (video control bar,
output dimensions, image hitches) are **NOT DONE** yet. P2-3 remains complete
and tagged `P2-3-pass`; P2-4 is still **NOT STARTED** and is not part of this
pass.

The lag and performance round (`docs/prompts/lag_performance_round.md`) is at
**L3 PASS**, which is the end of that round: L0 measured the lag, the soft
preview and the memory floor
(`L0-pass`); L1 (`L1-pass`, `6dd7aa1`) replaced four effect reads with one
buffer, fused posterize/duotone bit-identically, and made the preview backing
store follow the display up to 1920 px; L2 (`L2-pass`) removed dead code and
allocations and cut the published build. The final L2 set is three consecutive
full-gate runs on 23 November (`gate-run1..3.log`, 51/46/45 min, load
3.51/3.21/2.34, identical runtime manifest `1678dc048d7e3d80`): G1–G21 PASS,
G23 16/16 in all three, G22 red only on the eight known V3/V4 rows, G20
200/200 exact, G5 174 checks. L3 (`ee0189e`, tag `L3-pass`) then fixed six audit findings
(SVG XML escape, 30 s source-load timeout, export busy claim before the first
await, leaked still-export blob URL, modal Escape/focus/Tab trap, 320 px zoom
menu) and cut the build again: G5 181 checks, three consecutive gate runs on
25 November (47/47/47 min, identical manifest `77db52c1245f9166`), G1–G21 PASS,
G23 16/16, G20 200/200 exact, G22 only the known V3/V4 rows plus one known V5
Firefox 4K-drag row in run 1. L2's own measurements: source 442,738 → 441,162
B (gzip 95,856 → 95,710), published `dist/` 623,028 → 487,798 B in 15 files
instead of 17 (gzip all 187,391 → 161,298), zero renders when idle (10 s, 60 s,
paused, background), flat 11.2 MB heap, 720p light stack 70.6 → 44.1 ms and
1080p 81 → 61.2 ms. Code, measurements and rejected variants:
`docs/evidence/l2/report.md`.

| Work | State | Evidence |
| --- | --- | --- |
| P1-0 gate foundation | PASS | commit `ae85c1c`, tag `P1-0-pass` |
| P1-1 remove localisation / RTL | PASS | commit `2446db4`, tag `P1-1-pass` |
| P1-2 light theme parity | PASS | commit `961ede5`, tag `P1-2-pass` |
| P1-3 top bar | PASS | commit `855a5b4`, tag `P1-3-pass` |
| H0 top bar | PASS | `7940130`, tag `H0-pass` |
| H1 steppers | PASS | tag `H1-pass` |
| H2 white effects | PASS | tag `H2-pass` |
| H3 compare freeze + grab | PASS | tag `H3-pass` |
| H4 reduce load | PASS | tag `H4-pass` |
| C1 / C2 / C3 audit, video control, multi-effect cost | PASS | one commit, tags `C1-audit-pass`, `C2-video-control-pass`, `C3-perf-pass` |
| P2-1 before/after lag | PASS | tag `P2-1-pass`, gate runs 5–7, `docs/GATE.md` P2-1 |
| P2-1 post-PASS cleanup + publish build | PASS | tag `P2-1-cleanup-pass`, gate runs 8–10, `docs/GATE.md` cleanup |
| M1-1 mobile bottom sheet | PASS | Part M commit, tag `M1-1-pass` |
| M1-2 single-row mobile top bar | PASS | same commit, tag `M1-2-pass` |
| P2-2 Worker + OffscreenCanvas | PASS | tag `P2-2-pass`, gate runs 1–3, `docs/GATE.md` P2-2 |
| P2-3 fast preview + video limits | PASS | tag `P2-3-pass`, gate runs 1–3, `docs/GATE.md` P2-3 |
| Video fix V0 | PASS | tag `V0-pass`, `docs/evidence/v0/report.md` |
| Video fix V1 full-resolution frames | PASS | tag `V1-pass`, `docs/evidence/v1/report.md` |
| Video fix V2 real MP4/WebM export | PASS | tag `V2-pass`, `docs/evidence/v2/report.md` |
| Lag/perf L0 measure lag, softness, memory | PASS | tag `L0-pass`, `docs/evidence/l0/report.md` |
| Lag/perf L1 one buffer + sharp preview | PASS | tag `L1-pass`, `docs/evidence/l1/report.md` |
| Lag/perf L2 dead code, allocations, idle, build | PASS | tag `L2-pass`, `docs/evidence/l2/report.md` |
| Lag/perf L3 audit fixes, SVG, modal, zoom menu | PASS | tag `L3-pass`, `docs/evidence/l3/report.md` |
| Video fix V3–V5 | IN PROGRESS | control bar, output sizes, hitches |
| P2-4 undo / redo / history | NOT STARTED | history exists but is unfinished |
| P2-5 before/after finish | NOT STARTED | |
| P2-6 presets finish | NOT STARTED | |
| P3-1 … P3-5 | NOT STARTED | |

**Done in this step**

- The preview effect pipeline can run in a classic Web Worker drawing into
  `OffscreenCanvas`. Only rAF-driven renders are eligible: image source, worker
  ready, fonts ready, ≥6 enabled effects, preview ≥900,000 px, and no compare /
  original / cache-off / video-export. Everything else stays synchronous, so
  tests, video playback and export behave exactly as before.
- One job in flight, one latest-wins pending job; transferred `ImageBitmap`
  results, an epoch that drops stale jobs across image/video changes, and a
  persistent worker-side source bitmap.
- Pixel parity is exact (0/255, so the 1/255 allowance was not used). The
  preview starts from a persistent `ImageBitmap`, never the `HTMLImageElement`,
  because Chromium resamples the two differently when downscaling. The frame,
  composite and stage caches are cleared when that bitmap is installed.
- The worker registers the same self-hosted JetBrains Mono 400/700 bytes
  (`assets/fonts/JetBrainsMono-latin.woff2`) with `FontFace`. Font readiness
  also clears the cached glyph densities and rebuilds the ramp, so a page never
  keeps a fallback-font ramp.
- Fallback: `?worker=0`, `window.__GC_DISABLE_WORKER`, or any boot/runtime error
  permanently returns to the synchronous path with the same pixels and no page
  error.
- New permanent G19: the acceptance check proves no long task >50 ms over a 3 s
  seven-effect drag on 3840×2160, exact sync/worker parity, latest-only under 20
  rapid updates, `preview`/`full` job parity, and the disabled-worker fallback.
  6/6 break-it cases pass. 169 tests, G1–G19, the publish build and a
  deterministic `tools/dist_smoke.py` (`4135467496`) are green; the full gate
  passed three times in a row.

**P2-3 Step 3 (complete, tag `P2-3-A-pass`)**

- Full audit of every source, tool and test file: `docs/evidence/p2-3/audit.md`.
- Measured baseline on the unchanged tree: `docs/evidence/p2-3/baseline.json`
  and `baseline.log`. The preview clamps 1080p and 4K to 1600x900; native
  samples are one-shot. Slowest item is `oil` at 1.7–2.5 s preview and
  8.8–13.1 s native 4K. Worker drag stays at 16.7 ms rAF with 0 long tasks;
  sync drag is 83.3 ms with 1,000 long tasks. Playback is 16.7 ms in all six
  video cells. Headless software raster is a floor, not a GPU claim.
- 200 golden canvas hashes (22 effects × 3 modes × 1080p/4K, 44 native
  Effects Only cases, and 24 stack cases), seed `0x5EED1234`, no excluded
  effects: `tests/gate/golden_p2_3.json`, `docs/evidence/p2-3/golden.md`.
- New permanent G20 runs the golden check. It passed 200/200 exact in 193.5 s.
- Decision table: no module rebuild. `effects.js`, `engine.js`, `app.js` and
  the video path are OPTIMIZE IN PLACE; `reorder.js`, `render-worker.js`,
  `index.html`/`style.css` and the build are KEEP. See
  `docs/evidence/p2-3/decisions.md`.

**P2-3 Step 4 (complete, tag `P2-3-B-pass`)**

- Image and video limits are separate top-level constants:
  `IMAGE_MAX_FILE_BYTES = 40 MB` (unchanged) and
  `VIDEO_MAX_FILE_BYTES = 850 MB`. 850 MB exactly is accepted, +1 byte is
  rejected with a message naming the correct limit, and a 0-byte file is
  rejected as empty.
- Video export always uses `video.videoWidth` × `video.videoHeight`. The size
  preset, width, height, fit and lock controls stay visible but are disabled
  for video, with an inline note; an image re-enables them. Frames, the 20 s
  clamp, 24 fps and no audio are unchanged.
- New permanent G21 (`tests/gate/video_p2_3_check.py`): 25 checks, 0 failures,
  52.6 s standalone. It proves the split boundaries, a 0-byte rejection, zero
  `FileReader`/`Blob`/`fetch` calls on a video load, the disabled-but-visible
  controls, and ffprobe-equal native export for 1920x1080, 1280x720, 3840x2160,
  1080x1920, 1002x562 and a rotated stream — all with the preset deliberately
  set to `custom 320x180`.
- Closeout on a real 838.1 MB 4K VP9 WebM: load 0.70 s, 0 JS heap growth,
  50.3 fps playback with 3 effects, seek exact, native 3840x2160 export in
  107.9 s. See `docs/evidence/p2-3/video-audit.md` and `video-large.log`.
- 169 tests green at the time (the suite is 170 after Step 5 C3), G20 golden
  200/200 exact, existing video gate green, dist smoke hash `4135467496`.

**P2-3 Step 5 (complete)**

Every candidate was measured old-vs-new in one browser session with a paired
A/B/B/A window design, and kept only when it was at least 10% faster in 4 of 5
windows (or removed a measured long task) with identical output hashes. Logs
and raw data are in `docs/evidence/p2-3/perf-log.md`.

- C1 (`ad5bb37`): `fxOil` no longer allocates a `vals` array and a `best`
  array per quadrant of every pixel. Radius 2 at 1600×900: median 1470.4 →
  1137.5 ms (−22.6%), p95 −32.4%, 5/5 windows. Hashes identical at radius
  1/2/3 on 1600×900 and 3840×2160.
- C2 (`2443ee0`): palette parsing is cached by content and built once per
  render instead of per glyph or per pixel. Dither + palette: median 2395.5 →
  352.4 ms (−85.3%), p95 −81.8%, 5/5 windows. Script + palette only −5.7%, so
  no claim there. Old-vs-new parity matrix 26/26 across five built-in palettes,
  a custom `rgb()`/`rgba()`/hex palette, all nine dither kernels, mono,
  spectrum, Effects Only and the SVG/TXT exports.
- C3 (`ec5a726`): B4 — `filterControls()` now re-applies the mode-visibility
  rules last, so a panel search cannot reveal Dither-only controls in Script
  mode, and empty sections are hidden while a query is active. New regression
  check raises the suite to 170 (`tests/gate/run_gate.py` G5 requires 170).

- C4 (`4ab2169`): the adjustment pixel passes (highlights/shadows/sharpen,
  invert, sepia) share one `getImageData`/`putImageData` instead of up to
  three. Function-level paired probe: 5/5 windows and −11.0% / −17.5% in two
  runs, identical hash; the parity matrix gained nine adjustment profiles
  (35/35).
- C5 (reverted): diffusion-buffer pooling measured slower for both layouts
  (+3.5% planar, +2.5% interleaved, 0/5 windows), so `engine.js` stayed as C4.
  The negative result and the probe are kept in `perf-log.md`.
- The last two `decisions.md` items were measured and rejected: a cached 4K
  preview base could save <0.1% (the source draw is below timer resolution on
  the 1600×900 preview), and the render key costs 14–20 µs per call against a
  65–245 ms render. No code changed; both are recorded in `perf-log.md`.

**Video fix V2 (complete, tag `V2-pass`)**

- The export no longer uses `MediaRecorder`. Each frame is seeked, rendered
  through the real effect pipeline at the output size, and encoded with
  WebCodecs; `vendor/mp4-muxer.js` 5.2.2 and `vendor/webm-muxer.js` 5.1.4
  (MIT, Vanilagy, generated from the upstream `.mjs` files, SHA-256 in
  `vendor/README.md`) do the muxing. They are classic scripts loaded on
  demand, so export also works from `file://`, not only over HTTP. 60/60 and
  180/180 frames decode, with exact duration, cues and MP4 fast start.
- `#export-format` gains MP4. The export size follows the Output rules: the
  default preset is Original (native, rotation-aware), and a preset, Custom or
  Fit value is used when set. The P2-3 rule "video is always native" is
  replaced by owner decision and recorded in `docs/GATE.md`; the controls stay
  visible and disabled until V4 turns them on.
- Progress shows format, frames, elapsed, estimate and Cancel. Cancel stops
  cleanly with no download; loading a new file cancels a running export. The
  preview is paused and restored. A separate `Export Frame (PNG)` writes one
  full-size still.
- New G22 export subset: 16 checks, 0 failures in Chromium and Firefox.
  `tools/v2_export_matrix.py` probes 36 cells (18 per browser: 720p, 1080p, 4K,
  portrait, rotated, 640×360 in three Fit modes, and `dist`) with ffprobe,
  seeking and three extracted frames; all green.
- G21 grew from 25 to 31 checks: each fixture now asserts native size under
  Original **and** 320×180 under the custom preset.
- Peak browser RSS during a Chromium export: 727 → 1,432 MB for a 2 s 1080p
  clip and 1,336 → 2,437 MB for a 1 s 4K clip.
- Three consecutive full gate runs on the final tree (2026-11-16): G1–G21
  PASS; G22 is red only on the V3 control-bar checks, V4's size-controls check
  and one intermittent V5 Firefox hitch.

**P2-3 Step 6–7 (complete)**

- Three consecutive full gate runs passed on the final tree: 06:16–06:45,
  13:56–14:24 and 14:24–14:54 on 2026-11-11 (`docs/evidence/p2-3/gate-run-1/2/3.log`).
  Every run: G1–G21 PASS, G5 `170 checks, 0 failures`, G20 `200 cases, 0 problems`,
  G21 `25 checks`, `GATE PASS`, exit 0. An early aborted launch and one run
  interrupted by a server restart are kept in the evidence folder and do not
  count.
- Break-it: 31/31 PASS in 87.7 s (`tests/bench/breakit_p2_3.py`,
  `docs/evidence/p2-3/breakit.log`), covering all 12 required cases — the two
  limits, corrupt/truncated/renamed video, portrait/rotated/odd/4K video,
  export cancel/new file/background page, playback interactions, 360 px sheet,
  worker fallback / `file://` / Firefox, 4K 12-effect drag, 20 loads, source
  switches, out-of-range amounts, and light-theme reload.
- All 68 screenshots of the final run were opened in batches of 12
  (`docs/evidence/p2-3/screenshot-review.md`). Runs 1 and 2 are pixel-identical
  outside the preview canvas and the status digits (0 differing pixels in every
  file); runs 2 and 3 differ only by a 2,124 px one-capture slider reflow, which
  is listed under HUMAN-CHECK.
- Limits: video 850 MB, image 40 MB, both named constants. P2-3 exported
  video at the source's native pixel size only; the owner replaced that rule
  in V2 with the Output controls (default Original), proven with ffprobe on
  36 cells.
- Full evidence and decisions: `docs/GATE.md` P2-3 and P2-3 video fix V2.

**L3 — done in this step**

- Six audit findings reproduced as failing tests before the fix: SVG export now
  XML-escapes the charset char and colours (the old map was a no-op); a source
  that never fires load/error leaves "loading" after a 30 s ceiling; the export
  busy flag is claimed before `await ensureExportSupport()`; a still-video export
  revokes `pendingRevokeUrl` on both paths; the shortcuts modal closes on Escape
  from any control, traps Tab and restores focus; the zoom menu is anchored left
  at ≤380 px so it stays inside the viewport.
- Proof: `red.log` 181 checks / 7 failures, `green1.log` 181/0, golden 200/200
  exact, build JS 228,149 → 207,439 B and style 47,351 → 43,203 B,
  `dist_smoke` hash `4135467496`, break-it 22/22, real flow 26/26 in Chromium
  and Firefox with MP4 + WebM exports and no console errors.
- Final gate set, three consecutive runs on 25 November (`gate-run1..3.log`,
  47/47/47 min, identical runtime manifest `77db52c1245f9166`): G1–G21 PASS,
  G23 16/16 each, G20 200/200 exact each, G5 181, G22 only the known V3/V4 rows
  (run 1 also the known V5 Firefox 4K-drag row). One load-abort and one stopped
  pre-freeze streak are kept and do not count (`manifest-drift.md`).
- All 68 screenshots opened and described
  (`docs/evidence/l3/screenshot-review.md`); against L2, 7 files are identical,
  56 differ only inside the live canvas and 5 only in the status `NNms`.

**L2 — completed (kept for reference)**

- Dead CSS removed (−584 B) and one `gcScratchContext()` call replaces the two
  inline stage resets; a `rasterPixels()` helper replaces the repeated
  context/`ImageData` setup; `.mjs` files no longer ship in `dist/vendor/`
  (−133,955 B raw, −26,150 B gzip).
- Measured and kept: published build 623,028 → 487,798 B (15 files, gzip
  187,391 → 161,298), source gzip 95,856 → 95,710 B; a 720p light stack
  70.6 → 44.1 ms and 1080p 81 → 61.2 ms; idle is 0 renders in 10 s, in 60 s,
  when paused and when the tab is hidden; heap is flat at 11.2 MB.
- Measured and rejected with numbers: app.js splitting (compile 0.12–0.34 ms),
  vendor minification (−18,062 B for a provenance cost), `ImageData` buffer
  reuse (no API), gzip on the worker message (44.2 ms versus 0.1 ms transfer
  for 3.6 MB) and on history (5.9 ms per round trip for 1.4 % of the heap).
- G5 grew from 170 to 174 checks (idle renders, raster helper, dead CSS) and
  the gate constant follows; suite 174 checks, 0 failures, G20 200/200 exact,
  break-it 10/10, `npm run build` JS 225,377 → 205,092 bytes and
  `dist_smoke` hash-identical.
- All 68 screenshots opened and described (`docs/evidence/l2/screenshot-review.md`);
  compared with the final set, the only differences are the live canvas and the
  status render-time digits.

**L1 — completed (kept for reference)**

- Light-stack 720p frame: `getImageData` 4 → **1** (30.2 → 7.6 ms),
  `putImageData` 3 → **1** (4.0 → 1.2 ms), `renderScript` 37.1 → **14.2 ms**,
  whole render 88.7 → **49.4 ms**; 1080p 97.3 → 77.4 ms. Same ramp, same
  per-cell sampling, same glyph count.
- The saving is bit-exact, not approximate: auto-levels runs on the single
  effects buffer and that `ImageData` is handed to the scan, and posterize +
  duotone share one loop with the same `Uint8ClampedArray` store/read order.
  `tools/l1_parity.py` renders the same paused frame through the fused and the
  old paths: **12/12 hashes identical**; G20 stays **200/200 exact**.
- Preview sharpness: `renderPreviewSize()` follows `min(source native, CSS × DPR)`
  when that is larger than the old preview size, capped at 1920 px and the
  unchanged 2.56 MP cap. G23 sharpness went 4/8 → **8/8** cells, and layout plus
  golden hashes still use the old size, so nothing moved.
- G23's own measurements are now variance-robust without moving a budget: three
  control/light pairs, twenty pause clicks per side, true median, 3 s warm-up.
  The V2 tree still fails in every window it was measured in.
- Final gate set, three consecutive runs on 20 November: G1–G21 PASS, G23 16/16
  each time, G22 only the known V3/V4 rows (plus the known Firefox 4K drag row
  once), identical runtime manifest `c61ef811c9472438`.
- Build: JS 226,369 → 206,019 bytes; `dist_smoke` source hash equals dist hash.
- Evidence, rejected variants and the failed-attempt log:
  `docs/evidence/l1/report.md`.

**Next steps**

The lag and performance round is finished at L3; these are the next tasks in
the video-fix round and later.

1. **V3 video control bar**: seek bar plus jump buttons with 44 px targets.
2. **V4 Output Size controls**: enabled for video, with the G21 checks.
3. **V5 image hitches and closeout**.
4. **P2-4 undo/redo/history**, then P2-5 before/after finish and P2-6 presets.
   Do not start P2-4 before V5.
5. Owner hand-check: fresh reload in both themes, one real video over 100 MB,
   one phone; and the L1/L3 items under HUMAN-CHECK below.
6. Mobile landscape refinement (height <500 px): the sheet and controls work
   today, but add a landscape-specific snap once real-device testing is available.

**HUMAN-CHECK**

- L2 published build on the owner's host: `dist/` is 15 files because the
  `.mjs` worker duplicates are gone; the app still starts the worker from
  `dist/render-worker.mjs` when present, verified by `dist_smoke` in both
  Chromium and Firefox, but a real host deploy is a HUMAN-CHECK.
- L2 idle claim on a real browser: the gate measures 0 renders headless; a real
  desktop with a compositor may still repaint the page shell.
- L1 playback feel on the owner's real Zen browser and GPU: every G23 number is
  headless software raster; the direction is a measured 4→1 read and 3→1 write
  reduction, the felt result is not measured here.
- L1 sharpness at DPR 2 above ~140 % zoom on a 4K source: the 1920 px backing cap
  is reached, so the preview is the best the cap allows but below CSS × DPR.
- L1 real CPU and RAM on the owner's machine, and a long (multi-minute) clip:
  the headless 5-minute heap is flat at 24.5 MB (L0: 35.1 MB) with 60/60 equal
  samples, but that is still a headless measurement.
- Real-device frame rate, real GPU playback and real Safari: the worker's
  long-task numbers come from headless Chromium and are not a real-device
  claim.
- Worker `FontFace` support in a real Safari/Firefox: if a browser cannot
  register the self-hosted font in the worker, the code falls back to the
  synchronous path. Firefox break-it used that fallback with correct output and
  no errors; real-device feel is unverified.
- MP4/H.264 on a real browser: this Chromium build does not guarantee H.264, so
  the gate fixtures and the 838.1 MB closeout file are VP8/VP9 WebM. The largest
  real-world video on the owner's machine is not tested.
- Hidden-tab export: headless Chromium reports `document.hidden=false`, so the
  hidden-tab export branch was not exercised (export cancel, new file and a
  second page in front are covered).
- P2-3 screenshots: all 68 files of the final run were opened in batches of 12.
  Runs 1 and 2 are pixel-identical outside the preview canvas and status digits.
  Runs 2 and 3 differ in one file by a 2,124 px slider thumb shift (15 px
  narrower track in that capture); 60 consecutive reloads did not reproduce it.
- P2-3 inherited landscape limit at 740×360 (height <500): CSS uses the narrow
  desktop layout while the mobile sheet starts at ≤700 px, so the sidebar is
  off-screen. The P2-2 capture of the same cell is pixel-identical except the
  status digits; it is not a P2-3 regression and remains a later landscape step.
- Real Android Firefox/Chrome and iOS Safari: sheet drag feel, grabber tap
  cycle, soft keyboard and URL-bar collapse.
- Desktop: confirm 701–768 px still shows the old overlay and 1280 px is
  unchanged (G17 compares 15 rects, tolerance 1 px).

## Run it

```bash
cd glyphcraft
python -m http.server 8000
# open http://localhost:8000
```

Opening `index.html` directly over `file://` also works in Chromium-based
browsers. A local server is recommended because some browsers restrict
clipboard and font loading on `file://`.

## Modes

| Mode | What it does |
| --- | --- |
| **Script** | Maps brightness to characters from a ramp (18 categories/sets, charset presets from ASCII to Braille, cell size, weight, color/mono). |
| **Dither** | Error-diffusion and ordered dithering (Floyd–Steinberg, Atkinson, Sierra, Stucki, Burkes, JJN, Bayer 2/4/8, halftone, blue noise, random) with serpentine scanning and 2–16 levels. |
| **Effects Only** | Skips the glyph pass and applies the image effects directly to the source. |

Twenty-two stackable effects (CRT, glitch, halftone, VHS, bloom, …) are
available in every mode, plus adjustments (brightness, contrast, saturation,
hue, highlights, shadows, sharpen, blur, invert, sepia). Drag a box by its
six-dot handle (or focus the handle and press `Alt+Up` / `Alt+Down`) to change
the render order.

## Home screen

Drop a file, paste it (`Ctrl+V`) or press **Open file**. Images (PNG, JPG,
WebP, GIF, BMP, AVIF, SVG) up to **40 MB** and videos (WebM, MP4, …) up to
**850 MB** are accepted. If a file cannot be read, the drop area says why and
what to try. Video always exports at the source's original resolution; the
size preset, width, height and fit controls stay visible but are disabled for
video. The interface is English only.

## Keyboard

| Key | Action |
| --- | --- |
| `Ctrl+O` | Open a file |
| `E` | Export |
| `R` | Reset all (press twice) |
| `Ctrl+Z` / `Ctrl+Shift+Z` | Undo / redo |
| `C` | Compare split |
| `O` (hold) | Show the original |
| `+` / `−` | Zoom in / out |
| `0` / `F` | Fit window |
| `Space` + drag | Pan |
| `\` | Toggle the controls panel |
| `T` | Toggle theme |
| `Alt+Up` / `Alt+Down` | Move the focused effect up / down |
| `Esc` | Close menu / compare / full page |
| `?` | Shortcut list |

## Themes

Dark and light themes share one semantic token set in `style.css`. The choice
is stored in `localStorage` (`glyphcraft-theme`) and applied before first paint.
The automated contrast audit checks text, placeholders, form fields and control
borders in both themes at 360 px and 1280 px.

## Tests

```bash
python tests/test_suite.py        # 170 checks, headless Chromium via Playwright
python tests/test_contrast.py     # WCAG contrast audit, both themes, 2 widths
python tests/gate/p2_2_check.py   # worker acceptance (also permanent G19)
python tests/gate/golden_check.py # 200 effect/mode/input canvas hashes (also G20)
python tests/gate/video_p2_3_check.py # 850 MB split, no whole-file read, video size rules (G21)
python tests/gate/video_real_flow.py   # real video flow, control bar, seek, export (G22)
python tools/v2_export_matrix.py       # 36-cell MP4/WebM size matrix, both browsers
python tests/gate/video_large.py  # closeout only: one real 838 MB 4K video load/play/export
python tests/gate/p2_2_breakit.py # six hostile worker cases
python tools/dist_smoke.py        # publish build renders the same canvas
```

Reports and screenshots land in `tests/reports/` (gitignored). Tests use
`/tmp/glyphcraft_test.png` and generate a short WebM fixture with `ffmpeg`.
They do not modify the source tree.

## Deploying

The project is a static site. Pushing the folder to GitHub Pages (or any static
host) works as-is; `.nojekyll` is not required because there are no
underscore-prefixed paths. Apart from the files of the site itself (including
the two self-hosted woff2 fonts), the only third-party requests are the
optional Google Fonts stylesheet and the Crimson Text faces it selects; the
page falls back to Goodmountain/Georgia/serif if they are blocked. JetBrains
Mono is served from this origin; its SIL OFL 1.1 licence sits next to it in
`assets/fonts/JetBrainsMono-OFL.txt`.

## Limits

- **Video export has no audio.** Neither headless Chromium nor Firefox can
  encode AAC (measured with `AudioEncoder.isConfigSupported`), so an exported
  file carries the picture only. The app shows a visible note when the source
  has audio; it is never dropped silently.
- **Chromium cannot encode H.264 at 3840×2160** in this build. At that size the
  MP4 option stays visible but disabled, with the reason shown next to it; WebM
  works. Firefox encodes 4K H.264.
- **A Firefox MP4 starts at 67 ms.** Its encoder emits B-frames, and the
  vendored muxer writes no edit list, so the presentation timeline is shifted
  by the reorder delay. All frames decode; Chromium MP4s start at 0.
- **Export memory** is well above the output size: a 1 s 4K clip peaked at
  2.4 GB of browser RSS in Chromium. Long 4K exports are slow and heavy; the
  source seek dominates (a 6 s 4K source at 640×360 took 281 s).
- The vendored muxers are the only third-party code shipped besides the
  self-hosted font; no network access is needed at runtime or at build time.

## Browser support

Recent Chromium, Firefox and Safari. The test suite runs headless Chromium.
