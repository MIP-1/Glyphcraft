# L3 audit — raw surface map (read-only pass, 2026-11-22)

Collected before any L3 change, on the L2 tree (`b79b2ec`). Every row is a
candidate, not a confirmed defect; each is verified by a failing test before a
fix in `docs/evidence/l3/report.md`.

## A. Security and robustness surfaces

| # | Area | Finding | Where |
|---|---|---|---|
| A1 | file type | only `file.type` MIME is checked, no magic bytes | app.js:1460 |
| A2 | size | 40 MB image / 850 MB video limit, empty-file guard | app.js:1394-1413 |
| A3 | decode | `img.onerror` handled; video `error` + `loadedmetadata{once}`; **no timeout** if neither fires → drop zone stuck on "loading" | app.js:1492-1528 |
| A4 | image size | no dimension/area cap; full-res `createImageBitmap` kept as source (preview clamps to 1600) → decompression-bomb/OOM risk | app.js:1554, 630 |
| A5 | video size | 65535 side / 268 M px + canvas probe, export path only | app.js:1415-1434, 2011 |
| A6 | SVG | accepted by `accept="image/*"`, decoded through `<img>`, never innerHTML/DOMParser (scripts inert) | app.js:1460, 1577 |
| A7 | GIF | no animated-GIF handling: the current frame is drawn | app.js:1530 |
| A8 | paste | type gate repeated in `loadFile` | app.js:3721-3725 |
| A9 | XSS | all presets/groups escaped via `escHtml`; filenames only via `textContent` | app.js:2640-2733 |
| A10 | XSS | `VIDEO_FORMATS`/`STILL_FORMATS` option labels interpolated unescaped (trusted constants) | app.js:1908 |
| A11 | SVG export | `xmlEscape` map is a no-op; custom charset text and `bgColor` written raw into `<text>`/`fill` of the downloaded SVG (not the live page) | engine.js:390, 417-424 |
| A12 | URL | two rapid `loadFile` calls: `previousUrl` captured before assignment → first blob URL leaked / stale revoked | app.js:1470-1471, 1512-1574 |
| A13 | URL | `canvasToBlob` can resolve null → `createObjectURL(null)` throws | app.js:1781-1787 |
| A14 | localStorage | 4 keys, all parses guarded by try/catch; no size/schema cap; quota errors alert or swallowed | app.js:375, 524, 1708, 2266 |
| A15 | worker | `initWorker` needs Worker+OffscreenCanvas+http(s); worker clamps w/h lower bound only; errors terminate and fall back | app.js:869-889, render-worker.js:26-61 |
| A16 | worker | no `messageerror` handler | app.js:891-902 |
| A17 | vendor | README versions 5.2.2 / 5.1.4 not embedded in files; sha256 of both files match README; dist copies identical | vendor/README.md |
| A18 | network | no fetch/XHR/dynamic import in app scripts; fonts load from Google Fonts at page level (app works offline) | index.html:19-21 |
| A19 | CSP | needs `script-src` hash/nonce (inline bootstrap), `worker-src 'self'`, `img-src blob: data:`, `media-src blob:`, font/style hosts; no eval/new Function/JS data: URLs | index.html:8-21 |
| A20 | deps | package.json has no dependencies; Python Playwright is an undeclared/pip-only test dependency | package.json |

## B. Lifecycle, races, UI surfaces

| # | Area | Finding | Where |
|---|---|---|---|
| B1 | render | delayed `renderTimer` is not cleared by a later immediate `scheduleRender` → one extra render | app.js:680-691 |
| B2 | render | `render()` has no try/catch; dirty flag cleared before it, rAF id nulled first (no wedge) | app.js:693-700, 747 |
| B3 | worker | no watchdog: if the worker never replies, preview freezes (UI not disabled) | app.js:969-1015 |
| B4 | worker | `workerInvalidate()` does not reject outstanding `workerOnce` promises (sourceId check mitigates) | app.js:925-932 |
| B5 | export | still-image export has no busy flag; repeat clicks can start concurrent exports | app.js:1748-1778, 2302-2316 |
| B6 | export | MP4/WebM double-invoke guard sits before an `await` → two exports can start | app.js:2013-2029, 2163-2169 |
| B7 | export | `exportStillVideo.finally` never revokes `pendingRevokeUrl`; rapid reloads overwrite it | app.js:1510, 1537, 2232-2242 |
| B8 | export | cancel checked per frame and before flush, not during `encoder.flush()` | app.js:2078-2101 |
| B9 | video | play/pause toggle has no `videoExporting` guard and stays enabled during export | app.js:1614-1625 |
| B10 | video | every loaded video adds 6 listeners that are never removed; stale `pause`/`ended` handlers can stop the current loop | app.js:1476-1528 |
| B11 | video | new file during export cancels only on `loadedmetadata`/`onload`; a file picked during `ensureExportSupport` slips past `cancelVideoExport` | app.js:1509-1537, 2013-2042 |
| B12 | undo | history capped at 60; undo/redo have no render/export guard (export uses captured opts) | app.js:568-612 |
| B13 | theme | theme switch touches no render/export state | app.js:372-384 |
| B14 | presets | preset apply during playback/export mutates opts and refits while export uses captured opts | app.js:1711-1731 |
| B15 | listeners | `visibilitychange` registered twice; both start the video loop on show | app.js:3400, 3761-3769 |
| B16 | timers | stepper interval can leak if the control is re-rendered mid-hold | app.js:42-64, 2476-2486 |
| B17 | keyboard | Ctrl+O runs before the typing guard; Ctrl+Z/Y exempt for selects | app.js:3436-3446 |
| B18 | keyboard | Escape is skipped while `typing`; other shortcuts run with the modal open; no focus trap/restore | app.js:3283-3317, 3457-3488 |
| B19 | mobile | 320 px menubar is `nowrap` with ~296 px of fixed children plus gaps/borders | style.css:1304-1352 |
| B20 | mobile | cascade: `.zoom-level` 56 px at `max-width:380`, overridden to 64 px by the later `max-width:420` block | style.css:1445-1453 |
| B21 | mobile | status group collapses to zero visible width at 320 rather than wrapping | style.css:231-241 |
| B22 | mobile | zoom menu min-width 190 px can extend past the left edge at 320 | style.css:377-381 |
