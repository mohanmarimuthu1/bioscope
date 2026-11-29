# BioScope EEG

**Zenix Bio Hackathon 01 — Round 2 · Problem Statement 3**
**Team We2** · Mohankumar M (sole member)

A point-in-time brain-activity score from 4- or 8-channel frontal EEG, with longitudinal tracking.
BioScope turns a resting EEG recording into one 0–100 **typicality score** that decomposes into dimensions, features and z-scores against a
condition-matched reference built from public data. It reports the three named metrics — **Theta/Beta Ratio, Peak Alpha Frequency and
High Beta** — with a confidence value and plain-language explanations, and tracks a person's scores over sessions.

> Research prototype, not a diagnostic device. The score measures how typical a recording is compared with 40–47 adults from one
> public dataset. It is not a measure of health, attention ability or cognition.

---

## What it does

| Judge requirement | Where |
|---|---|
| Accepts 4-ch or 8-ch frontal EEG | Upload page: `frontal8` (Fp1 Fp2 AF3 AF4 F3 F4 F7 F8) or `muse4` (AF7 AF8 TP7 TP8), `.edf` / `.fif` |
| Theta/Beta Ratio, Peak Alpha Frequency, High Beta | Session page, "Named metrics": rhythm-above-1/f values with classic values beside them |
| One 0–100 score with breakdown, confidence, explanation | Session page: composite → 4 dimensions → feature z-scores → spectrum |
| Longitudinal view: baseline, trend, flagged changes | Longitudinal page: baseline band, EMA, Bayesian posterior, shift flags, deltas |
| Methodology traceable to the signal or a source | Methodology page + [methodology.md](methodology.md) |

**Pipeline:** load and normalise channel labels → average reference, 1–45 Hz band-pass, ICA blink removal (frontal channels as EOG proxies),
4 s epochs, 200 µV rejection → Welch PSD + FOOOF (1/f background vs rhythm) → features → z against the reference for the same preset and
condition → score → SQLite.

**Key results** (details and sources in [methodology.md](methodology.md)):
- The reference passes its sanity checks: eyes-open PAF 9.69 Hz (frontal8), eyes-closed alpha above eyes open.
- On 49 unseen subjects (89 scorable recordings), the median composite is 84.9 eyes open and 85.1 eyes closed against their own references.
- The feature-pipeline check (eyes open vs eyes closed, never part of the score) failed its original 80% accuracy gate (0.661). It passes the
  replacement gate (ADR-013): permutation p = 0.001, AUC 0.719, paired within-subject accuracy 0.886, and on the holdout AUC 0.684 with paired accuracy 0.833.
- Rankings are stable when weights shift by ±0.1 (Spearman ρ ≥ 0.93), and signal quality does not prop up the score ([docs/sensitivity.md](docs/sensitivity.md)).

## Screenshots

Light mode, 1440 × 900, captured from a fresh database with the built-in S060 sample.

| File | Shows |
|---|---|
| [01_home.png](docs/screenshots/01_home.png) | Home page: purpose, how to use, disclaimer |
| [02_upload.png](docs/screenshots/02_upload.png) | Upload page after loading the sample (composite 86.2) |
| [03_session.png](docs/screenshots/03_session.png) | Session breakdown, top: named metrics and composite with confidence |
| [03b_session_gauges.png](docs/screenshots/03b_session_gauges.png) | Session: dimension gauges, feature z-bars and explanations |
| [04_session_spectrum.png](docs/screenshots/04_session_spectrum.png) | Spectrum with 1/f fit, validation check with SHAP |
| [05_longitudinal.png](docs/screenshots/05_longitudinal.png) | 13-session tracker (S051) with EMA, posterior band and flags |
| [06_methodology.png](docs/screenshots/06_methodology.png) | Methodology page with CV and holdout metrics |

![Session breakdown](docs/screenshots/03b_session_gauges.png)

## Architecture

```
 .edf / .fif
     │
     ▼
 io_utils.load_eeg ──► preprocess.clean ──► features.extract ──► scoring.score ──► db.save_session ──► SQLite (bioscope.db)
  labels, preset        ref, filter, ICA,    Welch + FOOOF,        z vs reference       │
  channels, meta        epochs, rejection    TBR, PAF, high beta   (preset×condition)   │
                                                 │                      ▲               ▼
                                                 │        models/reference.json   db.load_subject ──► longitudinal.*
                                                 ▼                                       (baseline, EMA, Bayes, flags)
                                  per-epoch features ──► ml_sanity.predict                       │
                                                         (LightGBM + SHAP, check only)           ▼
                                                                 │                     pages/3_Longitudinal.py
                                                                 ▼
 src/pipeline.run (shared by Upload, demo seeding, tests) ──► pages/2_Session.py
```

Offline builders: `scripts/build_reference.py` → `models/reference.json`; `scripts/train_sanity_model.py` → `models/lgbm_eyes.joblib` and
`models/metrics.json`; `scripts/evaluate_holdout.py` → `models/holdout.json`; `scripts/sensitivity_analysis.py` → `docs/sensitivity.md`.
Stack: Python 3.11, MNE, FOOOF, antropy, LightGBM, SHAP, scikit-learn, Streamlit, Plotly, SQLite (stdlib). CPU only, no server.

## Setup

Requires **Python 3.11**. All data and models the app needs are in the repository; no download is needed to run it.

### Windows (PowerShell)
```powershell
cd bioscope
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### macOS / Linux
```bash
cd bioscope
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Versions are pinned in `requirements.txt` (verified on Python 3.11.15). On macOS, LightGBM may need OpenMP: `brew install libomp`.

## Run

```bash
streamlit run app.py
```

Open http://localhost:8501. On first start the app creates `bioscope.db` and seeds the 13-session S051 demo (about a minute; a progress bar shows).
To use a different database file, set the `BIOSCOPE_DB` environment variable to its path.

## Demo walkthrough

1. **Home** — purpose, how to use, the disclaimer, problem statement and team.
2. **Upload** — click **Load sample (S060 eyes-open)**, or upload your own `.edf`/`.fif`. Choose the channel preset (8-ch `frontal8` or
   4-ch `muse4`), the condition (eyes open / eyes closed), and the mains frequency (50 Hz for India, 60 Hz for the US data). The sample scores
   about **86** in roughly 5 seconds.
3. **Session** — the composite with confidence; four dimension gauges; the three named metrics (TBR above 1/f and classic, PAF with its
   fallback share, high beta); a z-bar per feature against the reference; plain-language explanations and warnings; the power spectrum with the FOOOF
   1/f fit; and the eyes-open/eyes-closed validation check with SHAP (stated as ~2-in-3 accurate on unseen people).
4. **Longitudinal** — subject S051, 13 sessions: composite trend, baseline band from sessions 1–3, EMA, Bayesian posterior band, shift flags and
   per-dimension deltas. *Sequential rest blocks from a single visit — demonstrates tracker mechanics, not multi-day change.*
5. **Methodology** — formulas, reference sizes, cross-validation and holdout metrics, the failed original gate, and limitations.

## Tests

```bash
pytest -q
```

Without `data/raw/`, the tests that need raw PhysioNet files are skipped (7 on a clean clone); everything else runs on committed data.
The UI tests render every page headless with Streamlit's `AppTest`.

## Optional: download the data and rebuild everything

The committed models and demo files are enough to run the app. To reproduce them from the raw recordings (PhysioNet, about 550 MB with the holdout):

```bash
python scripts/download_data.py                 # S001–S050 R01/R02 + S060 R01–R14 → data/raw/
python scripts/download_data.py --demo          # S051 R01 + R03–R14
python scripts/download_data.py --holdout       # S061–S109 R01/R02 (external holdout)

python scripts/build_reference.py               # → models/reference.json, models/reference_features.csv
python scripts/train_sanity_model.py            # → models/lgbm_eyes.joblib, models/metrics.json, models/epoch_features.csv
python scripts/evaluate_holdout.py              # → models/holdout.json, models/holdout_features.csv
python scripts/report_classification.py         # → confusion matrix + calibration in metrics/holdout JSON, docs/figures/
python scripts/build_demo_sessions.py           # → data/demo/*.fif and the S051 sessions in bioscope.db
python scripts/sensitivity_analysis.py          # → docs/sensitivity.md
```

Scripts that process many files accept `--workers N` (default 8). Every random step uses seed 42.

## Repository map

```
app.py                       Streamlit home page
pages/                       1_Upload · 2_Session · 3_Longitudinal · 4_Methodology
src/
  config.py                  every constant (bands, presets, thresholds, weights, paths), each with its source
  io_utils.py                load EDF/FIF, normalise labels, pick preset channels
  preprocess.py              reference, filter, ICA, epochs, rejection → QC
  features.py                Welch PSD, FOOOF, band powers, TBR, PAF, FAA, entropy
  reference.py               load the reference, z-scores (the only z implementation)
  scoring.py                 0–100 score, dimensions, confidence, explanations
  longitudinal.py            baseline, EMA, Bayesian update, shift flags
  ml_sanity.py               LightGBM eyes-open/closed check + SHAP
  db.py                      SQLite session store
  pipeline.py                one end-to-end path used by the UI, seeding and tests
  ui.py                      shared Streamlit helpers
scripts/                     data download, reference, model, holdout, report, demo, sensitivity
tests/                       pytest suite, including headless page tests
data/sample/                 S060 eyes-open sample (frontal8 .fif)
data/demo/                   13 S051 demo sessions (.fif)
models/                      reference.json, lgbm_eyes.joblib, metrics.json, holdout.json, feature tables
docs/                        FILE_GUIDE, DEVLOG, DECISIONS (ADRs), REVIEWS, PROJECT_GUIDE, JUDGE_QA, sensitivity, figures
methodology.md               the science, with every number and its source
```

## Data credit

EEG data: **EEG Motor Movement/Imagery Dataset v1.0.0** (Schalk et al.), distributed by PhysioNet under the
**Open Data Commons Attribution License (ODC-By) v1.0**: https://physionet.org/content/eegmmidb/1.0.0/
Please also cite PhysioNet (Goldberger et al., *Circulation* 101(23):e215–e220, 2000) and the BCI2000 system (Schalk et al.,
*IEEE Trans. Biomed. Eng.* 51(6):1034–1043, 2004), as the dataset page requests.
The files in `data/sample/` and `data/demo/` are derived from this dataset (channel subsets and rest segments).

## Limitations

- The score measures **typicality, not health**, against one public dataset of adults recorded on a research cap.
- The composite separates eyes open from eyes closed only weakly (holdout median 84.9 vs 83.6 when eyes-closed recordings are scored
  against the eyes-open reference). It is not a condition detector.
- Frontal alpha is often absent with eyes open, so PAF falls back to a centre-of-gravity estimate (52% of eyes-open holdout recordings); the
  UI shows the fallback share.
- The validation model never feeds the score, missed its original 80% gate, and gives overconfident probabilities.
- The longitudinal demo is one visit split into 13 rest blocks, not multi-day data.
- `muse4` approximates a Muse headset (TP7/TP8 instead of TP9/TP10).
- The dimension weights are a design choice; [docs/sensitivity.md](docs/sensitivity.md) shows how much they matter.

Full list: [methodology.md §9](methodology.md#9-limitations).
