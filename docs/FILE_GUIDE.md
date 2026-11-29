# File guide

One section per committed file (tests and generated artefacts that belong together share a section). Each covers purpose · inputs → outputs ·
algorithm in plain English · why this approach · key parameters · connections · change history.
Change-history tables are built from `git log --follow` (as of commit 30fb888); "Effect on numbers" keeps the hand-written notes.

Order: project docs → setup → pipeline (io → preprocess → features → reference → scoring → longitudinal/db → demo) → ML → holdout → reports → app → docs.

---

## README.md
**Purpose:** the entry point for judges and new users: PS3, Team We2 / Mohankumar M, what the app does mapped to the judge requirements, text architecture diagram, Windows and macOS setup, run steps, demo walkthrough, tests, optional data download and rebuild commands, repo map, PhysioNet ODC-By credit, limitations.
**Sources:** numbers are quoted from methodology.md and docs/sensitivity.md, which read the JSON artefacts.
**Connects to:** every other file via the repo map; screenshots (docs/screenshots/) are added in P9.

**Change history:**
| Date | Commit | Change | Effect on numbers |
|---|---|---|---|
| 2026-11-29 | 3b8862c | docs: add README with setup, run steps and demo walkthrough | none |

---

## methodology.md
**Purpose:** the judge-facing science: data, preprocessing, features, reference, score formulas, longitudinal maths, validation (original 80% gate and its ADR-013 replacement, holdout, confusion matrix, calibration, SHAP), weight sensitivity, limitations, and what the score IS / IS NOT.
**Rule:** every validation number comes from models/reference.json, models/metrics.json, models/holdout.json or docs/sensitivity.md; each section names its artefact and command. A scratch audit recomputed 56 values from the JSON before commit (P8).
**Connects to:** shown on pages/4_Methodology.py; summarised in README.md and docs/JUDGE_QA.md.

**Change history:**
| Date | Commit | Change | Effect on numbers |
|---|---|---|---|
| 2026-11-27 | 499c293 | docs: record feature tunes, ADR-007 to ADR-009 and P3 review | none |
| 2026-11-27 | a7c07a5 | docs: record reference coverage limit and ADR-010 inclusion rule | none |
| 2026-11-27 | c74ac45 | docs: scoring file guide, S060 breakdown and P4 review | none |
| 2026-11-27 | 2dfdd84 | docs: explain EO/EC typicality contrast and reference width check | none |
| 2026-11-27 | 7d4ef1d | docs: P5 longitudinal demo, S051 screening, ADR-012 addendum and reviews | none |
| 2026-11-29 | 5a68d9c | docs: write full methodology with validation and sensitivity | none |

---

## .gitignore
**Purpose:** keeps the virtualenv, caches, raw PhysioNet data (`data/raw/`), SQLite databases (`*.db`), `.env`, IDE folders and `dist/` out of git. Exactly the list in the project rules. Tooling files are excluded separately via `.git/info/exclude` (never committed).

**Change history:**
| Date | Commit | Change | Effect on numbers |
|---|---|---|---|
| 2026-11-27 | 0aa60dc | chore: initialise repo with gitignore and pinned requirements | none |

---

## requirements.txt
**Purpose:** the direct dependencies, pinned to the exact versions verified on Python 3.11.15 (ADR-001): mne, fooof, antropy, numpy, scipy, pandas, lightgbm, scikit-learn, shap, joblib, streamlit, plotly, matplotlib, pytest.
**Why pinned:** FOOOF fits, LightGBM splits and SHAP output shapes change between versions; pins make the committed artefacts reproducible.
**Check:** `uv pip install --dry-run -r requirements.txt` against the dev venv → "Would make no changes" (P8).

**Change history:**
| Date | Commit | Change | Effect on numbers |
|---|---|---|---|
| 2026-11-27 | 0aa60dc | chore: initialise repo with gitignore and pinned requirements | none |
| 2026-11-29 | bf92373 | chore(deps): pin matplotlib 3.11.2 for the confusion-matrix report | none |

---

## src/__init__.py
**Purpose:** marks `src/` as a package so `from src import config, scoring, …` works from scripts, pages and tests. Empty by design.

**Change history:**
| Date | Commit | Change | Effect on numbers |
|---|---|---|---|
| 2026-11-27 | 9a09d01 | feat(config): add central constants for bands, presets and thresholds | — |

---

## src/config.py
**Purpose:** The single home for every constant. No other module hard-codes a number.
**Inputs → outputs:** none → module-level constants imported as `from src import config`.
**Contents in plain English:**
- *Paths* are built from the project root (`Path(__file__).resolve().parents[1]`), so the repo runs from any folder.
- *Dataset split* (ADR-002, ADR-012 addendum): reference = S001–S050 R01/R02, sample/test subject = S060, longitudinal demo = S051, holdout = S061–S109.
- *Presets*: `frontal8` (8 frontal sites) and `muse4` (Muse-like 4 sites), each with left/right groups for frontal alpha asymmetry.
- *Preprocessing*: 1–45 Hz band-pass, ICA with frontal EOG proxies (frontal8: 7 components, |r| ≥ 0.7, cap 2; muse4: 3 components, cap 1), 4 s epochs with 2 s overlap, reject epochs over 200 µV peak-to-peak (stored in volts: `200e-6`; ADR-005).
- *Spectral*: 2 s Welch segments (0.5 Hz bins, ADR-003), FOOOF settings, PAF windows, bands theta 4–8, alpha 8–13, beta 13–30, high-beta 20–30 Hz.
- *Scoring*: per-feature score `100 − 15·|z|`; dimension weights 0.30/0.30/0.25/0.15; confidence weights.
- *Longitudinal*: baseline of first 3 sessions (std floor 2.0), EMA α 0.3, Bayesian prior SD 15, flag at |z| > 2.
- *ML*: 5 subject-grouped folds; gate = permutation p < 0.01, AUC > 0.65, paired accuracy ≥ 0.75 (ADR-013, replacing the failed 80% accuracy gate); 1000 permutations, 1000 bootstraps.
- *UI*: gauge thresholds 40 / 70, demo label, optional `BIOSCOPE_DB` path override.
**Why one file:** Every number in the methodology can be traced to one line with its source comment.
**Changing parameters:** `Z_PENALTY` ↑ → scores drop faster with distance from the reference. `REJECT_PTP_V` ↓ → cleaner but fewer epochs (lower confidence). `WEIGHTS` → composite mix (see sensitivity analysis).
**Connections:** imported by every `src/` module and script.
**Updates:**
- P6: ML_PRESET, ML_LABELS, LGBM_PARAMS, LR_MAX_ITER, EPOCH_FEATURES_PATH (77ebae2); CV_ACCURACY_GATE 0.80 replaced by GATE_PERM_P 0.01,
GATE_AUC 0.65, GATE_PAIRED_ACC 0.75, N_PERMUTATIONS 1000, SHAP_TOP_N 10 (5a446bb, ADR-013).
- P6b: HOLDOUT_PATH, HOLDOUT_FEATURES_PATH, N_BOOTSTRAP = 1000 (0e3a557).

**Change history:**
| Date | Commit | Change | Effect on numbers |
|---|---|---|---|
| 2026-11-27 | 9a09d01 | Created — feat(config): add central constants for bands, presets and thresholds | — (baseline) |
| 2026-11-27 | 896654c | feat(preprocess): add ICA blink removal with Fp1/Fp2 as EOG proxy | — |
| 2026-11-27 | df12993 | tune(preprocess): use EOG correlation for ICA and reject at 200 uV | see DEVLOG |
| 2026-11-27 | 5c30406 | feat(preprocess): add 3-component ICA for muse4 with AF7/AF8 proxies | — |
| 2026-11-27 | 131393e | feat(features): add FOOOF, band power, PAF, FAA and entropy features | — |
| 2026-11-27 | d3606d8 | tune(features): search PAF peaks in 8-13 Hz to avoid frontal theta | see DEVLOG |
| 2026-11-27 | fbfb3f1 | tune(features): use excess power above 1/f for TBR, alpha and high beta | see DEVLOG |
| 2026-11-27 | ed0a2e4 | feat(reference): add per-preset EO/EC reference builder with ADR-010 transforms | — |
| 2026-11-27 | 3408df9 | feat(config): add S051 longitudinal demo subject and extend leak guard | — |
| 2026-11-28 | 77ebae2 | feat(config): add fixed ML validation hyper-parameters | — |
| 2026-11-28 | 5a446bb | feat(config): replace the 80% accuracy gate with a significance gate | — |
| 2026-11-28 | 0e3a557 | feat(config): add holdout evaluation paths and bootstrap count | — |
| 2026-11-28 | 4684f66 | feat(pipeline): add shared run, save and demo seeding | — |
| 2026-11-28 | da26d86 | feat(ui): add shared UI helpers and offline Streamlit config | — |

---

## scripts/download_data.py
**Purpose:** Fetch the 114 EDF files BioScope uses from PhysioNet into `data/raw/<subject>/`.
**Inputs → outputs:** network → `data/raw/S001/S001R01.edf` … `data/raw/S060/S060R14.edf`.
**Algorithm:** build the list (50 subjects × 2 runs + 14 demo runs) → for each file: skip if it exists and is non-empty →
download to `.part` → rename on success → on error, delete the partial file, wait 2 s × attempt, retry up to 3 times → print a summary and exit 1 if anything failed.
**Why:** stdlib `urllib` (no new dependency); `.part` + rename means an interrupted run never leaves a truncated file that the skip check would treat as complete.
**Key parameters:** `MAX_RETRIES=3`, `BACKOFF_S=2`, `TIMEOUT_S=60`.
**Connections:** feeds `io_utils.load_eeg` via `build_reference.py`, `train_sanity_model.py`, `build_demo_sessions.py`.
**Updates:**
- `--holdout` (commit 211ca89): S061–S109 R01/R02, 98 files, all 160 Hz.
- `--demo` (commit 29aa9e8): S051 R01 + R03–R14 (13 files), mutually exclusive with `--holdout`.

**Change history:**
| Date | Commit | Change | Effect on numbers |
|---|---|---|---|
| 2026-11-27 | 4e2c2be | Created — feat(scripts): add idempotent PhysioNet EEGMMI downloader | 114 files downloaded (153.3 MB); rerun: 114 skipped |
| 2026-11-27 | 211ca89 | feat(scripts): add holdout download option | — |
| 2026-11-27 | 29aa9e8 | feat(scripts): add --demo download option for the longitudinal subject | — |

---

## src/io_utils.py
**Purpose:** Turn any supported EEG file into a Raw object holding exactly the preset's channels, in preset order, with standard names.
**Inputs → outputs:** `load_eeg(path, preset)` → `(raw, meta)`; meta = `sfreq, n_samples, duration_s, channels, preset, source`.
**Algorithm in plain English:**
1. Reject an unknown preset (lists the valid ones) or an unsupported extension (only `.edf`, `.fif`).
2. Open the file lazily with MNE (EDF or FIF reader).
3. Rename every channel with `normalise_label`: strip dots → uppercase → `FP…` back to `Fp…` → trailing `Z` back to `z`.
   This one rule covers every EEGMMI label class: `Fp1.`→Fp1, `Fpz.`→Fpz, `Afz.`→AFz, `Fc5.`→FC5, `Cz..`→Cz, `Tp7.`→TP7, `Iz..`→Iz, `Poz.`→POz, `T9..`→T9.
4. If any preset channel is absent → `ValueError` naming the missing channels and listing the available ones.
5. Keep only the preset channels, in preset order; load into memory. Annotations (T0/T1/T2) are kept for the demo builder.
6. Build `meta`: `duration_s = n_samples / sfreq`, `source` = file name.
**Why this approach:** one rule instead of a 64-entry lookup table — shorter, testable per class, and idempotent on already-standard names (FIF files we save).
**Key parameters:** the presets in `config.PRESETS`. Adding a preset needs no code change.
**Units:** volts, untouched (S060R01 frontal8 mean |x| ≈ 103 µV unfiltered, i.e. ~1e-4 V).
**Connections:** called by `preprocess.clean` callers (Upload page, `build_reference.py`, `build_demo_sessions.py`, `train_sanity_model.py`).
**Real numbers (S060R01):** source n_times 9760 → frontal8 (8, 9760), muse4 (4, 9760), sfreq 160.0, duration 61.0 s; 64/64 unique normalised labels; S060R03 keeps T0 ×15, T1 ×8, T2 ×7.

**Change history:**
| Date | Commit | Change | Effect on numbers |
|---|---|---|---|
| 2026-11-27 | 6a2f243 | Created — feat(io): load EDF/FIF and normalise EEGMMI channel labels | S060R01 → (8, 9760) / (4, 9760) @ 160 Hz, 61.0 s |

---

## tests/test_io.py · pytest.ini
**Purpose:** 20 tests: each label-mapping class, 64 unique labels, presets ⊆ labels, idempotence, gate shapes vs the source file's own `n_times` (no magic numbers), T0 annotations survive, meta keys, volts, FIF round-trip, missing channel / unknown preset / bad extension errors.
**Clean-clone behaviour:** the 3 tests needing `data/raw/` skip; the rest use `data/sample/` → 17 passed, 3 skipped.
`pytest.ini` puts the repo root on the import path so `from src import …` works.

**Change history:**
| Date | Commit | Change | Effect on numbers |
|---|---|---|---|
| 2026-11-27 | 9e3fb7c | Created — test(io): cover presets, label normalisation and missing channels | 20 passed (local), 17 passed + 3 skipped (clean clone) |

---

## src/preprocess.py
**Purpose:** Turn a preset-picked Raw into clean 4 s epochs plus a QC dict.
**Inputs → outputs:** `clean(raw, line_freq)` → `(epochs, qc)`; qc = n_total, n_kept, retained_frac, ica_used, ica_excluded, warnings + additive notch_applied, ica_eog_scores (|r| per component), epoch_ptp_uv.
**Steps:** copy → average reference → FIR 1–45 Hz zero-phase → notch only if line_freq < 45 (50/60 Hz: skipped, the low-pass already removes them) →
ICA (n_ch − 1 comps, seed 42; drop components with |r| ≥ 0.7 to the preset's EOG proxies, top-k by |r|: frontal8 Fp1/Fp2 k=2, muse4 AF7/AF8 k=1) →
4 s epochs, 2 s step → drop epochs over 200 µV p2p → warnings (0 kept: "Insufficient clean data: 0/N epochs passed rejection"; < 50% or < 6 kept: low-data warning).
**Why:** correlation, not z-score, because with 7 components a z-score can never reach 3 (ADR-005). Zero kept epochs return empty — never a fallback to unrejected data.
**Key parameters:** `ICA_EOG_THRESHOLD` ↓ → more components removed (risk: brain signal); `REJECT_PTP_V` ↓ → fewer epochs kept.
**Real numbers:** audit S001–S010 R01/R02 — frontal8 median 97% (EO 79%, EC 100%), muse4 100%; 0.73 / 0.11 s per file. S060R01 sample: 27/29 kept, component 0 removed.
**Connections:** io_utils.load_eeg → **clean** → features.extract.
**Update (ADR-012, BUG-002):** `_segment_events`: the 4 s / 2 s grid restarts at every concatenation boundary; boundary marks are removed from the working copy before
epoching. Continuous files: identical events (tested), reference unchanged. qc gains `n_segments`.

**Change history:**
| Date | Commit | Change | Effect on numbers |
|---|---|---|---|
| 2026-11-27 | c83c8bf | filter/epoch/reject — feat(preprocess): add filtering, epoching and amplitude rejection | S060R01 0/29 kept @150 µV (blinks) |
| 2026-11-27 | 896654c | ICA per spec (z ≥ 3) — feat(preprocess): add ICA blink removal with Fp1/Fp2 as EOG proxy | 0 comps removed in 20/20; median 12% |
| 2026-11-27 | df12993 | correlation ICA, 200 µV — tune(preprocess): use EOG correlation for ICA and reject at 200 uV | frontal8 median 12% → 97% |
| 2026-11-27 | 5c30406 | muse4 3-comp ICA — feat(preprocess): add 3-component ICA for muse4 with AF7/AF8 proxies | muse4 median 57% → 100% |
| 2026-11-27 | 6ebb2ae | Segment-aware epoching — feat(preprocess): epoch within concatenation boundaries | S060 R03 T0 n_total 1 → 11 |
| 2026-11-27 | 0b520a8 | BUG-002 boundary marks — fix(preprocess): stop boundary marks rejecting epochs inside a segment | n_total 11 → 15 |

---

## tests/test_preprocess.py
15 collected tests (P8 count): qc keys + retained_frac, 29 epochs from 61 s, frontal8 ICA (7 scores, ≤ 2 removed, each ≥ threshold), muse4 3-comp ICA, unknown montage → no ICA, caller raw untouched, 500 µV → 0 kept with exact warning, threshold read from config, < 4 s raises, notch at 30/50/60 Hz, forced ICA failure → warning + epochs.

**Change history:**
| Date | Commit | Change | Effect on numbers |
|---|---|---|---|
| 2026-11-27 | f2d707b | Created — test(preprocess): cover 4-ch path, full rejection and short files | suite 32 passed |
| 2026-11-27 | 6ebb2ae | feat(preprocess): epoch within concatenation boundaries | — |
| 2026-11-27 | 0b520a8 | fix(preprocess): stop boundary marks rejecting epochs inside a segment | see DEVLOG |
| 2026-11-27 | c71ad0d | test(preprocess): reproduce BUG-002 through a FIF round trip of S060 R03 | none |

---

## src/features.py
**Purpose:** Turn clean epochs into the session features the score uses, plus a per-epoch table for ML.
**Inputs → outputs:** `extract(epochs, preset)` → `(feats, per_epoch)`; `session_spectrum(epochs)` → `{freqs, psd_uv2, ap_fit_uv2, ch_names}` for the UI plot.
**Steps in plain English:**
1. Welch PSD of every epoch (2 s segments, 1 s overlap → 3 per epoch, 0.5 Hz bins, 1–40 Hz); ×1e12 to µV²/Hz.
2. Average epochs → one spectrum per channel → FOOOF splits it into a straight line in log-log (the 1/f "aperiodic" background: offset, exponent) plus Gaussian peaks (rhythms).
3. PAF: the strongest peak between 8 and 13 Hz; if a channel has none, the spectrum's centre of gravity over 7–13 Hz.
4. For each band: `abs` = area under the spectrum; `exc` = area *above the 1/f line* (the rhythm itself); `osc` = average height relative to the line (display/ML).
5. tbr_classic = theta_abs/beta_abs; tbr_osc = theta_exc/beta_exc (NaN if beta has < 5% excess); faa = ln(right alpha) − ln(left alpha); sample entropy.
6. Median across channels (a channel with a failed or poor fit is ignored and warned about).
7. Per epoch: same band features using the channel's *session* 1/f line (ADR-007); PAF by centre of gravity.
**Why:** a broadband slope change (age, arousal, reference) moves classic power and the ratio; excess power isolates the rhythm (ADR-008 table).
**Key parameters:** `PAF_PEAK_RANGE` (8–13), `FOOOF_SETTINGS`, `FOOOF_MIN_R2` 0.5, `TBR_MIN_BETA_EXC_FRAC` 0.05.
**Real numbers:** S060 frontal8 EO/EC: PAF 10.85/9.94 Hz, alpha_exc 3.55/21.20 µV², tbr_osc 0.68/1.04, r² 0.974/0.981. 20 reference recordings: see DEVLOG 21:40.
**Connections:** preprocess.clean → **extract** → scoring.score / ml_sanity; session_spectrum → Session page.

**Change history:**
| Date | Commit | Change | Effect on numbers |
|---|---|---|---|
| 2026-11-27 | 131393e | Created per §7.5 — feat(features): add FOOOF, band power, PAF, FAA and entropy features | S060 EO PAF 7.13 Hz (theta) |
| 2026-11-27 | d3606d8 | PAF 8–13 Hz — tune(features): search PAF peaks in 8-13 Hz to avoid frontal theta (change made in another file) | EO PAF mean 9.20 → 9.88 Hz |
| 2026-11-27 | fbfb3f1 | tune(features): use excess power above 1/f for TBR, alpha and high beta | TBR slope \|Δlog\| 0.68–1.04 → 0.01–0.03 |
| 2026-11-27 | 94a9d42 | docs(features): correct PAF peak range to 8-13 Hz in module docstring | none |

---

## tests/test_features.py
11 collected tests (P8 count): PAF 10 Hz ±0.5 with no fallback; excess TBR |Δlog| < 0.1 at 2 and 6 µV; FAA sign; 300 s pure 1/f → fallback; flat channel → warning + finite median; no-beta guard (direct + through extract); 0 epochs → NaN + flag; sample µV² range; session_spectrum shapes.

**Change history:**
| Date | Commit | Change | Effect on numbers |
|---|---|---|---|
| 2026-11-27 | 7a7d53d | Created — test(features): verify PAF, slope-robust TBR, FAA sign and fallbacks | suite 43 passed |

---

## data/sample/sample_frontal8_raw.fif
**Purpose:** a committed, real recording for tests and the README demo when raw data is not downloaded.
**What it is:** S060 R01 (eyes open), frontal8, full 61 s (9760 samples, 160 Hz), float32, 314,808 bytes, annotations kept.
Full length, not 20 s: 61 s gives ~29 epochs and full duration credit in the confidence formula (`min(61/60, 1) = 1`); 20 s would cap it at 0.33.

**Change history:**
| Date | Commit | Change | Effect on numbers |
|---|---|---|---|
| 2026-11-27 | d7bba16 | Created — data(sample): add 61 s frontal8 sample from S060 R01 | — |

---

## src/reference.py
**Purpose:** the reference distributions the score compares against, and the one place that turns a feature value into a z (ADR-010).
**Inputs → outputs:** `load_reference(condition, preset)` → `{feature: entry}`; `to_z(feature, x, entry)` → float z; `transform`, `build_entry`, `assert_no_leak`.
**Algorithm:** (1) transform the value: ln(1+x) for tbr_osc/alpha_exc/hibeta_exc (they can be 0), ln for tbr_classic, none otherwise.
(2) zscore cells: z = (t − mean)/std. (3) percentile cells (|skew| > 1 after transform): inside the reference range z = Φ⁻¹(rank/(n+1)),
mid-rank 1-based; outside, the parametric z if larger in magnitude; |z| ≤ 4.
**Why:** mean ± std on a skewed feature mislabels ordinary high values as extreme; ranks do not care about shape.
**Key parameters (config):** `REFERENCE_TRANSFORMS`, `SKEW_PERCENTILE_THRESHOLD` = 1 (lower → more percentile cells), `PERCENTILE_Z_CAP` = 4.
**Connects to:** built by scripts/build_reference.py; used by scoring.py (P4b).

**Change history:**
| Date | Commit | Change | Effect on numbers |
|---|---|---|---|
| 2026-11-27 | ed0a2e4 | Created — feat(reference): add per-preset EO/EC reference builder with ADR-010 transforms | 5/28 cells percentile |
| 2026-11-27 | 35511fb | Percentile z: continuous linear extension outside range (ADR-010 rev 2) — tune(reference): extend percentile z linearly outside the reference range | max+ε 3.85 → 2.05 (frontal8 EC hibeta_exc) |
| 2026-11-27 | fb264e3 | chore: log score and reference-load summaries | none |
| 2026-11-27 | 3408df9 | feat(config): add S051 longitudinal demo subject and extend leak guard | — |
| 2026-11-28 | 4684f66 | feat(pipeline): add shared run, save and demo seeding | — |

---

## scripts/build_reference.py
**Purpose:** build models/reference.json + models/reference_features.csv from S001–S050 R01/R02.
**Steps:** 200 jobs (2 presets × 50 subjects × 2 runs) on 8 worker processes → load_eeg → clean(60 Hz) → extract → skip insufficient_data →
`build_entry` per feature per cell → leak guard → sanity checks (EO PAF mean 9–11 Hz; EC alpha_exc > EO) → exit 1 on any failure.
**Run:** `python scripts/build_reference.py` (~30 s). Output is identical between runs except `build_date`.
**Current numbers (models/reference.json):** EO PAF mean 9.69 / 10.42 Hz; alpha_exc ln(1+x) mean EO→EC 0.70→1.29 / 1.61→2.85 (frontal8 / muse4); recordings used EO/EC 40/42 (frontal8) and 44/47 (muse4) of 50.

**Change history:**
| Date | Commit | Change | Effect on numbers |
|---|---|---|---|
| 2026-11-27 | ed0a2e4 | Created — feat(reference): add per-preset EO/EC reference builder with ADR-010 transforms | first reference |
| 2026-11-27 | db70e0b | Inclusion requires n_kept ≥ 6 — tune(reference): require at least 6 kept epochs for reference inclusion | used EO/EC frontal8 44/49 → 40/42, muse4 47/48 → 44/47 |
| 2026-11-27 | 3408df9 | feat(config): add S051 longitudinal demo subject and extend leak guard | — |

---

## tests/test_reference.py
12 collected tests (P8 count): transforms at 0, mid-rank percentile, outside-range rule and cap, NaN input, leak guard, built json (4 cells, no leak, percentile ⇔ values), load_reference + sanity.

**Change history:**
| Date | Commit | Change | Effect on numbers |
|---|---|---|---|
| 2026-11-27 | a6ceb2a | Created — test(reference): cover transforms, z methods, range rule, cap and leak guard | suite 53 passed |
| 2026-11-27 | 35511fb | tune(reference): extend percentile z linearly outside the reference range | see DEVLOG |
| 2026-11-27 | 3408df9 | feat(config): add S051 longitudinal demo subject and extend leak guard | — |

---

## models/reference.json · models/reference_features.csv
Per preset → condition: `subjects_used`, `subjects_skipped` (with reason), `features` {transform, method, mean, std, n, skew, min, max, values?};
top level: build_date, command, runs, candidate and excluded subjects, settings. The CSV has one row per recording (all session features + QC).

**Change history:**
| Date | Commit | Change | Effect on numbers |
|---|---|---|---|
| 2026-11-27 | 7d588c9 | Created — data(models): add reference built from S001-S050 EO/EC, both presets | see DEVLOG 21:10 |
| 2026-11-27 | b166c1d | data(models): rebuild reference with n_kept >= 6 inclusion (reference.json) | — |
| 2026-11-27 | 401d16c | data(models): record S051 as excluded in reference metadata (reference.json) | — |

---

## src/scoring.py
**Purpose:** one session → 0–100 typicality score that decomposes into dimensions, features and z (§7.6, ADR-011).
**Inputs → outputs:** `score(features, qc, condition, preset)`; qc must carry `duration_s` → dict with composite, confidence, dimensions,
feature_z, feature_scores, named_metrics, explanations, warnings (+ condition, preset).
**Algorithm:** z per feature from `reference.to_z` → s = clip(100 − 15·|z|, 0, 100) → dimension = mean of its feature scores →
signal_quality = 100·(0.5·retained + 0.5·r2n) → composite = weighted sum (0.30/0.30/0.25/0.15, renormalised if a dimension is missing) →
confidence = 0.5·retained + 0.3·r2n + 0.2·min(duration/60, 1). Explanations for |z| ≥ 1, largest first.
**Edge cases:** tbr_osc NaN → Attention from PAF + warning; a missing feature → its dimension uses the rest; whole dimension missing →
renormalise + warning; no EEG dimension → composite None; 0 epochs → composite None, confidence 0; None values treated as missing.
**Key parameters:** Z_PENALTY 15 (one SD costs 15 points; |z| ≥ 6.7 → 0), WEIGHTS, EXPLAIN_Z_THRESHOLD 1.
**Connects to:** reference.py (z), features.py/preprocess.py (inputs), db.py + pages (P5/P7).
**P8:** the weighted combination lives in `composite_from(dimensions, weights)`, shared with scripts/sensitivity_analysis.py; `score()` output unchanged (pipeline tests reproduce all 13 S051 composites exactly).

**Change history:**
| Date | Commit | Change | Effect on numbers |
|---|---|---|---|
| 2026-11-27 | b825445 | Created — feat(scoring): add typicality score with dimensions, confidence and explanations | S060 R01 vs EO 86.3 (frontal8) |
| 2026-11-27 | fb264e3 | chore: log score and reference-load summaries | none |
| 2026-11-29 | 5bab7c1 | refactor(scoring): extract composite_from for weight re-use | — |
| 2026-11-29 | bc07e37 | fix(scoring): require a positive-weight EEG dimension in composite_from (BUG-003) | none for every configured weight set |

---

## tests/test_scoring.py
20 collected tests (P8 count): weights sum, typical session ≈ 100 for all 4 cells, bounds on extreme values, NaN TBR, missing feature, missing dimension,
missing duration, bad args, 0 epochs end-to-end, sample file, S060 R01 > R02 vs EO (both presets), None value, all-EEG-missing.
P8 adds: composite_from equals score() with default weights; renormalisation with a missing dimension and a zero weight; signal quality alone → None.

**Change history:**
| Date | Commit | Change | Effect on numbers |
|---|---|---|---|
| 2026-11-27 | 7cbe9e3 | Created — test(scoring): cover bounds, weights, NaN TBR, zero epochs and presets | suite 72 passed |
| 2026-11-29 | 5bab7c1 | refactor(scoring): extract composite_from for weight re-use | — |
| 2026-11-29 | bc07e37 | fix(scoring): BUG-003 regression test | suite 115 passed |

---

## src/longitudinal.py
**Purpose:** turn a list of session composites into baseline, EMA, Bayesian posterior and shift flags (§7.7).
**Functions:** `compute_baseline(scores, n=3)` → {mean, std (ddof=1, floor 2.0), raw_std, n, provisional}; `ema(scores, 0.3)`;
`obs_sd_from_confidence(conf)` → 5 + 15·(1 − conf); `bayesian_track(scores, obs_sd)` → [(mean, sd)] with prior N(s1, 15²);
`flag_shifts(scores, baseline, 2.0)` (never flags the baseline sessions); `deltas_vs_baseline(values)`.
**Why Bayesian:** a session with confidence 0.3 has obs_sd 15.5 and barely moves the posterior; one with 0.98 (sd 5.3) moves it a lot.
**Caveat:** inputs must be finite; callers drop composite None sessions.

**Change history:**
| Date | Commit | Change | Effect on numbers |
|---|---|---|---|
| 2026-11-27 | 5c2a2dd | Created — feat(longitudinal): add baseline, EMA, Bayesian tracking and shift flags | S051 posterior 87.0 ± 5.3 → 84.3 ± 1.5 over 13 sessions |

---

## src/db.py
**Purpose:** SQLite store of every session (features, QC and the full score dict as JSON). `save_session`, `load_subject`, `list_subjects`,
`delete_subject`; optional `db_path` (ADR-012). NaN/inf are stored as null and return as None. DB file bioscope.db is gitignored.
**Update (ADR-014):** `extras_json` column (spectrum + validation summary + timings); older DBs migrate on connect; rows without extras load `{}`.

**Change history:**
| Date | Commit | Change | Effect on numbers |
|---|---|---|---|
| 2026-11-27 | 8a9a15b | Created — feat(db): add SQLite session store with None-safe JSON round trip | — |
| 2026-11-28 | 6ca1835 | extras column — feat(db): store spectrum and validation extras per session | none |

---

## scripts/build_demo_sessions.py
**Purpose:** build data/demo/ (13 × 8-ch frontal8 .fif) for S051 and seed the DB. s01 = R01; s02–s13 = T0 blocks of R03–R14 joined by
`mne.concatenate_raws` (boundary annotations kept, filtered per block, no epoch crosses a join — asserted). Prints the longitudinal table.
**Run:** `python scripts/download_data.py --demo` then `python scripts/build_demo_sessions.py` (~1 min).

**Change history:**
| Date | Commit | Change | Effect on numbers |
|---|---|---|---|
| 2026-11-27 | 81bea35 | Created (S051) — feat(scripts): add longitudinal demo builder with boundary-safe T0 sessions | 13/13 sessions scored, 14–15 epochs each |
| 2026-11-28 | 4684f66 | feat(pipeline): add shared run, save and demo seeding | — |

---

## tests/test_longitudinal.py · tests/test_db.py
7 longitudinal tests (hand-computed EMA and posterior, std floor, flags, posterior sd monotone ↓, None rejected); 5 db tests (incl. extras round trip and pre-ADR-014 migration) (None/NaN/inf/numpy
round trip, ordering with a None composite, list/delete) — all in a tmp_path database.

**Change history:**
| Date | Commit | Change | Effect on numbers |
|---|---|---|---|
| 2026-11-27 | 5a3b972 | Created — test(longitudinal): verify EMA, posterior, std floor and shift flags by hand (test_longitudinal.py) | suite 85 passed |
| 2026-11-27 | 8a9a15b | feat(db): add SQLite session store with None-safe JSON round trip (test_db.py) | — |
| 2026-11-28 | 6ca1835 | feat(db): store spectrum and validation extras per session (test_db.py) | — |

---

## data/demo/ (13 files)
13 files `S051_sNN_<run>_raw.fif`, frontal8, float32, annotations (T0 + BAD/EDGE boundary) kept, 4.0 MB total.
Files: `S051_s01_R01_raw.fif`, `S051_s02_R03_raw.fif`, `S051_s03_R04_raw.fif`, `S051_s04_R05_raw.fif`, `S051_s05_R06_raw.fif`, `S051_s06_R07_raw.fif`, `S051_s07_R08_raw.fif`, `S051_s08_R09_raw.fif`, `S051_s09_R10_raw.fif`, `S051_s10_R11_raw.fif`, `S051_s11_R12_raw.fif`, `S051_s12_R13_raw.fif`, `S051_s13_R14_raw.fif`.

**Change history:**
| Date | Commit | Change | Effect on numbers |
|---|---|---|---|
| 2026-11-27 | 3fd6025 | Created — data(demo): add 13 S051 longitudinal demo sessions | see DEVLOG 22:02 |

---

## src/ml_sanity.py
**Purpose:** eyes-open/closed validation model at runtime: `predict(per_epoch)` → p_eyes_closed (mean over epochs), p_epochs, SHAP values
(n_epochs × 17, log-odds), base_value, feature_names, warnings. Never feeds the score.
**Inputs → outputs:** frontal8 per-epoch table from `features.extract` → dict above. Empty table → p None + warning; missing column → ValueError.
**Algorithm:** load models/lgbm_eyes.joblib once (lru_cache) → LightGBM predict_proba → SHAP TreeExplainer built at runtime (lru_cache, never
pickled) → `shap_matrix` takes the eyes-closed class whatever shape shap returns (shap 0.51 returns a list for binary LightGBM).
Also holds `make_lgbm` / `make_lr`, so the pickled LR pipeline (log1p on *_abs/*_exc → median impute → scale → LR) unpickles from an importable module.
**Why:** pitch anchor 4. SHAP gives a per-epoch reason the UI can show.
**Parameters:** config.LGBM_PARAMS (fixed before CV), LR_MAX_ITER, ML_PRESET.
**Connects to:** features.EPOCH_COLUMNS; trained by scripts/train_sanity_model.py; shown on pages/2_Session (P7).

**Change history:**
| Date | Commit | Change | Effect on numbers |
|---|---|---|---|
| 2026-11-28 | c45b366 | Created — feat(ml): add runtime eyes-open/closed prediction with SHAP explanations | S060 R01 p(EC) 0.187, R02 0.914 |

---

## scripts/train_sanity_model.py
**Purpose:** train and validate the model; write lgbm_eyes.joblib, metrics.json, epoch_features.csv.
**Algorithm:** S001–S050 R01 (0) / R02 (1), frontal8, all epochs passing rejection (parallel workers) → leak guards → GroupKFold(5) by subject,
same folds for LightGBM and LR → per-epoch acc/AUC, per-recording acc, paired within-subject acc from out-of-fold p → permutation test
(labels shuffled within each subject, full CV per shuffle, 1000×, ~4 min on 14 workers) → final models on all data → SHAP top-10 → gate (ADR-013), exit 1 on FAIL.
**Why grouped CV:** epochs of one subject are correlated; mixing them across folds would inflate accuracy.
**Why within-subject permutation:** keeps each subject's label balance, so the null includes subject effects.
**Parameters:** `--workers`, `--permutations` (default 1000; p cannot go below 1/(n+1)).

**Change history:**
| Date | Commit | Change | Effect on numbers |
|---|---|---|---|
| 2026-11-28 | 9b3f8c6 | Created — feat(scripts): add subject-grouped CV training for eyes-open/closed model | LGBM acc 0.661, AUC 0.719, paired 0.886, p 0.001 |

---

## models/lgbm_eyes.joblib · models/metrics.json · models/epoch_features.csv
joblib = {lgbm, lr, feature_names, preset, train_subjects, lgbm_params, lr_max_iter, versions, build_date}; no explainer.
metrics.json = original_gate (0.80, FAIL, replaced), folds, summary, permutation, shap, gate. epoch_features.csv = 2206 training rows. `cv_extra` (confusion matrix, calibration) is added by scripts/report_classification.py.

**Change history:**
| Date | Commit | Change | Effect on numbers |
|---|---|---|---|
| 2026-11-28 | 1f73e00 | Created — data(models): add LightGBM eyes model, epoch features and CV metrics | see DEVLOG 2026-11-28 09:10 |
| 2026-11-28 | 857aeec | data(models): add confusion matrices, calibration and log-loss to CV and holdout metrics (metrics.json) | — |
| 2026-11-29 | 9d12c66 | data(models): add train-vs-CV fit gap to metrics.json (metrics.json) | cv_extra.fit_gap added; all other values identical |

---

## tests/test_ml_sanity.py
7 tests: EO sample p < 0.5; EC S060 R02 p > 0.5 (skips without raw data); SHAP shape + additivity (row sum + base = raw margin);
no shap object in the joblib; train subjects ⊆ S001–S050 and disjoint from held-out; empty table; missing column; log1p only on power columns.

**Change history:**
| Date | Commit | Change | Effect on numbers |
|---|---|---|---|
| 2026-11-28 | c6b114b | Created — test(ml): cover predictions on S060, SHAP additivity, empty input and leaks | suite 92 passed |

---

## scripts/evaluate_holdout.py
**Purpose:** external test on S061–S109 (never used by the reference or the model) with the saved model and reference — no refitting.
**Inputs → outputs:** 98 EDFs (R01/R02) → models/holdout.json (ML, scores, features, warnings, crashes, thresholds, CV summary for comparison)
+ models/holdout_features.csv (one row per recording with composites).
**Algorithm:** leak assert (holdout vs reference subjects used, S001–S050, model train_subjects, demo subjects) → parallel one-pass per recording
(load → clean → extract → score; any exception is recorded, not raised) → ML metrics as in P6 on holdout epochs; the permutation test
shuffles labels within subject against fixed predictions (no training here); subject-level bootstrap gives 95% CIs → score cells
EO/EO, EC/EC, EC/EO → PAF, retention, fallback, grouped warning counts → ADR-013 thresholds (information; FAIL exits 1).
**Why bootstrap by subject:** epochs within a subject are correlated; resampling epochs would make the CI too narrow.
**Connects to:** train_sanity_model (recording_accuracy, paired_accuracy), ml_sanity (load_model, shap_matrix), scoring.score; read by pages/4_Methodology (P7).

**Change history:**
| Date | Commit | Change | Effect on numbers |
|---|---|---|---|
| 2026-11-28 | 6e31d05 | Created — feat(scripts): add holdout evaluation of model, scores and features | holdout AUC 0.684, paired 0.833, p 0.001 |

---

## models/holdout.json · models/holdout_features.csv
holdout.json = subjects, n_recordings 98, crashes, n_epochs 2019, ml (LightGBM + LR: acc, AUC + CI, per-recording and paired accuracy, permutation), scores (EO/EO, EC/EC, EC/EO median + IQR + n_unscorable), features, warning_counts, thresholds, cv_reference, `extra` (confusion matrix + calibration from report_classification.py). holdout_features.csv = one row per recording: session features, QC and composites vs both references; read by scripts/sensitivity_analysis.py (89 scorable, 9 with 0 clean epochs).

**Change history:**
| Date | Commit | Change | Effect on numbers |
|---|---|---|---|
| 2026-11-28 | 4ded140 | Created — data(models): add holdout results for S061-S109 | see DEVLOG 2026-11-28 09:25 |
| 2026-11-28 | 857aeec | data(models): add confusion matrices, calibration and log-loss to CV and holdout metrics (holdout.json) | — |

---

## tests/test_holdout.py
3 tests: holdout set = S061–S109 and disjoint from reference/model/demo subjects; counts add up (98 = ok + crashes; scored + unscorable per cell);
every metric and CI in range, permutation p ≥ 1/(n+1).

**Change history:**
| Date | Commit | Change | Effect on numbers |
|---|---|---|---|
| 2026-11-28 | 7eb0aa3 | Created — test(holdout): verify holdout results are leak-free and consistent | suite 95 passed |

---

## scripts/report_classification.py
**Purpose:** report-only classification detail for the validation model: confusion matrices at 0.5 (per epoch and per recording),
precision/recall/specificity/F1/balanced accuracy, log-loss and Brier (+ chance baselines), 5-bin calibration, confusion-matrix figure.
**Inputs → outputs:** raw EDFs S001–S050 (re-extracted at full precision) + saved models + S061–S109 → metrics.json["cv_extra"],
holdout.json["extra"], docs/figures/confusion_matrix.png (2 × 2: CV/holdout × LightGBM/LR).
**Algorithm:** recompute out-of-fold predictions with train_sanity_model.cross_validate (same folds, same params) and assert they reproduce
the stored fold metrics → holdout per-epoch features via evaluate_holdout._one → metrics per model and dataset → figure.
**Why full precision:** the committed epoch_features.csv is rounded to 6 dp, which moves LightGBM split points (fold 1 accuracy 0.667 → 0.661).
**Connects to:** train_sanity_model, evaluate_holdout, ml_sanity.load_model; figure shown on the Methodology page (P7).
**Dependency:** matplotlib (pinned 3.11.2 in P8, ADR-001).
**Fit gap (P8):** `fit_gap()` refits the 5 CV fold models exactly as cross_validate does and reports in-fold (train) accuracy, AUC and log-loss next to the held-out fold, per fold and mean ± std → metrics.json `cv_extra.fit_gap`. LightGBM 0.979 vs 0.661 accuracy (gap +0.318); LR 0.728 vs 0.671 (+0.057). Asserts the out-of-fold values reproduce metrics.json.

**Change history:**
| Date | Commit | Change | Effect on numbers |
|---|---|---|---|
| 2026-11-28 | 78d4c05 | Created — feat(scripts): add confusion-matrix, calibration and log-loss report for the eyes model | none (report only) |
| 2026-11-29 | 4e2cc7c | feat(scripts): report in-fold vs out-of-fold fit gap for both models | none (report only) |

---

## docs/figures/confusion_matrix.png
2 × 2 confusion matrices (CV / holdout × LightGBM / LR, threshold 0.5, positive = eyes closed). Written by `python scripts/report_classification.py`; shown on the Methodology page and cited in methodology.md §7.3.

**Change history:**
| Date | Commit | Change | Effect on numbers |
|---|---|---|---|
| 2026-11-28 | 857aeec | data(models): add confusion matrices, calibration and log-loss to CV and holdout metrics | — |

---

## scripts/sensitivity_analysis.py
**Purpose:** report-only test of how much the composite depends on the dimension weights.
**Inputs → outputs:** models/holdout_features.csv (98 holdout recordings) + data/demo/*.fif (13 S051 sessions) → docs/sensitivity.md.
**Algorithm:** score each holdout recording once against its own condition's reference and once against the eyes-open reference, keeping the 4 dimension scores; assert the default weights reproduce the stored composites (tolerance 1e-3; max observed 2e-5). Re-run the S051 files through src.pipeline. Recombine dimensions with 6 weight sets via `scoring.composite_from` → per set: Spearman ρ vs default, max and median |Δcomposite|, gauge-band changes (40/70), median composite, EO-vs-EO-ref vs EC-vs-EO-ref median gap (holdout), flagged sessions (S051).
**Why recombine instead of re-running:** the dimensions do not depend on the weights, so 89 × 6 composites take seconds and use exactly the production combination rule.
**Weight sets (A/R/L/SQ):** default .30/.30/.25/.15, equal .25 each, att+.1/rel−.1, rel+.1/att−.1, load+.1/SQ−.1, no signal quality .35/.35/.30/0.
**Caveat:** report only; it never writes config.WEIGHTS. Recordings with 0 clean epochs are listed, not imputed. Runtime ~20 s.

**Change history:**
| Date | Commit | Change | Effect on numbers |
|---|---|---|---|
| 2026-11-29 | d190a01 | feat(scripts): add weight sensitivity analysis | — |

---

## docs/sensitivity.md
Output of `python scripts/sensitivity_analysis.py`. Headline: holdout ρ 0.934–0.982 for ±0.1 shifts, 0.808 without signal quality (median 84.9 → 86.0, so signal quality does not prop up the score); default mismatch gap +1.2; no S051 flag changes under any set.

**Change history:**
| Date | Commit | Change | Effect on numbers |
|---|---|---|---|
| 2026-11-29 | 974dc81 | data(docs): add weight sensitivity report | — |

---

## src/pipeline.py
**Purpose:** one recording end to end for every caller: `run(path, preset, condition, line_freq, progress)` → meta, qc, features,
per_epoch, score, spectrum, ml, timings_s; `save(result, subject_id, label, source)` → next session for that subject;
`seed_demo()` → re-scores the 13 committed demo files into S051.
**Algorithm:** check extension/condition → load (ValueError → PipelineError with the io_utils message listing missing channels) →
too-short check (< one 4 s epoch) → clean → extract + session_spectrum → score → validation check (frontal8 only) → timings.
**Why:** the UI must show exactly what the scripts and tests compute; no streamlit import keeps it testable.
**Connects to:** io_utils, preprocess, features, scoring, ml_sanity, db; used by pages/1_Upload.py, src/ui.ensure_seeded, tests.

**Change history:**
| Date | Commit | Change | Effect on numbers |
|---|---|---|---|
| 2026-11-28 | 4684f66 | Created — feat(pipeline): add shared run, save and demo seeding | sample 86.2 in 5.3 s; seeding = P5 composites |
| 2026-11-29 | 75e1c66 | fix(pipeline): MNE reader ValueErrors → friendly 'Could not read … as EEG' (BUG-004) | none |

---

## src/ui.py
**Purpose:** Streamlit-only helpers: page setup, `st.cache_resource` loaders (model, reference/metrics/holdout JSON), `ensure_seeded`
(re-seeds S051 if missing or pre-ADR-014), `guard` (any exception → st.error, details to the terminal log), labels, plotly charts
(gauge with red < 40 / amber 40–70 / green > 70, z bars, PSD + 1/f fit, SHAP bar). DB path = env BIOSCOPE_DB or config.DB_PATH.
**Light/dark:** no hard-coded text colours; semi-transparent bands; charts use theme="streamlit".

**Change history:**
| Date | Commit | Change | Effect on numbers |
|---|---|---|---|
| 2026-11-28 | da26d86 | Created — feat(ui): add shared UI helpers and offline Streamlit config | none |
| 2026-11-29 | aa2fab1 | fix(ui): shared typography in _layout (14/16/13 px), spectrum 380 px + decade ticks, friendly SHAP labels, 1200 px content cap, subject prefill/mismatch helpers | none |
| 2026-11-29 | b549e52 | fix(ui): gauge side margins 38 px so the 100 tick is not clipped (BUG-005) | none |

---

## app.py · pages/1_Upload.py · pages/2_Session.py · pages/3_Longitudinal.py · pages/4_Methodology.py
- **app.py:** st.navigation entrypoint (sidebar: Home, Upload, Session, Longitudinal, Methodology); home page: purpose, "typicality, not health — research prototype", PS3 + Team We2 / Mohankumar M, 3-step how-to, page links; seeds on first run.
- **1_Upload:** file / subject / preset / condition / line frequency, "Load sample (S060 eyes-open)", st.status steps with progress,
  friendly errors; upload bytes go to a temporary folder under data/ that is deleted right after processing.
- **2_Session:** named metrics (TBR rhythm vs classic, PAF + fallback share, high beta), composite ± confidence with the reference and n,
  4 gauges, feature z bars, explanations, warnings, PSD, validation (frontal8: ADR-013 wording + SHAP; muse4: frontal8-only note).
- **3_Longitudinal:** subject picker (S051 default), composite + EMA + posterior ±1 sd band + flags + ±2 SD baseline band,
  4 dimension mini-trends, delta table (dimensions + named metrics), DEMO_LABEL disclaimer.
- **4_Methodology:** live CV + holdout table (incl. original 80% gate FAIL + ADR-013), confusion-matrix figure, reference n per cell, methodology.md.

**Change history:**
| Date | Commit | Change | Effect on numbers |
|---|---|---|---|
| 2026-11-28 | acf41dc | Created — feat(ui): add upload page with stepwise pipeline and friendly errors (1_Upload.py) | none |
| 2026-11-28 | d909074 | Created — feat(ui): add session page with metrics, gauges, spectrum and SHAP (2_Session.py) | none |
| 2026-11-28 | 7683bca | Created — feat(ui): add longitudinal page with EMA, posterior band and deltas (3_Longitudinal.py) | none |
| 2026-11-28 | f11e716 | Created — feat(ui): add methodology page with CV and holdout metrics (4_Methodology.py) | none |
| 2026-11-28 | e2f4aad | Created — feat(ui): add home page with purpose, disclaimer and how-to (app.py) | none |
| 2026-11-29 | aa2fab1 | fix(ui): st.navigation (sidebar "Home"), upload subject prefill + mismatch warning, longitudinal charts via ui._layout, home wording (app.py, 1_Upload.py, 3_Longitudinal.py) | none |
| 2026-11-29 | 32ffe22 | fix(ui): friendly feature names in the methodology SHAP sentence (BUG-006) (4_Methodology.py) | none |
| 2026-11-29 | e047df6 | fix(ui): longitudinal baseline label moved into the chart subtitle (3_Longitudinal.py) | none |
| 2026-11-29 | 0ebbc14 | fix(ui): upload failure reason shown outside the collapsed status box (BUG-007) (1_Upload.py) | none |

---

## .streamlit/config.toml
Usage statistics off (offline), 200 MB upload limit, minimal toolbar; no forced theme (light and dark follow the system).

**Change history:**
| Date | Commit | Change | Effect on numbers |
|---|---|---|---|
| 2026-11-28 | da26d86 | feat(ui): add shared UI helpers and offline Streamlit config | — |

---

## tests/test_pipeline.py · tests/test_ui.py
8 pipeline tests (sample < 10 s, bad extension, missing channels listed, too short, 0 epochs not an error, save indexing + extras, demo
labels, seeding = P5 composites); 6 AppTest tests (first-run seeding, sample upload, muse4 missing-channel error, Session, Longitudinal, Methodology).

**Change history:**
| Date | Commit | Change | Effect on numbers |
|---|---|---|---|
| 2026-11-28 | 4684f66 | Created — feat(pipeline): add shared run, save and demo seeding (test_pipeline.py) | suite 111 passed |
| 2026-11-28 | b3c6821 | Created — test(ui): render every page headless with AppTest (test_ui.py) | suite 111 passed |
| 2026-11-29 | aa2fab1 | fix(ui): subject check and chart typography tests (test_ui.py) | suite 117 passed |
| 2026-11-29 | 75e1c66, b549e52, 32ffe22, 0ebbc14 | fix: regression tests for BUG-004…007 | suite 122 passed |

---

## docs/screenshots/ (7 files)
Light-mode app screenshots at 1440 x 900 for the README and the submission: `01_home.png`, `02_upload.png`, `03_session.png`, `03b_session_gauges.png`, `04_session_spectrum.png`, `05_longitudinal.png`, `06_methodology.png`. Captured with Playwright (scratch environment outside the repo, not a dependency) from a fresh temp database after loading the S060 sample (composite 86.2).

**Change history:**
| Date | Commit | Change | Effect on numbers |
|---|---|---|---|
| 2026-11-29 | ac3f820 | docs: add app screenshots | none |

---

## docs/FILE_GUIDE.md
This file: one section per committed file. Change-history tables are rebuilt from `git log --follow` (P8); hand-written effect-on-numbers notes are kept by commit hash. A commit that edits this file appears in its own table from the next rebuild.

**Change history:**
| Date | Commit | Change | Effect on numbers |
|---|---|---|---|
| 2026-11-27 | 487c1ea | docs: scaffold project docs with ADR-001 stack and ADR-002 data split | none |
| 2026-11-27 | f0cb096 | docs: add io_utils file guide, review and devlog entries | none |
| 2026-11-27 | 5cb0403 | docs: record preprocess audit, ADR-004 to ADR-006 and P2 review | none |
| 2026-11-27 | 499c293 | docs: record feature tunes, ADR-007 to ADR-009 and P3 review | none |
| 2026-11-27 | c76cd41 | docs: record ADR-010, reference results and P4a reviews | none |
| 2026-11-27 | c74ac45 | docs: scoring file guide, S060 breakdown and P4 review | none |
| 2026-11-27 | 7d4ef1d | docs: P5 longitudinal demo, S051 screening, ADR-012 addendum and reviews | none |
| 2026-11-28 | 618efe7 | docs: P6 validation results, ADR-013 gate replacement, reviews and judge questions | none |
| 2026-11-28 | e0f450b | docs: P6b holdout results, reviews and generalisation answer | none |
| 2026-11-28 | 78831cb | docs: confusion matrix, calibration finding and judge answer | none |
| 2026-11-28 | aae07fb | docs: P7 UI file guide, ADR-014, devlog, reviews and judge questions | none |
| 2026-11-29 | 809f9e8 | docs: complete file guide with per-file change history | none |

---

## docs/DEVLOG.md
Chronological journal: features, tuning, bugs (BUG-###), retros, each with before → after numbers.

**Change history:**
| Date | Commit | Change | Effect on numbers |
|---|---|---|---|
| 2026-11-27 | 487c1ea | docs: scaffold project docs with ADR-001 stack and ADR-002 data split | none |
| 2026-11-27 | 0fd8742 | fix(docs): make pre-commit trailer guard abort and avoid false match | see DEVLOG |
| 2026-11-27 | f0cb096 | docs: add io_utils file guide, review and devlog entries | none |
| 2026-11-27 | 5cb0403 | docs: record preprocess audit, ADR-004 to ADR-006 and P2 review | none |
| 2026-11-27 | 499c293 | docs: record feature tunes, ADR-007 to ADR-009 and P3 review | none |
| 2026-11-27 | c76cd41 | docs: record ADR-010, reference results and P4a reviews | none |
| 2026-11-27 | 35511fb | tune(reference): extend percentile z linearly outside the reference range | see DEVLOG |
| 2026-11-27 | db70e0b | tune(reference): require at least 6 kept epochs for reference inclusion | see DEVLOG |
| 2026-11-27 | c74ac45 | docs: scoring file guide, S060 breakdown and P4 review | none |
| 2026-11-27 | 2dfdd84 | docs: explain EO/EC typicality contrast and reference width check | none |
| 2026-11-27 | 0b520a8 | fix(preprocess): stop boundary marks rejecting epochs inside a segment | see DEVLOG |
| 2026-11-27 | 7d4ef1d | docs: P5 longitudinal demo, S051 screening, ADR-012 addendum and reviews | none |
| 2026-11-28 | 3d4225d | docs: record S051 eyes-closed probe as below the shift threshold | none |
| 2026-11-28 | 618efe7 | docs: P6 validation results, ADR-013 gate replacement, reviews and judge questions | none |
| 2026-11-28 | e0f450b | docs: P6b holdout results, reviews and generalisation answer | none |
| 2026-11-28 | 78831cb | docs: confusion matrix, calibration finding and judge answer | none |
| 2026-11-28 | aae07fb | docs: P7 UI file guide, ADR-014, devlog, reviews and judge questions | none |
| 2026-11-29 | cb34b53 | docs: record model fit gap in devlog and judge Q&A | none |

---

## docs/DECISIONS.md
ADR-lite records ADR-001…014: context, options, decision, consequence. Every design choice and contract change.

**Change history:**
| Date | Commit | Change | Effect on numbers |
|---|---|---|---|
| 2026-11-27 | 487c1ea | docs: scaffold project docs with ADR-001 stack and ADR-002 data split | none |
| 2026-11-27 | 5cb0403 | docs: record preprocess audit, ADR-004 to ADR-006 and P2 review | none |
| 2026-11-27 | 499c293 | docs: record feature tunes, ADR-007 to ADR-009 and P3 review | none |
| 2026-11-27 | c76cd41 | docs: record ADR-010, reference results and P4a reviews | none |
| 2026-11-27 | 35511fb | tune(reference): extend percentile z linearly outside the reference range | see DEVLOG |
| 2026-11-27 | a7c07a5 | docs: record reference coverage limit and ADR-010 inclusion rule | none |
| 2026-11-27 | b825445 | feat(scoring): add typicality score with dimensions, confidence and explanations | — |
| 2026-11-27 | 6ebb2ae | feat(preprocess): epoch within concatenation boundaries | — |
| 2026-11-27 | 7d4ef1d | docs: P5 longitudinal demo, S051 screening, ADR-012 addendum and reviews | none |
| 2026-11-28 | 618efe7 | docs: P6 validation results, ADR-013 gate replacement, reviews and judge questions | none |
| 2026-11-28 | aae07fb | docs: P7 UI file guide, ADR-014, devlog, reviews and judge questions | none |
| 2026-11-29 | bf92373 | chore(deps): pin matplotlib 3.11.2 for the confusion-matrix report | none |

---

## docs/REVIEWS.md
Adversarial file reviews and phase PR reviews: what was tried to break, numbers checked, issues found and fixed.

**Change history:**
| Date | Commit | Change | Effect on numbers |
|---|---|---|---|
| 2026-11-27 | 487c1ea | docs: scaffold project docs with ADR-001 stack and ADR-002 data split | none |
| 2026-11-27 | 0fd8742 | fix(docs): make pre-commit trailer guard abort and avoid false match | see DEVLOG |
| 2026-11-27 | f0cb096 | docs: add io_utils file guide, review and devlog entries | none |
| 2026-11-27 | 5cb0403 | docs: record preprocess audit, ADR-004 to ADR-006 and P2 review | none |
| 2026-11-27 | 499c293 | docs: record feature tunes, ADR-007 to ADR-009 and P3 review | none |
| 2026-11-27 | c76cd41 | docs: record ADR-010, reference results and P4a reviews | none |
| 2026-11-27 | c74ac45 | docs: scoring file guide, S060 breakdown and P4 review | none |
| 2026-11-27 | 7d4ef1d | docs: P5 longitudinal demo, S051 screening, ADR-012 addendum and reviews | none |
| 2026-11-28 | 618efe7 | docs: P6 validation results, ADR-013 gate replacement, reviews and judge questions | none |
| 2026-11-28 | e0f450b | docs: P6b holdout results, reviews and generalisation answer | none |
| 2026-11-28 | 78831cb | docs: confusion matrix, calibration finding and judge answer | none |
| 2026-11-28 | aae07fb | docs: P7 UI file guide, ADR-014, devlog, reviews and judge questions | none |

---

## docs/PROJECT_GUIDE.md
The owner's learning guide: problem, EEG basics, one recording end to end with real numbers, each file's role, how the algorithm evolved, current results, limitations, glossary.

**Change history:**
| Date | Commit | Change | Effect on numbers |
|---|---|---|---|
| 2026-11-27 | 487c1ea | docs: scaffold project docs with ADR-001 stack and ADR-002 data split | none |
| 2026-11-27 | f0cb096 | docs: add io_utils file guide, review and devlog entries | none |
| 2026-11-27 | 5cb0403 | docs: record preprocess audit, ADR-004 to ADR-006 and P2 review | none |
| 2026-11-27 | 499c293 | docs: record feature tunes, ADR-007 to ADR-009 and P3 review | none |
| 2026-11-27 | c76cd41 | docs: record ADR-010, reference results and P4a reviews | none |
| 2026-11-27 | c74ac45 | docs: scoring file guide, S060 breakdown and P4 review | none |
| 2026-11-27 | 7d4ef1d | docs: P5 longitudinal demo, S051 screening, ADR-012 addendum and reviews | none |
| 2026-11-28 | 618efe7 | docs: P6 validation results, ADR-013 gate replacement, reviews and judge questions | none |
| 2026-11-28 | e0f450b | docs: P6b holdout results, reviews and generalisation answer | none |
| 2026-11-28 | aae07fb | docs: P7 UI file guide, ADR-014, devlog, reviews and judge questions | none |

---

## docs/JUDGE_QA.md
40 likely judge questions with short answers backed by our own numbers (science, methodology, limitations, ML, validation, weights & sensitivity, product).

**Change history:**
| Date | Commit | Change | Effect on numbers |
|---|---|---|---|
| 2026-11-27 | 487c1ea | docs: scaffold project docs with ADR-001 stack and ADR-002 data split | none |
| 2026-11-27 | f0cb096 | docs: add io_utils file guide, review and devlog entries | none |
| 2026-11-27 | 5cb0403 | docs: record preprocess audit, ADR-004 to ADR-006 and P2 review | none |
| 2026-11-27 | 499c293 | docs: record feature tunes, ADR-007 to ADR-009 and P3 review | none |
| 2026-11-27 | c76cd41 | docs: record ADR-010, reference results and P4a reviews | none |
| 2026-11-27 | c74ac45 | docs: scoring file guide, S060 breakdown and P4 review | none |
| 2026-11-27 | 2dfdd84 | docs: explain EO/EC typicality contrast and reference width check | none |
| 2026-11-27 | 7d4ef1d | docs: P5 longitudinal demo, S051 screening, ADR-012 addendum and reviews | none |
| 2026-11-28 | 618efe7 | docs: P6 validation results, ADR-013 gate replacement, reviews and judge questions | none |
| 2026-11-28 | e0f450b | docs: P6b holdout results, reviews and generalisation answer | none |
| 2026-11-28 | 78831cb | docs: confusion matrix, calibration finding and judge answer | none |
| 2026-11-28 | aae07fb | docs: P7 UI file guide, ADR-014, devlog, reviews and judge questions | none |
| 2026-11-29 | 30fb888 | docs: extend judge Q&A with sensitivity and holdout answers | none |
| 2026-11-29 | cb34b53 | docs: record model fit gap in devlog and judge Q&A (40 questions) | none |
