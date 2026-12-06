"""Log-log demand regression and its diagnostics.

Model (constant elasticity):
    ln Q_t = b0 + b_p ln P_t + b_y ln Y_t + seasonality + geopolitics + shocks + e_t
b_p is the short-run price elasticity of gasoline demand, b_y the income elasticity.
"""
from __future__ import annotations

import warnings
from dataclasses import dataclass, field

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats
from statsmodels.stats.diagnostic import acorr_breusch_godfrey, het_breuschpagan, het_goldfeldquandt, het_white
from statsmodels.stats.outliers_influence import OLSInfluence, variance_inflation_factor
from statsmodels.stats.stattools import durbin_watson, jarque_bera, omni_normtest

Y = "ln_q"
BASE = ["ln_p", "ln_y", "sin12", "cos12", "covid_shock"]
GEO = ["ln_gpr", "war_iraq", "war_afghanistan", "war_russia_ukraine", "war_israel_gaza"]
MARKET = ["ln_wti", "ln_xle"]
FULL = BASE + GEO + MARKET


def _design(df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    X = df[cols].astype(float)
    X = X.loc[:, X.std() > 0]  # drop dummies that are constant in the chosen window
    return sm.add_constant(X)


def fit_ols(df: pd.DataFrame, cols: list[str], cov: str = "nonrobust"):
    X = _design(df, cols)
    kw = {"cov_type": "HAC", "cov_kwds": {"maxlags": 12}} if cov == "HAC" else {}
    if cov == "HC3":
        kw = {"cov_type": "HC3"}
    return sm.OLS(df[Y], X).fit(**kw)


def vif_table(df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    X = _design(df, cols)
    rows = [(c, variance_inflation_factor(X.values, i)) for i, c in enumerate(X.columns) if c != "const"]
    return pd.DataFrame(rows, columns=["variable", "VIF"]).set_index("variable").sort_values("VIF", ascending=False)


def drop_high_vif(df: pd.DataFrame, cols: list[str], threshold: float = 10.0,
                  protect: tuple[str, ...] = ("ln_p", "ln_y")) -> tuple[list[str], list[str]]:
    """Iteratively drop the highest-VIF regressor above threshold, never dropping protected ones."""
    cols, dropped = list(cols), []
    while True:
        v = vif_table(df, cols)
        cand = v[(v["VIF"] > threshold) & (~v.index.isin(protect))]
        if cand.empty:
            return cols, dropped
        worst = cand["VIF"].idxmax()
        cols.remove(worst)
        dropped.append(worst)


def partial_f(df: pd.DataFrame, restricted: list[str], extra: list[str]) -> dict:
    """Nested-model F test: do the `extra` regressors add explanatory power?"""
    r = fit_ols(df, restricted)
    u = fit_ols(df, restricted + [c for c in extra if c not in restricted])
    f, p, q = u.compare_f_test(r)
    return {"block": ", ".join(extra), "F": f, "p_value": p, "df_num": int(q),
            "df_den": int(u.df_resid), "R2_restricted": r.rsquared, "R2_unrestricted": u.rsquared}


def hessian_report(res) -> dict:
    """Hessian of the Gaussian log-likelihood w.r.t. the coefficients at the OLS optimum.

    H = -X'X / sigma^2 (sigma^2 = SSR/n, the MLE). It is negative definite at a maximum,
    and (-H)^-1 reproduces the MLE covariance of the coefficients. Its condition number
    measures how flat the likelihood is (a multicollinearity symptom).
    """
    X = res.model.exog
    sigma2_mle = res.ssr / res.nobs
    H = -(X.T @ X) / sigma2_mle  # analytic; second derivative of the profile log-likelihood at the optimum
    eig = np.linalg.eigvalsh(H)
    inv_neg = np.linalg.inv(-H)
    se_hess = np.sqrt(np.diag(inv_neg))
    se_ols = res.bse.values * np.sqrt(res.df_resid / res.nobs)  # same scaling as the MLE
    return {
        "hessian": pd.DataFrame(H, index=res.params.index, columns=res.params.index),
        "eigenvalues": eig,
        "negative_definite": bool(np.all(eig < 0)),
        "condition_number": float(abs(eig).max() / abs(eig).min()),
        "se_from_hessian": pd.Series(se_hess, index=res.params.index),
        "max_abs_diff_vs_ols_mle_se": float(np.max(np.abs(se_hess - se_ols))),
    }


def influence_table(res) -> pd.DataFrame:
    inf = OLSInfluence(res)
    n, k = int(res.nobs), int(res.df_model) + 1
    t = pd.DataFrame({
        "leverage": inf.hat_matrix_diag,
        "student_resid": inf.resid_studentized_external,
        "cooks_d": inf.cooks_distance[0],
        "dffits": inf.dffits[0],
    }, index=res.model.data.row_labels)
    t["high_leverage"] = t["leverage"] > 2 * k / n
    t["outlier"] = t["student_resid"].abs() > 3
    t["influential"] = (t["cooks_d"] > 4 / n) | (t["dffits"].abs() > 2 * np.sqrt(k / n))
    return t


@dataclass
class Diagnostics:
    normality: pd.DataFrame
    heteroskedasticity: pd.DataFrame
    durbin_watson: float
    notes: list[str] = field(default_factory=list)


def residual_tests(res) -> Diagnostics:
    e = res.resid
    exog = res.model.exog
    jb, jb_p, skew, kurt = jarque_bera(e)
    om, om_p = omni_normtest(e)
    sw, sw_p = stats.shapiro(e)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        ad = stats.anderson(e, dist="norm")
    norm = pd.DataFrame([
        ("Jarque-Bera", jb, jb_p),
        ("Omnibus (D'Agostino K2)", om, om_p),
        ("Shapiro-Wilk", sw, sw_p),
        ("Anderson-Darling (stat, 5% crit)", ad.statistic, ad.critical_values[2]),
    ], columns=["test", "statistic", "p_value_or_crit"]).set_index("test")
    bp = het_breuschpagan(e, exog)
    with warnings.catch_warnings():  # White's squared dummies duplicate columns; harmless
        warnings.simplefilter("ignore")
        wh = het_white(e, exog)
        gq = het_goldfeldquandt(res.model.endog, exog, idx=None, alternative="two-sided")
    het = pd.DataFrame([
        ("Breusch-Pagan", bp[0], bp[1]),
        ("White", wh[0], wh[1]),
        ("Goldfeld-Quandt (time-ordered)", gq[0], gq[1]),
    ], columns=["test", "statistic", "p_value"]).set_index("test")
    notes = [f"skew={skew:.3f}, kurtosis={kurt:.3f}"]
    return Diagnostics(norm, het, float(durbin_watson(e)), notes)


def summary_stats(res) -> dict:
    return {
        "n": int(res.nobs),
        "R": float(np.sqrt(res.rsquared)),
        "R2": float(res.rsquared),
        "adj_R2": float(res.rsquared_adj),
        "F": float(res.fvalue),
        "F_p_value": float(res.f_pvalue),
        "AIC": float(res.aic),
        "BIC": float(res.bic),
        "price_elasticity": float(res.params.get("ln_p", np.nan)),
        "price_elasticity_se": float(res.bse.get("ln_p", np.nan)),
        "income_elasticity": float(res.params.get("ln_y", np.nan)),
    }


def penalized(df: pd.DataFrame, cols: list[str], n_splits: int = 5) -> pd.DataFrame:
    """RidgeCV and LassoCV on standardised regressors with time-series cross-validation.

    Coefficients are mapped back to the original units so they read as elasticities, side by side with OLS.
    """
    from sklearn.linear_model import LassoCV, RidgeCV
    from sklearn.model_selection import TimeSeriesSplit
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    X = _design(df, cols).drop(columns="const")
    y = df[Y]
    cv = TimeSeriesSplit(n_splits=n_splits)
    ridge = make_pipeline(StandardScaler(), RidgeCV(alphas=np.logspace(-4, 3, 60), cv=cv)).fit(X, y)
    lasso = make_pipeline(StandardScaler(), LassoCV(alphas=100, cv=cv, max_iter=50000, random_state=0)).fit(X, y)
    ols = sm.OLS(y, sm.add_constant(X)).fit()
    cols_out = {"OLS": ols.params.drop("const")}
    for name, m in [("Ridge", ridge), ("Lasso", lasso)]:
        cols_out[name] = pd.Series(m[-1].coef_ / m[0].scale_, index=X.columns)
    out = pd.DataFrame(cols_out)
    out.loc["alpha (penalty)"] = [np.nan, ridge[-1].alpha_, lasso[-1].alpha_]
    out.loc["in-sample R2"] = [ols.rsquared, ridge.score(X, y), lasso.score(X, y)]
    out.loc["coefficients set to 0"] = [0, 0, float((lasso[-1].coef_ == 0).sum())]
    return out


def decide(vif_full: pd.DataFrame, diag: "Diagnostics", flagged: list, bg_p: float,
           vif_threshold: float = 10.0) -> dict:
    """Let the tests choose the remedies."""
    het = diag.heteroskedasticity["p_value"]
    d = {
        "multicollinearity": bool((vif_full["VIF"] > vif_threshold).any()),
        "outliers_or_influence": len(flagged) > 0,
        "heteroskedasticity": bool((het[["Breusch-Pagan", "White"]] < 0.05).any()),
        "autocorrelation": bool(bg_p < 0.05),
        "non_normal": bool(diag.normality.loc[["Jarque-Bera", "Shapiro-Wilk"], "p_value_or_crit"].lt(0.05).any()),
    }
    d["remedies"] = [r for r, on in [
        ("VIF screening + Ridge/Lasso comparison", d["multicollinearity"]),
        ("Huber robust regression (RLM) + refit without flagged points", d["outliers_or_influence"]),
        ("HAC (Newey-West) standard errors", d["autocorrelation"]),
        ("HC3 heteroskedasticity-robust standard errors", d["heteroskedasticity"] and not d["autocorrelation"]),
        ("Bootstrap CI for the elasticity (does not rely on normal errors)", d["non_normal"] or d["autocorrelation"]),
    ] if on]
    d["inference_se"] = "HAC" if d["autocorrelation"] else "HC3" if d["heteroskedasticity"] else "OLS"
    return d


def run_all(df: pd.DataFrame, vif_threshold: float = 10.0) -> dict:
    """Full workflow: VIF screening, final OLS, tests, influence handling, robust refits."""
    df = df.dropna(subset=[Y] + FULL)
    vif_full = vif_table(df, FULL)
    kept, dropped = drop_high_vif(df, FULL, vif_threshold)
    res = fit_ols(df, kept)
    infl = influence_table(res)
    flagged = infl.index[infl["influential"] & (infl["outlier"] | infl["high_leverage"])]
    res_trim = fit_ols(df.drop(index=flagged), kept)
    res_hac = fit_ols(df, kept, cov="HAC")
    res_hc3 = fit_ols(df, kept, cov="HC3")
    rlm = sm.RLM(df[Y], _design(df, kept), M=sm.robust.norms.HuberT()).fit()
    base_kept = [c for c in BASE if c in kept]
    diag = residual_tests(res)
    bg_lm, bg_p, _, _ = acorr_breusch_godfrey(res, nlags=12)
    decisions = decide(vif_full, diag, list(flagged), bg_p, vif_threshold)
    decisions["breusch_godfrey_p"] = float(bg_p)
    tests = [partial_f(df, base_kept, [c for c in GEO if c in kept])]
    tests.append(partial_f(df, [c for c in kept if c not in MARKET], MARKET))  # VIF-dropped block, tested anyway
    tests.append(partial_f(df, [c for c in kept if c != "ln_y"], ["ln_y"]))
    compare = pd.DataFrame({
        "OLS": res.params, "OLS SE": res.bse, "HAC SE (12 lags)": res_hac.bse, "HC3 SE": res_hc3.bse,
        f"OLS w/o {len(flagged)} influential": res_trim.params, "Huber RLM": rlm.params,
    })
    return {
        "data": df, "vif_full": vif_full, "vif_final": vif_table(df, kept), "kept": kept, "dropped": dropped,
        "model": res, "model_trimmed": res_trim, "model_hac": res_hac, "model_rlm": rlm,
        "summary": summary_stats(res), "summary_trimmed": summary_stats(res_trim),
        "partial_f": pd.DataFrame(tests).set_index("block"), "hessian": hessian_report(res),
        "influence": infl, "flagged": list(flagged), "diagnostics": diag, "decisions": decisions,
        "penalized": penalized(df, FULL) if decisions["multicollinearity"] else None,
        "comparison": compare, "corr": df[[Y] + FULL].corr(),
    }
