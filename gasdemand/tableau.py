"""Tidy CSV extracts for the Tableau dashboard (see tableau/README.md for the build guide).

scripts/run_analysis.py calls export() at the end of every refresh, so the extracts always match the report.
Every file is long or wide-tidy, with one row per month (or per month x series / model), real dates
(YYYY-MM-01) and plain column names, so Tableau reads them without any reshaping.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from .data import WAR_PERIODS

OUT_DIR = Path(__file__).resolve().parent.parent / "tableau"

WAR_NAMES = {
    "war_afghanistan": "Afghanistan", "war_iraq": "Iraq", "war_libya": "Libya", "war_isis": "ISIS campaign",
    "war_russia_ukraine": "Russia-Ukraine", "war_israel_gaza": "Israel-Gaza", "war_israel_iran": "Israel-Iran",
}
OIL_WARS = ["war_iraq", "war_libya", "war_russia_ukraine", "war_israel_gaza", "war_israel_iran"]

SERIES = {  # column: (label, unit)
    "gas_consumption": ("Gasoline consumption", "thousand barrels/day"),
    "gas_price": ("Retail gasoline price", "$/gal"),
    "real_gas_price": ("Real retail gasoline price", "$/gal, latest-month dollars"),
    "wti": ("WTI crude (CL=F)", "$/bbl"),
    "real_wti": ("Real WTI crude", "$/bbl, latest-month dollars"),
    "xle": ("Energy ETF XLE", "$"),
    "income": ("Real disposable income", "$bn, chained"),
    "cpi": ("CPI-U", "index 1982-84=100"),
    "inflation_yoy": ("CPI inflation, y/y", "%"),
    "gpr": ("Geopolitical Risk Index", "index"),
}
FORECAST_SERIES = {"ln_q": "Gasoline consumption", "ln_p": "Real retail gasoline price"}


def _date(idx: pd.PeriodIndex) -> pd.Series:
    return pd.Series(idx.to_timestamp().strftime("%Y-%m-%d"), index=idx)


def monthly(df: pd.DataFrame, regimes: dict | None = None, cls: dict | None = None) -> pd.DataFrame:
    out = pd.DataFrame({"month": _date(df.index), "year": df.index.year, "month_num": df.index.month})
    for c in SERIES:
        out[c] = df[c]
    out["gpr_high"] = (df["gpr"] >= df["gpr"].quantile(0.75)).astype(int)
    wars = [w for w in WAR_NAMES if w in df]
    out["any_war"] = df["any_war"]
    out["oil_war"] = df[[w for w in OIL_WARS if w in df]].max(axis=1)
    out["wars_active"] = df[wars].apply(lambda r: ", ".join(WAR_NAMES[w] for w in wars if r[w] == 1), axis=1)
    out["oil_war_name"] = df[[w for w in OIL_WARS if w in df]].apply(
        lambda r: ", ".join(WAR_NAMES[w] for w in OIL_WARS if w in r.index and r[w] == 1), axis=1)
    out["covid_shock"] = df["covid_shock"]
    if regimes is not None:
        lab = pd.Series(np.asarray(regimes["labels"]), index=regimes["pcs"].index)
        out["regime"] = lab.map(regimes["names"]).reindex(df.index)
        out["pc1"] = regimes["pcs"]["PC1"].reindex(df.index)
        out["pc2"] = regimes["pcs"]["PC2"].reindex(df.index)
    if cls is not None:
        out["high_demand"] = cls["labels"].reindex(df.index)
        if "Random forest" in cls["probs"]:  # test months only (the classifier never saw them)
            out["p_high_demand_rf_test"] = cls["probs"]["Random forest"].reindex(df.index)
    return out.reset_index(drop=True)


def monthly_long(df: pd.DataFrame) -> pd.DataFrame:
    m = _date(df.index)
    rows = [pd.DataFrame({"month": m.values, "series": label, "unit": unit, "value": df[c].values})
            for c, (label, unit) in SERIES.items()]
    return pd.concat(rows, ignore_index=True).dropna(subset=["value"])


def forecasts(df: pd.DataFrame, arima: dict, lstm: dict) -> pd.DataFrame:
    """Actuals and both models' forecasts in levels, one row per month x series x model."""
    rows = []
    for col, name in FORECAST_SERIES.items():
        hist = np.exp(df[col].dropna())
        rows.append(pd.DataFrame({"month": _date(hist.index).values, "series": name, "model": "Actual",
                                  "value": hist.values, "lower_95": np.nan, "upper_95": np.nan}))
        for model, src in [("ARIMA", arima), ("LSTM", lstm)]:
            if col not in src:
                continue
            f = src[col]["forecast"]
            rows.append(pd.DataFrame({"month": _date(f.index).values, "series": name, "model": model,
                                      "value": f["mean"].values, "lower_95": f["lower_95"].values,
                                      "upper_95": f["upper_95"].values}))
    return pd.concat(rows, ignore_index=True)


def evaluation(ev: dict) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Scores, Diebold-Mariano tests and every rolling-origin forecast, for all series."""
    scores, dms, fcs = [], [], []
    for col, e in ev.items():
        name = FORECAST_SERIES.get(col, col)
        s = e["scores"].stack(level="h", future_stack=True).reset_index()
        s.insert(0, "series", name)
        scores.append(s.rename(columns={"RMSE %": "rmse_pct", "MAE %": "mae_pct", "h": "horizon"}))
        d = e["dm"].reset_index().rename(columns={"h": "horizon", "ARIMA vs.": "benchmark", "DM stat": "dm_stat"})
        d.insert(0, "series", name)
        dms.append(d)
        f = e["forecasts"].melt(id_vars=["origin", "target", "h", "actual"], value_vars=e["models"],
                                var_name="model", value_name="forecast_log")
        f["origin"], f["target"] = _date(pd.PeriodIndex(f["origin"])).values, _date(pd.PeriodIndex(f["target"])).values
        f["actual"], f["forecast"] = np.exp(f["actual"]), np.exp(f["forecast_log"])
        f["error_pct"] = (f["forecast"] - f["actual"]) / f["actual"] * 100
        f.insert(0, "series", name)
        fcs.append(f.drop(columns="forecast_log").rename(columns={"h": "horizon"}))
    return (pd.concat(scores, ignore_index=True), pd.concat(dms, ignore_index=True),
            pd.concat(fcs, ignore_index=True))


def war_periods(df: pd.DataFrame) -> pd.DataFrame:
    last = df.index.max()
    rows = [{"war": WAR_NAMES[w], "start": str(pd.Period(a, "M").to_timestamp().date()),
             "end": str((pd.Period(b, "M") if b else last).to_timestamp().date()), "ongoing": b is None,
             "oil_relevant": w in OIL_WARS} for w, (a, b) in WAR_PERIODS.items()]
    return pd.DataFrame(rows)


def rolling_elasticity(rq: dict) -> pd.DataFrame:
    ro = rq["rolling"]
    return pd.DataFrame({"month": _date(ro.index).values, "elasticity": ro["elasticity"].values,
                         "lower_95": (ro["elasticity"] - 1.96 * ro["se"]).values,
                         "upper_95": (ro["elasticity"] + 1.96 * ro["se"]).values, "gpr_60m_avg": ro["gpr_avg"].values})


def export(df: pd.DataFrame, rq: dict, regimes: dict, cls: dict, arima: dict, lstm: dict, ev: dict,
           out_dir: Path = OUT_DIR) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    scores, dm, fcs = evaluation(ev)
    files = {
        "monthly.csv": monthly(df, regimes, cls), "monthly_long.csv": monthly_long(df),
        "forecasts.csv": forecasts(df, arima, lstm), "forecast_scores.csv": scores, "diebold_mariano.csv": dm,
        "rolling_origin_forecasts.csv": fcs, "war_periods.csv": war_periods(df),
        "rolling_elasticity.csv": rolling_elasticity(rq),
    }
    paths = []
    for name, t in files.items():
        p = out_dir / name
        t.to_csv(p, index=False, float_format="%.6g")
        paths.append(p)
    return paths
