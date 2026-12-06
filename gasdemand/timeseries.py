"""ARIMA forecasts, with GARCH added only when the ARCH LM test rejects constant variance."""
from __future__ import annotations

import itertools
import warnings

import numpy as np
import pandas as pd
from statsmodels.stats.diagnostic import acorr_ljungbox, het_arch
from statsmodels.tsa.arima.model import ARIMA
from statsmodels.tsa.stattools import adfuller, kpss

SERIES = {
    "ln_q": "Gasoline consumption (thousand barrels/day)",
    "ln_p": "Real retail gasoline price ($/gal, latest-month dollars)",
}


def stationarity(y: pd.Series) -> pd.DataFrame:
    rows = []
    for label, s in [("level", y), ("first difference", y.diff().dropna())]:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            adf = adfuller(s, autolag="AIC")
            kp = kpss(s, regression="c", nlags="auto")
        rows.append((label, adf[0], adf[1], kp[0], kp[1]))
    return pd.DataFrame(rows, columns=["series", "ADF stat", "ADF p (H0: unit root)", "KPSS stat",
                                       "KPSS p (H0: stationary)"]).set_index("series")


def select_arima(y: pd.Series, d: int = 1, max_p: int = 2, max_q: int = 2, seasonal: bool = True):
    """Small AIC grid over (p,d,q) x (P,0,Q)_12. Returns the best fitted model and the grid."""
    y = y.copy()
    y.index = y.index.to_timestamp() if isinstance(y.index, pd.PeriodIndex) else y.index
    y = y.asfreq("MS")
    seas = [(0, 0, 0, 0), (1, 0, 0, 12), (0, 0, 1, 12), (1, 0, 1, 12)] if seasonal else [(0, 0, 0, 0)]
    grid, best = [], None
    for p, q, so in itertools.product(range(max_p + 1), range(max_q + 1), seas):
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                m = ARIMA(y, order=(p, d, q), seasonal_order=so, trend="t" if d == 1 else "c").fit()
        except Exception:
            continue
        grid.append({"order": (p, d, q), "seasonal": so[:3], "aic": m.aic, "bic": m.bic})
        if best is None or m.aic < best.aic:
            best = m
    return best, pd.DataFrame(grid).sort_values("aic").reset_index(drop=True)


def arch_test(resid: pd.Series, lags: int = 12) -> dict:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        lm, lm_p, f, f_p = het_arch(resid.dropna(), nlags=lags)
    return {"LM": lm, "LM_p": lm_p, "F": f, "F_p": f_p, "lags": lags, "reject_constant_variance": lm_p < 0.05}


def fit_garch(resid: pd.Series):
    from arch import arch_model

    scaled = resid.dropna() * 100  # arch prefers percentage-scale data
    return arch_model(scaled, mean="Zero", vol="GARCH", p=1, q=1, dist="t").fit(disp="off")


def analyse(df: pd.DataFrame, col: str, horizon: int = 24, alpha: float = 0.05) -> dict:
    y = df[col].dropna()
    st = stationarity(y)
    model, grid = select_arima(y)
    resid = model.resid.iloc[13:]  # drop start-up residuals of the differenced/seasonal filter
    lb = acorr_ljungbox(resid, lags=[12, 24], return_df=True)
    arch = arch_test(resid)
    garch = fit_garch(resid) if arch["reject_constant_variance"] else None

    fc = model.get_forecast(horizon)
    mean = fc.predicted_mean
    se = fc.se_mean
    z = 1.959963984540054
    if garch is not None:
        # replace the constant innovation variance in the ARIMA error bands with GARCH conditional variance
        # h-step variance with time-varying innovations: sum_j psi_j^2 * h_{T+h-j}, where psi are the
        # ARIMA impulse responses (MA-infinity weights, incl. differencing) and h the GARCH variance forecasts
        gv = garch.forecast(horizon=horizon, reindex=False).variance.values[-1] / 1e4
        psi = np.r_[1.0, model.impulse_responses(horizon - 1).values.ravel()[1:]] if horizon > 1 else np.array([1.0])
        var = np.array([np.sum(psi[: i + 1] ** 2 * gv[: i + 1][::-1]) for i in range(horizon)])
        se = pd.Series(np.sqrt(var), index=mean.index)
    out = pd.DataFrame({"mean": mean, "lower_95": mean - z * se, "upper_95": mean + z * se})
    out.index = out.index.to_period("M")
    level = np.exp(out)  # back from logs to the original units
    fitted = model.fittedvalues
    fitted.index = fitted.index.to_period("M")
    return {"series": col, "label": SERIES.get(col, col), "stationarity": st, "model": model, "grid": grid,
            "order": model.model.order, "seasonal_order": model.model.seasonal_order,
            "ljung_box": lb, "arch": arch, "garch": garch, "forecast_log": out, "forecast": level,
            "fitted": np.exp(fitted.iloc[13:]), "resid": resid}


def backtest(df: pd.DataFrame, col: str, test_months: int = 24) -> dict:
    """Fit on all but the last `test_months`, forecast them, report MAPE vs. a seasonal-naive benchmark."""
    y = df[col].dropna()
    train, test = y.iloc[:-test_months], y.iloc[-test_months:]
    model, _ = select_arima(train)
    pred = model.get_forecast(test_months).predicted_mean.values
    naive = y.shift(12).iloc[-test_months:].values
    actual = np.exp(test.values)
    mape = lambda f: float(np.mean(np.abs(np.exp(f) - actual) / actual) * 100)  # noqa: E731
    return {"arima_mape": mape(pred), "seasonal_naive_mape": mape(naive), "test_start": test.index[0],
            "pred": pd.Series(np.exp(pred), index=test.index), "actual": pd.Series(actual, index=test.index)}
