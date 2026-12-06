"""Download and merge the monthly dataset.

Sources
-------
EIA:
    MGFUPUS2          US product supplied of finished motor gasoline (thousand barrels/day): consumption
FRED (official API with FRED_API_KEY; public CSV endpoint otherwise):
    APU000074714      Average price, gasoline, unleaded regular, US city average ($/gal)
    TRFVOLUSM227NFWA  Vehicle miles traveled (millions of miles, NSA), secondary demand measure
    DSPIC96           Real disposable personal income (billions of chained 2017 $)
    CPIAUCSL          CPI-U, all items (1982-84=100)
yfinance:
    CL=F              WTI crude oil front-month futures ($/bbl), monthly mean of daily closes
    XLE               Energy Select Sector SPDR ETF, monthly mean of daily closes
Caldara & Iacoviello Geopolitical Risk Index (GPR), monthly:
    https://www.matteoiacoviello.com/gpr_files/data_gpr_export.xls
War dummies are built from the WAR_PERIODS table below.
"""
from __future__ import annotations

import io
import os
import re
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

FRED_SERIES = {
    "gas_price": "APU000074714",
    "vmt": "TRFVOLUSM227NFWA",
    "income": "DSPIC96",
    "cpi": "CPIAUCSL",
}
# Tried in order if the main ID is unavailable (FRED occasionally renames or retires series).
FRED_FALLBACKS = {
    "gas_price": ["GASREGCOVM", "GASREGM"],
    "income": ["W875RX1"],
}
OPTIONAL = {"vmt"}
YF_TICKERS = {"wti": "CL=F", "xle": "XLE"}
# FRED has no monthly gasoline quantity series (its PCE gasoline data is quarterly), so consumption comes from
# EIA's own monthly series: US product supplied of finished motor gasoline, thousand barrels per day. The
# spreadsheet download needs no key. If it fails, vehicle miles traveled (FRED) stands in as a driving proxy.
EIA_GASOLINE_XLS = "https://www.eia.gov/dnav/pet/hist_xls/MGFUPUS2m.xls"
GPR_URL = "https://www.matteoiacoviello.com/gpr_files/data_gpr_export.xls"
FRED_CSV = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}"
FRED_API = "https://api.stlouisfed.org/fred/series/observations"

# Major conflicts with plausible oil-market or US-demand relevance.
# End=None means ongoing at the time of the last observation.
WAR_PERIODS = {
    "war_afghanistan": ("2001-10", "2021-08"),
    "war_iraq": ("2003-03", "2011-12"),
    "war_libya": ("2011-02", "2011-10"),
    "war_isis": ("2014-08", "2017-12"),
    "war_russia_ukraine": ("2022-02", None),
    "war_israel_gaza": ("2023-10", None),
    "war_israel_iran": ("2025-06", "2025-06"),
}
# Non-war shock control, used so COVID lockdown months are not mistaken for price effects.
COVID_PERIOD = ("2020-03", "2020-06")

DEFAULT_START = "2000-09"  # first full month of CL=F futures history on Yahoo
DATA_DIR = Path(__file__).resolve().parent.parent / "data"
MERGED_CSV = DATA_DIR / "merged_monthly.csv"


# ---------------------------------------------------------------- fetchers
def fred_api_key() -> str | None:
    """FRED API key from FRED_API_KEY in the environment, Streamlit secrets or Colab secrets.

    Whitespace is stripped: a key pasted with a trailing newline makes FRED answer 400 Bad Request.
    """
    key = os.environ.get("FRED_API_KEY")
    if not key:
        try:
            import streamlit as st

            key = st.secrets.get("FRED_API_KEY")
        except Exception:
            key = None
    if not key:
        try:
            from google.colab import userdata  # type: ignore

            key = userdata.get("FRED_API_KEY")
        except Exception:
            key = None
    return key.strip() if key else None


def fetch_fred(series_id: str, retries: int = 3) -> pd.Series:
    """Official FRED API when a key is available (works from cloud machines); else the public CSV endpoint."""
    import time

    import requests

    key = fred_api_key()
    if not key:
        retries = 1  # the public endpoint often times out from cloud machines; fail fast and say why
    last = None
    for attempt in range(retries):
        try:
            if key:
                r = requests.get(FRED_API, timeout=60, params={
                    "series_id": series_id, "api_key": key, "file_type": "json"})
                r.raise_for_status()
                obs = pd.DataFrame(r.json()["observations"])
                s = pd.to_numeric(obs["value"], errors="coerce")  # FRED marks missing values as "."
                s.index = pd.to_datetime(obs["date"]).dt.to_period("M")
            else:
                r = requests.get(FRED_CSV.format(sid=series_id), timeout=20, headers={"User-Agent": "Mozilla/5.0"})
                r.raise_for_status()
                df = pd.read_csv(io.StringIO(r.text))
                s = pd.to_numeric(df[series_id], errors="coerce")
                s.index = pd.to_datetime(df[df.columns[0]]).dt.to_period("M")
            return s.dropna()
        except Exception as exc:
            last = exc
            if getattr(getattr(exc, "response", None), "status_code", None) in (400, 404):
                break  # series does not exist; no point retrying
            time.sleep(2 * (attempt + 1))
    raise last


def fetch_eia_gasoline() -> pd.Series:
    import requests

    r = requests.get(EIA_GASOLINE_XLS, timeout=60, headers={"User-Agent": "Mozilla/5.0"})
    r.raise_for_status()
    raw = pd.read_excel(io.BytesIO(r.content), sheet_name="Data 1", skiprows=2)
    s = pd.to_numeric(raw.iloc[:, 1], errors="coerce")
    s.index = pd.to_datetime(raw.iloc[:, 0]).dt.to_period("M")
    return s.dropna()


def redact(text: str) -> str:
    """Never let an API key reach a log file."""
    return re.sub(r"(api_key=)[^&\s)]+", r"\1REDACTED", str(text))


def fetch_yf_monthly(ticker: str, start: str = "1998-01-01") -> pd.Series:
    import yfinance as yf

    px = yf.download(ticker, start=start, progress=False, auto_adjust=True)
    close = px["Close"]
    if isinstance(close, pd.DataFrame):  # newer yfinance returns a column per ticker
        close = close.iloc[:, 0]
    m = close.groupby(close.index.to_period("M")).mean()
    return m.dropna()


def fetch_gpr() -> pd.DataFrame:
    raw = pd.read_excel(GPR_URL)
    raw["month"] = pd.to_datetime(raw["month"]).dt.to_period("M")
    keep = {"GPR": "gpr", "GPRT": "gpr_threats", "GPRA": "gpr_acts"}
    out = raw.set_index("month")[[c for c in keep if c in raw.columns]].rename(columns=keep)
    return out.dropna(how="all")


def war_dummies(index: pd.PeriodIndex) -> pd.DataFrame:
    out = pd.DataFrame(index=index)
    for name, (a, b) in WAR_PERIODS.items():
        start = pd.Period(a, "M")
        end = pd.Period(b, "M") if b else index.max()
        out[name] = ((index >= start) & (index <= end)).astype(int)
    out["any_war"] = out.max(axis=1)
    a, b = COVID_PERIOD
    out["covid_shock"] = ((index >= pd.Period(a, "M")) & (index <= pd.Period(b, "M"))).astype(int)
    return out


# ---------------------------------------------------------------- features
def add_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    base_cpi = df["cpi"].iloc[-1]  # express real prices in latest-month dollars
    df["real_gas_price"] = df["gas_price"] * base_cpi / df["cpi"]
    df["real_wti"] = df["wti"] * base_cpi / df["cpi"]
    df["ln_q"] = np.log(df["gas_consumption"])
    df["ln_p"] = np.log(df["real_gas_price"])
    df["ln_y"] = np.log(df["income"])
    df["ln_wti"] = np.log(df["real_wti"])
    df["ln_xle"] = np.log(df["xle"])
    df["ln_gpr"] = np.log(df["gpr"])
    m = df.index.month
    df["month"] = m
    df["sin12"] = np.sin(2 * np.pi * m / 12)
    df["cos12"] = np.cos(2 * np.pi * m / 12)
    df["trend"] = np.arange(len(df)) / 12.0
    df["inflation_yoy"] = df["cpi"].pct_change(12) * 100
    return df


def clean_series(s: pd.Series, name: str, log: list[str], max_gap: int = 2) -> pd.Series:
    """pandas cleaning for one monthly series: numeric, unique sorted months, positive, short gaps filled."""
    s = pd.to_numeric(s, errors="coerce").sort_index()
    dup = s.index.duplicated(keep="last")
    if dup.any():
        log.append(f"{name}: dropped {dup.sum()} duplicate months")
        s = s[~dup]
    full = pd.period_range(s.index.min(), s.index.max(), freq="M")
    s = s.reindex(full)
    bad = s <= 0
    if bad.any():  # logs need positive values (e.g. a negative WTI print)
        log.append(f"{name}: {int(bad.sum())} non-positive values set to NaN")
        s[bad] = np.nan
    n_missing = int(s.isna().sum())
    if n_missing:
        s = s.interpolate(limit=max_gap, limit_area="inside")
        log.append(f"{name}: {n_missing} missing months, {n_missing - int(s.isna().sum())} filled by "
                   f"linear interpolation (gaps <= {max_gap})")
    return s


def merge_sources(fred: dict[str, pd.Series], yf: dict[str, pd.Series], gpr: pd.DataFrame,
                  start: str = DEFAULT_START) -> pd.DataFrame:
    """Clean each source with pandas, align on a monthly PeriodIndex, add dummies and features."""
    log: list[str] = []
    parts = {k: clean_series(v, k, log) for k, v in {**fred, **yf}.items()}
    parts.update({c: clean_series(gpr[c], c, log) for c in gpr.columns})
    df = pd.concat(parts, axis=1).sort_index()
    df = df[df.index >= pd.Period(start, "M")]
    core = ["gas_price", "gas_consumption", "income", "cpi", "wti", "xle", "gpr"]
    before = len(df)
    df = df.dropna(subset=core)
    log.append(f"kept {len(df)} of {before} months with all core series "
               f"({df.index.min()} to {df.index.max()}); trailing months wait on the slowest release")
    df = df.join(war_dummies(df.index))
    df.index.name = "month"
    out = add_features(df)
    out.attrs["cleaning_log"] = log
    return out


def fetch_fred_with_fallback(key: str, log: list[str]) -> pd.Series | None:
    for sid in [FRED_SERIES[key]] + FRED_FALLBACKS.get(key, []):
        try:
            s = fetch_fred(sid)
            log.append(f"{key}: FRED {sid}, {len(s)} obs")
            return s
        except Exception as exc:
            log.append(f"{key}: FRED {sid} failed ({redact(exc)})")
    if key in OPTIONAL:
        return None
    raise RuntimeError(f"No FRED series available for {key}: " + "; ".join(log))


def build_live(start: str = DEFAULT_START) -> pd.DataFrame:
    """Download every source, report all failures together, then clean and merge."""
    log: list[str] = [f"FRED via {'official API (key found)' if fred_api_key() else 'public CSV endpoint (no key)'}"]
    errors = []
    fred = {}
    for k in FRED_SERIES:
        try:
            s = fetch_fred_with_fallback(k, log)
            if s is not None:
                fred[k] = s
        except Exception as exc:
            errors.append(redact(exc)[:300])
    try:
        fred["gas_consumption"] = fetch_eia_gasoline()
        log.append(f"gas_consumption: EIA MGFUPUS2 (thousand barrels/day), {len(fred['gas_consumption'])} months")
    except Exception as exc:
        if "vmt" in fred:
            fred["gas_consumption"] = fred["vmt"]
            log.append(f"gas_consumption: EIA download failed ({redact(exc)[:120]}); using vehicle miles traveled instead")
        else:
            errors.append(f"EIA gasoline: {redact(exc)}"[:300])
    yf = {}
    for k, t in YF_TICKERS.items():
        try:
            yf[k] = fetch_yf_monthly(t)
            log.append(f"{k}: yfinance {t}, {len(yf[k])} months")
        except Exception as exc:
            errors.append(f"yfinance {t}: {exc}"[:300])
    try:
        gpr = fetch_gpr()
        log.append(f"gpr: {len(gpr)} months")
    except Exception as exc:
        errors.append(f"GPR: {exc}"[:300])
    print("\n".join(log))
    if errors:
        raise RuntimeError("Downloads failed:\n- " + "\n- ".join(errors))
    out = merge_sources(fred, yf, gpr, start)
    out.attrs["cleaning_log"] = log + out.attrs["cleaning_log"]
    return out


# ---------------------------------------------------------------- synthetic
def build_synthetic(start: str = DEFAULT_START, end: str = "2026-10", seed: int = 7) -> pd.DataFrame:
    """Offline stand-in with the same columns, for tests and when sources are unreachable.

    Numbers are simulated, not real. Never report results computed from this data.
    """
    rng = np.random.default_rng(seed)
    idx = pd.period_range(start, end, freq="M")
    n = len(idx)
    t = np.arange(n)
    cpi = 175 * np.exp(0.0021 * t + np.cumsum(rng.normal(0, 0.002, n)))
    ln_wti_real = np.log(60) + np.cumsum(rng.normal(0, 0.08, n)) * 0.6
    ln_wti_real = ln_wti_real - 0.02 * (ln_wti_real - np.log(70)).cumsum() / np.arange(1, n + 1)
    wti = np.exp(ln_wti_real) * cpi / cpi[-1]
    gas_real = 0.9 + 0.028 * np.exp(ln_wti_real) + rng.normal(0, 0.08, n)
    gas_price = gas_real * cpi / cpi[-1]
    income = 9000 * np.exp(0.0016 * t + rng.normal(0, 0.004, n))
    gpr = np.exp(np.log(95) + 0.25 * np.sin(t / 9) + rng.normal(0, 0.18, n))
    wd = war_dummies(idx)
    gpr *= np.exp(0.5 * wd["war_russia_ukraine"].values * (t > 0) * np.exp(-np.maximum(0, t - np.argmax(wd["war_russia_ukraine"].values)) / 6))
    m = idx.month.values
    e = np.zeros(n)
    for i in range(1, n):
        e[i] = 0.5 * e[i - 1] + rng.normal(0, 0.012)
    ln_q = (2.0 - 0.18 * np.log(gas_real) + 0.25 * np.log(income) + 0.035 * np.sin(2 * np.pi * (m - 3) / 12)
            - 0.15 * wd["covid_shock"].values - 0.01 * wd["any_war"].values + e)
    vol = np.where(t > n * 0.7, 0.06, 0.025)  # volatility shift so ARCH effects exist
    xle = 50 * np.exp(0.4 * (ln_wti_real - ln_wti_real.mean()) + np.cumsum(rng.normal(0.002, 0.03, n)))
    df = pd.DataFrame({
        "gas_price": gas_price * np.exp(rng.normal(0, vol)),
        "gas_consumption": np.exp(ln_q) * 100 / np.exp(ln_q).mean(),
        "vmt": 250000 * np.exp(ln_q - ln_q.mean()),
        "income": income, "cpi": cpi, "wti": wti, "xle": xle,
        "gpr": gpr, "gpr_threats": gpr * 1.05, "gpr_acts": gpr * 0.9,
    }, index=idx)
    df = df.join(wd)
    df.index.name = "month"
    out = add_features(df)
    out.attrs["synthetic"] = True
    return out


# ---------------------------------------------------------------- entry
def save(df: pd.DataFrame, path: Path = MERGED_CSV) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    out = df.copy()
    out.index = out.index.astype(str)
    out.to_csv(path)
    return path


def load_csv(path: Path | str = MERGED_CSV) -> pd.DataFrame:
    df = pd.read_csv(path)
    df["month"] = pd.PeriodIndex(df["month"], freq="M")
    return df.set_index("month")


def load(prefer: str = "auto") -> pd.DataFrame:
    """Return the merged monthly frame.

    prefer="auto" tries, in order:
      1. data/merged_monthly.csv, if present (written by scripts/build_dataset.py)
      2. a live download from FRED / yfinance / GPR, cleaned with pandas
      3. synthetic data, with a warning (offline testing only)
    Set GASDEMAND_OFFLINE=1 to force synthetic data.
    """
    if os.environ.get("GASDEMAND_OFFLINE") == "1" or prefer == "synthetic":
        return build_synthetic()
    if prefer in ("auto", "csv") and MERGED_CSV.exists():
        df = load_csv()
        df.attrs["synthetic"] = False
        return df
    try:
        df = build_live()
        df.attrs["synthetic"] = False
        return df
    except Exception as exc:  # network blocked, source moved, etc.
        if prefer == "live":
            raise
        warnings.warn(f"Live download failed ({exc!r}); using SYNTHETIC data.")
        return build_synthetic()
