import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import numpy as np
import pandas as pd
import pytest

from gasdemand import credit as C


@pytest.fixture(scope="module")
def fin():
    return C.load_financials()


def test_source_file_totals_match_the_releases(fin):
    # total debt is computed from the two printed balance-sheet lines
    assert fin.loc[2025, "total_debt"] == pytest.approx(2182.6)
    # the company's EBITDA reconciliation: net income + tax + net interest + D&A (net interest 110.7 in 2025)
    assert 470.6 + 138.6 + 110.7 + 276.8 == pytest.approx(fin.loc[2025, "ebitda"])
    assert set(fin.index) == {2023, 2024, 2025}


def test_classify_uses_band_edges():
    assert C.classify("debt_to_ebitda", 1.49) == "minimal"
    assert C.classify("debt_to_ebitda", 2.0) == "intermediate"  # 2x is the lower edge of intermediate
    assert C.classify("debt_to_ebitda", 5.1) == "highly leveraged"
    assert C.classify("ffo_to_debt", 30) == "intermediate"
    assert C.classify("ffo_to_debt", 29.9) == "significant"
    assert C.classify("ebitda_interest", 1.5) == "highly leveraged"
    assert C.classify("ffo_to_debt", 36, table="medial") == "modest"


def test_indicated_frp_takes_the_weaker_ratio():
    assert C.indicated_frp({"ffo_to_debt": 50, "debt_to_ebitda": 3.5}) == "significant"


def test_anchor_matrix_cells_for_bb_plus():
    cells = C.anchors_for("bb+")
    assert ("fair", "intermediate") in cells and ("satisfactory", "significant") in cells
    assert C.ANCHOR.loc["fair", "significant"] == "bb"


def _forecasts(price_mean=4.0, price_hi=5.0, q=9000.0, n=24):
    idx = pd.period_range("2027-01", periods=n, freq="M")
    p = pd.DataFrame({"mean": price_mean, "lower_95": 3.0, "upper_95": price_hi}, index=idx)
    c = pd.DataFrame({"mean": q, "lower_95": q - 500, "upper_95": q + 500}, index=idx)
    hist = pd.DataFrame({"gas_consumption": q}, index=pd.period_range("2026-01", periods=12, freq="M"))
    return p, c, hist


def test_base_case_with_base_margin_reproduces_fy2025(fin):
    p, c, hist = _forecasts()
    s = C.scenario_inputs(p, c, hist, -0.016, -0.067, {"base": 30.7, "stress": 30.7, "severe": 30.7})
    assert s.loc["base", "volume_index"] == pytest.approx(1.0)
    out = C.project(fin, s, price_ref=4.0)
    assert out.loc["base", "ebitda"] == pytest.approx(fin.loc[2025, "ebitda"])
    assert out.loc["base", "revenue"] == pytest.approx(fin.loc[2025, "total_revenue"])
    # higher price lowers volume by exactly (P_s / P_base) ** elasticity
    assert s.loc["stress", "volume_index"] == pytest.approx((5.0 / 4.0) ** -0.016)


def test_lower_margin_lowers_ebitda_and_decomposition_adds_up(fin):
    p, c, hist = _forecasts()
    s = C.scenario_inputs(p, c, hist, -0.016, -0.067, {"base": 30.7, "stress": 26.3, "severe": 16.1})
    out = C.project(fin, s, price_ref=4.0)
    assert out["ebitda"].is_monotonic_decreasing
    d = C.decompose(fin, s)
    np.testing.assert_allclose(fin.loc[2025, "ebitda"] + d["total_change"], out["ebitda"])
    assert (d["volume_effect"].abs() < d["margin_effect"].abs()).loc[["stress", "severe"]].all()


def test_breakeven_margins_hit_the_thresholds(fin):
    m = C.breakeven_margin(fin, 3.0)
    p, c, hist = _forecasts()
    s = C.scenario_inputs(p, c, hist, 0.0, 0.0, {"base": m, "stress": m, "severe": m})
    assert C.project(fin, s, 4.0).loc["base", "debt_to_ebitda"] == pytest.approx(3.0)
    m2 = C.breakeven_margin_ffo(fin, 30.0)
    s2 = C.scenario_inputs(p, c, hist, 0.0, 0.0, {"base": m2, "stress": m2, "severe": m2})
    assert C.project(fin, s2, 4.0).loc["base", "ffo_to_debt"] == pytest.approx(30.0)
