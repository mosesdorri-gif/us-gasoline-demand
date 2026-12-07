"""Research question and causal identification.

Question: did geopolitical shocks change how US drivers respond to gasoline prices?

1. Interaction model: the price elasticity is allowed to differ in high-geopolitical-risk months and in months
   of oil-relevant wars. HAC standard errors throughout (monthly residuals are autocorrelated).
2. Rolling 60-month elasticity, to see whether the response drifts with GPR.
3. IV / 2SLS: retail price is partly set by demand itself (simultaneity), which biases OLS toward zero.
   Instrument ln P with crude oil prices and geopolitical risk, and report the instrument diagnostics.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import statsmodels.api as sm

CONTROLS = ["ln_y", "sin12", "cos12", "covid_shock"]
OIL_WARS = ["war_iraq", "war_libya", "war_russia_ukraine", "war_israel_gaza", "war_israel_iran"]
HAC = {"cov_type": "HAC", "cov_kwds": {"maxlags": 12}}


def _varying(d: pd.DataFrame, cols) -> list:
    """Columns that actually vary in this sample (a dummy that is all 0 in a short window makes X rank-deficient)."""
    return [c for c in cols if c in d and d[c].nunique(dropna=True) > 1]


def shock_indicators(df: pd.DataFrame, gpr_quantile: float = 0.75) -> pd.DataFrame:
    out = pd.DataFrame(index=df.index)
    out["high_gpr"] = (df["gpr"] > df["gpr"].quantile(gpr_quantile)).astype(int)
    wars = [w for w in OIL_WARS if w in df]
    out["oil_war"] = df[wars].max(axis=1).astype(int) if wars else 0
    out["gpr_z"] = (df["ln_gpr"] - df["ln_gpr"].mean()) / df["ln_gpr"].std()
    return out


def interaction_models(df: pd.DataFrame) -> dict:
    d = df.join(shock_indicators(df))
    lnp_c = d["ln_p"] - d["ln_p"].mean()  # centre so the main effects stay interpretable
    results, rows = {}, []
    for name, shock in [("High GPR (top quartile)", "high_gpr"), ("Oil-relevant war", "oil_war"),
                        ("GPR, continuous (z-score)", "gpr_z")]:
        if d[shock].nunique() < 2:  # e.g. no war months inside the chosen window
            rows.append({"shock": name, "elasticity_calm": np.nan, "elasticity_shock": np.nan, "difference": np.nan,
                         "difference_se": np.nan, "p_value": np.nan, "shock_months": int((d[shock] > 0).sum())})
            continue
        X = d[_varying(d, CONTROLS) + ["ln_p", shock]].copy()
        X["ln_p_x_shock"] = lnp_c * d[shock]
        res = sm.OLS(d["ln_q"], sm.add_constant(X)).fit(**HAC)
        results[name] = res
        b, bi = res.params["ln_p"], res.params["ln_p_x_shock"]
        rows.append({
            "shock": name, "elasticity_calm": b,
            "elasticity_shock": b + bi if shock != "gpr_z" else b + bi,  # for z: per +1 SD of GPR
            "difference": bi, "difference_se": res.bse["ln_p_x_shock"], "p_value": res.pvalues["ln_p_x_shock"],
            "shock_months": int((d[shock] > 0).sum()) if shock != "gpr_z" else len(d),
        })
    table = pd.DataFrame(rows).set_index("shock")
    return {"table": table, "models": results}


def rolling_elasticity(df: pd.DataFrame, window: int = 60) -> pd.DataFrame:
    window = min(window, max(24, len(df) // 2))  # short history windows get a shorter rolling window
    rows = []
    for end in range(window, len(df) + 1):
        w = df.iloc[end - window:end]
        X = sm.add_constant(w[["ln_p", "ln_y", "sin12", "cos12"]])
        r = sm.OLS(w["ln_q"], X).fit(**HAC)
        rows.append({"month": w.index[-1], "elasticity": r.params["ln_p"], "se": r.bse["ln_p"],
                     "gpr_avg": w["gpr"].mean()})
    if not rows:
        return pd.DataFrame(columns=["elasticity", "se", "gpr_avg", "corr_with_gpr"], index=pd.Index([], name="month"))
    out = pd.DataFrame(rows).set_index("month")
    out["corr_with_gpr"] = np.nan
    out.iloc[-1, -1] = out["elasticity"].corr(out["gpr_avg"])
    return out


def iv_2sls(df: pd.DataFrame, instruments=("ln_wti", "ln_gpr")) -> dict:
    """2SLS for the price elasticity, with diagnostics, next to OLS on the same controls."""
    from linearmodels.iv import IV2SLS

    d = df.copy()
    d.index = d.index.to_timestamp()
    exog_cols = _varying(d, CONTROLS + ["war_iraq", "war_russia_ukraine", "war_israel_gaza"])
    exog = sm.add_constant(d[exog_cols])
    inst = list(instruments)
    iv = IV2SLS(d["ln_q"], exog, d[["ln_p"]], d[inst]).fit(cov_type="kernel", kernel="bartlett", bandwidth=12)
    ols = IV2SLS(d["ln_q"], exog.join(d[["ln_p"]]), None, None).fit(cov_type="kernel", kernel="bartlett", bandwidth=12)
    fs = iv.first_stage.diagnostics
    diag = {
        "first_stage_partial_F": float(fs["f.stat"].iloc[0]),
        "first_stage_partial_F_p": float(fs["f.pval"].iloc[0]),
        "first_stage_partial_R2": float(fs["partial.rsquared"].iloc[0]),
        "weak_instrument_rule": "F > 10 (Staiger-Stock); compare with Stock-Yogo critical values",
    }
    tests = {}
    for label, fn in [("Wu-Hausman (H0: ln P exogenous)", lambda: iv.wu_hausman()),
                      ("Durbin (H0: ln P exogenous)", lambda: iv.durbin()),
                      ("Sargan overidentification (H0: instruments valid)", lambda: iv.sargan),
                      ("Wooldridge score overid (robust)", lambda: iv.wooldridge_overid)]:
        try:
            t = fn()
            tests[label] = {"stat": float(t.stat), "p_value": float(t.pval)}
        except Exception as exc:  # e.g. overid tests need more instruments than endogenous regressors
            tests[label] = {"stat": np.nan, "p_value": np.nan, "note": str(exc)[:80]}
    compare = pd.DataFrame({
        "OLS": [ols.params["ln_p"], ols.std_errors["ln_p"]],
        f"2SLS ({', '.join(inst)})": [iv.params["ln_p"], iv.std_errors["ln_p"]],
    }, index=["price elasticity", "HAC SE"])
    first = iv.first_stage.individual["ln_p"]
    return {"iv": iv, "ols": ols, "compare": compare, "first_stage": diag, "tests": pd.DataFrame(tests).T,
            "first_stage_coefs": pd.DataFrame({"coef": first.params, "t": first.tstats}).loc[inst],
            "instruments": inst}


VALIDITY_NOTE = (
    "Instrument logic. Crude oil (CL=F) is set on a world market, so US gasoline demand moves it only a little; "
    "it shifts the retail price through refiners' costs (relevance). Geopolitical risk moves crude through supply "
    "fears (relevance). Exclusion requires that neither affects US gasoline consumption except through the pump "
    "price. That can fail: crude also rises when the world economy (and US driving) is booming, and geopolitical "
    "news could change behaviour directly. Income and seasonality are controlled for, the overidentification test "
    "checks the instruments against each other, but it cannot prove both are valid. Treat 2SLS as a robustness "
    "check on the direction of OLS bias, not as the final word."
)


def run_all(df: pd.DataFrame) -> dict:
    d = df.dropna(subset=["ln_q", "ln_p", "ln_y", "ln_wti", "ln_gpr"])
    out = {"interactions": interaction_models(d), "rolling": rolling_elasticity(d), "iv": iv_2sls(d),
           "iv_wti_only": iv_2sls(d, instruments=("ln_wti",)), "iv_note": VALIDITY_NOTE}
    out["answer"] = headline(out)
    return out


def headline(r: dict) -> str:
    t = r["interactions"]["table"]
    parts = []
    for shock in ["High GPR (top quartile)", "Oil-relevant war"]:
        row = t.loc[shock]
        if pd.isna(row["p_value"]):
            parts.append(f"{shock.lower()}: no such months in this window, so it cannot be tested")
            continue
        sig = row["p_value"] < 0.05
        parts.append(f"{shock.lower()}: elasticity {row['elasticity_shock']:.3f} vs. {row['elasticity_calm']:.3f} "
                     f"otherwise (difference p = {row['p_value']:.3f}, "
                     f"{'significant' if sig else 'not significant'} at 5%)")
    n_sig = int((t.loc[["High GPR (top quartile)", "Oil-relevant war"], "p_value"] < 0.05).sum())
    verdict = {2: "Yes: drivers' price response differs during geopolitical shocks.",
               1: "Partly: the price response differs under one shock measure but not the other.",
               0: "No clear evidence: the price response is statistically the same during shocks."}[n_sig]
    c = r["iv"]["compare"]
    iv_line = (f"Correcting for price endogeneity with 2SLS moves the elasticity from {c.iloc[0, 0]:.3f} (OLS) to "
               f"{c.iloc[0, 1]:.3f}.")
    return verdict + " " + "; ".join(parts) + ". " + iv_line
