"""Honest out-of-sample evaluation with rolling forecast origins.

At each origin the models see only data up to that month, forecast h = 1, 3 and 12 months ahead, and are
scored against what actually happened. Benchmarks: naive (last value) and seasonal naive (same month last
year). The regression forecast is ex-ante: price and income are held at their last observed value, while the
calendar terms and dummies, which are known in advance, are filled in. Diebold-Mariano tests (squared loss,
Harvey-Leybourne-Newbold small-sample correction) compare ARIMA with each benchmark.

The LSTM (gasdemand/lstm.py) is scored the same way. It is retrained every `lstm_refit` origins on data up to
that origin only (warm-started from the previous fit), and in between it forecasts from each origin with the
latest weights, so it never sees the future.

For the price series, 1-step 95% intervals with and without GARCH are scored for coverage and width.
"""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats
from statsmodels.tsa.arima.model import ARIMA

from .lstm import DIFF_LAG, LSTMForecaster
from .timeseries import fit_garch, select_arima

REG_COLS = ["ln_p", "ln_y", "sin12", "cos12", "covid_shock"]
HORIZONS = (1, 3, 12)


def _arima_fit(y: pd.Series, order, seasonal_order):
    y = y.copy()
    y.index = y.index.to_timestamp()
    y = y.asfreq("MS")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return ARIMA(y, order=order, seasonal_order=seasonal_order, trend="t").fit()


def rolling_origin(df: pd.DataFrame, col: str = "ln_q", n_origins: int = 48, step: int = 1,
                   horizons=HORIZONS, lstm: bool = True, lstm_refit: int = 6) -> dict:
    y = df[col].dropna()
    H = max(horizons)
    first = len(y) - n_origins - H + 1
    best, _ = select_arima(y.iloc[:first])  # order chosen once, on data before the first origin only
    order, sorder = best.model.order, best.model.seasonal_order
    rows = []
    net = None
    for k, o in enumerate(range(first, len(y) - min(horizons) + 1, step)):
        train = y.iloc[:o]
        m = _arima_fit(train, order, sorder)
        fc = m.forecast(H).values
        if lstm:
            if net is None or k % lstm_refit == 0:
                net = LSTMForecaster(diff_lag=DIFF_LAG.get(col, 12)).fit(train, warm=net)
            fc_lstm = net.forecast(train, H).values
        reg = None
        if col == "ln_q":
            dtr = df.iloc[:o]
            reg = sm.OLS(dtr["ln_q"], sm.add_constant(dtr[REG_COLS])).fit()
        for h in horizons:
            t = o + h - 1
            if t >= len(y):
                continue
            # note: at h = 12 the naive and seasonal-naive forecasts coincide by construction
            row = {"origin": y.index[o - 1], "target": y.index[t], "h": h, "actual": y.iloc[t],
                   "ARIMA": fc[h - 1], "Naive": train.iloc[-1], "Seasonal naive": y.iloc[t - 12]}
            if lstm:
                row["LSTM"] = fc_lstm[h - 1]
            if reg is not None:
                x = df.iloc[[t]][REG_COLS].copy()
                x["ln_p"], x["ln_y"] = df["ln_p"].iloc[o - 1], df["ln_y"].iloc[o - 1]
                row["Regression (ex-ante)"] = float(reg.predict(sm.add_constant(x, has_constant="add")).iloc[0])
            rows.append(row)
    f = pd.DataFrame(rows)
    models = [c for c in ["ARIMA", "LSTM", "Naive", "Seasonal naive", "Regression (ex-ante)"] if c in f]
    return {"forecasts": f, "models": models, "order": order, "seasonal_order": sorder,
            "scores": score(f, models), "dm": dm_table(f, models)}


def score(f: pd.DataFrame, models) -> pd.DataFrame:
    rows = []
    for h, g in f.groupby("h"):
        for m in models:
            e = (np.exp(g[m]) - np.exp(g["actual"])) / np.exp(g["actual"]) * 100  # % errors in levels
            rows.append({"h": h, "model": m, "RMSE %": np.sqrt(np.mean(e ** 2)), "MAE %": np.mean(np.abs(e)),
                         "n": len(g)})
    return pd.DataFrame(rows).pivot(index="model", columns="h", values=["RMSE %", "MAE %"]).round(3)


def diebold_mariano(e1: np.ndarray, e2: np.ndarray, h: int) -> tuple[float, float]:
    """DM test of equal squared-error loss; negative statistic = model 1 more accurate. HLN corrected."""
    d = e1 ** 2 - e2 ** 2
    n = len(d)
    dbar = d.mean()
    gamma = [np.mean((d[k:] - dbar) * (d[: n - k] - dbar)) for k in range(h)]
    # Bartlett weights keep the long-run variance positive
    var = (gamma[0] + 2 * sum((1 - k / h) * gamma[k] for k in range(1, h))) / n
    if var <= 0:
        return np.nan, np.nan
    dm = dbar / np.sqrt(var)
    hln = np.sqrt((n + 1 - 2 * h + h * (h - 1) / n) / n)
    stat = dm * hln
    return float(stat), float(2 * stats.t.sf(abs(stat), df=n - 1))


def dm_table(f: pd.DataFrame, models) -> pd.DataFrame:
    rows = []
    for h, g in f.groupby("h"):
        e_ar = (g["ARIMA"] - g["actual"]).values
        for m in models:
            if m == "ARIMA":
                continue
            stat, p = diebold_mariano(e_ar, (g[m] - g["actual"]).values, h)
            rows.append({"h": h, "ARIMA vs.": m, "DM stat": stat, "p_value": p,
                         "verdict": ("ARIMA better" if stat < 0 else "benchmark better") if p < 0.05 else "no significant difference"})
    return pd.DataFrame(rows).set_index(["h", "ARIMA vs."])


def interval_check(df: pd.DataFrame, col: str = "ln_p", n_origins: int = 60) -> pd.DataFrame:
    """1-step 95% intervals: constant-variance ARIMA vs. ARIMA + GARCH(1,1). Coverage should be near 95%."""
    y = df[col].dropna()
    first = len(y) - n_origins
    best, _ = select_arima(y.iloc[:first])
    order, sorder = best.model.order, best.model.seasonal_order
    z = 1.959963984540054
    rows = []
    for o in range(first, len(y)):
        m = _arima_fit(y.iloc[:o], order, sorder)
        f = m.get_forecast(1)
        mu, se = float(f.predicted_mean.iloc[0]), float(f.se_mean.iloc[0])
        g = fit_garch(m.resid.iloc[13:])
        se_g = float(np.sqrt(g.forecast(horizon=1, reindex=False).variance.values[-1, 0] / 1e4))
        a = y.iloc[o]
        rows.append({"ARIMA_hit": abs(a - mu) <= z * se, "GARCH_hit": abs(a - mu) <= z * se_g,
                     "ARIMA_width": 2 * z * se, "GARCH_width": 2 * z * se_g})
    r = pd.DataFrame(rows)
    return pd.DataFrame({
        "coverage (target 95%)": [r["ARIMA_hit"].mean() * 100, r["GARCH_hit"].mean() * 100],
        "avg width (log points)": [r["ARIMA_width"].mean(), r["GARCH_width"].mean()],
    }, index=["ARIMA, constant variance", "ARIMA + GARCH(1,1)"]).round(3)
