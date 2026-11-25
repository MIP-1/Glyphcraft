# Why the first L3 streak was stopped at 2/3

Two valid runs landed before the closeout:

| run | window | length | manifest | screenshots |
|---|---|---|---|---|
| 1 | 10:20–11:12 | 51 min | `3cee23aae400dbbe`, 67 files | `ac2e59fd7a166122` |
| 2 | 11:47–12:32 | 45 min | `77db52c1245f9166`, 67 files | `d55705c3a5efbbdc` |

Both were valid: G1–G21 PASS, G20 200/200 exact, G23 16/16, and G22 red only on
the known rows (run 1: 4 Chromium + 4 known Firefox + the known Firefox 4K
compare-drag hitch; run 2: exactly the 4 + 4).

The manifests differ, and the cause is not the app: between run 1 and run 2
`tools/l3_shots_compare.py` was created (10:52) and edited twice (11:20–11:24,
its own diff-report formatting). That file is inside `gate_set.manifest()`'s
`tools` glob, but the gate never imports or runs it. No file under `app.js`,
`engine.js`, `effects.js`, `reorder.js`, `render-worker.js`, `style.css`,
`index.html`, `tests/gate` or `tests/test_suite.py` changed between the runs
(`git log` between the two starts is the docs/tool commit only).

The L2 standard is three runs with **one** manifest, so the streak was stopped
at 2/3 rather than explained away. The tree is now frozen (no file inside the
manifest glob will change), and a fresh 1/3..3/3 streak was started. The two
runs above are kept as stability evidence under `manifest-drift-*`:

- `manifest-drift-run1.log`, `manifest-drift-run2.log` — full gate logs
- `manifest-drift-shots-run1.sha256`, `manifest-drift-shots-run2.sha256`
- `manifest-drift-run1-load.txt`, `manifest-drift-run2-load.txt`
- `gate-progress-pre-freeze.txt`, `gate-runs-pre-freeze.txt`,
  `code-hashes-pre-freeze.txt` — driver state at the stop

The final report quotes the three frozen-streak runs, not these two.
