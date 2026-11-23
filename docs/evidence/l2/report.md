# L2 — lighter and faster code, without breaking anything

Rule for the whole task: **zero behaviour change, zero pixel change**. Every
step below either removes code that nothing calls or extracts code that was
copied, and each one is marked KEEP or REJECTED with its own numbers. The
authoritative pixel proof is G19/G20/G21 plus `tests/gate/golden_check.py`
(200/200 cases exact, 0/255 difference), not a screenshot.

## 1. What was measured, and how

| Harness | What it produces | Files |
|---|---|---|
| `tools/l0_measure.py --part code` | source lines/bytes/gzip/brotli/minified, parse and compile, dist transfer | `code-runtime.json` |
| `tools/l0_measure.py --part compress` | per-file dist sizes | `compress-runtime.json` |
| `tools/l0_measure.py --part stages` | per-frame canvas traffic and stage times | `stages-runtime.json` |
| `tools/l2_measure.py --part idle` | renders, rAF, CPU and heap while nothing changes, paused, background | `idle-runtime.json` |
| `tools/l2_measure.py --part frames` | forced-render medians for 0/2/7 effects at 720p/1080p | `frames-runtime.json` |
| `tools/l2_measure.py --part messages` | structured clone vs transfer vs gzip round trip | `messages-runtime.json` |
| `tools/l2_measure.py --part history` | gzip/round-trip cost of the undo history | `history-runtime.json` |

"Before" is the L1 tree (`L1-pass`). For the timing-insensitive size tables the
before numbers are re-measured from a read-only `git archive L1-pass` checkout
(`/tmp/opencode/l1tree`) after building it there, so they are not copied by
hand. The timing runs were made on the owner's machine; each file records the
`/proc/loadavg` at its start:

| Run | Load (1/5/15 min) |
|---|---|
| before: idle, frames (12:21) | 4.39 / 4.98 / 3.91 |
| after: idle (12:35) | 5.36 / 4.34 / 4.13 |
| after: frames (12:36) | 3.33 / 3.91 / 3.99 |
| after: stages (12:34) | 4.62 / 4.14 / 4.06 |

## 2. Steps, each KEEP or REJECTED

| # | Step | Why it was a candidate | Change | Measured result | State |
|---|---|---|---|---|---|
| 1 | Dead CSS | L0's class scan left `.btn-icon` (214 B), `.confirm-inline` (335 B) and `.canvas-area.drag-over` (139 B) with no producer in `index.html` or any script | Removed the two rules and the dead half of the grouped drop-zone selector | **−584 B**, −24 lines; no selector count change | **KEEP** |
| 2 | Duplicated stage reset | `renderScript`'s else-branch and `renderDither` each repeated the six-line reset that `gcScratchContext()` already performs | Both call `gcScratchContext("stage", …)` | 16 lines → 2, no behaviour difference; the removed canvas self-assignment measures **< 0.1 ms** on a 1280×720 canvas (40 iterations, median 0.0 ms) | **KEEP** (clarity, no speed claim) |
| 3 | Duplicated raster prep | `canvasToSvg` and `canvasToTxt` each built a temp canvas, drew, adjusted, ran auto-levels and read back the same 8 lines | One `rasterPixels(canvas, opts)` helper | 16 lines → 3; new byte-for-byte equivalence check passes | **KEEP** |
| 4 | Unused publish copies | `dist/vendor/` shipped both the upstream `.mjs` and the generated classic `.js`; only the `.js` is ever loaded | `npm run build` excludes `*.mjs` from `dist/vendor/` | **−133,955 B raw, −26,122 B gzip, −22,596 B brotli**; 17 → 15 dist files | **KEEP** |
| 5 | Split `app.js` into several scripts | L0 says code length is not the lag cause, but L2 asks whether structure is worth it | Not implemented | `app.js` compiles on the main thread in **0.12–0.34 ms** across runs; the whole app's scripts total **4.1–10.2 ms**; splitting adds requests and script boundaries for no measured load win | **REJECTED** |
| 6 | Minify the vendored muxers | They are the largest unminified files in `dist` | Not implemented | `mp4-muxer.js` 69,375 → 58,280 B (gzip 14,597 → 12,141), `webm-muxer.js` 65,311 → 58,244 B (gzip 11,995 → 10,830): **−18,062 B raw / −3,621 B gzip**, loaded only when an export starts, at the cost of losing the byte-for-byte provenance claim in `vendor/README.md` | **REJECTED** |
| 7 | Reuse an `ImageData` buffer for the no-effect path | A 1280×720 frame is 3.7 MB; the harness shows one readback per render | Not implemented | Canvas 2D `getImageData()` always returns a new `ImageData` (there is no read-into-buffer API); the effects path already hands its buffer to `renderScript` with no copy (L1). Only WebGL/WebGPU would remove it | **REJECTED** |
| 8 | Always-on idle work | Check whether any timer, rAF or render runs while nothing changes | None needed — measured, not assumed | **0 renders** in 10 s image idle, **0** in 60 s, **0** in 10 s paused video, **0** in 6 s background; 0 rAF callbacks outside the app's own schedule; idle CPU 1.0 ms/s (10 s) and 4.2 ms/s (60 s) including the harness's own heap sampler | **KEEP (no change)** |
| 9 | Worker message compression | L2 item 6a | Not shipped | transfer **0.1 ms**, structured clone **10.9 ms**, gzip round trip **44.2 ms** for a 3,686,400 B frame; the app's real payload is an `ImageBitmap` transfer list, already zero-copy | **REJECTED** |
| 10 | Compress the undo history | L2 item 6b | Not shipped | 146,434 B JSON → 1,913 B gzip (−98.7 %), but 4.0 ms compress + 1.9 ms decompress per history operation; at a 10–24.5 MB heap the 144 KB saved is **0.6–1.4 %**, and the live heap is canvas/video, not history | **REJECTED** |

## 3. Code size, before and after

### 3a. Source (readable, tracked)

| File | Lines | Bytes | gzip | brotli | minified |
|---|---:|---:|---:|---:|---:|
| app.js | 3,821 | 143,787 | 36,048 | 29,602 | 131,440 |
| engine.js | 853 → **830** | 37,701 → **36,709** | 8,519 → **8,464** | 7,496 → **7,468** | 34,525 → **33,598** |
| effects.js | 888 | 33,083 | 8,584 | 7,647 | 30,000 |
| reorder.js | 289 | 9,972 | 2,515 | 2,182 | 8,376 |
| render-worker.js | 71 | 2,662 | 1,093 | 930 | 2,514 |
| style.css | 1,480 → **1,456** | 47,715 → **47,131** | 9,200 → **9,105** | 8,012 → **7,926** | 43,668 → **43,141** |
| index.html | 525 | 33,132 | 5,564 | 4,637 | 26,353 |
| vendor/mp4-muxer.js | 1,883 | 69,375 | 14,597 | 12,564 | 58,280 |
| vendor/webm-muxer.js | 1,453 | 65,311 | 11,995 | 10,324 | 58,244 |
| **total** | **11,263 → 11,240** | **442,738 → 441,162** | **95,856 → 95,710** | **76,430 → 76,392** | **393,400 → 391,946** |

Source savings are small by design: L2 removed what was provably unused, not
shorter-looking code. −1,576 B raw, −146 B gzip, −38 B brotli, −23 lines.

### 3b. Publish build (`dist/`)

| Metric | Before (17 files) | After (15 files) | Change |
|---|---:|---:|---:|
| bytes | 623,028 | **487,798** | **−135,230** |
| gzip, text files (fonts excluded) | 124,611 | **98,461** | **−26,150** |
| brotli, text files (fonts excluded) | 105,968 | **83,393** | **−22,575** |
| gzip, all files | 187,391 | 161,241 | −26,150 |
| brotli, all files | 168,700 | 146,125 | −22,575 |

The WOFF2 fonts are already compressed (brotli makes them 4 B larger), so the
text-only row is the honest transfer figure. Concatenating all dist files and
compressing the result gives 623,028 → 487,798 B, gzip 186,172 → 161,298,
brotli 138,867 → **138,702**: brotli barely moves because the removed `.mjs`
files were near-duplicates of the `.js` files and shared the concatenation
dictionary. Per-file sums (what a host actually sends) are the numbers above.

`npm run build`: `dist/ ready: JS 225,377 -> 205,092 bytes, 18 paths`
(15 files + 3 directories). `python tools/dist_smoke.py`:
`source hash=4135467496 canvas=900x600`, `dist hash=4135467496 canvas=900x600`,
`errors: []`, **DIST SMOKE PASS**.

## 4. Idle and background cost

10 s and 60 s windows after the last render, light stack enabled, image loaded;
then a paused video; then a second page brought to the front.

| Window | Renders | rAF callbacks | CPU s | CPU ms/s | Main-thread task | Script | Heap |
|---|---:|---:|---:|---:|---:|---:|---|
| image idle, 10 s | **0** | 0 | 0.01 | 1.0 | 4.5 ms | 0.8 ms | 11.2 MB flat (12 samples) |
| image idle, 60 s | **0** | 0 | 0.25 | 4.2 | 135.6 ms | 8.7 ms | 11.2 MB flat (62 samples) |
| paused video, 10 s | **0** | 0 | 0.01 | 1.0 | 9.1 ms | 1.4 ms | 11.2 MB flat |
| background, 6 s | **0** | 0 | 0.19 | 31.7 | 107.5 ms | 1.3 ms | 11.2 MB flat |

The 60 s task time includes the harness's own 1 s heap sampler; the app's
script time in that minute is 8.7 ms. Nothing schedules work when the state has
not changed: `scheduleRender` is one-shot, the video loop is guarded by
`paused`, `videoExporting` and `document.hidden`, and no interval exists outside
the pressed stepper. This matches the L0 finding and needed no code change.

**Caveat:** headless Chromium keeps `document.visibilityState === "visible"`
after `bring_to_front()`, so the background row is a second visible page, not a
throttled tab. Hidden-tab behaviour is a HUMAN-CHECK; the code guards are
present and are what the row verifies.

## 5. Per-frame cost and canvas traffic

Forced renders, five per case, Chromium, light theme, 1440×1000 viewport:

| Case | Before median | After median | L1 stages warm (last samples) | L2 stages warm (last samples) |
|---|---:|---:|---:|---:|
| 720p, no effects | 54.7 ms | 36.2 ms | 27.9–29.1 ms | 29.8–30.8 ms |
| 720p, light2 | 70.6 ms | 44.1 ms | 39.2–42.3 ms | 48.9–49.4 ms |
| 720p, heavy7 | 1,216.6 ms | 1,053.7 ms | — | — |
| 1080p, no effects | 78.5 ms | 44.3 ms | — | — |
| 1080p, light2 | 81.0 ms | 61.2 ms | 64.4–65.9 ms | 61.0–62.6 ms |
| 1080p, heavy7 | 1,497.3 ms | 1,329.2 ms | — | — |

The 720p light2 median improves by 26 ms in this pair, but the step cannot
cause that: the light path already receives its pixels from L1's fused buffer,
so the edited reset code does not run for it, and the removed operations measure
below 0.1 ms. The difference is session noise between two runs at load ≈4.4 and
≈4.6, and the warm stage samples straddle L1's values in both directions
(720p +8 ms, 1080p −3 ms). **No speed claim is made for L2**; the gate's paired
G23 windows are the authoritative number.

Canvas traffic is unchanged, measured in the same run:

| 720p light2 | L1 | L2 |
|---|---:|---:|
| `getImageData` calls | 1 | 1 |
| `putImageData` calls | 1 | 1 |
| `drawImage` calls | 1 | 1 |
| `fillText` calls | 2,240 | 2,240 |
| `prepareBase` | 34.78 ms | 72.38 ms (cold session; warm renders 48.9–49.4 ms total) |

## 6. Memory over time

- Idle image: 11.2 MB at 1 s, 11.2 MB at 60 s, 62/62 samples equal.
- Paused video: 11.2 MB, 12/12 samples equal.
- L1's five-minute playback run remains the long check: **24.5 MB flat,
  60/60 samples**, 4,126 renders. L2 adds no cache, pool or listener; the only
  new object is the local temp canvas inside `rasterPixels`, which is the same
  one `canvasToSvg`/`canvasToTxt` created before and is released when the
  export returns.
- History is unchanged: 60 entries, 124,653 B of text / 146,434 B of JSON.

## 7. Compression experiments

### 7a. Worker messages (L2 item 6a)

Round trip through a real Chromium worker, median of 7, payload created fresh
each iteration, gzip via `CompressionStream`, worker decompresses and returns
the bytes; a separate round trip verifies byte identity.

| Payload | Structured clone | Transfer | gzip round trip | of which gzip |
|---|---:|---:|---:|---:|
| options object, 2,552 B | 0.1 ms | 0.0 ms | 1.3 ms | 0.6 ms |
| 720p RGBA frame, 3,686,400 B | 10.9 ms | **0.1 ms** | 44.2 ms | 33.2 ms |

Round trip is byte-identical in both cases. **REJECTED**: transfer is 44–440×
cheaper than gzip, and the app's real message is an `ImageBitmap` transfer list
plus a 2,552 B options object. Compression would add 33 ms of CPU per frame to
save transfer on a same-process channel that is already zero-copy.

### 7b. Undo history (L2 item 6b)

60 history entries, 124,653 B of text, 146,434 B of JSON:

| Metric | Value |
|---|---:|
| gzip size | 1,913 B (−98.7 %) |
| gzip time | 4.0 ms |
| gunzip time | 1.9 ms |
| round trip identical | yes |
| heap at the time | 10.0 MB |
| share of heap saved | 1.4 % (0.6 % at L1's 24.5 MB) |

**REJECTED**: it would cost 5.9 ms of CPU per history save/restore and one more
failure mode (corrupt or partial entry) to save at most 1.4 % of a heap whose
resident cost is the video decoder and canvas buffers.

### 7c. Re-checked, still rejected (from L0, not retried)

Fonts are already WOFF2 (gzip/brotli make them ~28 B larger). The worker's
options payload is 2,552 B / 22 effects / 36 keys, so compression adds CPU for
2.5 KB. Cached frames cannot be serialised without a Canvas readback; a lossless
codec costs more than it saves. These keep L0's numbers and verdicts.

## 8. Tests: G5 170 → 174, and the zero-pixel proof

Four checks were added to `tests/test_suite.py` (the suite G5 runs). The gate
now requires exactly **174** checks (`tests/gate/run_gate.py`), up from 170:

1. **`idle image: no render while nothing changes`** — wraps `render`, waits
   3 s, requires 0 calls. Fails if an idle timer or loop is reintroduced.
2. **`idle paused video: no render while paused`** — pauses explicitly, then
   requires 0 calls. During its first run this check failed with 51 renders and
   `paused: false`, because the suite left the video playing; the check was
   wrong (it assumed paused), the playback renders were correct. It now pauses
   first and passes.
3. **`raster helper byte-identical to the inline path`** — builds a 37×23
   deterministic canvas, runs the pre-refactor inline sequence and
   `rasterPixels()`, compares every byte with adjustments and auto-levels on.
   This is the guard that fails if the removed inline path drifts.
4. **`no dead CSS class selectors`** — strips CSS comments, extracts every
   class selector and requires a source reference. This is the check that would
   have caught `.btn-icon`, `.confirm-inline` and `.canvas-area.drag-over`.

Results on the fixed tree:

- `python tests/test_suite.py`: **174 checks, 0 failures**.
- `python tests/gate/golden_check.py`: **GOLDEN PASS 200/200 cases exact
  (0/255)** — the extracted raster path and the stage-context refactor produce
  the same pixels as before.
- `npm run build` and `python tools/dist_smoke.py`: PASS (same canvas hash
  4135467496 in source and dist).

## 9. Break-it

`GATE_TASK=l2 python tools/l0_breakit.py` — 10/10 PASS (`breakit.json`, log in
`logs/l2-breakit.log`):

| Probe | Result |
|---|---|
| fixtures are reused, not regenerated | PASS (`src-1280x720.webm`, `src-1920x1080.webm`) |
| DPR1 zoom 1.12 sharpness from the real canvas | PASS, backing 1600×900 covers need 1493×840 |
| DPR1 zoom 2.0 sharpness from the real canvas | PASS, backing 1920×1080 covers need 1920×1080 |
| the render wrapper counts the video loop | PASS, 32 renders / 32 rVFC |
| pause samples resume playback afterwards | PASS, playing=True |
| DPR2 zoom 1 uses the context DPR | PASS, backing 1920×1080 covers need 1920×1080 |
| 720p backing never above the source | PASS, 1280×720 |
| light theme renders through the same wrapper | PASS, 39 renders |
| worker-disabled path still renders | PASS, hash 720560626 |
| no page errors in any probe | PASS, `[]` |

## 10. Full gate, three consecutive valid runs

`GATE_TASK=l2`, runs of 23 November (`gate-run1..3.log`). The runtime manifest
`1678dc048d7e3d80` (64 files) is identical after all three, so no code changed
between them. Load at start 3.51 / 3.21 / 2.34.

| Run | Started | Minutes | G1–G21 | G22 | G23 | Screenshots |
|---|---|---|---|---|---|---|
| gate-run1 | 14:05 | 51 | PASS | 4 + 4 known | 16/16 | 68, sha256 `6d5105113749deed` |
| gate-run2 | 14:56 | 46 | PASS | 4 + 4 known | 16/16 | 68, sha256 `04346fe53b0eaced` |
| gate-run3 | 15:47 | 45 | PASS | 4 + 4 known | 16/16 | 68, sha256 `f6ed671badc15794` |

G22's exact failures, identical in all three runs, are the known V3/V4 rows:

- `chromium FAIL [seek] video control bar exists`
- `chromium FAIL [seek] seek bar is a range input`
- `chromium FAIL [seek] jump buttons meet 44px touch target`
- `chromium FAIL [output] size controls are enabled for video`
- the same four for `firefox`

No other G22 row failed. G19, G20 (200/200 exact, 0/255) and G21 (31/31) passed
in every run.

G23, third run: Chromium p50 43.4 ms against a 31.3 ms control (delta 12.4,
budget 20), p95 49.2, fps ratio 0.8 (budget 0.6), pause p90 delta 14.4 ms,
max delta 23.0 ms; Firefox p50 76 ms against 62 (delta 14, budget 30), fps ratio
0.8, pause p90 delta 49.8 ms, max delta 35.8 ms; all eight sharpness cells pass
(backing 1600×900 at 720p preview and 1920×1080 at DPR 2). Third-run values are
in `g23.json`; runs 1 and 2 are identical in structure and also 16/16.

### Attempts that did not count

The driver only starts on a quiet machine and aborts a run whose 1-minute load
stays above 8.0 for three minutes, so the streak restarted twice before these
three:

| Attempt | Result | Why |
|---|---|---|
| 22 Nov 12:04 | load-abort | owner's browser + G23 Firefox pushed load to 22.7 |
| 22 Nov 13:27 | invalid g23 | Firefox p50 delta 34 ms against a 30 ms budget at load 3.9 |
| 22 Nov 17:52 | invalid G15 | G15 failed |
| 22 Nov 19:26 | valid, later superseded | the 19:26 run was valid; its screenshots are the ones described in §11 |

Two operational calibrations were made after measuring the box, and neither
touches a pass threshold:

1. The gate driver now runs the gate with `PYTHONUNBUFFERED=1`, so an aborted
   run keeps its G-lines instead of losing the output buffer.
2. The start gate uses load < 3.0 instead of < 2.2 and the frame canary allows
   at most two frames over 40 ms and none over 100 ms per browser, because this
   box has one permanent D-state thread (`kworker/u17 i915_flip`) and short swap
   bursts that put the 1-minute load near 2 even at 76–78 % idle CPU. A busy
   machine still fails (measured 53 and 39 stalled frames at load 11.0 / 7.9),
   and every validity rule is unchanged.

## 11. Screenshots, opened and described

All 68 PNGs were opened and described file by file in `screenshot-review.md`
(labelled 6-up contact sheets at 600 px per cell for every file, full size for
menus, focus rings, the size picker and the zoom menu).

The described set is the 19:26 run (commit `fabc70e`). To prove the description
still holds for the final committed set, those 68 PNGs were compared with the
run-3 set (15:47) pixel by pixel: **7 of 68 are byte-identical, 56 differ only
inside the render canvas** (live frame; for example `(50,19)–(955,775)` on the
1280-wide dark shots), and **5 differ only in the render-time readout** of the
status row (`60ms` versus `64–67ms`, 104–294 changed pixels, e.g.
`m1-g14-light-740x360-half`). Measured inside the opaque menu rectangles the
change is 0–1 pixels on every menu shot, so menus, toolbars, panels, focus rings,
hover states and the rest of the status row are pixel-identical. The difference
is live content, not layout.

Findings: no clipped labels, no overlapping text, no tofu, no element past the
viewport edge, focus rings complete, hover states distinct, menus readable in
both themes (cream on dark, near-black on light by design). Two HUMAN-CHECK
items: the native theme tooltip is not rendered in headless screenshots, and the
background-tab behaviour cannot be reproduced headlessly.

## 12. HUMAN-CHECK

- Hidden-tab throttling: headless Chromium cannot reproduce it
  (`visibilityState` stays `visible` after `bring_to_front`), so the background
  row is not a hidden-tab measurement. The guards exist; a real tab switch on
  the owner's browser is the check.
- 4K export memory: `rasterPixels` creates the same temp canvas per SVG/TXT
  export that the code created before; peak export memory is unchanged, but the
  real 4K case is still the owner's to confirm.
- Real CPU/RAM at idle on the owner's machine: 0.1–0.4 % of one core in
  headless software raster is a floor, not a guarantee.

## 13. Next

L3 (audit, security review, real-flow checks, closeout) is next. V3/V4/V5 and
P2-4 remain out of scope for this round.
