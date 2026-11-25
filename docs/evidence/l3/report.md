# L3 — audit, fixes and closeout

Tree: `ffe392a` (fixes + tests) plus the closeout commit below. L2 ended at
`669e3cb` / tag `L2-pass`. Everything below was measured on this machine,
headless Chromium and Firefox, no display.

## 1. Method

The read-only audit came first (`audit-raw.md`, 20 security/robustness and 22
lifecycle/UI candidates, all with file:line). Every candidate was reproduced as
a failing check in `tests/test_suite.py` (G5) before any fix; the RED run was
kept as `red.log` (181 checks, 7 failures: six L3 plus one theme-reload flake),
the GREEN run as `green1.log` (181 checks, 0 failures). G5's exact count in
`tests/gate/run_gate.py` rose from 174 to **181** (six fixes plus a page-error
guard).

The audit was run on the L2 tree; the numbers in the RED column below are from
that tree, measured again after the fixes in the GREEN column.

## 2. Fixed findings

| ID | Severity | Root cause | RED (storage) | Fix | GREEN (storage) |
|---|---|---|---|---|---|
| S1 | low | `canvasToSvg` wrote the charset character and `bgColor`/fills raw; the escape map at `engine.js:417` mapped every character to itself | `red.log`: `Unexpected token inside opening tag: &`, `textCount 0`, no `<rect>` parsed | one real `xmlEscape()` for text, background rect and fill | `parseError null`, 12 `<text>`, all chars within the ramp, `rectFill "#fff\"&<"`, `monoFill "#000\"&<"` |
| S2 | medium | if a picked image/video never fired `load`/`error`, `setDropZoneState("loading")` was final: no timeout, blob URL never revoked | `red.log`: `state "loading"`, no error text, `revoked 0` after 900 ms | `SOURCE_LOAD_TIMEOUT_MS = 30000` armed in `loadFile`, cleared on load/error, late events ignored; on fire revoke + error state | `state "error"`, message shown, `revoked 1` at the 300 ms test seam |
| S3 | medium | `state.videoExporting = true` only after `await ensureExportSupport(...)`, so a second click during that await started a second encoder on the same video | `red.log`: support probe called **2** times, `busyAfterFirst false` | claim the flag before the await, release on every early return (including a rejected support probe) and in `finally`; same for `exportStillVideo` | support probe called **1** time, `busyAfterFirst true`, `busyAfter false` |
| S4 | medium | `exportStillVideo().finally` never revoked `state.pendingRevokeUrl` (only `exportVideo` did), so a source replaced during a still-video export leaked its blob URL | `red.log`: `revoked false`, `pending "blob:null/…"` still set | shared `releasePendingRevoke()` called from both `finally` blocks | `revoked true`, `pending null`, `exporting false` |
| S5 | low | the shortcuts modal ignored Escape while focus was in a form control (the global typing guard ran first), never restored focus to the invoker and had no focus trap | `red.log`: focus tore out after two Tabs (`trapped false`), Escape from an input left the modal open (`closed false`), focus stayed on `depth-num` | Escape handled before the typing guard when the modal is open; Tab/Shift+Tab wrap inside `.modal-card`; closing restores the remembered invoker | `trapped true`, `closed true`, focus back on `canvas-area` |
| S6 | medium (visual) | at 320 px the open zoom menu is anchored `inset-inline-end: 0` on a 64 px trigger: 190 px wide menu at left 102 → left edge **−24 px**, so the start of every label was cut | `red.log`: menu `[-24, 166]`, `minLeft -23`, menubar `scrollW 320 = clientW 320` | at ≤380 px anchor the menu to the trigger's left edge | menu `[102, 292]`, `minLeft 103`, `maxRight 291` |

S6 corrects the audit hypothesis: the 320 px menubar itself does **not**
overflow (320 = 320); the defect was the open dropdown. The `.zoom-level`
56/64 px cascade (`B20`) was left alone because the measured bar fits, and
changing it would move pixels at 320 without fixing anything.

The theme-reload failure in `red.log` was a pre-existing reload/storage race:
`stored=dark` is now printed with the result. It passed in `green1.log`
(`dark stored=dark`) and in every gate run; the test was not weakened.

## 3. Audit findings left open

| ID | Severity | Finding | Why open |
|---|---|---|---|
| A4 | medium | no decoded-dimension cap; a 40 MB compressed image can decode to a very large bitmap | needs a product decision on large images (the owner's 40 MB limit is a file-size rule, not an area rule); `createImageBitmap` failure is caught and the preview is clamped |
| A1 | low | only `file.type` MIME is checked, no magic bytes | the browser decoder is the real gate: wrong bytes land in `img.onerror`/video `error` (probe: corrupt PNG → error, good file loads next) |
| A13 | low | `canvasToBlob` can resolve `null` for an unsupported canvas/type, then `createObjectURL(null)` throws | all current export paths use supported types; guarded by the L3 page-error check, no reproduction found |
| A16 | low | no worker `messageerror` handler | a malformed reply would surface as a dropped frame, not a crash; G19/G12 cover worker rendering |
| B1 | low | a delayed `renderTimer` is not cancelled by a later immediate `scheduleRender`, so one extra render can run | measured cost is below the idle check's resolution (0 renders while idle); fixing needs a timer map |
| B3/B4 | low | no worker watchdog and outstanding `workerOnce` promises are not rejected on invalidate | sourceId checks already discard stale results; a hung worker needs a real worker deadlock to reproduce |
| B5 | low | still-image export has no busy flag; two clicks can run two `toBlob` calls | exports are short and independent; the L3 busiest paths (video) are now guarded |
| B8 | low | cancel is checked per frame and before flush, not during `encoder.flush()` | one flush at the end; a cancel during flush only delays the toast |
| B9 | low | the video play/pause toggle stays enabled during export | the export pauses the source and captures its own frames; pressing play during export does not corrupt the file (G21) |
| B10 | low | each loaded video adds six listeners that are never removed | handlers are idempotent and compare `vid === state.video`; removing them needs a teardown path that G20/G21 do not exercise |
| B15 | low | `visibilitychange` is registered twice | both handlers start the loop only when a video is playing; measured 0 idle renders |
| B16 | low | a stepper hold interval can outlive a control re-render | not reproduced; hold tests (G9) pass |
| B17 | low | Ctrl+O runs before the typing guard, so it opens the file picker from a text field | that is the documented "Open a file" shortcut; Ctrl+Z/Y are already exempt for text fields |
| B21 | low | at 320 px the status group collapses to no visible width instead of wrapping | layout is deliberate and G14 passes; a redesign would move 320 px pixels with no complaint behind it |

## 4. Real-flow run (Chromium and Firefox)

`tools/l3_realflow.py`, log `realflow.log`, data `realflow.json`: **26 checks,
0 failures**, console/page errors `[]` in both browsers.

| Step | Chromium | Firefox |
|---|---|---|
| load image 900×600 | PASS | PASS |
| apply Terminal Green, change to Newsprint | PASS | PASS |
| export image → PNG | PASS | PASS |
| undo, redo the preset | PASS | PASS |
| load video 320×240, play, pause, seek 1.0 s | PASS | PASS |
| export video frame → PNG | PASS | PASS |
| export video WebM | PASS, 245,134 B | PASS, 526,768 B |
| export video MP4 | PASS (`ftyp`) | PASS (`ftyp`) |
| theme switch both ways | PASS | PASS |
| 360 px mobile width, overflow 0 | PASS | PASS |
| console/page errors | none | none |

## 5. Break-it list (11 probes × 2 browsers = 22)

`tools/l3_breakit.py`, log `breakit.log`, data `breakit.json`: **22/22 PASS**.

1. SVG special characters (`& < > " '` in the ramp, `bgColor` and `monoColor`) stay valid XML; transparent SVG has no rect.
2. A source that never fires load/error falls back to the error state and revokes its URL.
3. Two export clicks during the support await start one run.
4. A failed still-video export revokes its replaced source URL.
5. Escape closes the shortcuts modal from a form control and restores focus.
6. Tab and Shift+Tab stay inside the modal.
7. A corrupt PNG reports an error, and a good image still loads afterwards.
8. A `text/plain` file is rejected with a message.
9. An SVG carrying `<script>` cannot execute it (loaded through `<img>`, `window.__gcPwned` stays undefined).
10. The open zoom menu at 320 px stays inside the viewport.
11. No console or page errors during the probes.

## 6. Verification

| Check | Result |
|---|---|
| suite (G5) | 181 checks, 0 failures (`green1.log`) |
| golden | `GOLDEN CHECK 200 cases, seed 1592594996, 0 problem(s)` / **200/200 exact (0/255)** |
| build | JS 228,149 → 207,439 bytes, 18 paths; `style.css` 47,351 → 43,203 |
| dist smoke | source hash `4135467496` = dist hash, canvas 900×600, errors `[]` |
| G19/G20/G21/G22 parity | gate rows below; golden and export hashes unchanged |

## 7. Full gate, three consecutive runs

GATE-RESULTS

## 8. Screenshots

SCREENSHOT-RESULTS

## 9. HUMAN-CHECK

- Feel of the 30 s source timeout on a real slow disk/network share: 30 s is a
  deliberately generous ceiling; the browser's own decoder error still wins
  when it arrives first.
- A real SVG opened in the owner's editor after exporting a charset containing
  `&`, `<` or quotes: the XML now parses here in DOMParser, but the owner's
  editor is the target.
- The shortcuts modal with a real keyboard/screen reader: Escape and the Tab
  trap are verified by synthetic key events, not by a human.
- Zoom menu at 320 px on a real phone: measured inside the viewport headless.
- Every L1/L2 HUMAN-CHECK still applies (real GPU playback, real CPU/RAM,
  exported files in the owner's player/editor, H.264 in Zen, largest real
  video).

## 10. Files changed

`app.js` (timeout, export claim/release, revoke helper, modal), `engine.js` (XML
escape), `style.css` (≤380 zoom menu anchor), `tests/test_suite.py` (seven new
checks), `tests/gate/run_gate.py` (181), `tools/l3_realflow.py`,
`tools/l3_breakit.py`, this directory.
