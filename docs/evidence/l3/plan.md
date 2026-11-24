# L3 plan — findings to fix, test-first

Every fix below starts with a failing check in `tests/test_suite.py` (G5), then the
fix, then GREEN. G5's exact count in `tests/gate/run_gate.py` rises again.

| ID | Severity | Finding (evidence) | Test (RED first) | Fix |
|---|---|---|---|---|
| S1 | low | SVG export writes raw `<`, `&` from a custom charset and raw `bgColor`; the escape map at engine.js:417 maps every char to itself, so the downloaded SVG can be invalid XML | export SVG with charset `A<B&C"D'E`, parse the blob with `DOMParser`, require no parsererror and `<text>` values equal to the charset characters | real `&amp; &lt; &gt; &quot; &apos;` map; escape `bgColor` and palette fills |
| S2 | medium | if a selected image/video never fires `load`/`error`, the drop zone stays "loading" forever (no timeout); app.js:1492-1528 | stub `window.Image` with a constructor that never dispatches, drop a file, require the drop zone returns to idle/error within the timeout (test sets the timeout to 300 ms) | `SOURCE_LOAD_TIMEOUT_MS` (30 s default, test seam) armed in `loadFile`, cleared on load/error; on fire: revoke URL, `showDropError` |
| S3 | medium | `state.videoExporting` is set only after `await ensureExportSupport(...)` (app.js:2013, 2163), so a second click during that await starts a second export | stub `ensureExportSupport` with a slow promise, call `exportVideo()` twice, require the second call returns immediately and shows one progress run | claim the flag before the await; release it on every early return and in `finally` |
| S4 | medium | `exportStillVideo().finally` (app.js:2232) never revokes `state.pendingRevokeUrl`, unlike `exportVideo().finally` (2136); a source replaced mid-export leaks its blob URL | set `state.pendingRevokeUrl` to a real object URL, force `loadMuxer` to reject, run `exportStillVideo`, require the URL is revoked | shared `releasePendingRevoke()` called from both `finally` blocks |
| S5 | low | shortcuts modal: Escape is ignored while focus is in a form control, focus is never restored to the invoker, no focus trap (app.js:3283-3317, 3457) | open the modal from the Help button, press Escape with focus in the modal, require it closes and focus returns to the invoker; Tab from the last control stays inside | Escape handled before the typing guard when the modal is open; remember and restore `document.activeElement`; wrap Tab |
| S6 | medium (visual) | at 320 px the menubar is `flex-wrap: nowrap` with ~296 px of fixed children and `.zoom-level` gets the 64 px rule from the later 420 px block (style.css:1304-1352, 1445-1453), so the top bar overflows | 320×640 viewport: require `#menubar.scrollWidth <= clientWidth` and no element crosses the viewport edge | allow the status group to shrink/hide at <=380 and correct the cascade so 380 wins over 420 |

Reported, not fixed (with reasons in the final report): B1 extra delayed
render when superseded, B4 worker promises not rejected on invalidate, B10 stale
per-video listeners (fixed only if cheap), B17 Ctrl+O from a text field, B20/B22
remaining minor mobile geometry, B5 still exports can run concurrently (no busy
UI today), A4 image dimension cap (needs a product decision on large images).
