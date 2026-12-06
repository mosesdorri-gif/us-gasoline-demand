"""Run the whole analysis and write figures plus reports/results.md.

    python scripts/run_analysis.py              # uses data/merged_monthly.csv or downloads live
    GASDEMAND_OFFLINE=1 python scripts/run_analysis.py   # synthetic data, for testing only
"""
import sys
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
warnings.filterwarnings("ignore")

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from gasdemand import data as D, evaluation as E, numerics as N, research as Q, plots as P, regression as R, segments as S, timeseries as T  # noqa: E402

OUT = ROOT / "reports"
FIG = OUT / "figures"
FIG.mkdir(parents=True, exist_ok=True)


def md(df: pd.DataFrame, digits: int = 4) -> str:
    return df.round(digits).to_markdown()


df = D.load()
synthetic = bool(df.attrs.get("synthetic"))
lines = ["# Results", ""]
if synthetic:
    lines += ["> **SYNTHETIC DATA.** These numbers come from simulated data used to test the code. "
              "Run `python scripts/build_dataset.py` with internet access, then rerun this script.", ""]
lines += [f"Sample: {df.index.min()} to {df.index.max()}, {len(df)} months.", ""]

# ---------------- research question (leads the report)
rq = Q.run_all(df)
inter, iv, iv1 = rq["interactions"], rq["iv"], rq["iv_wti_only"]
import matplotlib.pyplot as plt  # noqa: E402
fig, axes = plt.subplots(2, 1, figsize=(11, 6), sharex=True)
ro = rq["rolling"]
x = ro.index.to_timestamp()
axes[0].plot(x, ro["elasticity"], color=P.SERIES[0])
axes[0].fill_between(x, ro["elasticity"] - 1.96 * ro["se"], ro["elasticity"] + 1.96 * ro["se"], color=P.SERIES[0], alpha=0.15, lw=0)
axes[0].axhline(0, color=P.INK2, lw=0.8)
axes[0].set_title("Rolling 60-month price elasticity (HAC 95% band)")
axes[1].plot(x, ro["gpr_avg"], color=P.SERIES[1])
axes[1].set_title("Geopolitical Risk Index, 60-month average")
P.shade_wars(axes[0], df.loc[ro.index]); P.shade_wars(axes[1], df.loc[ro.index])
fig.tight_layout()
fig.savefig(FIG / "00_rolling_elasticity.png")
lines += [
    "## Research question: did geopolitical shocks change how US drivers respond to gas prices?", "",
    f"**Answer.** {rq['answer']}", "",
    "### Price elasticity in calm vs. shock months (interaction models, HAC SE)", "",
    "For the continuous GPR row, 'shock' means one standard deviation above average GPR.", "",
    md(inter["table"]), "",
    "![rolling](figures/00_rolling_elasticity.png)", "",
    f"Correlation between the rolling elasticity and average GPR: {ro['corr_with_gpr'].iloc[-1]:.3f}.", "",
    "### Endogeneity: IV / 2SLS", "",
    "Price and quantity are set together, so OLS can be biased. 2SLS instruments ln P with crude oil and GPR.", "",
    md(pd.concat([iv["compare"], iv1["compare"].iloc[:, 1:]], axis=1)), "",
    "First stage (instruments: " + ", ".join(iv["instruments"]) + f"): partial F = {iv['first_stage']['first_stage_partial_F']:.1f} "
    f"(p = {iv['first_stage']['first_stage_partial_F_p']:.2e}), partial R² = {iv['first_stage']['first_stage_partial_R2']:.3f}. "
    "Rule of thumb: F > 10 means the instruments are not weak.", "",
    md(iv["first_stage_coefs"]), "", md(iv["tests"].drop(columns=[c for c in ["note"] if c in iv["tests"]])), "",
    rq["iv_note"], "",
]

# ---------------- EDA
P.overview(df, synthetic=synthetic).savefig(FIG / "01_overview.png")
P.distributions(df).savefig(FIG / "02_distributions.png")
P.seasonality(df).savefig(FIG / "03_seasonality.png")
P.price_scatter(df).savefig(FIG / "04_price_vs_quantity.png")
desc = df[["gas_consumption", "real_gas_price", "income", "real_wti", "xle", "gpr", "inflation_yoy"]].describe().T
lines += ["## 1. EDA", "", md(desc, 2), "", "![overview](figures/01_overview.png)", "",
          "![seasonality](figures/03_seasonality.png)", ""]

# ---------------- regression
reg = R.run_all(df)
P.correlation_heatmap(reg["corr"]).savefig(FIG / "05_correlation.png")
P.regression_diagnostics(reg["model"], reg["influence"]).savefig(FIG / "06_regression_diagnostics.png")
s, h, dg = reg["summary"], reg["hessian"], reg["diagnostics"]
lines += [
    "## 2. Elasticity regression (log-log OLS)", "",
    "`ln Q = b0 + b_p ln P + b_y ln Y + seasonality + COVID + GPR + war dummies + market controls`", "",
    f"**Price elasticity: {s['price_elasticity']:.3f}** (SE {s['price_elasticity_se']:.3f}); "
    f"income elasticity {s['income_elasticity']:.3f}.", "",
    f"R = {s['R']:.4f}, R² = {s['R2']:.4f}, adjusted R² = {s['adj_R2']:.4f}, "
    f"F = {s['F']:.1f} (p = {s['F_p_value']:.2e}), n = {s['n']}.", "",
    "![correlation](figures/05_correlation.png)", "",
    "### VIF (all candidate regressors)", "", md(reg["vif_full"], 2), "",
    f"Dropped for VIF > 10: {', '.join(reg['dropped']) or 'none'}. Price and income are protected from dropping.", "",
    "### VIF (final model)", "", md(reg["vif_final"], 2), "",
    "### Coefficients", "", reg["model"].summary().tables[1].as_html(), "",
    "### Partial F tests (nested models)", "", md(reg["partial_f"]), "",
    "### Hessian of the log-likelihood", "",
    f"Negative definite: {h['negative_definite']} (the OLS solution is a strict maximum). "
    f"Condition number {h['condition_number']:.3g}. Standard errors from (-H)^-1 match the MLE OLS standard "
    f"errors to within {h['max_abs_diff_vs_ols_mle_se']:.2e}.", "",
    "### Normality of residuals", "", md(dg.normality), "",
    "### Constant variance", "", md(dg.heteroskedasticity), "",
    f"Durbin-Watson = {dg.durbin_watson:.3f} (2 = no first-order autocorrelation). Because monthly residuals are "
    "autocorrelated, HAC (Newey-West) standard errors are reported next to the plain ones.", "",
    "![diagnostics](figures/06_regression_diagnostics.png)", "",
    "### Leverage and influence", "",
    f"Flagged (influential and either high-leverage or |studentized residual| > 3): "
    f"{', '.join(map(str, reg['flagged'])) or 'none'}.", "",
    "Handling: rather than silently deleting points, the model is refit without them and with a Huber robust "
    "regression. If the elasticity barely moves, the flagged months are not driving the result.", "",
    md(reg["comparison"]), "",
]

dec = reg["decisions"]
lines += [
    "### What the tests decided", "",
    f"- Multicollinearity (any VIF > 10): **{dec['multicollinearity']}**",
    f"- Influential points flagged: **{dec['outliers_or_influence']}**",
    f"- Heteroskedasticity (Breusch-Pagan or White p < 0.05): **{dec['heteroskedasticity']}**",
    f"- Autocorrelation (Breusch-Godfrey, 12 lags, p = {dec['breusch_godfrey_p']:.2e}): **{dec['autocorrelation']}**",
    f"- Non-normal residuals (Jarque-Bera or Shapiro-Wilk p < 0.05): **{dec['non_normal']}**", "",
    "Remedies applied: " + ("; ".join(dec["remedies"]) or "none needed") + ".",
    f"Standard errors used for inference: **{dec['inference_se']}**.", "",
]
if reg["penalized"] is not None:
    lines += ["### Ridge and Lasso (all candidate regressors, time-series CV)", "",
              "Run because VIF flagged multicollinearity. Coefficients are in original units, so the `ln_p` row "
              "is directly comparable to the OLS elasticity.", "", md(reg["penalized"]), ""]

num = N.run_all(reg["model"])
bs = num["bootstrap"]
import matplotlib.pyplot as plt  # noqa: E402
fig, ax = plt.subplots(figsize=(7, 3.5))
ax.hist(bs["draws"], bins=40, color=P.SERIES[0], edgecolor="#ffffff", linewidth=0.6)
for v in bs["ci_95"]:
    ax.axvline(v, color=P.SERIES[1], ls="--", lw=1.2)
ax.axvline(bs["estimate"], color=P.INK, lw=1.5)
ax.set_title("Moving-block bootstrap of the price elasticity (999 draws, 12-month blocks)")
fig.savefig(FIG / "09_bootstrap_elasticity.png")
nr, bf = num["newton"], num["bfgs"]
lines += [
    "## 2b. Numerical methods", "",
    "**Linear-algebra solvers** for the same OLS problem. QR and SVD avoid forming X'X, whose condition "
    "number is the square of X's, so they lose fewer digits.", "", md(num["solvers"], 14), "",
    f"**Newton-Raphson** on the log-likelihood (analytic gradient and Hessian), started at zero: converged in "
    f"{nr['iterations']} iterations, step sizes {[f'{x:.1e}' for x in nr['step_sizes']]}, max difference from OLS "
    f"{nr['max_abs_diff_vs_ols']:.1e}. The first step lands on the OLS solution because the "
    "log-likelihood is quadratic in beta; the later steps only confirm convergence.", "",
    f"**BFGS** (quasi-Newton, builds its own Hessian approximation) on the full likelihood in (beta, log sigma): "
    f"{bf['iterations']} iterations, '{bf['message']}', max coefficient difference from OLS "
    f"{bf['max_abs_diff_vs_ols']:.1e}, sigma {bf['sigma_mle']:.6f} vs. {bf['sigma_ols_mle']:.6f}.", "",
    f"**Finite-difference Hessian** vs. analytic: relative Frobenius error "
    f"{num['hessian_check']['rel_frobenius_diff']:.1e}.", "",
    f"**Moving-block bootstrap** of the price elasticity: estimate {bs['estimate']:.4f}, bootstrap SE "
    f"{bs['boot_se']:.4f} (plain OLS SE {bs['ols_se']:.4f}), 95% CI [{bs['ci_95'][0]:.4f}, {bs['ci_95'][1]:.4f}].", "",
    "![bootstrap](figures/09_bootstrap_elasticity.png)", "",
]

# ---------------- classification & regimes
cls = S.classify(df)
reg_k = S.regimes(df)
P.regime_plots(reg_k, df).savefig(FIG / "07_regimes.png")
met = cls["metrics"].drop(columns="confusion")
lines += [
    "## 3. High vs. low demand classification", "",
    "Label: month is *high demand* when de-trended, de-seasonalised consumption is above its median. "
    "Features are last month's values (no look-ahead). Time-ordered split: "
    f"train {cls['n_train']} months, test {cls['n_test']} months from {cls['test_start']}.", "",
    md(met, 3), "", f"Majority-class baseline accuracy: {cls['baseline_accuracy']:.3f}.", "",
    "Confusion matrices (rows actual low/high, columns predicted low/high):", "",
    *[f"- {k}: {v['confusion'].tolist()}" for k, v in cls["metrics"].iterrows()], "",
    "Random forest feature importance:", "", md(cls["importance"].to_frame("importance"), 3), "",
    "## 4. K-means + PCA regimes", "",
    f"PCA on standardised year-over-year changes, GPR, inflation and the price gap; PC1+PC2 explain "
    f"{reg_k['explained_variance'].sum():.0%}. k = {reg_k['k']} chosen by silhouette.", "",
    md(reg_k["silhouette"].to_frame("silhouette"), 3), "", md(reg_k["profile"], 3), "",
    "PCA loadings:", "", md(reg_k["loadings"], 3), "", "![regimes](figures/07_regimes.png)", "",
]

# ---------------- time series
lines += ["## 5. ARIMA forecasts, ARCH test and GARCH", ""]
for i, col in enumerate(["ln_q", "ln_p"]):
    ts = T.analyse(df, col, horizon=24)
    bt = T.backtest(df, col)
    P.forecast_plot(ts, df, history_start="2015-01").savefig(FIG / f"08_forecast_{col}.png")
    a = ts["arch"]
    lines += [
        f"### {ts['label']}", "", md(ts["stationarity"], 3), "",
        f"Selected by AIC: ARIMA{ts['order']} x {ts['seasonal_order'][:3]}_12. "
        f"Ljung-Box p (12, 24 lags): {ts['ljung_box']['lb_pvalue'].round(3).tolist()}.", "",
        f"Engle ARCH LM test (12 lags): LM = {a['LM']:.2f}, p = {a['LM_p']:.4f} -> "
        + ("**constant variance rejected, GARCH(1,1) added** for the forecast bands." if a["reject_constant_variance"]
           else "constant variance not rejected, **no GARCH** needed."), "",
    ]
    if ts["garch"] is not None:
        g = ts["garch"]
        lines += [md(pd.DataFrame({"coef": g.params, "p_value": g.pvalues})), ""]
    lines += [f"Backtest on the last 24 months: ARIMA MAPE {bt['arima_mape']:.2f}% vs. seasonal-naive "
              f"{bt['seasonal_naive_mape']:.2f}%.", "", md(ts["forecast"].head(12), 3), "",
              f"![forecast](figures/08_forecast_{col}.png)", ""]

# ---------------- honest out-of-sample evaluation
lines += ["## 6. Out-of-sample evaluation (rolling origin)", "", E.__doc__.strip().replace("\n", " "), ""]
for col, label in [("ln_q", "Consumption"), ("ln_p", "Real gasoline price")]:
    ev = E.rolling_origin(df, col)
    lines += [f"### {label}: ARIMA{ev['order']} x {ev['seasonal_order'][:3]}_12, {len(ev['forecasts'][ev['forecasts'].h == 1])} origins", "",
              "Errors in % of the actual level.", "", md(ev["scores"], 3), "", "Diebold-Mariano tests:", "",
              md(ev["dm"], 4), ""]
ic = E.interval_check(df, "ln_p")
lines += ["### Do GARCH bands earn their place? (1-step 95% intervals, real gasoline price, last 60 months)", "",
          md(ic), "", "Good intervals cover close to 95% of outcomes; narrower is better only once coverage is right.", ""]

(OUT / "results.md").write_text("\n".join(lines))
print("wrote", OUT / "results.md")
