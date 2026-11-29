# Weight sensitivity analysis

Built 2026-11-29T13:36:39 · Command: `python scripts/sensitivity_analysis.py` · preset `frontal8`

**Report only.** These results do not change `config.WEIGHTS`, and the weights were not chosen from them. The condition-mismatch gap below is reported for information; it was not used to pick or tune weights.

## Weight sets

| Set | Attention | Relaxation | Load | Signal quality |
|---|---|---|---|---|
| default | 0.30 | 0.30 | 0.25 | 0.15 |
| equal | 0.25 | 0.25 | 0.25 | 0.25 |
| att+.1 / rel−.1 | 0.40 | 0.20 | 0.25 | 0.15 |
| rel+.1 / att−.1 | 0.20 | 0.40 | 0.25 | 0.15 |
| load+.1 / SQ−.1 | 0.30 | 0.30 | 0.35 | 0.05 |
| no signal quality | 0.35 | 0.35 | 0.30 | 0.00 |

Every set sums to 1. Dimensions that could not be scored are dropped and the remaining weights renormalised (`scoring.composite_from`, ADR-011), exactly as in production.

## Holdout: 49 unseen subjects (S061–S109), R01 eyes open + R02 eyes closed

98 recordings; **89 scored** (42 eyes open, 47 eyes closed), **9 unscorable**: every epoch exceeded the 200 µV peak-to-peak rejection limit (0 clean epochs), so no composite exists under any weight set. They are listed below, not imputed.

Each recording is scored against its own condition's reference. Check: the default set reproduces the stored composites in `models/holdout.json` / `holdout_features.csv` within 0.001.

| Set | Spearman ρ vs default | max \|Δ\| | median \|Δ\| | gauge-band changes | median composite | median EO vs EO ref | median EC vs EO ref | mismatch gap |
|---|---|---|---|---|---|---|---|---|
| default | 1.000 | 0.00 | 0.00 | 0/89 | 84.9 | 84.9 | 83.6 | +1.2 |
| equal | 0.980 | 8.04 | 1.19 | 3/89 | 84.9 | 84.1 | 84.0 | +0.1 |
| att+.1 / rel−.1 | 0.982 | 2.64 | 0.66 | 2/89 | 85.6 | 85.6 | 84.9 | +0.7 |
| rel+.1 / att−.1 | 0.981 | 2.64 | 0.66 | 0/89 | 84.7 | 84.5 | 84.2 | +0.3 |
| load+.1 / SQ−.1 | 0.934 | 6.44 | 1.33 | 3/89 | 85.7 | 85.5 | 85.4 | +0.1 |
| no signal quality | 0.808 | 10.96 | 1.95 | 4/89 | 86.0 | 85.9 | 85.5 | +0.3 |

- Gauge bands are the UI thresholds: red < 40, amber 40–70, green > 70.
- Mismatch gap = median(eyes-open recordings vs eyes-open reference, n = 42) − median(eyes-closed recordings vs eyes-open reference, n = 47). A positive gap means scoring against the wrong condition lowers the composite.

Unscorable recordings (0 clean epochs):

| Subject | Condition | Clean epochs |
|---|---|---|
| S061 | eyes_open | 0/29 |
| S084 | eyes_open | 0/29 |
| S084 | eyes_closed | 0/29 |
| S090 | eyes_open | 0/29 |
| S095 | eyes_open | 0/29 |
| S095 | eyes_closed | 0/29 |
| S096 | eyes_open | 0/29 |
| S097 | eyes_open | 0/29 |
| S099 | eyes_open | 0/29 |

## Longitudinal demo: S051, 13 sessions

Baseline = first 3 sessions (std floor 2.0); flag = |score − baseline mean| / baseline std > 2.0. Sessions numbered 1–13.

| Set | Spearman ρ vs default | max \|Δ\| | flagged sessions | flags differ from default |
|---|---|---|---|---|
| default | 1.000 | 0.00 | none | no |
| equal | 0.912 | 1.42 | none | no |
| att+.1 / rel−.1 | 0.951 | 1.53 | none | no |
| rel+.1 / att−.1 | 0.923 | 1.53 | none | no |
| load+.1 / SQ−.1 | 0.989 | 3.28 | none | no |
| no signal quality | 0.973 | 2.84 | none | no |

Default composites per session: 87.0, 83.5, 82.1, 85.1, 85.6, 86.6, 82.8, 84.8, 85.9, 85.4, 82.6, 79.8, 84.8.

## Reading this

- ρ close to 1 means the ordering of recordings barely depends on the weights.
- The *no signal quality* row answers whether signal quality props up the score: compare its median composite with the default row.
- S051 sessions are sequential rest blocks from a single visit (ADR-012); the flags show tracker mechanics, not multi-day change.
