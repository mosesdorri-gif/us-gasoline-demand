"""Save and load fitted models with joblib, so the app does not refit on startup.

scripts/run_analysis.py calls save_all() on the full sample during every refresh; the Streamlit app calls
load_all() and only refits when the user narrows the history window. Library versions are pinned in
requirements.txt because pickled models must be loaded with the versions that wrote them.
"""
from __future__ import annotations

import json
import platform
from datetime import datetime, timezone
from pathlib import Path

import joblib

MODEL_DIR = Path(__file__).resolve().parent.parent / "models"
FILES = {
    "regression": "regression.joblib",      # OLS + diagnostics, HAC/robust refits, Ridge/Lasso comparison
    "research": "research.joblib",          # interaction models, rolling elasticity, 2SLS
    "classifier": "classifier.joblib",      # logistic regression + random forest pipelines and metrics
    "regimes": "regimes.joblib",            # PCA + K-means regimes
    "forecast_ln_q": "forecast_ln_q.joblib",  # ARIMA (+ GARCH if the ARCH test rejected), consumption
    "forecast_ln_p": "forecast_ln_p.joblib",  # same for the real gasoline price
    "lstm_ln_q": "lstm_ln_q.joblib",          # NumPy LSTM ensemble (weights + scaling), consumption
    "lstm_ln_p": "lstm_ln_p.joblib",          # same for the real gasoline price
}


def _versions() -> dict:
    import arch
    import linearmodels
    import numpy
    import pandas
    import scipy
    import sklearn
    import statsmodels

    mods = {"numpy": numpy, "pandas": pandas, "scipy": scipy, "statsmodels": statsmodels,
            "scikit-learn": sklearn, "arch": arch, "linearmodels": linearmodels, "joblib": joblib}
    return {k: getattr(v, "__version__", "?") for k, v in mods.items()} | {"python": platform.python_version()}


def slim_forecast(ts: dict) -> dict:
    """Keep the fitted ARIMA as its specification and estimated parameters instead of the full results object.

    The statsmodels results object stores the whole Kalman smoother output (about 16 MB). rebuild_arima() turns
    the spec + params back into a working model in well under a second, with identical forecasts.
    """
    m = ts["model"]
    out = {k: v for k, v in ts.items() if k != "model"}
    out["arima"] = {"order": m.model.order, "seasonal_order": m.model.seasonal_order, "trend": m.model.trend,
                    "params": m.params, "aic": m.aic, "bic": m.bic, "summary": m.summary().as_text()}
    return out


def rebuild_arima(ts: dict, y):
    """Recreate the saved ARIMA on series y (PeriodIndex) with the stored parameters, without re-estimating."""
    from statsmodels.tsa.arima.model import ARIMA

    a = ts["arima"]
    y = y.copy()
    y.index = y.index.to_timestamp()
    y = y.asfreq("MS")
    return ARIMA(y, order=a["order"], seasonal_order=a["seasonal_order"], trend=a["trend"]).filter(a["params"])


def save_all(objs: dict, sample: tuple[str, str], n: int, model_dir: Path = MODEL_DIR) -> Path:
    model_dir.mkdir(parents=True, exist_ok=True)
    for key, fname in FILES.items():
        if key in objs:
            obj = slim_forecast(objs[key]) if key.startswith("forecast_") else objs[key]
            joblib.dump(obj, model_dir / fname, compress=3)
    meta = {"trained_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "sample_start": sample[0],
            "sample_end": sample[1], "n_months": n, "versions": _versions(), "files": FILES}
    (model_dir / "meta.json").write_text(json.dumps(meta, indent=2))
    return model_dir


def load_all(model_dir: Path = MODEL_DIR) -> dict | None:
    """Return {'meta': ..., key: object} or None if models are missing or unreadable (e.g. version mismatch)."""
    meta_path = model_dir / "meta.json"
    if not meta_path.exists():
        return None
    try:
        out = {"meta": json.loads(meta_path.read_text())}
        for key, fname in FILES.items():
            path = model_dir / fname
            if path.exists():
                out[key] = joblib.load(path)
        return out
    except Exception as exc:  # caller falls back to refitting
        return {"meta": None, "error": repr(exc)}
