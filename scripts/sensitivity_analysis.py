"""Weight sensitivity analysis (P8): how much do the composite and its rankings depend on the dimension weights?

WHAT:  Six weight sets (default, equal, three ±0.1 shifts, no signal quality) are applied to
       (a) the 49-subject holdout (S061–S109, R01 + R02, frontal8): dimensions from models/holdout_features.csv,
           scored once per reference cell, then recombined with each weight set;
       (b) the 13 S051 longitudinal demo sessions (data/demo/*.fif), re-run through src.pipeline.
       Reports per set: Spearman ρ vs the default ranking, max/median |Δcomposite|, gauge-band changes (holdout),
       the EO-vs-EO-ref vs EC-vs-EO-ref median gap (holdout), and shift flags (S051) → docs/sensitivity.md.
WHY:   The weights are a design choice (config.WEIGHTS). Judges should see whether conclusions survive other choices.
CAVEATS:
  - REPORT ONLY. Nothing here changes config.WEIGHTS, and the mismatch gap is not used to choose weights.
  - Combination uses scoring.composite_from, the same renormalisation rule as production (ADR-011).
  - Holdout recordings with no clean epochs have no composite under any weight set; they are listed, not imputed.
  - duration_s is not stored in the holdout CSV; it only affects confidence, which is not reported here.

Usage:  python scripts/sensitivity_analysis.py
"""
from __future__ import annotations

import logging
import sys
import warnings
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy.stats import spearmanr  # noqa: E402

from src import config, longitudinal, pipeline, scoring  # noqa: E402

OUT = ROOT / "docs" / "sensitivity.md"
HOLDOUT_CSV = ROOT / "models" / "holdout_features.csv"
PRESET = config.ML_PRESET                    # frontal8: the holdout and the demo were both run with it

# design choice (P8 plan, owner-approved): default, equal, ±0.1 shifts, and no signal quality
WEIGHT_SETS = {
    "default": config.WEIGHTS,
    "equal": {"attention": 0.25, "relaxation": 0.25, "load": 0.25, "signal_quality": 0.25},
    "att+.1 / rel−.1": {"attention": 0.40, "relaxation": 0.20, "load": 0.25, "signal_quality": 0.15},
    "rel+.1 / att−.1": {"attention": 0.20, "relaxation": 0.40, "load": 0.25, "signal_quality": 0.15},
    "load+.1 / SQ−.1": {"attention": 0.30, "relaxation": 0.30, "load": 0.35, "signal_quality": 0.05},
    "no signal quality": {"attention": 0.35, "relaxation": 0.35, "load": 0.30, "signal_quality": 0.0},
}
REPRO_TOL = 1e-3                             # default set must reproduce the stored holdout composites


def _band(x: float) -> str:
    return "red" if x < config.GAUGE_RED_BELOW else ("green" if x > config.GAUGE_GREEN_ABOVE else "amber")


def _holdout_dimensions() -> tuple[pd.DataFrame, list[dict]]:
    """Score every holdout recording vs its own condition and vs the eyes-open reference; keep dimensions."""
    df = pd.read_csv(HOLDOUT_CSV)
    rows, unscored = [], []
    for _, r in df.iterrows():
        feats = r.to_dict()
        feats["warnings"] = []               # CSV stores warnings as text; not needed for dimensions
        qc = {"retained_frac": r.retained_frac, "n_kept": r.n_kept, "n_total": r.n_total,
              "duration_s": np.nan, "warnings": []}
        own = scoring.score(feats, qc, r.condition, PRESET)
        vs_eo = scoring.score(feats, qc, "eyes_open", PRESET)
        stored = r.composite_vs_eyes_open if r.condition == "eyes_open" else r.composite_vs_eyes_closed
        if own["composite"] is None:
            unscored.append({"subject": r.subject, "condition": r.condition,
                             "n_kept": int(r.n_kept), "n_total": int(r.n_total)})
            continue
        if abs(own["composite"] - stored) > REPRO_TOL:
            raise SystemExit(f"STOP: {r.subject} {r.condition} composite {own['composite']:.4f} != stored {stored:.4f}")
        rows.append({"subject": r.subject, "condition": r.condition,
                     "own": own["dimensions"], "vs_eo": vs_eo["dimensions"]})
    return pd.DataFrame(rows), unscored


def _s051_dimensions() -> pd.DataFrame:
    files = sorted(config.DATA_DEMO.glob(f"{config.DEMO_LONGITUDINAL_SUBJECT}_s*_raw.fif"))
    rows = []
    for f in files:
        res = pipeline.run(f, PRESET, "eyes_open", config.DATASET_LINE_FREQ)
        rows.append({"session": pipeline.demo_label(f), "dims": res["score"]["dimensions"],
                     "composite": res["score"]["composite"]})
        print(f"  {f.name}: composite {res['score']['composite']:.2f}")
    return pd.DataFrame(rows)


def _flags(scores: list[float]) -> list[int]:
    base = longitudinal.compute_baseline(scores)
    return [i + 1 for i, f in enumerate(longitudinal.flag_shifts(scores, base)) if f]


def main() -> None:
    logging.basicConfig(level=logging.ERROR)
    warnings.filterwarnings("ignore", category=UserWarning, module="shap")  # repeated per file; SHAP not used here
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")      # Windows console is cp1252
    for name, w in WEIGHT_SETS.items():
        assert abs(sum(w.values()) - 1) < 1e-9, f"{name} weights do not sum to 1"

    print("Holdout: rescoring dimensions from", HOLDOUT_CSV.relative_to(ROOT).as_posix())
    ho, unscored = _holdout_dimensions()
    print(f"  {len(ho)} scored, {len(unscored)} unscorable; default reproduces stored composites (tol {REPRO_TOL})")
    print("S051: re-running 13 demo sessions through src.pipeline")
    s51 = _s051_dimensions()

    comp = {n: np.array([scoring.composite_from(d, w) for d in ho["own"]]) for n, w in WEIGHT_SETS.items()}
    comp_eo = {n: np.array([scoring.composite_from(d, w) for d in ho["vs_eo"]]) for n, w in WEIGHT_SETS.items()}
    s51c = {n: np.array([scoring.composite_from(d, w) for d in s51["dims"]]) for n, w in WEIGHT_SETS.items()}
    assert np.allclose(s51c["default"], s51["composite"].to_numpy(float)), "S051 default != pipeline composite"

    is_eo = (ho["condition"] == "eyes_open").to_numpy()
    is_ec = ~is_eo
    d0, s0 = comp["default"], s51c["default"]
    flags0 = _flags(list(s0))
    ho_rows, s_rows = [], []
    for n in WEIGHT_SETS:
        c, s = comp[n], s51c[n]
        dh, ds = np.abs(c - d0), np.abs(s - s0)
        band_changes = int(sum(_band(a) != _band(b) for a, b in zip(c, d0)))
        med_eo, med_ec_eo = float(np.median(comp_eo[n][is_eo])), float(np.median(comp_eo[n][is_ec]))
        ho_rows.append((n, float(spearmanr(c, d0).statistic), dh.max(), float(np.median(dh)), band_changes,
                        float(np.median(c)), med_eo, med_ec_eo, med_eo - med_ec_eo))
        fl = _flags(list(s))
        s_rows.append((n, float(spearmanr(s, s0).statistic), ds.max(), fl, fl != flags0))

    w = WEIGHT_SETS
    lines = [
        "# Weight sensitivity analysis",
        "",
        f"Built {datetime.now().isoformat(timespec='seconds')} · Command: `python scripts/sensitivity_analysis.py` · preset `{PRESET}`",
        "",
        "**Report only.** These results do not change `config.WEIGHTS`, and the weights were not chosen from them. "
        "The condition-mismatch gap below is reported for information; it was not used to pick or tune weights.",
        "",
        "## Weight sets",
        "",
        "| Set | Attention | Relaxation | Load | Signal quality |",
        "|---|---|---|---|---|",
        *[f"| {n} | {v['attention']:.2f} | {v['relaxation']:.2f} | {v['load']:.2f} | {v['signal_quality']:.2f} |"
          for n, v in w.items()],
        "",
        "Every set sums to 1. Dimensions that could not be scored are dropped and the remaining weights renormalised "
        "(`scoring.composite_from`, ADR-011), exactly as in production.",
        "",
        "## Holdout: 49 unseen subjects (S061–S109), R01 eyes open + R02 eyes closed",
        "",
        f"98 recordings; **{len(ho)} scored** ({int(is_eo.sum())} eyes open, {int(is_ec.sum())} eyes closed), "
        f"**{len(unscored)} unscorable**: every epoch exceeded the {config.REJECT_PTP_V * 1e6:.0f} µV peak-to-peak rejection "
        "limit (0 clean epochs), so no composite exists under any weight set. They are listed below, not imputed.",
        "",
        f"Each recording is scored against its own condition's reference. Check: the default set reproduces the stored "
        f"composites in `models/holdout.json` / `holdout_features.csv` within {REPRO_TOL}.",
        "",
        "| Set | Spearman ρ vs default | max \\|Δ\\| | median \\|Δ\\| | gauge-band changes | median composite "
        "| median EO vs EO ref | median EC vs EO ref | mismatch gap |",
        "|---|---|---|---|---|---|---|---|---|",
        *[f"| {n} | {r:.3f} | {mx:.2f} | {md:.2f} | {bc}/{len(ho)} | {mc:.1f} | {a:.1f} | {b:.1f} | {g:+.1f} |"
          for n, r, mx, md, bc, mc, a, b, g in ho_rows],
        "",
        f"- Gauge bands are the UI thresholds: red < {config.GAUGE_RED_BELOW:.0f}, amber "
        f"{config.GAUGE_RED_BELOW:.0f}–{config.GAUGE_GREEN_ABOVE:.0f}, green > {config.GAUGE_GREEN_ABOVE:.0f}.",
        f"- Mismatch gap = median(eyes-open recordings vs eyes-open reference, n = {int(is_eo.sum())}) − "
        f"median(eyes-closed recordings vs eyes-open reference, n = {int(is_ec.sum())}). A positive gap means scoring "
        "against the wrong condition lowers the composite.",
        "",
        "Unscorable recordings (0 clean epochs):",
        "",
        "| Subject | Condition | Clean epochs |",
        "|---|---|---|",
        *[f"| {u['subject']} | {u['condition']} | {u['n_kept']}/{u['n_total']} |" for u in unscored],
        "",
        f"## Longitudinal demo: {config.DEMO_LONGITUDINAL_SUBJECT}, 13 sessions",
        "",
        f"Baseline = first {config.BASELINE_N} sessions (std floor {config.BASELINE_STD_FLOOR}); "
        f"flag = |score − baseline mean| / baseline std > {config.FLAG_Z}. Sessions numbered 1–13.",
        "",
        "| Set | Spearman ρ vs default | max \\|Δ\\| | flagged sessions | flags differ from default |",
        "|---|---|---|---|---|",
        *[f"| {n} | {r:.3f} | {mx:.2f} | {', '.join(map(str, fl)) or 'none'} | {'yes' if diff else 'no'} |"
          for n, r, mx, fl, diff in s_rows],
        "",
        "Default composites per session: " + ", ".join(f"{x:.1f}" for x in s0) + ".",
        "",
        "## Reading this",
        "",
        "- ρ close to 1 means the ordering of recordings barely depends on the weights.",
        "- The *no signal quality* row answers whether signal quality props up the score: compare its median composite "
        "with the default row.",
        "- S051 sessions are sequential rest blocks from a single visit (ADR-012); the flags show tracker mechanics, "
        "not multi-day change.",
        "",
    ]
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    print(f"Wrote {OUT.relative_to(ROOT).as_posix()}")


if __name__ == "__main__":
    main()
