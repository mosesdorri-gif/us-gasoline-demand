import numpy as np
import pandas as pd

from gasdemand import lstm as LS


def test_gradients_match_finite_differences():
    assert LS.gradient_check() < 1e-4


def test_learns_a_seasonal_series_and_rebuilds_levels():
    idx = pd.period_range("2000-01", periods=200, freq="M")
    rng = np.random.default_rng(0)
    y = pd.Series(9 + 0.001 * np.arange(200) + 0.05 * np.sin(2 * np.pi * idx.month / 12)
                  + rng.normal(0, 0.005, 200), index=idx)
    m = LS.LSTMForecaster(n_seeds=2, epochs=200).fit(y.iloc[:-12])
    f = m.forecast(y.iloc[:-12], 12)
    assert list(f.index) == list(idx[-12:])
    assert np.sqrt(np.mean((f - y.iloc[-12:]) ** 2)) < 0.03  # far below the 0.05 seasonal swing


def test_forecast_beyond_twelve_months_and_monthly_difference():
    idx = pd.period_range("2000-01", periods=120, freq="M")
    y = pd.Series(np.cumsum(np.random.default_rng(1).normal(0, 0.02, 120)), index=idx)
    m = LS.LSTMForecaster(diff_lag=1, n_seeds=1, epochs=50).fit(y)
    f = m.forecast(y, 30)
    assert len(f) == 30 and f.notna().all()
