"""Numerical methods around the OLS demand model.

- Linear-algebra solvers: normal equations vs. QR vs. SVD, and the conditioning of X'X.
- Maximum likelihood by Newton-Raphson (analytic gradient and Hessian) and by BFGS (quasi-Newton),
  both checked against the closed-form OLS answer.
- Analytic Hessian vs. a finite-difference Hessian.
- Moving-block bootstrap confidence interval for the price elasticity (keeps autocorrelation intact).
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import optimize
from statsmodels.tools.numdiff import approx_hess


def solvers(res) -> pd.DataFrame:
    X, y = res.model.exog, res.model.endog
    b_ne = np.linalg.solve(X.T @ X, X.T @ y)
    Q, Rm = np.linalg.qr(X)
    b_qr = np.linalg.solve(Rm, Q.T @ y)
    b_svd, *_ = np.linalg.lstsq(X, y, rcond=None)
    ref = res.params.values
    return pd.DataFrame({
        "method": ["Normal equations (X'X)^-1 X'y", "QR decomposition", "SVD (lstsq)"],
        "max_abs_diff_vs_statsmodels": [np.abs(b - ref).max() for b in (b_ne, b_qr, b_svd)],
    }).set_index("method").assign(cond_X=np.linalg.cond(X), cond_XtX=np.linalg.cond(X.T @ X))


def _negloglik(theta, X, y):
    beta, log_s = theta[:-1], theta[-1]
    e = y - X @ beta
    n = len(y)
    return 0.5 * n * np.log(2 * np.pi) + n * log_s + 0.5 * (e @ e) / np.exp(2 * log_s)


def _grad(theta, X, y):
    beta, log_s = theta[:-1], theta[-1]
    e = y - X @ beta
    s2 = np.exp(2 * log_s)
    return np.r_[-(X.T @ e) / s2, len(y) - (e @ e) / s2]


def newton_raphson(res, tol: float = 1e-10, max_iter: int = 50) -> dict:
    """Newton-Raphson on the log-likelihood in beta (sigma^2 profiled out), starting from zero."""
    X, y = res.model.exog, res.model.endog
    beta = np.zeros(X.shape[1])
    path = []
    for it in range(1, max_iter + 1):
        e = y - X @ beta
        s2 = (e @ e) / len(y)
        grad = X.T @ e / s2                 # d logL / d beta
        hess = -(X.T @ X) / s2              # d2 logL / d beta d beta'
        step = np.linalg.solve(hess, grad)
        beta = beta - step
        path.append(float(np.abs(step).max()))
        if path[-1] < tol:
            break
    return {"iterations": it, "step_sizes": path, "max_abs_diff_vs_ols": float(np.abs(beta - res.params.values).max())}


def bfgs(res) -> dict:
    X, y = res.model.exog, res.model.endog
    theta0 = np.r_[np.zeros(X.shape[1]), np.log(y.std())]
    out = optimize.minimize(_negloglik, theta0, args=(X, y), method="BFGS", jac=_grad,
                            options={"gtol": 1e-4, "maxiter": 5000})
    return {"converged": bool(out.success), "message": str(out.message), "iterations": int(out.nit),
            "max_abs_diff_vs_ols": float(np.abs(out.x[:-1] - res.params.values).max()),
            "sigma_mle": float(np.exp(out.x[-1])), "sigma_ols_mle": float(np.sqrt(res.ssr / res.nobs))}


def hessian_check(res) -> dict:
    """Analytic Hessian (statsmodels) vs. central finite differences of the profile log-likelihood."""
    X = res.model.exog
    analytic = -(X.T @ X) / (res.ssr / res.nobs)
    numeric = approx_hess(res.params.values, res.model.loglike)
    rel = np.linalg.norm(analytic - numeric) / np.linalg.norm(analytic)  # Frobenius-norm relative error
    return {"rel_frobenius_diff": float(rel), "analytic_diag": np.diag(analytic), "numeric_diag": np.diag(numeric)}


def block_bootstrap(res, coef: str = "ln_p", block: int = 12, reps: int = 999, seed: int = 0) -> dict:
    """Moving-block bootstrap of (X, y) rows: resample blocks of `block` consecutive months."""
    X, y = res.model.exog, res.model.endog
    n = len(y)
    j = list(res.params.index).index(coef)
    rng = np.random.default_rng(seed)
    starts = np.arange(n - block + 1)
    draws = np.empty(reps)
    for r in range(reps):
        idx = np.concatenate([np.arange(s, s + block) for s in rng.choice(starts, n // block + 1)])[:n]
        b, *_ = np.linalg.lstsq(X[idx], y[idx], rcond=None)
        draws[r] = b[j]
    lo, hi = np.percentile(draws, [2.5, 97.5])
    return {"coef": coef, "estimate": float(res.params[coef]), "boot_se": float(draws.std(ddof=1)),
            "ci_95": (float(lo), float(hi)), "ols_se": float(res.bse[coef]), "draws": draws}


def run_all(res) -> dict:
    return {"solvers": solvers(res), "newton": newton_raphson(res), "bfgs": bfgs(res),
            "hessian_check": hessian_check(res), "bootstrap": block_bootstrap(res)}
