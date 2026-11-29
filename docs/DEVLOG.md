# Dev log

Format:
```
### <YYYY-MM-DD HH:MM> — <title>  (commit <hash>)
Type: feature | bugfix (BUG-###) | tuning | refactor | retro
Change:  Why:  Effect on calculations:
Before → After: <numbers>
Files: <paths>
```

### 2026-11-27 19:45 — Environment and repo setup  (commit 0aa60dc)
Type: feature
Change: Python 3.11.15 installed via `uv` onto E: (no C: usage); `.venv`; pinned direct dependencies; `.gitignore`.
Why: Reproducible environment matching CLAUDE.md §5.
Effect on calculations: none. FOOOF smoke test on synthetic 1/f + 10 Hz: peak 10.15 Hz, r² 1.000.
Files: requirements.txt, .gitignore

### 2026-11-27 19:58 — Central config  (commit 9a09d01)
Type: feature
Change: All §7 constants in `src/config.py`.  Why: single source for every number.
Effect on calculations: defines them. Welch kept at 2 s → 0.5 Hz bins (ADR-003).
Files: src/__init__.py, src/config.py

### 2026-11-27 20:20 — PhysioNet downloader  (commit 4e2c2be)
Type: feature
Change: `scripts/download_data.py`, idempotent with retries.  Why: reproducible data.
Effect on calculations: none. Data in place: 100 reference + 14 demo EDF = 114 files, 153.3 MB. Rerun skipped all 114.
Files: scripts/download_data.py

### 2026-11-27 20:30 — BUG-001: pre-commit trailer guard did not block  (commit: this docs fix)
Type: bugfix (BUG-001) — process, not calculation
Symptom: guard printed STOP on the docs commit, but the chained command still committed and pushed.
Root cause: (1) the guard only printed STOP instead of aborting; (2) REVIEWS.md text quoting the guard's own search word made it match (false positive — no commit message contains a trailer; verified with `git log --format=%B | grep`).
Fix: REVIEWS wording changed to "AI-trailer grep"; guard now `throw`s before `git commit` so a match stops the commit, and scans only added (`+`) diff lines so deleting bad text is not itself blocked.
Test: guard blocked the first attempt of this fix (matched the removed line) → proved it now aborts; with added-lines filter → clean.
Before → After: guard matches on HEAD content 1 → 0.
Files: docs/REVIEWS.md, docs/DEVLOG.md

### 2026-11-27 20:25 — P0 retro
Type: retro
Went well: env built entirely on E: (Python 3.11 via uv, no C: growth); FOOOF verified on numpy 2.4 before any feature code.
Broke + fix: a placeholder commit hash slipped into this log; caught in self-review and replaced with the real hash (0aa60dc).
Next: start ~4.5 h late → P2/P3 move to Sat morning; keep doc entries short during build, expand in P8.

### 2026-11-27 20:15 — Local git hooks installed (not committed)
Type: feature (process)
Change: `.git/hooks/pre-commit` blocks AI-trailer text in staged added lines, forbidden paths (CLAUDE.md, plan.md, .claude/, .claude-flow/, data/raw/, *.db, .venv/, case-insensitive) and user.name ≠ "Mohankumar M"; `.git/hooks/commit-msg` blocks AI trailers in the message. CLAUDE.md §11 updated to the blocking, added-lines-only check.
Test: 6 cases — forbidden path → blocked; trailer in added line → blocked; clean file → pass; trailer in message → blocked; clean message → pass; wrong user.name → blocked.
Effect on calculations: none.

### 2026-11-27 20:40 — io_utils: loader + label normalisation  (commits 6a2f243, d7bba16, 9e3fb7c)
Type: feature
Change: `load_eeg` (EDF/FIF, preset pick in order, annotations kept, meta incl. n_samples); `normalise_label`; 61 s sample FIF; 20 tests.
Why: one consistent channel set for every downstream step.
Effect on calculations: defines input shape. **Correction:** the plan assumed R01 = 9,600 samples (60 s); the real file has **9,760 samples = 61.0 s**.
Gate rewritten to compare against the source file's own `n_times` (no hard-coded count). Confidence will use the actual duration_s (61 s → duration term 1.0).
Before → After: expected R01 length 9,600 (assumed) → 9,760 (measured).
Process note: the commit-msg hook blocked a data-commit body that began with the forbidden phrase; data-commit bodies now start "Command:".
Files: src/io_utils.py, tests/test_io.py, pytest.ini, data/sample/sample_frontal8_raw.fif

### 2026-11-27 21:00 — CLAUDE.md edits log (file is untracked; changes recorded here)
Type: refactor (rules)
1. §7.4 step 4: "(0.25 Hz resolution)" → "PSD bins are 0.5 Hz (Welch n_per_seg = 2 s) … (ADR-003)". Why: the old note was wrong for 2 s segments.
2. §11 pre-commit block: printing guard → blocking, added-lines-only guard + hooks note (BUG-001, ADR-004).
3. §11 rules: data-commit bodies start with `Command:` (the hook blocks the AI-attribution phrase).
Effect on calculations: none. Rule from now on: every CLAUDE.md edit is shown to the owner as a diff and logged here.

### 2026-11-27 20:05 — preprocess stage 1: filter, epoch, reject  (commit c83c8bf)
Type: feature
Change: average ref → FIR 1–45 Hz → conditional notch → 4 s / 2 s-overlap epochs → p2p rejection; qc dict (+ notch_applied, ica_eog_scores, epoch_ptp_uv).
Finding: S060R01 kept 0/29 epochs at 150 µV. Diagnosis: units correct (EDF µV, 1:1 digital/physical); Fp1/Fp2 4 s p2p 328/301 µV vs 75–115 µV elsewhere → blinks (EO).
Files: src/preprocess.py

### 2026-11-27 20:20 — ICA as specified  (commit 896654c)
Type: feature
Change: fastica, n−1 comps, find_bads_eog z ≥ 3, cap 2.  Result: 0 components excluded in 20/20 audit files → root cause for ADR-005.
Files: src/preprocess.py, src/config.py

### 2026-11-27 20:25 — tune: EOG correlation ICA + 200 µV  (commit df12993)
Type: tuning
Change: `measure="correlation"`, |r| ≥ 0.7, cap 2; REJECT_PTP_V 150 → 200 µV.  Why: z ≥ 3 unreachable with 7 comps (max √6 ≈ 2.45). ADR-005.
Before → After (frontal8, S001–S010 × R01/R02): median retention 12% → 97%; EO 9% → 79%; EC 74% → 100%;
components excluded per file 0×20 → 0×2, 1×15, 2×3; epoch p2p p50/p90/p99 174.9/463.9/675.7 → 133.8/364.6/543.3 µV; mean 0.73 s/file. S009 R01/R02 still 0%.
Files: src/config.py, src/preprocess.py

### 2026-11-27 20:30 — muse4 3-component ICA trial (kept)  (commit 5c30406)
Type: tuning
Change: per-preset ICA settings; muse4 3 comps, AF7/AF8 proxies, |r| ≥ 0.7, cap 1 (ADR-006). Timeboxed 20 min, done in ~5.
Before → After (muse4, no ICA @200 µV → ICA): median 57% → 100%; EO 31% → 100%; EC 93% → 100%; 1 comp removed in 20/20 files; p2p p50/p90/p99 194.0/430.8/706.1 → 124.5/298.6/414.6 µV; 0.11 s/file.
Risk: component removed in every EC file too → verify EC > EO alpha_osc survives for muse4 in P3.
Files: src/config.py, src/preprocess.py

### 2026-11-27 20:35 — CLAUDE.md §7.4 amended (shown to owner as diff)
Step 3: ICA via EOG correlation |r| ≥ 0.7; 8-ch Fp1/Fp2 cap 2 (ADR-005); 4-ch 3-component ICA, AF7/AF8, cap 1 (ADR-006). Step 5: 150 → 200 µV.

### 2026-11-27 20:45 — P1 retro
Type: retro
Went well: one label rule covers all 64 EEGMMI names; clean-clone run proved tests stay green without raw data (17 passed, 3 skipped).
Broke + fix: assumed 9,600-sample length was wrong (9,760) → gate now data-driven; hook blocked a commit body wording → reworded.
Next: P2 preprocess — watch ICA on Windows and the 150 µV retention on unfiltered ~100 µV signals.

### 2026-11-27 21:00 — Holdout download  (commit 211ca89)
Type: feature
Change: `download_data.py --holdout` → S061–S109 R01/R02. Result: 98/98, rerun 98 skipped, total raw 272.5 MB (E:).
TODO(verify) resolved: I expected S088/S092/S100 at 128 Hz — **wrong**: all 98 files are 160 Hz (95 × 61.0 s, 3 × 60.0 s).
Files: scripts/download_data.py

### 2026-11-27 21:10 — features as specified  (commit 131393e)
Type: feature
Change: §7.5 features + per-epoch table (ADR-007). Timing: preprocess + extract 0.2–1.7 s per 61 s file (gate < 10 s ✓).
Findings: frontal8 EO PAF 7.13 Hz (theta caught); tbr_osc ratio less robust than classic; pure-1/f test found spurious FOOOF peaks (60 s noise ≈ 0.05 log units vs min_peak_height 0.1).
Files: src/features.py, src/config.py

### 2026-11-27 21:30 — tune: PAF search 8–13 Hz  (commit d3606d8)
Type: tuning — ADR-009
Before → After (frontal8, 20 recordings): EO PAF mean 9.20 → 9.88 Hz, sd 1.53 → 1.08, EO < 8 Hz 2/10 → 0/10; EC 9.85 → 9.87 Hz.

### 2026-11-27 21:40 — tune: excess power for TBR, alpha, high beta  (commit fbfb3f1)
Type: tuning — ADR-008
Before → After (synthetic slope change, |Δlog|): TBR 0.68–1.04 (ratio) → 0.01–0.03 (excess); through `extract` 0.064–0.071.
S060 frontal8 tbr_osc EO/EC 1.012/1.142 → 0.68/1.04. Score features alpha_osc → alpha_exc, hibeta_osc → hibeta_exc.
Real data after both tunes (S001–S010 + S060, S009 insufficient):
| preset | EO PAF | EC PAF | EO fallback | **EC fallback** | EC > EO alpha (exc / osc) | tbr NaN | s/file |
|---|---|---|---|---|---|---|---|
| frontal8 | 9.88 ± 1.08 | 9.87 ± 0.53 | 0.74 | **0.23** | 9/10 / 9/10 | 0 | 0.45 |
| muse4 | 10.51 ± 1.11 | 10.25 ± 0.58 | 0.55 | **0.17** | 9/10 / 9/10 | 0 | 0.20 |
EO fallback ≫ EC fallback = alpha appears when eyes close → physiological, accepted (Q3). frontal8 EO alpha_exc exactly 0 in 3/10 → P4 question.
Files: src/features.py, src/config.py, tests/test_features.py (7a7d53d)

### 2026-11-27 21:50 — CLAUDE.md §7.5/§7.6/§15 amended (diff shown to owner)
§7.5: PAF 8–13 Hz + session-PAF rule; `_exc` row; `_osc` display-only; tbr_osc = theta_exc/beta_exc + guard; FOOOF-failure nanmedian; per-epoch rule (ADR-007).
§7.6: sanity uses alpha_exc; skip insufficient_data; ln(tbr); Attention from paf when tbr_osc NaN; dimensions alpha_exc/hibeta_exc; named_metrics + paf_fallback_frac, hibeta_exc.
§15: pitch anchor 1 reworded.

### 2026-11-27 21:55 — P3 retro
Type: retro
Went well: probes on synthetic data with known ground truth caught two spec errors (theta-as-PAF, slope-sensitive ratio TBR) before they reached the score.
Broke + fix: ratio "osc" was less robust than classic → excess power (ADR-008); 7–14 Hz PAF caught theta → 8–13 Hz (ADR-009); my 128 Hz recollection was wrong (verified 160 Hz).
Next: P4 — decide zero/skew handling for alpha_exc & hibeta_exc before building the reference; skip S009.

### 2026-11-27 20:40 — P2 retro
Type: retro
Went well: audit-first caught a spec bug (z ≥ 3 unreachable with 7 comps) with numbers before any feature code; every option was evaluated on the same 20 files.
Broke + fix: 0–12% retention → ADR-005 (correlation ICA, 200 µV) → 97%; muse4 14–57% → ADR-006 (3-comp ICA) → 100%. Audit table column mislabelled "|z|" (values are |r|) — corrected in docs.
Next: P3 must verify muse4 ICA did not remove alpha (EC > EO alpha_osc); S009 is an outlier to watch in the reference.

### 2026-11-27 21:10 — P4a reference built (commits ed0a2e4, a6ceb2a, 7d588c9)
Type: feature
Change: scripts/build_reference.py + src/reference.py → models/reference.json (4 cells) + reference_features.csv (200 rows). ADR-010 transforms and percentile method.
Why: score = typicality vs a condition- and preset-matched reference (§7.6).
Effect on calculations: first reference. 5 of 28 feature cells use percentile z (tbr_osc ×3, frontal8 EO paf, frontal8 EC hibeta_exc).
Numbers: EO PAF mean 9.65 Hz (frontal8) / 10.42 Hz (muse4) — PASS 9–11. alpha_exc mean EO → EC: 1.71 → 4.90 µV² (frontal8), 7.92 → 32.14 (muse4) — PASS. Used EO/EC: frontal8 44/49, muse4 47/48. Skipped (0 epochs kept): S009 (all cells), S013, S048 (EO, + muse4 EC), S022, S024, S028 (frontal8 EO). Build 29–50 s on 8 workers; rebuild byte-identical except build_date.
Files: src/config.py, src/reference.py, scripts/build_reference.py, tests/test_reference.py, models/

### 2026-11-27 21:15 — P4a retro
Went well: features were fast enough (200 extractions in ~30 s) to audit skew on the full reference before designing, and every number above comes from that run.
Broke: ln(tbr_osc) = −inf on 6 recordings (theta_exc = 0); leak guard used bare `assert` (stripped by `python -O`) — both caught before commit.
Next: P4b scoring must decide the percentile range-edge jump (ADR-010 KNOWN) and the frontal8 EO 12% skip rate.

### 2026-11-27 21:25 — Percentile z: continuous extension outside the reference range
Type: tuning
Change: `reference.to_z` percentile cells outside [min, max] use z_pct(edge) + (t − edge)/std (was: larger of parametric / percentile z).
Why: rev 1 jumped 2.05 → 3.85 just above the max (≈ 27 feature-score points for an infinitesimal change). ADR-010 rev 2.
Effect on calculations: only values outside a percentile cell's reference range; reference.json unchanged.
Before → After (frontal8 EC hibeta_exc): max + ε 3.85 → 2.05; 311 µV² 4.00 → 3.26; 0 µV² −2.33 → −2.21; median 0.00 → 0.00.
Files: src/reference.py, tests/test_reference.py (+ continuity/monotonicity test, 12 passed)

### 2026-11-27 21:30 — Reference inclusion requires n_kept ≥ 6
Type: tuning
Change: build_reference keeps a recording only if features exist and n_kept ≥ MIN_EPOCHS (6, the low-data warning threshold).
Why: a reference value from 1–5 epochs (4–12 s) is noisy; it should not define "typical".
Effect on calculations: 15 more recordings dropped; 2 cells switch method; sanity still PASS.
Before → After (n used of 50, EO/EC): frontal8 44/49 → 40/42; muse4 47/48 → 44/47.
Newly dropped: frontal8 EO S018 S023 S043 S044; frontal8 EC S015 S017 S027 S028 S043 S048 S049; muse4 EO S017 S022 S044; muse4 EC S043.
Methods: frontal8 EC hibeta_exc skew 1.43 → 0.76, percentile → zscore (the tail came from low-epoch recordings);
muse4 EC hibeta_exc 0.96 → 1.02, zscore → percentile (borderline). Percentile cells still 5 of 28.
Sanity: EO PAF mean 9.65 → 9.69 Hz (frontal8), 10.42 → 10.42 (muse4); alpha_exc EO→EC 1.41→3.93 (frontal8), 7.55→29.79 µV² (muse4).
Files: scripts/build_reference.py, models/reference.json, models/reference_features.csv

### 2026-11-27 21:26 — P4b scoring  (commits b825445, 7cbe9e3, fb264e3)
Type: feature
Change: src/scoring.py per §7.6 with ADR-011 (preset argument, duration from qc, missing-dimension renormalisation).
Why: the single score with breakdown judges must see.
Effect on calculations: first composite. S060 (held out), both runs, both references, both presets:
| preset | run | ref | composite | conf | attention | relaxation | load | signal q. | z alpha_exc |
|---|---|---|---|---|---|---|---|---|---|
| frontal8 | R01 (EO) | EO | **86.3** | 0.93 | 87.3 | 80.6 | 89.6 | 89.9 | 1.38 |
| frontal8 | R01 (EO) | EC | 88.9 | 0.93 | 90.7 | 90.6 | 84.3 | 89.9 | 0.28 |
| frontal8 | R02 (EC) | EO | **84.1** | 0.97 | 90.1 | 64.3 | 93.8 | 95.3 | 4.06 |
| frontal8 | R02 (EC) | EC | **89.4** | 0.97 | 96.7 | 79.4 | 89.1 | 95.3 | 2.24 |
| muse4 | R01 (EO) | EO | **84.2** | 0.83 | 91.3 | 78.6 | 89.0 | 72.9 | 1.17 |
| muse4 | R01 (EO) | EC | 84.1 | 0.83 | 84.8 | 86.6 | 87.1 | 72.9 | 0.02 |
| muse4 | R02 (EC) | EO | **83.7** | 0.81 | 97.2 | 69.9 | 87.0 | 79.2 | 3.30 |
| muse4 | R02 (EC) | EC | **86.5** | 0.81 | 98.9 | 78.4 | 85.8 | 79.2 | 1.94 |

Sanity: R01 vs EO > R02 vs EO — PASS both (margins 2.2 and 0.5 points); R02 vs EC > R02 vs EO — PASS both (5.3, 2.8).
Read: the eyes-open/closed contrast is carried almost entirely by alpha_exc (z 4.06 / 3.30 for R02 vs EO); other features are near-typical
in both runs, and averaging dilutes the contrast. Not tuned toward the expected result.
Review bugs (fixed before commit): None feature value crashed to_z (TypeError); all EEG features NaN gave composite 100 from signal quality alone.
Files: src/scoring.py, tests/test_scoring.py, docs/DECISIONS.md

### 2026-11-27 21:30 — P4 retro
Went well: every rule change (continuous z, n_kept ≥ 6) was measured before → after on the full reference, and both sanity directions hold.
Broke: two scoring edge cases (None value, signal-quality-only composite) — caught by adversarial probes, regression-tested.
Next: the composite separates EO from EC weakly (0.5–2.2 points on S060); sensitivity analysis (P6) should show how weights move this.

### 2026-11-27 21:40 — Check: why S060 R01 scores higher vs the EC reference (88.9) than vs EO (86.3)
Type: analysis (report only, no tuning)
frontal8 reference SDs on the transformed scale, eyes-open vs eyes-closed, with S060 R01 z:
| Feature | EO sd | EC sd | EO/EC | z vs EO | z vs EC |
|---|---|---|---|---|---|
| tbr_osc (ln1p) | 0.469 | 0.534 | 0.88 | 0.58 | −0.06 |
| tbr_classic (ln) | 0.789 | 0.588 | 1.34 | — | — |
| paf | 1.126 | 0.867 | 1.30 | 1.11 | 1.18 |
| alpha_exc (ln1p) | 0.592 | 0.808 | 0.73 | 1.38 | 0.28 |
| faa | 0.283 | 0.305 | 0.93 | −1.21 | −0.98 |
| hibeta_exc (ln1p) | 0.883 | 0.718 | 1.23 | 0.94 | 1.79 |
| ap_exponent | 0.389 | 0.260 | 1.50 | 0.45 | −0.30 |
Finding: the EO reference is wider for 4/7 features (ap_exponent, tbr_classic, paf, hibeta_exc) but narrower for alpha_exc, tbr_osc and faa.
The 2.6-point gap is location, not width: S060's eyes-open alpha is high for an eyes-open recording (z 1.38) and near the eyes-closed mean
(z 0.28) → Relaxation 80.6 vs 90.6; partly offset by high beta (Load 89.6 vs 84.3). Typicality is not a condition classifier.

### 2026-11-27 21:53 — BUG-002: boundary marks rejected valid epochs in concatenated sessions
Type: bugfix (BUG-002)
Symptom: S060 R03 demo session (15 T0 blocks × 4.1 s) gave n_total 11, not 15; drop_log said ('BAD boundary',) for epochs 7, 9, 12, 14.
Root cause: zero-length "BAD boundary" marks sit on a segment's first sample; MNE's time rounding put some inside the epoch window.
Fix: segment events are computed from the marks, then the marks are removed from clean()'s working copy before epoching
(other BAD_ annotations still reject). Test: test_boundary_marks_do_not_reject_valid_epochs (n_total == 15).
Before → After: S060 s02 n_total 11 → 15 (n_kept 3 → 3); continuous files unaffected (no boundary marks).
Files: src/preprocess.py, tests/test_preprocess.py

### 2026-11-27 21:47 — P5 longitudinal + DB  (commits 5c2a2dd, 5a3b972, 8a9a15b)
Type: feature
Change: src/longitudinal.py (baseline ddof=1 + 2.0 floor, EMA α 0.3, Gaussian posterior with obs_sd = 5 + 15·(1 − conf), flags |z| > 2 after the
baseline window, deltas vs baseline); src/db.py (one sqlite table, JSON columns, NaN/inf → null, numpy → Python).
Effect on calculations: none on scores. Hand-checked: EMA 80, 90, 70 → 80, 83, 79.1; posterior after (80, 90) with sd 5 → 84.737 ± 3.44.
Files: src/longitudinal.py, src/db.py, tests/test_longitudinal.py, tests/test_db.py

### 2026-11-27 21:55 — Finding: between-task rest in S060 is much noisier than true rest
Type: analysis
S060's T0 blocks inside the motor runs R03–R14 are 1.5–2× the amplitude of its R01 rest on every channel (median p2p F3 ≈ 300 vs 196 µV,
Fp2 ≈ 420 vs 222 µV, before ICA). Filtering the continuous run first gives the same p2p (351–469 µV on R03), so it is the data, not the joins.
After ICA, 0–5 of 15 epochs passed 200 µV; 5 of 12 sessions unscorable, the rest confidence 0.25–0.43 — the confidence score flagged it.
Threshold not loosened. Demo subject switched to S051 (ADR-012 addendum); S060 remains the sample/test subject.

### 2026-11-27 22:02 — Longitudinal demo built on S051  (commits 3408df9, 29aa9e8, 81bea35, 3fd6025)
Type: feature + data
Command: python scripts/download_data.py --demo && python scripts/build_demo_sessions.py
Before → After (demo subject S060 → S051): sessions scored 8/13 → 13/13; T0 kept per session 0–5 → 14–15; T0 confidence 0.25–0.43 → 0.87–0.99.
| Session | Source | Kept | Composite | Confidence | EMA | Posterior mean ± sd | Flag |
|---|---|---|---|---|---|---|---|
| s01 | R01 eyes-open rest | 29/29 | 87.0 | 0.96 | 87.0 | 87.0 ± 5.3 | |
| s02 | R03 T0 blocks | 15/15 | 83.5 | 0.97 | 85.9 | 85.3 ± 3.8 | |
| s03 | R04 T0 blocks | 15/15 | 82.1 | 0.98 | 84.8 | 84.2 ± 3.1 | |
| s04 | R05 T0 blocks | 15/15 | 85.1 | 0.98 | 84.9 | 84.4 ± 2.6 | |
| s05 | R06 T0 blocks | 15/15 | 85.6 | 0.98 | 85.1 | 84.7 ± 2.4 | |
| s06 | R07 T0 blocks | 15/15 | 86.6 | 0.98 | 85.5 | 85.0 ± 2.2 | |
| s07 | R08 T0 blocks | 15/15 | 82.8 | 0.99 | 84.7 | 84.7 ± 2.0 | |
| s08 | R09 T0 blocks | 15/15 | 84.8 | 0.98 | 84.8 | 84.7 ± 1.9 | |
| s09 | R10 T0 blocks | 15/15 | 85.9 | 0.87 | 85.1 | 84.8 ± 1.8 | |
| s10 | R11 T0 blocks | 15/15 | 85.4 | 0.99 | 85.2 | 84.8 ± 1.7 | |
| s11 | R12 T0 blocks | 15/15 | 82.6 | 0.96 | 84.4 | 84.6 ± 1.6 | |
| s12 | R13 T0 blocks | 14/15 | 79.8 | 0.96 | 83.0 | 84.3 ± 1.6 | |
| s13 | R14 T0 blocks | 15/15 | 84.8 | 0.97 | 83.6 | 84.3 ± 1.5 | |
Baseline (s01–s03): 84.2 ± 2.53. No flags: largest deviation s12, |79.8 − 84.2| / 2.53 = 1.74 < 2. Not tuned.

Files: src/config.py, src/reference.py, scripts/download_data.py, scripts/build_demo_sessions.py, data/demo/ (13 × ~0.3 MB)

### 2026-11-27 22:05 — P5 retro
Went well: the T0 problem was diagnosed with numbers before any change (grid misalignment → ADR-012; boundary rounding → BUG-002;
amplitude → data), and the screening rule was fixed before looking at candidates.
Broke: epoching straddled joins (1 epoch/session); boundary marks rejected 4/15 valid epochs after a FIF round trip; the first BUG-002 test
did not reproduce the bug (in-memory only) — rewritten to round-trip through FIF and shown to fail on the old code.
Next: P6 ML validation (train subjects from reference.json; assert_no_leak covers S051/S060/holdout).

### 2026-11-28 08:44 — Probe: S051 R02 (eyes closed) as a "condition change" session — not added
Type: analysis
Question: would an eyes-closed recording, scored against the eyes-open frontal8 reference, flag in the S051 tracker?
Command: score S051 R02 with the demo pipeline (load_eeg → clean(line_freq 60) → extract → score(condition="eyes_open", preset="frontal8")).
Result: composite 87.0, confidence 0.82, kept 28/29. z vs baseline = (87.0 − 84.16) / 2.53 = **+1.13 < 2 → no flag**. Not added to the demo.
| Dimension | S051 R02 vs EO ref | Baseline s01–s03 mean |
|---|---|---|
| Attention | 91.6 | 82.9 |
| Relaxation | 85.5 | 86.4 |
| Load | 92.7 | 76.3 |
| Signal quality | 71.5 | 95.5 |
Feature z: tbr_osc −1.00, paf +0.12, alpha_exc −1.18, faa −0.75, hibeta_exc −0.93, ap_exponent +0.05. Control: R02 vs EC ref = 85.5.
Why it does not move: S051 has no frontal alpha rhythm above the 1/f background in either condition —
alpha_exc 0.016 (R01) → 0.000 (R02) µV², alpha_osc 0.90 → 0.79, paf_fallback_frac 1.0 in both. Classic alpha_abs does rise
1.18 → 1.56 µV² (+32%), but the score uses excess power (ADR-008), so eyes closing is invisible for this subject; dimension changes
partly cancel (Load up, Signal quality down via fooof_r2 0.973 → 0.893). Limitation worth stating: a subject with no frontal alpha
peak cannot show an EO→EC shift in the excess-power score. Nothing tuned.
Files: none (data/raw/S051/S051R02.edf fetched, gitignored)

### 2026-11-28 09:10 — P6: eyes-open/closed validation model; 80% gate failed, replaced (ADR-013)  (commits 77ebae2, 5a446bb, c45b366, 9b3f8c6, 1f73e00, c6b114b)
Type: feature + data
Command: python scripts/train_sanity_model.py --workers 14
Data: S001–S050 R01/R02, frontal8, every epoch passing rejection: 2206 epochs (EO 1023, EC 1183), 49/50 subjects (S009 none), median 28/recording.
**Original gate (set before evidence): LightGBM accuracy ≥ 0.80 → FAIL at 0.661 ± 0.033 (AUC 0.719).** Diagnosis: no bug
(per-epoch vs session r 0.92–0.995; per-epoch PAF r 0.39 by design, ADR-007). Within-subject EC−EO direction (subjects up / 44):
alpha_osc 37, tbr_classic 34, alpha_exc 32, alpha_abs 25; hibeta_abs 8, beta_abs 9, samp_entropy 13 (these drop with eyes closed:
less eye-movement/muscle activity). Exploratory scratch runs (not in the repo): posterior8 LGBM 0.704 / LR 0.760; session-level 0.688;
relative power 0.659–0.666. Owner replaced the gate (ADR-013).
| Fold | Test subj | Epochs | LGBM acc | AUC | Rec acc | LR acc | AUC | Rec acc |
|---|---|---|---|---|---|---|---|---|
| 0 | 10 | 440 | 0.607 | 0.680 | 0.53 | 0.741 | 0.796 | 0.88 |
| 1 | 10 | 442 | 0.667 | 0.748 | 0.65 | 0.649 | 0.767 | 0.60 |
| 2 | 10 | 443 | 0.670 | 0.677 | 0.75 | 0.605 | 0.648 | 0.60 |
| 3 | 10 | 442 | 0.665 | 0.739 | 0.78 | 0.661 | 0.741 | 0.67 |
| 4 | 9 | 439 | 0.697 | 0.753 | 0.78 | 0.699 | 0.751 | 0.78 |

| Metric | LightGBM | LogReg |
|---|---|---|
| Per-epoch accuracy | 0.661 ± 0.033 | 0.671 ± 0.052 |
| Per-epoch ROC-AUC | 0.719 ± 0.038 | 0.740 ± 0.056 |
| Per-recording accuracy | 0.697 ± 0.107 | 0.705 ± 0.123 |
| Paired within-subject (n = 44) | 0.886 | 0.886 |
| Permutation p (1000, within subject) | 0.001 (null 0.501 ± 0.017, max 0.561) | 0.001 (null 0.507 ± 0.016, max 0.551) |

SHAP top-10 (mean |SHAP|): hibeta_abs 0.651, samp_entropy 0.558, alpha_osc 0.500, beta_exc 0.441, alpha_abs 0.211, faa 0.199,
tbr_classic 0.183, beta_abs 0.183, alpha_exc 0.162, paf 0.152. Alpha does not lead (best rank 3).
**ADR-013 gate: PASS** (p 0.001 < 0.01, AUC 0.719 > 0.65, paired 0.886 ≥ 0.75). Runtime check: S060 R01 p(EC) 0.187, S060 R02 0.914.
Effect on calculations: none on scores (the model never feeds the score).
Files: src/config.py, src/ml_sanity.py, scripts/train_sanity_model.py, tests/test_ml_sanity.py, models/{lgbm_eyes.joblib, metrics.json, epoch_features.csv}

### 2026-11-28 09:15 — P6 retro
Went well: the gate failure was diagnosed with measurements (no bug; montage + between-subject spread) before any change, and nothing was tuned to pass.
Broke: the 80% gate was set without evidence and failed; replaced openly (ADR-013) with metrics fixed before the rerun. Console cp1252 crashed on "→" (fixed).
Next: P6b holdout (S061–S109) with the same metrics, no refitting; then P7 UI with the ADR-013 wording.

### 2026-11-28 09:25 — P6b: holdout evaluation on S061–S109, no refitting  (commits 0e3a557, 6e31d05, 4ded140, 7eb0aa3)
Type: feature + data
Command: python scripts/evaluate_holdout.py --workers 14
98/98 recordings processed, 0 crashes, all 160 Hz. 2019 epochs (EO 896, EC 1123) from 47 subjects (2 subjects had no clean epochs in either run).
| Metric | CV (S001–S050) LightGBM | Holdout LightGBM | Holdout LogReg |
|---|---|---|---|
| Per-epoch accuracy | 0.661 ± 0.033 | 0.640 | 0.654 |
| Per-epoch ROC-AUC [95% CI, subject bootstrap] | 0.719 ± 0.038 | 0.684 [0.626, 0.744] | 0.711 [0.648, 0.780] |
| Per-recording accuracy | 0.697 | 0.674 | 0.629 |
| Paired within-subject [95% CI] | 0.886 (n = 44) | 0.833 (n = 42) [0.707, 0.933] | 0.833 [0.718, 0.932] |
| Permutation p (1000, within subject) | 0.001 | 0.001 (null 0.521 ± 0.009, max 0.545) | 0.001 |
ADR-013 thresholds on the holdout: PASS (p 0.001, AUC 0.684 > 0.65, paired 0.833 ≥ 0.75). Caveat: the AUC CI lower bound 0.626 is below 0.65.
SHAP top-3 unchanged (hibeta_abs, samp_entropy, alpha_osc); alpha does not lead.
Scores (frontal8 composite, median [IQR], n): EO vs EO ref 84.9 [79.0–87.7] n 42 (7 unscorable: 0 clean epochs); EC vs EC ref 85.1 [82.1–89.5] n 47;
EC vs EO ref 83.6 [81.1–87.3] n 47. **Finding:** an eyes-closed recording scored against the eyes-open reference is only ~1.3 points lower
(median) than eyes-open vs eyes-open — the composite separates conditions weakly (consistent with the S051 probe). It is a typicality score,
and most subjects stay within ~1 SD on most features in either condition.
Features: PAF EO 9.97 ± 1.09 Hz, EC 10.00 ± 0.84 Hz; retention median EO 0.79, EC 0.93; paf_fallback EO 52%, EC 21%.
Effect on calculations: none (evaluation only).
Files: src/config.py, scripts/evaluate_holdout.py, tests/test_holdout.py, models/holdout.json, models/holdout_features.csv

### 2026-11-28 09:30 — P6b retro
Went well: the external test reproduced the CV picture (AUC 0.72 → 0.68, paired 0.89 → 0.83, p 0.001), with zero crashes on 98 unseen files.
Broke: nothing; one honest caveat (AUC CI touches 0.63) and one product finding (EC-vs-EO composite only ~1.3 lower) to state in the pitch.
Next: P7 UI — ADR-013 wording, Methodology page reads metrics.json + holdout.json.

### 2026-11-28 10:30 — Classification detail: confusion matrices, calibration, log-loss (report only)
Type: analysis
Command: python scripts/report_classification.py --workers 14
No retraining, no tuning. CV = out-of-fold predictions recomputed with the same folds/params from full-precision features (the committed
epoch_features.csv is rounded to 6 dp; reading it shifted fold 1 LightGBM accuracy 0.667 → 0.661, so the script re-extracts from the raw EDFs
and asserts every stored fold accuracy/AUC is reproduced). Holdout = saved models on S061–S109. EO = negative, EC = positive, threshold 0.5.
| Set · model · level | TN | FP | FN | TP | Precision | Recall | Specificity | F1 | Bal. acc |
|---|---|---|---|---|---|---|---|---|---|
| CV · LightGBM · epoch | 650 | 373 | 374 | 809 | 0.684 | 0.684 | 0.635 | 0.684 | 0.660 |
| CV · LightGBM · recording | 30 | 14 | 14 | 35 | 0.714 | 0.714 | 0.682 | 0.714 | 0.698 |
| CV · LR · epoch | 667 | 356 | 370 | 813 | 0.695 | 0.687 | 0.652 | 0.691 | 0.670 |
| CV · LR · recording | 29 | 15 | 13 | 36 | 0.706 | 0.735 | 0.659 | 0.720 | 0.697 |
| Holdout · LightGBM · epoch | 579 | 317 | 409 | 714 | 0.693 | 0.636 | 0.646 | 0.663 | 0.641 |
| Holdout · LightGBM · recording | 28 | 14 | 15 | 32 | 0.696 | 0.681 | 0.667 | 0.688 | 0.674 |
| Holdout · LR · epoch | 575 | 321 | 378 | 745 | 0.699 | 0.663 | 0.642 | 0.681 | 0.653 |
| Holdout · LR · recording | 25 | 17 | 16 | 31 | 0.646 | 0.660 | 0.595 | 0.653 | 0.627 |

| Set · model | Log-loss (chance = class prior) | Brier (chance 0.25; prior-only) |
|---|---|---|
| CV · LightGBM | **0.752 (chance 0.691) — worse than chance** | 0.237 (prior 0.249) |
| CV · LR | 0.633 (chance 0.691) | 0.214 |
| Holdout · LightGBM | **0.837 (chance 0.687) — worse than chance** | **0.260 — worse than 0.25** |
| Holdout · LR | 0.655 (chance 0.687) | 0.225 |

Calibration (5 equal bins, mean p → observed EC rate): LightGBM is **overconfident** at both ends — CV 0.08 → 0.30 and 0.93 → 0.77;
holdout 0.07 → 0.39 and 0.92 → 0.76. LR is close in the middle (CV 0.50 → 0.50, 0.69 → 0.68) and mildly overconfident at the extremes
(CV 0.11 → 0.23, 0.89 → 0.82). Errors are balanced (FP ≈ FN in CV), so no class is systematically missed.
**Finding:** LightGBM ranks well (AUC 0.72/0.68, permutation p 0.001) but its probabilities should not be read literally: its log-loss is
worse than predicting the class prior. Not fixed here (report only). Implication for the UI: show p_eyes_closed as a ranking/direction with
SHAP, not as a calibrated probability; LR has better probability quality. Figure: docs/figures/confusion_matrix.png.
Effect on calculations: none.
Files: scripts/report_classification.py, models/metrics.json (cv_extra), models/holdout.json (extra), docs/figures/confusion_matrix.png

### 2026-11-28 10:50 — P7: Streamlit UI (home + 4 pages), shared pipeline, ADR-014  (commits 6ca1835, 4684f66, da26d86, acf41dc, d909074, 7683bca, f11e716, e2f4aad, b3c6821)
Type: feature
Change: `src/pipeline.py` (run/save/seed_demo), DB extras (ADR-014), `src/ui.py`, app.py + pages 1–4, `.streamlit/config.toml` (usage stats off), AppTest suite.
Numbers:
- Sample upload (S060 R01, 61 s, frontal8): **5.3 s total** (load 0.01, clean 3.6, features 0.9, score 0.01, check 0.8) — target < 10 s.
- First-run seeding of 13 S051 sessions: ~17 s in a test run, 42 s on the first app run (includes imports); composites identical to P5 (tested).
- **Sample scores 86.2, docs say 86.3 — not a bug.** S060R01.edf → 86.26 (conf 0.926); the committed float32 sample FIF → 86.21 (0.923).
  The demo video uses the sample, so it shows 86.2.
- **Finding: the validation check leans eyes-closed on every S051 eyes-open session** (mean model output 0.95–0.99), while S060 R01 → 0.19.
  Consistent with ~66% per-epoch accuracy on unseen subjects (S051 has no frontal alpha rhythm and low high-beta). Not tuned; the Session
  page now says the check reads about 2 in 3 epochs correctly and can misread a single recording.
- Clean clone (git clone → uv venv → install requirements, 6 s warm cache): pytest 104 passed, 7 skipped (raw-data tests);
  `streamlit run` health OK; fresh DB auto-seeded; all 5 pages render with 0 exceptions and 0 errors after a sample upload.
Bugs caught by the new tests before commit (not in any commit): gauge passed `margin` twice to plotly (TypeError → shown as a friendly
error by the guard, caught by AppTest); AppTest needed app.py as entrypoint for `st.page_link` to resolve.
Effect on calculations: none.
Files: src/pipeline.py, src/db.py, src/ui.py, src/config.py, src/reference.py, scripts/build_demo_sessions.py, app.py, pages/*.py,
.streamlit/config.toml, tests/test_pipeline.py, tests/test_db.py, tests/test_ui.py

### 2026-11-28 10:55 — P7 retro
Went well: one shared pipeline means the UI, seeding and tests compute the same numbers (13/13 P5 composites reproduced); AppTest gives
every page a headless render test, and it caught a real plotly bug before commit.
Broke: nothing shipped broken; visual light/dark checks still need a human in a browser (AppTest renders no pixels).
Next: P8 hardening — README, methodology.md full version, sensitivity analysis; owner checks pages by eye before screenshots.

### 2026-11-29 14:05 — ML fit gap: in-fold train vs out-of-fold CV  (commits 4e2cc7c, 9d12c66)
Type: feature (report only)
Change: `scripts/report_classification.py` gains `fit_gap()`: for each of the 5 GroupKFold folds it refits LightGBM and LR exactly as
`cross_validate` does, and scores the training folds (in-fold) and the held-out fold (out-of-fold) → `metrics.json["cv_extra"]["fit_gap"]`
(per fold + mean ± std; gap = train − CV, log-loss gap = CV − train so positive always means worse on unseen subjects).
Why: owner request — answer "is the model overfitting?" with numbers instead of an opinion.
Effect on calculations: none. The score never uses the model, the saved models are untouched, the out-of-fold values reproduce metrics.json
(asserted, |diff| ≤ 1e-3), and every other metrics.json / holdout.json value is identical (JSON diff before vs after); the figure is byte-identical.

| Mean ± std over 5 folds | LightGBM train | LightGBM CV | gap | LR train | LR CV | gap |
|---|---|---|---|---|---|---|
| Accuracy | 0.979 ± 0.003 | 0.661 ± 0.033 | +0.318 | 0.728 ± 0.011 | 0.671 ± 0.052 | +0.057 |
| ROC-AUC | 0.998 ± 0.001 | 0.719 ± 0.038 | +0.279 | 0.797 ± 0.013 | 0.740 ± 0.056 | +0.057 |
| Log-loss | 0.161 ± 0.009 | 0.752 ± 0.181 | +0.591 | 0.544 ± 0.017 | 0.633 ± 0.085 | +0.089 |

Per fold: LightGBM train accuracy is 0.977–0.984 in every fold against CV 0.607–0.697; LR train 0.715–0.740 against CV 0.605–0.741 (fold 0 CV > train).
Reading: LightGBM (200 trees, 15 leaves, fixed before CV) nearly memorises the training epochs; that is the source of its overconfident
probabilities (CV log-loss 0.752 vs chance 0.691; holdout 0.837 vs 0.687). LR barely overfits and matches LightGBM on unseen subjects
(CV AUC 0.740 vs 0.719, holdout 0.711 vs 0.684). Not acted on: no retraining or tuning (report only). Every generalisation number we quote
is out-of-fold or holdout, never in-fold.
Files: scripts/report_classification.py, models/metrics.json

### 2026-11-29 13:40 — P8: weight sensitivity analysis  (commits 5bab7c1, d190a01, 974dc81)
Type: feature (report only)
Change: `scoring.composite_from(dimensions, weights)` extracted from `score()` (same ADR-011 rule; signature and output of `score()` unchanged).
`scripts/sensitivity_analysis.py` recombines dimension scores under 6 weight sets → `docs/sensitivity.md`.
Why: the weights are a design choice; judges should see whether rankings and flags survive other choices.
Effect on calculations: none on the score. Checks: the default set reproduces all 89 stored holdout composites (max |diff| 2e-5) and all 13 S051 composites.
Before → After: n/a. Results — holdout (89 scorable; 9 of 98 had 0/29 clean epochs): Spearman ρ vs default 0.980 equal, 0.982 / 0.981 for
attention/relaxation ±0.1, 0.934 load+.1/SQ−.1, 0.808 no signal quality. Median composite 84.9 (default) → 86.0 without signal quality, so signal quality
does not prop up the score (the change correlates −0.98 with the SQ dimension). Condition-mismatch gap (EO-vs-EO-ref − EC-vs-EO-ref medians)
+1.2 default, +0.1 to +0.7 otherwise; reported, not used to choose weights. S051: ρ 0.912–0.989, no flags under any set.
Files: src/scoring.py, tests/test_scoring.py, scripts/sensitivity_analysis.py, docs/sensitivity.md

### 2026-11-29 13:55 — P8: methodology, README, judge Q&A, file guide  (commits 5a68d9c, 3b8862c, 30fb888, 809f9e8)
Type: docs
Change: full methodology.md (56 numbers re-derived from the JSON artefacts by a scratch audit before commit); README for judges; JUDGE_QA
29 → 39 (40 with the fit-gap answer); FILE_GUIDE rebuilt with one section per tracked file (70/70) and git-derived change history.
Stale facts corrected on the way: FILE_GUIDE said 150 µV and an 80% gate in config, 44/49 reference recordings and old test counts;
PROJECT_GUIDE said EO PAF 9.65 Hz (reference.json: 9.69 after the ≥ 6-epoch rule) and "healthy" adults (not established by the dataset);
"healthy" also removed from methodology and README.
Effect on calculations: none.
Files: methodology.md, README.md, docs/JUDGE_QA.md, docs/FILE_GUIDE.md, docs/PROJECT_GUIDE.md

### 2026-11-29 14:20 — BUG-003: composite_from could return a signal-quality-only composite  (commit bc07e37)
Type: bugfix (BUG-003)
Symptom: phase review probe — every scored EEG dimension weighted 0, signal quality weighted 1 → composite 90.0 (signal quality alone).
Root cause: the "no EEG dimension" guard checked which dimensions were scored, not whether any of them carried weight.
Fix: return None unless at least one scored EEG dimension has a positive weight.
Test: `test_composite_from_zero_weight_eeg_does_not_fall_back_to_signal_quality` (None; was 90.0).
Before → After: no configured weight set reaches this case; pytest, pipeline composites and docs/sensitivity.md are identical before and after.
Files: src/scoring.py, tests/test_scoring.py

### 2026-11-29 14:40 — P8 retro
Went well: the sensitivity analysis reused production code (composite_from) and the stored holdout features, so it ran in ~20 s and reproduced
every stored composite; every methodology number was audited against the artefacts before commit.
Broke: two shell-tooling slips while editing docs (GNU sed treated `\|` as alternation; a heredoc mangled ± on Windows stdin) — both caught by
diff checks before commit and redone with literal replacements; review found BUG-003 in new code.
Next: owner visual check, then freeze, tag v1.0-submission, screenshots and videos (P9).

### 2026-11-29 15:05 — UI fixes from the owner's visual check  (commit aa2fab1)
Type: bugfix (UI only)
Change and before → after:
- Session data: local bioscope.db held one mislabelled row (id 27: subject S060, source S051_s01_R01_raw.fif, composite 86.97) from an upload
  of a demo file under the default subject ID. Deleted after a backup; DB now S051 × 13 only. The DB is not committed (gitignored).
- Upload: subject ID defaulted to S060 whatever the file → now prefilled from bundled file names (S051_*, S060*, sample_frontal8 → S060) and a
  warning shows when the ID does not match, at the field and again when processing.
- Chart text: plotly defaults (~12 px body, gauge titles 15 px) → body 14 px, titles 16 px, ticks 13 px, legend 13 px, through one helper
  (`ui._layout`) used by the Session and Longitudinal pages; long titles split into title + subtitle.
- Spectrum: 360 px, median line 3 px, 1/f line 2 px, default log ticks → 380 px, 4.5 px, 3 px, one labelled tick per decade.
- SHAP: raw column names (hibeta_abs, samp_entropy, …) → friendly names ("High-beta power (classic)", "Sample entropy (complexity)"),
  same labels as the z-bars for shared features; height 300 → 360 px.
- Layout: wide layout stretched charts across the screen → main content capped at 1200 px.
- Sidebar: first entry "app" (file name) → "Home" via st.navigation in app.py.
- Home text: "50 healthy adults" → "40–47 adults from a public dataset" (reference cells hold 40–47 recordings; health status is not established).
Found on the way: `_layout` passed `legend` twice when a chart set its own legend (TypeError, caught by AppTest before commit) → merged.
Effect on calculations: none. pytest 117 passed (115 + 2 new UI tests), including the S051 composite reproduction and sample score tests;
live app: health ok, all 5 page routes 200, no log errors. Gauge number size is left to plotly's auto-size (not set), needs the owner's eye.
Files: app.py, pages/1_Upload.py, pages/3_Longitudinal.py, src/ui.py, tests/test_ui.py

### 2026-11-29 14:25 — BUG-004: MNE reader errors shown verbatim, incl. the server temp path  (commit 75e1c66)
Type: bugfix (BUG-004, S2)
Symptom: uploading a corrupt .fif showed "file WindowsPath('E:/…/data/tmpXXXX/corrupt_raw.fif') does not start with a file id tag";
a non-EEG or empty .edf showed MNE's bare "Bad EDF file provided."
Root cause: MNE's readers raise ValueError, and pipeline.run passed every ValueError through as a user message (meant for io_utils' own
missing-channel / preset errors).
Fix: a ValueError is shown as is only when raised inside io_utils; reader ValueErrors get "Could not read <file> as EEG (the file is empty,
corrupt or not EEG)…", like OSError. Test: `test_unreadable_file_gives_friendly_message_without_server_path` ×3 (corrupt .fif, text .edf,
empty .edf): failed before, pass after. Effect on calculations: none.
Files: src/pipeline.py, tests/test_pipeline.py

### 2026-11-29 14:32 — BUG-005: gauge end tick "100" clipped to "10"  (commit b549e52)
Type: bugfix (BUG-005, S2 — wrong label on screen)
Symptom: rendered at 1440×900 (light and dark), all four dimension gauges read 0 … "10".
Root cause: the readability pass raised gauge tick labels to 13 px but kept 20 px side margins, so the last digit fell outside the figure.
Fix: `GAUGE_SIDE_MARGIN` = 38 px. Test: `test_gauge_leaves_room_for_the_100_tick` (fails at 20 px). Verified visually after the fix.
Effect on calculations: none.
Files: src/ui.py, tests/test_ui.py

### 2026-11-29 14:33 — BUG-006: raw feature names on the Methodology page  (commit 32ffe22)
Type: bugfix (BUG-006, S2)
Symptom: "Most influential features (SHAP): hibeta_abs, samp_entropy, alpha_osc, beta_exc, alpha_abs".
Root cause: the sentence printed metrics.json feature keys directly; the Session page's friendly labels were not used here.
Fix: same `ui.ML_FEATURE_LABELS` mapping → "High-beta power (classic), Sample entropy (complexity), Alpha rhythm/background ratio, …".
Test: `test_methodology_page_has_no_raw_feature_names` (failed before). Effect on calculations: none.
Files: pages/4_Methodology.py, tests/test_ui.py

### 2026-11-29 14:45 — BUG-007: upload failure reason hidden in the collapsed status box  (commit 0ebbc14)
Type: bugfix (BUG-007, S2 — broken flow)
Symptom: for every failing upload (2 s file, missing channels, unreadable file) the page showed only "Could not process this file"; the
reason was inside the collapsed st.status block. AppTest still found the error element, so the existing test passed.
Root cause: st.error was called inside `with st.status(...)`, and the status collapses when set to state="error".
Fix: the message is kept and shown with st.error after the status block. Test: the muse4 missing-channel AppTest now also requires the
error to be a top-level element (failed before). Rendered check: "Recording is too short: 2.0 s…" visible without clicking.
Effect on calculations: none.
Files: pages/1_Upload.py, tests/test_ui.py

### 2026-11-29 15:05 — QA bug bash before the freeze (rendered + functional + consistency + robustness)
Type: retro / QA
Scope: Playwright + Chromium in a scratch venv outside the repo (never in requirements.txt); app on temp DBs (BIOSCOPE_DB), never bioscope.db.
- Rendered: 7 views × light/dark at 1440×900 (Home, Upload before/after sample, Session S060 + S051 #5, Longitudinal S051, Methodology),
  scrolled in parts → found BUG-005, BUG-006 and the longitudinal label overlap (S3, fixed e047df6); after the fixes 0 automated findings.
- Functional (real browser): .csv, text-as-.edf, empty .edf, corrupt .fif, 2 s, 500 µV noise (0/29 epochs → "No score", saved with
  warnings), muse4 on 64-ch data (84.2), frontal8 data as muse4 (missing AF7/AF8/TP7/TP8), eyes closed (89.4), 50 Hz (86.2, notch skipped
  either way), blank / unicode / 300-char subject IDs, wrong-subject warning, prefill from S051 file names, same upload twice, odd file name
  with spaces/accents and .FIF, refresh mid-run, rapid subject switching, two sessions at once → no traceback anywhere; found BUG-004, BUG-007.
  DB after the run: no rows for failed uploads, no partial row from the refresh, unicode and long IDs intact, integrity_check ok.
- Consistency: screen = DB = pipeline.run for the sample (86.2084, conf 0.9234) and S051 #1/#5/#10 (86.97/85.65/85.35); Longitudinal
  baseline 84.16 ± 2.53, posterior 84.30 ± 1.50, 0 flags = longitudinal.py on the stored composites; Methodology table = metrics.json/holdout.json.
- Robustness: first launch on an empty DB auto-seeds in 35 s; pre-ADR-014 DB migrates and re-seeds 13 sessions with extras; sample upload
  5.6–6.8 s in the browser (two at once: 9.9 s for both); server memory 402 → 413 MB over ~21 uploads; outbound HTTP(S) proxied to a dead
  port on the server and all non-localhost requests blocked in the browser → app fully functional, 0 external requests.
- Clean clone at 0ebbc14: install OK, pytest 115 passed + 7 raw-data skips, health ok, first-run seed 35 s, sample upload 6.1 s → 86.2.
Logged, not fixed (S3): lowercase deep links (/upload) fall back to Home (page URLs are case-sensitive); .csv rejected by the uploader
with a red marker but no text; a repeated upload creates a second session (no de-duplication); re-seeding the demo (empty or pre-ADR-014 DB)
deletes user uploads stored under S051; first paint briefly shows the file-based sidebar ("app") before st.navigation runs; Methodology
results table needs horizontal scroll for its last column at 1200 px; confusion-matrix PNG keeps a white background in dark mode;
Windows asyncio "ConnectionResetError" lines in the server log when a browser closes (noise); the wrong-subject warning does not block saving
(owner's choice: prefill or warn).
Tests: 117 → 122 (BUG-004 ×3, BUG-005, BUG-006; BUG-007 extends an existing test). Scores, reference, models and thresholds unchanged.
