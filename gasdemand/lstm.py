"""LSTM forecasts of a monthly log series, written in NumPy (forward pass, backpropagation through time, Adam).

Why NumPy and not PyTorch/TensorFlow: the network is tiny (one layer, 16 units, ~300 training windows), so a
from-scratch version trains in seconds, keeps the Streamlit app light enough for Community Cloud, and makes every
step inspectable. `gradient_check()` compares the analytic gradients with finite differences.

Set-up. Target: z_t = y_t - y_{t-d}, standardized with the training mean and SD. d = 12 (year-over-year log change) for
consumption, which removes trend and seasonality like the seasonal difference in SARIMA; d = 1 (monthly log
change) for the price, which has no stable seasonal pattern. See DIFF_LAG.
Input at each of the last `lookback` months: z, plus sin/cos of the calendar month.
Output: z for the next 12 months at once (direct multi-horizon "MIMO" head), so no errors are fed back for
h <= 12. Levels are rebuilt as y_{T+h} = y_{T+h-d} + z_{T+h}. Horizons beyond 12 apply the network again to its
own forecasts.
Training: MSE, Adam, gradient-norm clipping, early stopping on the last 15% of windows (chronological), and an
ensemble of seeds averaged to cut the variance that comes from random initialization.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

HORIZON = 12
DIFF_LAG = {"ln_q": 12, "ln_p": 1}


# ---------------------------------------------------------------- network
def _sigmoid(x):
    return 0.5 * (1.0 + np.tanh(0.5 * x))  # numerically stable


def init_params(n_in: int, n_hidden: int, n_out: int, rng: np.random.Generator) -> dict:
    k = 1.0 / np.sqrt(n_hidden)
    p = {
        "Wx": rng.uniform(-k, k, (n_in, 4 * n_hidden)),
        "Wh": rng.uniform(-k, k, (n_hidden, 4 * n_hidden)),
        "b": np.zeros(4 * n_hidden),
        "Wy": rng.uniform(-k, k, (n_hidden, n_out)),
        "by": np.zeros(n_out),
    }
    p["b"][n_hidden:2 * n_hidden] = 1.0  # forget-gate bias 1: remember by default
    return p


def forward(p: dict, X: np.ndarray):
    """X: (batch, time, features). Gate order in the stacked weights: input, forget, output, candidate."""
    B, T, _ = X.shape
    H = p["Wh"].shape[0]
    h, c = np.zeros((B, H)), np.zeros((B, H))
    cache = []
    for t in range(T):
        a = X[:, t] @ p["Wx"] + h @ p["Wh"] + p["b"]
        i, f, o = _sigmoid(a[:, :H]), _sigmoid(a[:, H:2 * H]), _sigmoid(a[:, 2 * H:3 * H])
        g = np.tanh(a[:, 3 * H:])
        c_prev, h_prev = c, h
        c = f * c_prev + i * g
        tc = np.tanh(c)
        h = o * tc
        cache.append((X[:, t], h_prev, c_prev, i, f, o, g, tc))
    return h @ p["Wy"] + p["by"], (cache, h)


def loss_and_grads(p: dict, X: np.ndarray, Y: np.ndarray, l2: float = 0.0):
    out, (cache, h_last) = forward(p, X)
    B = X.shape[0]
    diff = out - Y
    loss = float(np.mean(diff ** 2)) + l2 * float(np.sum(p["Wx"] ** 2) + np.sum(p["Wh"] ** 2))
    d_out = 2.0 * diff / diff.size
    g = {k: np.zeros_like(v) for k, v in p.items()}
    g["Wy"] = h_last.T @ d_out
    g["by"] = d_out.sum(axis=0)
    dh = d_out @ p["Wy"].T
    dc = np.zeros_like(dh)
    for x, h_prev, c_prev, i, f, o, gg, tc in reversed(cache):
        do = dh * tc
        dc = dc + dh * o * (1 - tc ** 2)
        di, df, dg = dc * gg, dc * c_prev, dc * i
        da = np.hstack([di * i * (1 - i), df * f * (1 - f), do * o * (1 - o), dg * (1 - gg ** 2)])
        g["Wx"] += x.T @ da
        g["Wh"] += h_prev.T @ da
        g["b"] += da.sum(axis=0)
        dh = da @ p["Wh"].T
        dc = dc * f
    g["Wx"] += 2 * l2 * p["Wx"]
    g["Wh"] += 2 * l2 * p["Wh"]
    _ = B
    return loss, g


def gradient_check(seed: int = 0, eps: float = 1e-6) -> float:
    """Max relative error between analytic and central finite-difference gradients on a random problem."""
    rng = np.random.default_rng(seed)
    X, Y = rng.normal(size=(5, 7, 3)), rng.normal(size=(5, 4))
    p = init_params(3, 6, 4, rng)
    _, g = loss_and_grads(p, X, Y, l2=1e-3)
    worst = 0.0
    for k in p:
        flat = p[k].ravel()
        for j in rng.choice(flat.size, size=min(flat.size, 12), replace=False):
            old = flat[j]
            flat[j] = old + eps
            lp, _ = loss_and_grads(p, X, Y, l2=1e-3)
            flat[j] = old - eps
            lm, _ = loss_and_grads(p, X, Y, l2=1e-3)
            flat[j] = old
            num = (lp - lm) / (2 * eps)
            ana = g[k].ravel()[j]
            worst = max(worst, abs(num - ana) / max(1e-8, abs(num) + abs(ana)))
    return worst


def train(X, Y, n_hidden=16, epochs=400, lr=0.01, l2=1e-4, clip=5.0, val_frac=0.15, patience=40, seed=0,
          init=None):
    """Full-batch Adam with early stopping on the chronologically last windows. Returns (params, history)."""
    rng = np.random.default_rng(seed)
    p = {k: v.copy() for k, v in init.items()} if init else init_params(X.shape[2], n_hidden, Y.shape[1], rng)
    n_val = max(1, int(len(X) * val_frac))
    Xt, Yt, Xv, Yv = X[:-n_val], Y[:-n_val], X[-n_val:], Y[-n_val:]
    m = {k: np.zeros_like(v) for k, v in p.items()}
    v = {k: np.zeros_like(v) for k, v in p.items()}
    b1, b2 = 0.9, 0.999
    best, best_p, wait, hist = np.inf, p, 0, []
    for ep in range(1, epochs + 1):
        loss, g = loss_and_grads(p, Xt, Yt, l2)
        norm = np.sqrt(sum(np.sum(x ** 2) for x in g.values()))
        scale = min(1.0, clip / (norm + 1e-12))
        for k in p:
            gk = g[k] * scale
            m[k] = b1 * m[k] + (1 - b1) * gk
            v[k] = b2 * v[k] + (1 - b2) * gk ** 2
            p[k] = p[k] - lr * (m[k] / (1 - b1 ** ep)) / (np.sqrt(v[k] / (1 - b2 ** ep)) + 1e-8)
        val = float(np.mean((forward(p, Xv)[0] - Yv) ** 2))
        hist.append((loss, val))
        if val < best - 1e-6:
            best, best_p, wait = val, {k: x.copy() for k, x in p.items()}, 0
        else:
            wait += 1
            if wait >= patience:
                break
    return best_p, pd.DataFrame(hist, columns=["train_mse", "val_mse"])


# ---------------------------------------------------------------- forecasting model
@dataclass
class LSTMForecaster:
    lookback: int = 24
    diff_lag: int = 12
    n_hidden: int = 16
    n_seeds: int = 5
    epochs: int = 400
    lr: float = 0.01
    l2: float = 1e-4
    seed: int = 0
    params: list = field(default_factory=list)
    mu: float = 0.0
    sd: float = 1.0
    history: list = field(default_factory=list)

    @staticmethod
    def _features(z: np.ndarray, months: np.ndarray) -> np.ndarray:
        return np.column_stack([z, np.sin(2 * np.pi * months / 12), np.cos(2 * np.pi * months / 12)])

    def _windows(self, zs: np.ndarray, months: np.ndarray):
        F = self._features(zs, months)
        L = self.lookback
        idx = range(L, len(zs) - HORIZON + 1)
        X = np.stack([F[t - L:t] for t in idx])
        Y = np.stack([zs[t:t + HORIZON] for t in idx])
        return X, Y

    def fit(self, y: pd.Series, warm: "LSTMForecaster | None" = None) -> "LSTMForecaster":
        """y: monthly log series with a PeriodIndex. warm: a previous fit whose weights start the training."""
        z = (y - y.shift(self.diff_lag)).dropna()
        self.mu, self.sd = float(z.mean()), float(z.std())
        zs = (z.to_numpy() - self.mu) / self.sd
        X, Y = self._windows(zs, z.index.month.to_numpy())
        if len(X) < 30:
            raise ValueError(f"only {len(X)} training windows; need a longer history")
        self.params, self.history = [], []
        for s in range(self.n_seeds):
            init = warm.params[s] if warm is not None and len(warm.params) > s else None
            p, h = train(X, Y, self.n_hidden, self.epochs if init is None else self.epochs // 2, self.lr, self.l2,
                         seed=self.seed + s, init=init)
            self.params.append(p)
            self.history.append(h)
        return self

    def _predict_z(self, zs_hist: np.ndarray, months_hist: np.ndarray) -> np.ndarray:
        x = self._features(zs_hist[-self.lookback:], months_hist[-self.lookback:])[None]
        return np.mean([forward(p, x)[0][0] for p in self.params], axis=0)

    def forecast(self, y: pd.Series, horizon: int = HORIZON, members: bool = False):
        """Forecast y (log level) for `horizon` months after its last observation."""
        z = (y - y.shift(self.diff_lag)).dropna()
        zs = (z.to_numpy() - self.mu) / self.sd
        months = z.index.month.to_numpy()
        last = y.index[-1]
        out_z = []
        while len(out_z) < horizon:
            pz = self._predict_z(zs, months)
            step_months = np.array([(last + len(out_z) + k + 1).month for k in range(HORIZON)])
            out_z.extend(pz.tolist())
            zs, months = np.r_[zs, pz], np.r_[months, step_months]
        zf = np.array(out_z[:horizon]) * self.sd + self.mu
        idx = pd.period_range(last + 1, periods=horizon, freq="M")
        level = pd.concat([y, pd.Series(np.nan, index=idx)])
        for k, t in enumerate(idx):
            level[t] = level[t - self.diff_lag] + zf[k]
        fc = level[idx].rename("mean")
        if not members:
            return fc
        return fc, self._member_spread(y, horizon)

    def _member_spread(self, y: pd.Series, horizon: int) -> pd.DataFrame:
        """Each seed's forecast on its own: a rough picture of model uncertainty (not a calibrated interval)."""
        cols = {}
        for s, p in enumerate(self.params):
            one = LSTMForecaster(self.lookback, self.diff_lag, self.n_hidden, 1, params=[p], mu=self.mu, sd=self.sd)
            cols[f"seed_{s}"] = one.forecast(y, horizon)
        return pd.DataFrame(cols)


def residual_interval(model: LSTMForecaster, y: pd.Series, n_back: int = 36, horizon: int = HORIZON,
                      z: float = 1.959963984540054) -> pd.Series:
    """Empirical h-step error SD from pseudo-out-of-sample forecasts over the last n_back origins of the
    training data (weights fixed, so this understates uncertainty somewhat)."""
    errs = {h: [] for h in range(1, horizon + 1)}
    for o in range(len(y) - n_back - horizon, len(y) - 1):
        f = model.forecast(y.iloc[:o + 1], horizon)
        for h in range(1, horizon + 1):
            t = o + h
            if t < len(y):
                errs[h].append(y.iloc[t] - f.iloc[h - 1])
    return pd.Series({h: z * np.sqrt(np.mean(np.square(e))) for h, e in errs.items() if e})


def analyse(df: pd.DataFrame, col: str = "ln_q", horizon: int = 36, **kw) -> dict:
    """Fit on the whole series, forecast `horizon` months with approximate 95% bands (in levels)."""
    y = df[col].dropna()
    kw.setdefault("diff_lag", DIFF_LAG.get(col, 12))
    m = LSTMForecaster(**kw).fit(y)
    fc, spread = m.forecast(y, horizon, members=True)
    half = residual_interval(m, y, horizon=min(horizon, HORIZON))
    half = half.reindex(range(1, horizon + 1)).ffill().to_numpy()
    half = half * np.sqrt(np.maximum(1, np.arange(1, horizon + 1) / HORIZON))  # widen beyond 12 months
    log = pd.DataFrame({"mean": fc, "lower_95": fc - half, "upper_95": fc + half})
    return {"series": col, "model": m, "forecast_log": log, "forecast": np.exp(log), "members": np.exp(spread),
            "history": m.history}
