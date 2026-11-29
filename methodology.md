# BioScope EEG — Methodology

Zenix Bio Hackathon 01 · Round 2 · **Problem Statement 3** · Team We2 · Mohankumar M

This document explains every number BioScope produces and where it comes from. Validation numbers are read from the committed
artefacts — `models/reference.json`, `models/metrics.json`, `models/holdout.json` and `docs/sensitivity.md` — and each section
names the artefact and the command that produced it. Design decisions are numbered ADRs in `docs/DECISIONS.md`.

**What the score IS:** a 0–100 measure of how *typical* a resting frontal-EEG recording is, compared with a condition-matched reference
built from public data, decomposed into dimensions, features and z-scores.
**What it IS NOT:** a health, diagnostic, attention-ability or cognitive-performance score. It is a research prototype, not a medical device.

---

## 1. Data

| Set | Subjects | Runs | Used for |
|---|---|---|---|
| Reference | S001–S050 | R01 eyes open, R02 eyes closed (~60 s each) | `reference.json`, ML training and cross-validation |
| Sample / test subject | S060 | R01–R14 | `data/sample/`, tests (ADR-002) |
| Longitudinal demo | S051 | R01 + T0 rest blocks of R03–R14 | 13 demo sessions (ADR-012 addendum) |
| External holdout | S061–S109 (49) | R01 + R02 | `holdout.json` (P6b) — never used to build or tune anything |

Source: PhysioNet EEG Motor Movement/Imagery Dataset v1.0.0 (ODC-By licence). 64 channels, 160 Hz, EDF, recorded in the US
(60 Hz mains). Channel labels carry trailing dots and odd case (`Fp1.`, `Af3.`); `io_utils.load_eeg` normalises them.
`build_reference.py` asserts that the demo, longitudinal and holdout subjects are absent from the reference.

### Channel presets
| Preset | Channels | FAA left / right |
|---|---|---|
| `frontal8` | Fp1 Fp2 AF3 AF4 F3 F4 F7 F8 | Fp1 AF3 F3 F7 / Fp2 AF4 F4 F8 |
| `muse4` | AF7 AF8 TP7 TP8 | AF7 TP7 / AF8 TP8 — a Muse-like approximation (a real Muse uses TP9/TP10) |

## 2. Preprocessing (`src/preprocess.py`)

1. Pick the preset channels, average reference.
2. Band-pass 1–45 Hz (FIR, zero-phase). A notch at `line_freq` is applied only if it is below 45 Hz; at 50 or 60 Hz the band-pass already removes it.
   `line_freq` is a parameter, never hard-coded (60 Hz for this dataset; Indian recordings use 50 Hz).
3. ICA (`fastica`, n_channels − 1 components, `random_state=42`). There is no EOG channel, so frontal channels act as EOG proxies
   (frontal8: Fp1/Fp2; muse4: AF7/AF8). Components whose |correlation| with a proxy is ≥ 0.7 are removed, strongest first, capped at 2 (frontal8)
   or 1 (muse4). *Why correlation and not MNE's default z ≥ 3:* with 7 components the largest attainable z is √6 ≈ 2.45, so z ≥ 3 can never fire
   (ADR-005, ADR-006). If ICA fails, processing continues without it and a warning is shown.
4. Epochs: 4 s windows, 50% overlap. Epochs never cross a join between concatenated rest blocks (ADR-012).
5. Reject any epoch whose peak-to-peak amplitude exceeds **200 µV** on any channel (ADR-005; 150 µV rejected too much clean eyes-closed data).
6. Fewer than 6 clean epochs, or less than 50% retained, still produces a score but with a warning and lower confidence.
   Zero clean epochs produces no score.

## 3. Features (`src/features.py`)

Welch PSD per epoch (2 s segments → 0.5 Hz bins, 3 overlapping segments per 4 s epoch; ADR-003), averaged over clean epochs, 1–40 Hz.
FOOOF (`fooof` 1.1.0, fixed aperiodic mode, peak width 1–8 Hz, ≤ 6 peaks, min height 0.1) splits each channel's spectrum into a
1/f "aperiodic" background and rhythmic peaks.

| Feature | Definition | Why |
|---|---|---|
| `ap_exponent`, `ap_offset` | Slope and offset of the 1/f background | Background activity; changes with arousal and age |
| `fooof_r2` | FOOOF goodness of fit | Fit quality; a channel with r² < 0.5 is dropped with a warning |
| `paf` | Centre of the strongest FOOOF peak in 8–13 Hz; session value = median over channels with a peak. Fallback: spectral centre of gravity 7–13 Hz | **Named metric.** 8–13 Hz, not 7–14, so frontal theta is not mistaken for alpha (ADR-009) |
| `{band}_abs` | ∫ PSD over the band (µV²) | Classic band power, shown for comparison |
| `{band}_exc` | ∫ max(PSD − 1/f fit, 0) over the band (µV²) | Rhythm power *above* the background (ADR-008) |
| `{band}_osc` | mean(PSD / 1/f fit) over the band | Display and ML only; not robust to slope changes (ADR-008) |
| `tbr_classic` | theta_abs / beta_abs | **Named metric**, the version most papers report |
| `tbr_osc` | theta_exc / beta_exc | **Named metric used in the score.** NaN with a warning when beta_exc < 5% of beta_abs (no beta rhythm above background) |
| `hibeta_exc`, `hibeta_abs` | Excess / classic power in 20–30 Hz | **Named metric** (high beta) |
| `faa` | ln(mean right alpha_abs) − ln(mean left alpha_abs) | Frontal alpha asymmetry |
| `samp_entropy` | `antropy.sample_entropy`, mean over epochs | Signal complexity (ML only) |

Bands: theta 4–8, alpha 8–13, beta 13–30, high beta 20–30 Hz. Session value = median across channels.
*Why rhythm power above 1/f:* classic band power mixes the background and the rhythm, so a change in the background slope looks like a rhythm change.
In our synthetic test, a pure slope change moved classic TBR by |Δlog| 0.16–0.58 but `tbr_osc` by only 0.01–0.03 (ADR-008; `tests/test_features.py`).

## 4. Reference (`scripts/build_reference.py` → `models/reference.json`)

For each **preset × condition** cell, the session features of every reference recording with ≥ 6 clean epochs are summarised as
mean, std, n, skew, min and max (and the sorted values for rank-based z). Cells are never mixed.

| Cell | Recordings included (of 50) |
|---|---|
| frontal8 eyes open | 40 |
| frontal8 eyes closed | 42 |
| muse4 eyes open | 44 |
| muse4 eyes closed | 47 |

Transforms (ADR-010): ln(1+x) for `tbr_osc`, `alpha_exc` and `hibeta_exc` (they can be 0); ln for `tbr_classic`.
If |skew| > 1 after transforming, z comes from the rank instead: z = Φ⁻¹(rank/(n+1)), linear past the reference range, capped at |z| = 4.
`src/reference.to_z` is the only z implementation.

**Sanity checks (passed):**
- Eyes-open PAF mean is 9.69 Hz (frontal8) and 10.42 Hz (muse4), inside the expected 9–11 Hz.
- Eyes-closed alpha excess is above eyes open: ln(1+x) means 1.29 vs 0.70 (frontal8) and 2.85 vs 1.61 (muse4).

## 5. Score (`src/scoring.py`)

```
z_f   = (transform(x_f) − μ_ref) / σ_ref            (or rank-based z, see §4)
s_f   = clip(100 − 15·|z_f|, 0, 100)                 1 SD from typical costs 15 points
```

| Dimension | Features | Weight |
|---|---|---|
| Attention | `tbr_osc`, `paf` | 0.30 |
| Relaxation | `alpha_exc`, `faa` | 0.30 |
| Arousal/Load | `hibeta_exc`, `ap_exponent` | 0.25 |
| Signal quality | `retained_frac`, `fooof_r2` (direct, not z-scored) | 0.15 |

```
dimension      = mean of its available feature scores   (tbr_osc NaN → Attention from paf alone + warning)
r2n            = clip((fooof_r2 − 0.8) / 0.2, 0, 1)
signal_quality = 100 · (0.5·retained_frac + 0.5·r2n)
composite      = Σ w·dimension / Σ w over dimensions that could be scored   (ADR-011; scoring.composite_from)
confidence     = 0.5·retained_frac + 0.3·r2n + 0.2·min(duration_s / 60, 1)
```

The weights are a design choice; §8 tests how much they matter. Every score also returns the per-feature z and s, the three named
metrics (both TBRs, PAF with its fallback share, high beta), plain-language explanations for |z| ≥ the configured threshold, and every warning.
Uploads are scored against the reference of the condition the user selects; the UI always states which reference was used.

## 6. Longitudinal tracking (`src/longitudinal.py`)

- **Baseline:** mean and sample std of the first 3 sessions, std floored at 2.0 (avoids flags caused by a tiny std).
- **EMA:** α = 0.3.
- **Bayesian Gaussian update:** prior N(first score, 15²); each session has observation sd = 5 + 15·(1 − confidence), so low-confidence
  sessions move the estimate less. post_var = 1/(1/prior_var + 1/obs_var); post_mean = post_var·(prior_mean/prior_var + obs/obs_var); the posterior
  becomes the next prior.
- **Flag:** a session after the baseline window is flagged if |score − baseline mean| / baseline std > 2.
- Per-dimension and named-metric deltas versus baseline are shown.

**Demo (S051):** session 1 = R01 eyes-open rest; sessions 2–13 = the T0 rest blocks of R03–R14, concatenated per run. These are
*sequential rest blocks from a single visit — they demonstrate tracker mechanics, not multi-day change.* Default composites:
87.0, 83.5, 82.1, 85.1, 85.6, 86.6, 82.8, 84.8, 85.9, 85.4, 82.6, 79.8, 84.8 (`docs/sensitivity.md`). Baseline 84.2 ± 2.53; no session is
flagged (largest deviation, session 12, is 1.74 SD).

## 7. Validation

Two separate questions:
1. Do the features carry real physiological information? → an eyes-open vs eyes-closed classifier (§7.1–7.4). **It never feeds the score.**
2. Does the score behave sensibly on people it has never seen? → the external holdout (§7.5) and the weight sensitivity analysis (§8).

### 7.1 Model and cross-validation (`scripts/train_sanity_model.py` → `models/metrics.json`)
- 17 per-epoch features (all band `abs`/`osc`/`exc`, both TBRs, PAF, FAA, sample entropy) from frontal8 R01 (label 0) and R02 (label 1).
- 2206 epochs from 49 reference subjects (1023 eyes open, 1183 eyes closed; S009 had no clean epochs).
- LightGBM (200 trees, learning rate 0.05, 15 leaves, seed 42) and a Logistic Regression baseline, **GroupKFold(5) by subject**: no person
  appears in both training and test folds.

| Metric (mean ± std over 5 folds) | LightGBM | Logistic Regression |
|---|---|---|
| Per-epoch accuracy | 0.661 ± 0.033 | 0.671 ± 0.052 |
| Per-epoch ROC-AUC | 0.719 ± 0.038 | 0.740 ± 0.056 |
| Per-recording accuracy (mean p > 0.5) | 0.697 ± 0.107 | 0.705 ± 0.123 |
| Paired within-subject accuracy (p(R02) > p(R01)), 44 subjects | 0.886 | 0.886 |
| Label-permutation test, 1000 shuffles: null AUC mean / max | 0.501 / 0.561, p = 0.001 | 0.507 / 0.551, p = 0.001 |

p = 0.001 is the smallest value 1000 permutations can give (1/1001): no shuffle came close to the observed AUC.

**Fit gap** (`metrics.json` `cv_extra.fit_gap`): LightGBM reaches 0.979 accuracy on its own training folds versus 0.661 on held-out
subjects — it memorises training epochs, which is the source of its overconfident probabilities (§7.3) — while Logistic Regression
scores 0.728 versus 0.671; every number reported in this document is out-of-fold or holdout, never in-fold.

### 7.2 The original gate failed, and what replaced it (ADR-013)
The plan set a gate **before any evidence**: LightGBM CV accuracy ≥ 80%. The result was **0.661 ± 0.033 — the gate failed**, and it is
reported as failed in `metrics.json` (`original_gate.passed = false`).
Telling one person's eyes-open epoch from another person's eyes-closed epoch using frontal channels only is hard: eyes-closed alpha is strongest
over the back of the head, and people differ more from each other than between their own two conditions. The paired within-subject accuracy
(0.886) shows the features do track the condition *within* a person.
ADR-013 replaced the gate *after seeing this result* — we say so openly. New gate, all three required:

| Check | Threshold | Value | Pass |
|---|---|---|---|
| Permutation p | < 0.01 | 0.001 | ✓ |
| Per-epoch ROC-AUC | > 0.65 | 0.719 | ✓ |
| Paired within-subject accuracy | ≥ 0.75 | 0.886 | ✓ |

Because the replacement came after the result, we also tested it on data nobody had touched (§7.5).

### 7.3 Confusion matrix and calibration (`scripts/report_classification.py`; figure `docs/figures/confusion_matrix.png`)
Positive class = eyes closed, threshold 0.5, LightGBM.

| | Cross-validation, per epoch (n = 2206) | CV, per recording (n = 93) | Holdout, per epoch (n = 2019) | Holdout, per recording (n = 89) |
|---|---|---|---|---|
| TN / FP | 650 / 373 | 30 / 14 | 579 / 317 | 28 / 14 |
| FN / TP | 374 / 809 | 14 / 35 | 409 / 714 | 15 / 32 |
| Accuracy | 0.661 | 0.699 | 0.640 | 0.674 |
| Balanced accuracy | 0.660 | 0.698 | 0.641 | 0.674 |

**Calibration — the probabilities are overconfident.** On the holdout, epochs with p in 0.8–1.0 (mean p 0.917) were eyes-closed only 76% of the time;
epochs with p in 0.0–0.2 (mean p 0.069) were eyes-closed 39% of the time. Holdout log-loss 0.837 is worse than the 0.687 of always predicting the
base rate, and the Brier score is 0.260 versus 0.25 for chance. The ranking (AUC) is real; the probability values are not to be read literally.
The UI therefore shows the model as a pipeline check with its accuracy stated, not as a verdict.

### 7.4 SHAP
`TreeExplainer` is built at runtime (never pickled). Mean |SHAP| ranks high-beta absolute power, sample entropy and alpha oscillatory
power as the top 3 in CV, and the same 3 on the holdout. Alpha excess ranks 9th: the frontal montage carries little alpha, consistent with §7.2.

### 7.5 External holdout: 49 unseen subjects (`scripts/evaluate_holdout.py` → `models/holdout.json`)
S061–S109, R01 + R02, frontal8, saved model and reference, **no refitting**. 98 recordings, 0 crashes.
**9 recordings are unscorable** — every one of their 29 epochs exceeded 200 µV peak-to-peak, leaving 0 clean epochs (7 eyes open, 2 eyes
closed: S061, S084 ×2, S090, S095 ×2, S096, S097, S099). They have no score and no ML prediction; they are reported, not imputed.
That leaves **89 scored recordings** (42 eyes open, 47 eyes closed) and 2019 clean epochs.

| ML on the holdout | LightGBM | Logistic Regression |
|---|---|---|
| Per-epoch accuracy | 0.640 | 0.654 |
| ROC-AUC (subject-bootstrap 95% CI) | 0.684 (0.626–0.744) | 0.711 (0.648–0.780) |
| Per-recording accuracy | 0.674 | 0.629 |
| Paired accuracy, 42 subjects (95% CI) | 0.833 (0.707–0.933) | 0.833 (0.718–0.932) |
| Permutation p (1000) | 0.001 | 0.001 |

All three ADR-013 checks also pass on the holdout. Holdout numbers sit slightly below CV, as expected for unseen people.

| Score on the holdout | n | Median composite (IQR) |
|---|---|---|
| Eyes open vs eyes-open reference | 42 | 84.9 (79.0–87.7) |
| Eyes closed vs eyes-closed reference | 47 | 85.1 (82.1–89.5) |
| Eyes closed vs eyes-open reference (wrong condition) | 47 | 83.6 (81.1–87.3) |

Feature sanity on unseen people: PAF 9.97 ± 1.09 Hz eyes open, 10.00 ± 0.84 Hz eyes closed. Median retention 79% eyes open and
93% eyes closed. The PAF fallback was used in 52% of eyes-open and 21% of eyes-closed recordings (frontal alpha peaks are often absent with eyes open).

## 8. Weight sensitivity (`scripts/sensitivity_analysis.py` → `docs/sensitivity.md`)

The dimension weights are a design choice, so we re-ran the 89 scorable holdout recordings and the 13 S051 sessions under six weight sets.
Dimensions were computed once and recombined with the production rule (`scoring.composite_from`). **This is a report only: no weights
were changed or chosen because of it.**

| Weight set (A / R / L / SQ) | Holdout ρ vs default | Holdout max \|Δ\| | Gauge-band changes | Holdout median | S051 ρ | S051 flags |
|---|---|---|---|---|---|---|
| default .30/.30/.25/.15 | 1.000 | 0.00 | 0/89 | 84.9 | 1.000 | none |
| equal .25 each | 0.980 | 8.04 | 3/89 | 84.9 | 0.912 | none |
| att+.1/rel−.1 .40/.20/.25/.15 | 0.982 | 2.64 | 2/89 | 85.6 | 0.951 | none |
| rel+.1/att−.1 .20/.40/.25/.15 | 0.981 | 2.64 | 0/89 | 84.7 | 0.923 | none |
| load+.1/SQ−.1 .30/.30/.35/.05 | 0.934 | 6.44 | 3/89 | 85.7 | 0.989 | none |
| no signal quality .35/.35/.30/0 | 0.808 | 10.96 | 4/89 | 86.0 | 0.973 | none |

- **Rankings are stable** under ±0.1 shifts (ρ ≥ 0.93 on the holdout) and no S051 flag changes under any set.
- **Signal quality does not prop up the score.** Removing it raises the holdout median from 84.9 to 86.0. It mainly lowers recordings with
  poor retention or fit, which is why it changes the ranking most (ρ 0.808, max change 10.96 points).
- **Condition-mismatch gap:** median eyes-open-vs-eyes-open-reference minus median eyes-closed-vs-eyes-open-reference is +1.2 points with the
  default weights and +0.1 to +0.7 under the others. Reported for information only; it was not used to pick weights. It confirms the
  limitation below: the composite is not a condition detector.

## 9. Limitations

- **The composite separates conditions weakly.** Scoring eyes-closed recordings against the eyes-open reference lowers the holdout median only
  from 84.9 to 83.6 (§7.5). On S060 the eyes-open/eyes-closed difference is 0.5–2.2 points (P4 DEVLOG). The difference is carried by alpha
  (z 3.3–4.1 on S060) and is diluted by averaging with near-typical features.
- **Typicality is not condition detection.** S060's eyes-open run scores 88.9 against the eyes-closed reference and 86.3 against the eyes-open
  reference (frontal8, original EDF; the float32 sample file gives 86.2). The eyes-open reference is also wider for 4 of 7 features, so eyes-open
  deviations cost fewer points.
- **Frontal alpha with eyes open is often absent.** In S001–S010, 74% of frontal channels had no FOOOF alpha peak with eyes open versus 23% with
  eyes closed; on the holdout the PAF fallback was used in 52% of eyes-open recordings. The UI shows the fallback share beside PAF.
- **The eyes-open frontal reference is the thinnest:** 40 of 50 recordings (blink-heavy recordings fail the ≥ 6-epoch rule), and
  the excluded people may be systematically blinkier (ADR-010). On the holdout, 9 of 98 recordings had no clean epochs at all.
- **The ML model is a pipeline check, not a product feature.** It missed its original 80% gate (0.661), its probabilities are overconfident (§7.3),
  and it reads most S051 eyes-open sessions as eyes closed. It never feeds the score.
- **Between-task rest is noisier than true rest.** S060's rest blocks inside the motor runs were 1.5–2× the amplitude of its rest run; only 0–5 of
  15 epochs survived. The confidence score caught it, and we used S051 for the longitudinal demo instead of loosening the threshold.
- **The longitudinal demo is one visit** (13 sequential rest blocks). It demonstrates the tracker, not change over days.
- **muse4 is an approximation** of a Muse headset (TP7/TP8 instead of TP9/TP10) with a 3-component ICA.
- **One public dataset**, adults recorded at 160 Hz on a research cap. Consumer headsets, other ages and other sites may differ.
- **The weights are a design choice.** §8 shows rankings are stable to ±0.1 changes, but no external outcome validates them.
- **Research prototype, not a diagnostic device.**
