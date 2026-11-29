"""Headless render tests for the Streamlit app (streamlit.testing AppTest) on a temporary DB.

Covers: first-run seeding from an empty DB, every page renders without exception or error box, the sample upload path,
and the friendly missing-channel error.
"""
import os

import pytest
from streamlit.testing.v1 import AppTest

from src import config, db

TIMEOUT = 240


@pytest.fixture(scope="module", autouse=True)
def temp_db(tmp_path_factory):
    path = tmp_path_factory.mktemp("ui") / "ui.db"
    old = os.environ.get(config.DB_ENV_VAR)
    os.environ[config.DB_ENV_VAR] = str(path)
    yield path
    if old is None:
        os.environ.pop(config.DB_ENV_VAR, None)
    else:
        os.environ[config.DB_ENV_VAR] = old


def _run(page: str) -> AppTest:
    """Start from app.py (the real entrypoint, so page links resolve) and switch to `page`."""
    at = AppTest.from_file(str(config.ROOT / "app.py"), default_timeout=TIMEOUT)
    at.run()
    if page != "app.py":
        at.switch_page(page).run()
    assert not at.exception, [e.value for e in at.exception]
    return at


def _texts(at: AppTest) -> str:
    parts = [m.value for m in at.markdown] + [s.value for s in at.success] + [i.value for i in at.info]
    return "\n".join(str(p) for p in parts)


def test_home_seeds_demo_on_first_run(temp_db):
    at = _run("app.py")
    assert not at.error, [e.value for e in at.error]
    assert "Typicality, not health" in at.warning[0].value
    assert len(db.load_subject(config.DEMO_LONGITUDINAL_SUBJECT, db_path=temp_db)) == 13


def test_upload_sample(temp_db):
    at = _run("pages/1_Upload.py")
    at.button[1].click().run()                       # "Load sample (S060 eyes-open)"
    assert not at.exception and not at.error, [e.value for e in at.error]
    assert any("Composite" in s.value for s in at.success)
    assert len(db.load_subject("S060", db_path=temp_db)) == 1


def test_upload_sample_with_muse4_shows_missing_channels():
    at = _run("pages/1_Upload.py")
    at.selectbox[0].set_value("muse4").run()
    at.button[1].click().run()
    assert not at.exception
    assert any("AF7" in e.value and "missing" in e.value.lower() for e in at.error)
    # BUG-007: the reason must sit on the page itself, not inside the collapsed pipeline-status box
    top_level = [c for c in at.main.children.values() if type(c).__name__ == "Error"]
    assert any("AF7" in e.value for e in top_level), [type(c).__name__ for c in at.main.children.values()]


def test_session_page_renders():
    at = _run("pages/2_Session.py")
    assert not at.error, [e.value for e in at.error]
    labels = [m.label for m in at.metric]
    assert "Theta/beta ratio — rhythm" in labels and "Composite (typicality, 0–100)" in labels
    assert "reference, n = " in _texts(at)


def test_longitudinal_page_renders():
    at = _run("pages/3_Longitudinal.py")
    assert not at.error, [e.value for e in at.error]
    metrics = {m.label: m.value for m in at.metric}
    assert metrics["Sessions scored"] == "13"
    assert config.DEMO_LABEL in _texts(at)


def test_methodology_page_renders():
    at = _run("pages/4_Methodology.py")
    assert not at.error, [e.value for e in at.error]
    assert "FAIL" in at.warning[0].value and "ADR-013" in at.warning[0].value


def test_subject_prefill_and_mismatch_for_bundled_files():
    from src import ui
    assert ui.expected_subject("S051_s01_R01_raw.fif") == "S051"
    assert ui.expected_subject("s060R01.edf") == "S060"
    assert ui.expected_subject("sample_frontal8_raw.fif") == "S060"
    assert ui.expected_subject("my_recording.edf") is None
    assert "S051" in ui.subject_mismatch("S051_s01_R01_raw.fif", "S060")
    assert ui.subject_mismatch("S051_s01_R01_raw.fif", "s051 ") is None
    assert ui.subject_mismatch("my_recording.edf", "S060") is None


def test_chart_typography_and_friendly_shap_labels():
    import numpy as np
    from src import ui
    spec = {"freqs": [1.0, 2.0, 3.0], "psd_uv2": [[10.0, 5.0, 2.0]], "ap_fit_uv2": [[9.0, 4.5, 1.5]], "ch_names": ["Fp1"]}
    ml = {"mean_shap": list(np.linspace(-1, 1, 17)), "feature_names": list(ui.ML_FEATURE_LABELS)[:17]}
    figs = [ui.z_bars({"paf": 1.2, "faa": -0.3}), ui.psd_fig(spec), ui.shap_fig(ml), ui.gauge(80.0, "Attention")]
    for fig in figs:
        assert fig.layout.font.size >= 14 and fig.layout.legend.font.size >= 13
    for fig in figs[:3]:
        assert fig.layout.title.font.size == 16
        assert fig.layout.xaxis.tickfont.size >= 12 and fig.layout.yaxis.tickfont.size >= 12
    assert figs[1].layout.height == 380 and figs[1].data[-2].line.width >= 4
    assert figs[3].data[0].gauge.axis.tickfont.size >= 12
    shap_names = list(figs[2].data[0].y)
    assert all("_" not in n for n in shap_names), shap_names      # no raw column names on screen


def test_gauge_leaves_room_for_the_100_tick():
    """BUG-005: 20 px side margins clipped the '100' end tick to '10' at 13 px tick font."""
    from src import ui
    fig = ui.gauge(87.0, "Attention")
    assert fig.layout.margin.l >= 35 and fig.layout.margin.r >= 35


def test_methodology_page_has_no_raw_feature_names():
    """BUG-006: the SHAP sentence listed column names (hibeta_abs, samp_entropy, ...)."""
    import re
    at = _run("pages/4_Methodology.py")
    shap_lines = [m.value for m in at.markdown if "Most influential features" in str(m.value)]
    assert len(shap_lines) == 1
    text = shap_lines[0]          # the methodology.md tab defines the code names on purpose; only this sentence is UI prose
    raw = re.findall(r"\b(?:theta|alpha|beta|hibeta)_(?:abs|osc|exc)\b|\bsamp_entropy\b|\btbr_(?:osc|classic)\b", text)
    assert not raw, raw
