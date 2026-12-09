"""Streamlit dashboard: history, elasticity, demand classes, regimes and forecasts.

    streamlit run streamlit_app.py
"""
import sys
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
warnings.filterwarnings("ignore")

import streamlit as st  # noqa: E402

st.set_page_config(page_title="US Gasoline Demand", layout="wide")
# Shown at once on a cold start while the heavy libraries below import.
_booting = st.empty()
_booting.info("Starting up: loading the statistics libraries, data and saved models (first visit can take ~30 seconds)...")

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import plotly.express as px  # noqa: E402
import plotly.graph_objects as go  # noqa: E402

from gasdemand import artifacts as A, data as D, evaluation as E, lstm as LS, research as Q, regression as R, segments as S, timeseries as T  # noqa: E402
from gasdemand.plots import SERIES  # noqa: E402

LAYOUT = dict(template="plotly_white", margin=dict(l=10, r=10, t=40, b=10), colorway=SERIES, hovermode="x unified")


@st.cache_data(ttl=6 * 3600, show_spinner="Loading data...")
def get_data():
    df = D.load()
    return df, bool(df.attrs.get("synthetic"))


@st.cache_resource(show_spinner="Loading saved models...")
def get_saved_models():
    """Models fitted on the full sample by the monthly refresh (models/*.joblib)."""
    return A.load_all()


def _saved(key, start, end):
    """Use a saved model only when the window is the full sample it was trained on."""
    m = get_saved_models()
    if not m or not m.get("meta") or key not in m:
        return None
    meta = m["meta"]
    if (start is None or start == meta["sample_start"]) and end == meta["sample_end"]:
        return m[key]
    return None


def guarded(fn):
    """If a model can't be fitted on the chosen window, say so and stop this page instead of crashing the app."""
    import functools

    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except Exception as exc:
            st.warning(f"This model could not be fitted on the selected history window ({type(exc).__name__}: "
                       f"{str(exc)[:120]}). Try a wider window, or reset it to the full sample.")
            st.stop()
    return wrapper


@st.cache_data(show_spinner="Fitting regression on your window...")
def _fit_regression(start, end):
    return R.run_all(_window(start, end))


@guarded
def get_regression(start, end):
    return _saved("regression", start, end) or _fit_regression(start, end)


@st.cache_data(show_spinner="Estimating interaction and IV models on your window...")
def _fit_research(start, end):
    return Q.run_all(_window(start, end))


@guarded
def get_research(start, end):
    return _saved("research", start, end) or _fit_research(start, end)


@st.cache_data(show_spinner="Training classifiers on your window...")
def _fit_classifier(start, end):
    return S.classify(_window(start, end))


@guarded
def get_classifier(start, end):
    return _saved("classifier", start, end) or _fit_classifier(start, end)


@st.cache_data(show_spinner="Clustering regimes on your window...")
def _fit_regimes(start, end, k):
    return S.regimes(_window(start, end), k=k)


@guarded
def get_regimes(start, end, k):
    saved = _saved("regimes", start, end) if k is None else None
    return saved or _fit_regimes(start, end, k)


@guarded
@st.cache_data(show_spinner="Running rolling-origin forecasts (about a minute)...")
def get_evaluation(col, end, n_origins):
    return E.rolling_origin(_window(None, end), col, n_origins=n_origins)


@st.cache_data(show_spinner="Fitting ARIMA (and GARCH if needed) up to your window's end...")
def _fit_forecast(col, horizon, end):
    return T.analyse(_window(None, end), col, horizon=horizon)


@guarded
def get_forecast(col, horizon, end):
    saved = _saved(f"forecast_{col}", None, end)
    if saved is not None and len(saved["forecast"]) >= horizon:
        out = dict(saved)  # the saved model forecasts 36 months; show the first `horizon`
        out["forecast"] = saved["forecast"].iloc[:horizon]
        return out
    return _fit_forecast(col, horizon, end)


@st.cache_data(show_spinner="Training the LSTM ensemble up to your window's end (a few seconds)...")
def _fit_lstm(col, horizon, end):
    return LS.analyse(_window(None, end), col, horizon=horizon)


@guarded
def get_lstm(col, horizon, end):
    saved = _saved(f"lstm_{col}", None, end)
    if saved is not None and len(saved["forecast"]) >= horizon:
        out = dict(saved)
        out["forecast"] = saved["forecast"].iloc[:horizon]
        return out
    return _fit_lstm(col, horizon, end)


def _window(start, end):
    df, _ = get_data()
    if start is not None:
        df = df[df.index >= pd.Period(start, "M")]
    return df[df.index <= pd.Period(end, "M")]


def ts(idx):
    return idx.to_timestamp()


NICE = {
    "const": "Intercept", "ln_p": "Real gasoline price (log)", "ln_y": "Real disposable income (log)",
    "ln_q": "Gasoline consumption (log)", "ln_wti": "Real crude price (log)", "ln_xle": "Energy ETF XLE (log)",
    "ln_gpr": "Geopolitical Risk Index (log)", "sin12": "Season (sine)", "cos12": "Season (cosine)",
    "covid_shock": "COVID lockdown", "any_war": "Any war", "inflation_yoy": "CPI inflation, y/y",
    "war_iraq": "Iraq War", "war_afghanistan": "Afghanistan War", "war_russia_ukraine": "Russia-Ukraine War",
    "war_israel_gaza": "Israel-Gaza War", "war_libya": "Libya", "war_isis": "ISIS campaign",
    "war_israel_iran": "Israel-Iran War", "lag_high": "Last month high demand",
    "d_ln_p": "Price change, y/y", "d_ln_q": "Consumption change, y/y", "d_ln_wti": "Crude change, y/y",
    "d_ln_xle": "XLE change, y/y", "p_gap": "Price vs. 3-year norm", "p_value": "p-value", "p_value_or_crit": "p-value",
    "roc_auc": "ROC AUC", "f1": "F1", "accuracy": "Accuracy", "R2_restricted": "R² restricted",
    "R2_unrestricted": "R² unrestricted", "months": "Months", "name": "Regime",
    "gas_consumption": "Gasoline consumption (k bbl/day)", "real_gas_price": "Real gasoline price ($/gal)",
    "real_wti": "Real WTI ($/bbl)", "xle": "XLE ($)", "gpr": "Geopolitical Risk Index",
    "income": "Real disposable income ($bn)",
}


def nice(t: pd.DataFrame) -> pd.DataFrame:
    """Readable labels for tables (index and columns)."""
    return t.rename(index=lambda x: NICE.get(x, x) if isinstance(x, str) else x, columns=lambda x: NICE.get(x, x))


df_all, synthetic = get_data()
_booting.empty()
months = [str(p) for p in df_all.index]

st.title("US gasoline demand")
st.caption("EIA, BLS, BEA, yfinance (CL=F, XLE) and the Caldara-Iacoviello Geopolitical Risk Index, monthly, cleaned with pandas.")
if synthetic:
    st.error("Live sources were unreachable, so this app is showing SYNTHETIC data. Results are not real. "
             "Run `python scripts/build_dataset.py` with internet access to create data/merged_monthly.csv.")

SECTIONS = ["Home", "Overview", "Regression", "Classification", "Regimes", "Forecasting", "Report"]
horizon, fc_series, k_choice, dp = 12, "ln_q", 0, 20  # defaults when a control is hidden
with st.sidebar:
    section = st.radio("Section", SECTIONS)
    st.divider()
    st.header("Controls")
    start, end = st.select_slider("History window", options=months, value=(months[0], months[-1]),
                                  help="Every model refits on this window. The full range uses the saved models.")
    if section == "Forecasting":
        horizon = st.slider("Forecast horizon (months)", 1, 36, 12)
        fc_series = st.radio("Forecast series", list(T.SERIES), format_func=T.SERIES.get)
    if section == "Regimes":
        k_choice = st.slider("Number of regimes (0 = choose by silhouette)", 0, 6, 0)
    if section == "Regression":
        dp = st.slider("What-if: change in real gasoline price (%)", -50, 100, 20, step=5)
    st.divider()
    _m = get_saved_models()
    if _m and _m.get("meta"):
        st.caption(f"Saved models trained {_m['meta']['trained_at'][:10]} on {_m['meta']['sample_start']} to "
                   f"{_m['meta']['sample_end']}.")
    else:
        st.caption("No saved models found; fitting live.")

df = _window(start, end)
if len(df) < 60:
    st.warning("Pick at least 60 months so the models have enough data.")
    st.stop()

# ================================================================== HOME
if section == "Home":
    rq = get_research(start, end)
    reg = get_regression(start, end)
    hac = reg["model_hac"]
    lo, hi = hac.conf_int().loc["ln_p"]
    st.header("Did geopolitical shocks change how US drivers respond to gas prices?")
    st.success(rq["answer"].split(". ")[0] + ".")
    t = rq["interactions"]["table"]
    c = st.columns(4)
    c[0].metric("Price elasticity", f"{reg['summary']['price_elasticity']:.3f}", f"95% CI {lo:.3f} to {hi:.3f}",
                delta_color="off", delta_arrow="off", help="% change in consumption for a 1% change in the real price (HAC errors)")
    c[1].metric("Change in high-risk months", f"{t.loc['High GPR (top quartile)', 'difference']:+.3f}",
                f"p = {t.loc['High GPR (top quartile)', 'p_value']:.2f}", delta_color="off", delta_arrow="off")
    c[2].metric("Change during oil-relevant wars", f"{t.loc['Oil-relevant war', 'difference']:+.3f}",
                f"p = {t.loc['Oil-relevant war', 'p_value']:.2f}", delta_color="off", delta_arrow="off")
    c[3].metric("2SLS elasticity", f"{rq['iv']['compare'].iloc[0, 1]:.3f}",
                f"first-stage F = {rq['iv']['first_stage']['first_stage_partial_F']:.0f}", delta_color="off", delta_arrow="off")
    st.markdown(
        f"In plain terms: a 10% rise in the real pump price changes US gasoline consumption by about "
        f"**{((1.1) ** reg['summary']['price_elasticity'] - 1) * 100:+.2f}%** in the same month, and that response is "
        "statistically the same in calm and in high-risk periods. Shocks move the *level* of demand, not drivers' "
        "sensitivity to price.")
    st.markdown("**Explore:** *Overview* for the data · *Regression* for the elasticity, diagnostics and a demand "
                "predictor · *Classification* for high vs. low demand months · *Regimes* for market states · "
                "*Forecasting* for ARIMA/GARCH and LSTM forecasts and how well they do out of sample · *Report* for the full "
                "write-up.")
    st.caption(f"Sample {df.index.min()} to {df.index.max()} ({len(df)} months). Data refreshes monthly.")

# ================================================================== OVERVIEW
if section == "Overview":
    choices = {"Gasoline consumption (thousand barrels/day)": "gas_consumption", "Real gasoline price ($/gal)": "real_gas_price",
               "Real WTI ($/bbl)": "real_wti", "XLE ($)": "xle", "Geopolitical Risk Index": "gpr",
               "Real disposable income ($bn)": "income", "CPI inflation, y/y (%)": "inflation_yoy"}
    pick = st.multiselect("Series (each gets its own panel)", list(choices), default=list(choices)[:2] + ["Geopolitical Risk Index"])
    for name in pick:
        c = choices[name]
        fig = go.Figure(go.Scatter(x=ts(df.index), y=df[c], name=name, line=dict(color=SERIES[0], width=2)))
        # shade the oil-relevant wars only; Afghanistan and the ISIS campaign span most of the sample
        for w in [w for w in ["war_iraq", "war_libya", "war_russia_ukraine", "war_israel_gaza", "war_israel_iran"]
                  if w in df and df[w].any()]:
            on = df.index[df[w] == 1]
            fig.add_vrect(x0=ts(on)[0], x1=ts(on)[-1], fillcolor="#f2a600", opacity=0.07, line_width=0,
                          annotation_text=w.replace("war_", "").replace("_", "-"), annotation_position="top left",
                          annotation_font_size=9)
        fig.update_layout(title=name, height=260, **LAYOUT)
        st.plotly_chart(fig, width="stretch")
    c1, c2 = st.columns(2)
    cols = ["ln_q", "ln_p", "ln_y", "ln_wti", "ln_xle", "ln_gpr", "inflation_yoy"]
    corr = df[cols].corr()
    c1.plotly_chart(px.imshow(corr, text_auto=".2f", zmin=-1, zmax=1, color_continuous_scale=["#1757ac", "#efefef", "#c4501b"],
                              title="Correlation matrix").update_layout(height=420, margin=LAYOUT["margin"]),
                    width="stretch")
    sc = px.scatter(df.assign(year=df.index.year), x="ln_p", y="ln_q", color="year", color_continuous_scale="Blues",
                    title="ln price vs. ln consumption")
    c2.plotly_chart(sc.update_layout(height=420, template="plotly_white"), width="stretch")
    st.dataframe(nice(df[list(choices.values())].describe().T.round(2)), width="stretch")


# ================================================================== REGRESSION
if section == "Regression":
    st.header("Regression: price elasticity of gasoline demand")
    t_reg, t_q, t_pred = st.tabs(["Elasticity & diagnostics", "Shocks & 2SLS (research question)", "Predict demand"])
    with t_reg:
        reg = get_regression(start, end)
        s, dec = reg["summary"], reg["decisions"]
        m = st.columns(5)
        m[0].metric("Price elasticity", f"{s['price_elasticity']:.3f}", help="% change in consumption for a 1% price change")
        m[1].metric("Income elasticity", f"{s['income_elasticity']:.3f}")
        m[2].metric("R² (R)", f"{s['R2']:.3f}", help=f"Multiple correlation R = {s['R']:.3f}")
        m[3].metric("Adjusted R²", f"{s['adj_R2']:.3f}")
        m[4].metric("F statistic", f"{s['F']:.0f}", help=f"p = {s['F_p_value']:.1e}")
        hac = reg["model_hac"]
        st.info(f"What-if: a {dp:+d}% real price change implies about "
                f"**{((1 + dp / 100) ** s['price_elasticity'] - 1) * 100:+.2f}%** consumption "
                f"(HAC 95% CI for the elasticity: {hac.conf_int().loc['ln_p', 0]:.3f} to {hac.conf_int().loc['ln_p', 1]:.3f}).")
        st.markdown("**What the tests decided:** " + ("; ".join(dec["remedies"]) or "plain OLS is adequate")
                    + f". Inference uses **{dec['inference_se']}** standard errors.")
        c1, c2 = st.columns(2)
        c1.subheader("VIF, all candidates")
        c1.dataframe(nice(reg["vif_full"].round(2)), width="stretch")
        c2.subheader("Partial F tests")
        pf = reg["partial_f"][["F", "p_value", "R2_restricted", "R2_unrestricted"]].copy()
        pf.index = ["Geopolitical block (GPR + wars)", "Market block (crude, XLE)", "Income"][: len(pf)]
        c2.dataframe(nice(pf.round(4)), width="stretch")
        st.subheader("Coefficients under each remedy")
        st.dataframe(nice(reg["comparison"].round(4)), width="stretch")
        if reg["penalized"] is not None:
            st.subheader("Ridge and Lasso (time-series CV)")
            st.dataframe(nice(reg["penalized"].round(4)), width="stretch")
        c1, c2 = st.columns(2)
        c1.subheader("Normality tests")
        c1.dataframe(nice(reg["diagnostics"].normality.round(4)), width="stretch")
        c2.subheader("Constant-variance tests")
        c2.dataframe(nice(reg["diagnostics"].heteroskedasticity.round(4)), width="stretch")
        h = reg["hessian"]
        st.caption(f"Hessian of the log-likelihood: negative definite = {h['negative_definite']}, "
                   f"condition number = {h['condition_number']:.2e}. Durbin-Watson = {reg['diagnostics'].durbin_watson:.2f}.")
        res = reg["model"]
        osm = np.sort(res.resid.values)
        from scipy import stats
        th = stats.norm.ppf((np.arange(1, len(osm) + 1) - 0.5) / len(osm))
        c1, c2 = st.columns(2)
        qq = go.Figure([go.Scatter(x=th, y=(osm - osm.mean()) / osm.std(), mode="markers", name="residuals",
                                   marker=dict(color=SERIES[0], size=5)),
                        go.Scatter(x=[-3.2, 3.2], y=[-3.2, 3.2], mode="lines", name="normal", line=dict(color=SERIES[1]))])
        c1.plotly_chart(qq.update_layout(title="QQ plot", height=380, template="plotly_white"), width="stretch")
        infl = reg["influence"].copy()
        infl["month"] = infl.index.astype(str)
        infl["flagged"] = infl.index.isin(reg["flagged"])
        ip = px.scatter(infl, x="leverage", y="student_resid", size="cooks_d", color="flagged", hover_name="month",
                        color_discrete_map={False: SERIES[0], True: SERIES[1]}, title="Leverage vs. studentized residual")
        c2.plotly_chart(ip.update_layout(height=380, template="plotly_white"), width="stretch")


    with t_q:
        st.header("Did geopolitical shocks change how US drivers respond to gas prices?")
        rq = get_research(start, end)
        st.success(rq["answer"])
        t = rq["interactions"]["table"]
        c = st.columns(3)
        for col_, shock in zip(c, t.index):
            r_ = t.loc[shock]
            col_.metric(shock, f"{r_['elasticity_shock']:.3f}", f"{r_['difference']:+.3f} vs. calm (p = {r_['p_value']:.3f})",
                        delta_color="off", delta_arrow="off")
        ro = rq["rolling"]
        fig = go.Figure([
            go.Scatter(x=ts(ro.index), y=ro["elasticity"] + 1.96 * ro["se"], line=dict(width=0), showlegend=False, hoverinfo="skip"),
            go.Scatter(x=ts(ro.index), y=ro["elasticity"] - 1.96 * ro["se"], fill="tonexty", fillcolor="rgba(37,125,224,0.15)",
                       line=dict(width=0), name="95% band"),
            go.Scatter(x=ts(ro.index), y=ro["elasticity"], name="elasticity", line=dict(color=SERIES[0], width=2)),
        ])
        st.plotly_chart(fig.update_layout(title="Rolling 60-month price elasticity", height=320, **LAYOUT), width="stretch")
        g = go.Figure(go.Scatter(x=ts(ro.index), y=ro["gpr_avg"], name="GPR", line=dict(color=SERIES[1], width=2)))
        st.plotly_chart(g.update_layout(title="Geopolitical Risk Index, 60-month average", height=240, **LAYOUT), width="stretch")
        st.subheader("Correcting for price endogeneity (2SLS)")
        iv, iv1 = rq["iv"], rq["iv_wti_only"]
        st.dataframe(pd.concat([iv["compare"], iv1["compare"].iloc[:, 1:]], axis=1).round(4), width="stretch")
        fs = iv["first_stage"]
        st.markdown(f"First-stage partial F = **{fs['first_stage_partial_F']:.1f}** (weak if below 10), partial R² = "
                    f"{fs['first_stage_partial_R2']:.3f}.")
        st.dataframe(nice(iv["tests"][["stat", "p_value"]].round(4)), width="stretch")
        st.caption(rq["iv_note"])


    with t_pred:
        reg = get_regression(start, end)
        res = reg["model_hac"]
        cols = [c for c in res.params.index if c != "const"]
        last = df.iloc[-1]
        st.markdown("Set the conditions for a month and the fitted model predicts gasoline consumption. "
                    "The band is the 95% confidence interval for the expected value (HAC standard errors).")
        c1, c2, c3 = st.columns(3)
        price = c1.slider("Real gasoline price ($/gal)", 1.5, 7.0, float(round(last["real_gas_price"], 2)), 0.05)
        income = c2.slider("Real disposable income ($bn)", float(int(df["income"].min() * 0.9)),
                           float(int(df["income"].max() * 1.1)), float(round(last["income"])), 50.0, format="%.0f")
        month = c3.select_slider("Month", options=list(range(1, 13)), value=int(df.index[-1].month),
                                 format_func=lambda m: pd.Timestamp(2000, m, 1).strftime("%B"))
        c1, c2 = st.columns([1, 2])
        gpr = c1.slider("Geopolitical Risk Index", 40.0, 520.0, float(round(last["gpr"], 1)), 1.0)
        wars = [c for c in cols if c.startswith("war_")]
        active = c2.multiselect("Wars ongoing", wars, default=[w for w in wars if last.get(w, 0) == 1],
                                format_func=lambda w: w.replace("war_", "").replace("_", "-").title())
        covid = c2.checkbox("COVID lockdown month", value=False)

        def design(p):
            row = {"const": 1.0, "ln_p": np.log(p), "ln_y": np.log(income), "sin12": np.sin(2 * np.pi * month / 12),
                   "cos12": np.cos(2 * np.pi * month / 12), "covid_shock": float(covid), "ln_gpr": np.log(gpr)}
            row.update({w: float(w in active) for w in wars})
            return pd.DataFrame([{c: row.get(c, 0.0) for c in res.params.index}])

        pr = res.get_prediction(design(price)).summary_frame(alpha=0.05)
        m = st.columns(3)
        m[0].metric("Predicted consumption", f"{np.exp(pr['mean'].iloc[0]):,.0f} k bbl/day")
        m[1].metric("95% interval", f"{np.exp(pr['mean_ci_lower'].iloc[0]):,.0f} to {np.exp(pr['mean_ci_upper'].iloc[0]):,.0f}")
        m[2].metric("Sample average", f"{df['gas_consumption'].mean():,.0f} k bbl/day")
        grid = np.linspace(1.5, 7.0, 56)
        curve = pd.concat([res.get_prediction(design(p_)).summary_frame(alpha=0.05) for p_ in grid])
        fig = go.Figure([
            go.Scatter(x=grid, y=np.exp(curve["mean_ci_upper"]), line=dict(width=0), showlegend=False, hoverinfo="skip"),
            go.Scatter(x=grid, y=np.exp(curve["mean_ci_lower"]), fill="tonexty", fillcolor="rgba(37,125,224,0.15)",
                       line=dict(width=0), name="95% interval"),
            go.Scatter(x=grid, y=np.exp(curve["mean"]), name="predicted", line=dict(color=SERIES[0], width=2)),
            go.Scatter(x=[price], y=[np.exp(pr["mean"].iloc[0])], mode="markers", name="your scenario",
                       marker=dict(color=SERIES[1], size=11)),
        ])
        fig.update_layout(title="Demand curve implied by the model (other inputs held at your settings)",
                          xaxis_title="Real gasoline price ($/gal)", yaxis_title="thousand barrels/day", height=400,
                          template="plotly_white", margin=LAYOUT["margin"])
        st.plotly_chart(fig, width="stretch")
        st.caption(f"Elasticity used: {res.params['ln_p']:.3f}. A flat curve means drivers barely respond to price in "
                   "the short run.")

# ================================================================== CLASSIFICATION
if section == "Classification":
    st.header("Classification: high vs. low demand months")
    cls = get_classifier(start, end)
    t_perf, t_cpred = st.tabs(["Model performance", "Predict a month"])
    with t_perf:
        st.markdown("A month is **high demand** when de-trended, de-seasonalised consumption is above its median. "
                    f"Models use last month's data only. Test set: {cls['n_test']} months from {cls['test_start']}.")
        st.dataframe(nice(cls["metrics"].drop(columns="confusion").astype(float).round(3)), width="stretch")
        st.caption(f"Majority-class baseline accuracy: {cls['baseline_accuracy']:.3f}")
        pr = cls["probs"].copy()
        fig = go.Figure([go.Scatter(x=ts(pr.index), y=pr[c], name=c, line=dict(color=SERIES[i])) for i, c in enumerate(pr)])
        lab = cls["labels"].reindex(pr.index)
        fig.add_trace(go.Scatter(x=ts(pr.index), y=lab, mode="markers", name="actual (1 = high)",
                                 marker=dict(color="#191919", size=5)))
        st.plotly_chart(fig.update_layout(title="Predicted probability of a high-demand month", height=360, **LAYOUT),
                        width="stretch")
        st.bar_chart(cls["importance"].rename(index=lambda x: NICE.get(x, x)), horizontal=True)

        c1, c2 = st.columns(2)
        for col_, (name, cm) in zip((c1, c2), cls["confusion"].items()):
            cmf = pd.DataFrame(cm, index=["actual low", "actual high"], columns=["predicted low", "predicted high"])
            col_.plotly_chart(px.imshow(cmf, text_auto=True, color_continuous_scale="Blues", title=name)
                              .update_layout(height=300, coloraxis_showscale=False, margin=LAYOUT["margin"]), width="stretch")
        st.subheader("Logistic regression coefficients (standardised features)")
        st.bar_chart(cls["logit_coefs"].rename(index=lambda x: NICE.get(x, x)), horizontal=True)

    with t_cpred:
        st.markdown("Enter last month's conditions; both models estimate the probability that **this** month is a "
                    "high-demand month. Defaults are the latest observed month.")
        xl = cls["X_last"]
        c1, c2, c3 = st.columns(3)
        p_ = c1.slider("Real gasoline price ($/gal)", 1.5, 7.0, float(round(np.exp(xl["ln_p"]), 2)), 0.05, key="cp")
        y_ = c1.slider("Real disposable income ($bn)", float(int(df["income"].min() * 0.9)), float(int(df["income"].max() * 1.1)),
                       float(round(np.exp(xl["ln_y"]))), 50.0, key="cy")
        w_ = c2.slider("Real WTI crude ($/bbl)", 10.0, 220.0, float(round(np.exp(xl["ln_wti"]), 1)), 1.0)
        x_ = c2.slider("XLE ($)", 5.0, 120.0, float(round(np.exp(xl["ln_xle"]), 1)), 0.5)
        g_ = c2.slider("Geopolitical Risk Index", 40.0, 520.0, float(round(np.exp(xl["ln_gpr"]), 1)), 1.0, key="cg")
        i_ = c3.slider("CPI inflation, y/y (%)", -3.0, 10.0, float(round(xl["inflation_yoy"], 1)), 0.1)
        mo_ = c3.select_slider("Month being predicted", options=list(range(1, 13)), value=int(df.index[-1].month % 12 + 1),
                               format_func=lambda m: pd.Timestamp(2000, m, 1).strftime("%B"))
        war_ = c3.checkbox("War ongoing", value=bool(xl["any_war"]))
        cov_ = c3.checkbox("COVID lockdown", value=False, key="ccov")
        lag_ = c3.checkbox("Last month was high demand", value=bool(xl["lag_high"]))
        prev = (mo_ - 2) % 12 + 1  # features are last month's values, so the calendar terms are last month's
        row = pd.DataFrame([{"ln_p": np.log(p_), "ln_y": np.log(y_), "ln_wti": np.log(w_), "ln_xle": np.log(x_),
                             "ln_gpr": np.log(g_), "any_war": float(war_), "covid_shock": float(cov_),
                             "sin12": np.sin(2 * np.pi * prev / 12), "cos12": np.cos(2 * np.pi * prev / 12),
                             "inflation_yoy": i_, "lag_high": float(lag_)}])[cls["features"]]
        m = st.columns(len(cls["models"]))
        for col_, (name, mdl) in zip(m, cls["models"].items()):
            pr_ = float(mdl.predict_proba(row)[0, 1])
            col_.metric(name, f"{pr_:.0%} high demand", "high" if pr_ >= 0.5 else "low", delta_color="off", delta_arrow="off")
        st.caption(f"On held-out months the best model's accuracy was {cls['metrics']['accuracy'].max():.2f} vs. a "
                   f"baseline of {cls['baseline_accuracy']:.2f}, so treat these probabilities as weak signals.")

# ================================================================== REGIMES
if section == "Regimes":
    st.header("Market regimes: K-means on PCA")
    rg = get_regimes(start, end, k_choice or None)
    lab = rg["labels"]
    pcs = rg["pcs"].assign(regime=lab.map(lambda g: f"{g}: {rg['names'][g]}"), month=lab.index.astype(str))
    ev = rg["explained_variance"]
    c1, c2 = st.columns([1, 1.4])
    cmap = {f"{g}: {rg['names'][g]}": SERIES[g % len(SERIES)] for g in sorted(rg["names"])}
    f1 = px.scatter(pcs, x="PC1", y="PC2", color="regime", hover_name="month", color_discrete_map=cmap,
                    category_orders={"regime": list(cmap)},
                    title=f"PCA space (PC1 {ev[0]:.0%}, PC2 {ev[1]:.0%}), k = {rg['k']}")
    c1.plotly_chart(f1.update_layout(height=420, template="plotly_white", legend=dict(orientation="h", y=-0.25)),
                    width="stretch")
    p = df.loc[lab.index, "real_gas_price"]
    f2 = px.scatter(x=ts(p.index), y=p.values, color=pcs["regime"].values, color_discrete_map=cmap,
                    category_orders={"color": list(cmap)},
                    title="Regimes over time (real gasoline price)", labels={"x": "", "y": "$/gal"})
    c2.plotly_chart(f2.update_layout(height=420, template="plotly_white", showlegend=False), width="stretch")
    st.dataframe(nice(rg["profile"].round(3)), width="stretch")
    st.caption("Silhouette by k: " + ", ".join(f"{k}: {v:.3f}" for k, v in rg["silhouette"].items()))


# ================================================================== FORECASTING
if section == "Forecasting":
    st.header("Forecasting: ARIMA (with GARCH when the ARCH test calls for it) and an LSTM")
    t_fc, t_ev = st.tabs(["Forecast", "Out-of-sample evaluation"])
    with t_fc:
        f = get_forecast(fc_series, horizon, end)
        a = f["arch"]
        st.markdown(f"**ARIMA{f['order']} x {f['seasonal_order'][:3]}_12** chosen by AIC. Engle ARCH test p = {a['LM_p']:.4f}: "
                    + ("constant variance rejected, so **GARCH(1,1)** sets the forecast bands."
                       if a["reject_constant_variance"] else "constant variance not rejected, so **no GARCH**."))
        c_hist, c_lstm = st.columns(2)
        full_hist = c_hist.checkbox("Show full history", value=False)
        show_lstm = c_lstm.checkbox("Compare with the LSTM", value=True)
        lt = get_lstm(fc_series, horizon, end) if show_lstm else None
        hist = np.exp(df[fc_series])
        if not full_hist:
            hist = hist[hist.index > hist.index[-1] - 60]  # last 5 years, so the forecast is readable
        fc = f["forecast"]
        fig = go.Figure([
            go.Scatter(x=ts(hist.index), y=hist, name="history", line=dict(color=SERIES[0], width=2)),
            go.Scatter(x=ts(fc.index), y=fc["upper_95"], mode="lines", line=dict(width=0), showlegend=False, hoverinfo="skip"),
            go.Scatter(x=ts(fc.index), y=fc["lower_95"], mode="lines", fill="tonexty", fillcolor="rgba(244,114,48,0.18)",
                       line=dict(width=0), name="ARIMA 95% band"),
            go.Scatter(x=ts(fc.index), y=fc["mean"], mode="lines", name="ARIMA forecast", line=dict(color=SERIES[1], width=2)),
        ])
        if lt is not None:
            lf = lt["forecast"]
            fig.add_trace(go.Scatter(x=ts(lf.index), y=lf["mean"], mode="lines", name="LSTM forecast",
                                     line=dict(color=SERIES[2], width=2, dash="dash"),
                                     customdata=np.c_[lf["lower_95"], lf["upper_95"]],
                                     hovertemplate="%{y:,.3f} (approx. 95%: %{customdata[0]:,.3f} to %{customdata[1]:,.3f})"))
        st.plotly_chart(fig.update_layout(title=f["label"], height=440, **LAYOUT), width="stretch")
        if lt is not None:
            m = lt["model"]
            st.caption(f"LSTM: written in NumPy, {len(m.params)}-seed ensemble, {m.n_hidden} units, {m.lookback}-month "
                       f"lookback, modelling the {'year-over-year' if m.diff_lag == 12 else 'monthly'} log change. Its "
                       "band (in the hover) comes from its own past errors and is approximate. See *Out-of-sample "
                       "evaluation* for which model actually forecasts better.")
            fc = fc.join(lt["forecast"].add_prefix("lstm_"))
        st.caption("The forecast is fitted on all data up to the end of the history window, so you can move the window "
                   "back in time and compare the forecast with what happened.")
        st.dataframe(fc.round(3), width="stretch")
        with st.expander("Stationarity tests and ARIMA grid"):
            st.dataframe(f["stationarity"].round(4))
            st.dataframe(f["grid"].head(10))


    with t_ev:
        st.markdown(E.__doc__)
        ev_series = st.radio("Series to evaluate", list(T.SERIES), format_func=T.SERIES.get, key="ev_series", horizontal=True)
        n_orig = st.slider("Number of forecast origins", 12, 72, 36, step=6)
        if st.button("Run evaluation"):
            ev = get_evaluation(ev_series, end, n_orig)
            st.markdown(f"ARIMA{ev['order']} x {ev['seasonal_order'][:3]}_12, order chosen on data before the first origin.")
            st.subheader("Errors (% of actual level)")
            st.dataframe(ev["scores"], width="stretch")
            st.subheader("Diebold-Mariano tests")
            st.dataframe(ev["dm"].round(4), width="stretch")
            f1 = ev["forecasts"][ev["forecasts"].h == 1].set_index("target")
            fig = go.Figure([go.Scatter(x=ts(f1.index), y=np.exp(f1[m]), name=m, line=dict(color=SERIES[i % 8], width=2 if m == "actual" else 1.5))
                             for i, m in enumerate(["actual"] + ev["models"])])
            st.plotly_chart(fig.update_layout(title="1-month-ahead forecasts vs. actual", height=380, **LAYOUT), width="stretch")

# ================================================================== REPORT
if section == "Report":
    REPORTS = ROOT / "reports"
    key_md, full_md = REPORTS / "key_results.md", REPORTS / "results.md"
    if not full_md.exists():
        st.warning("No report yet. Run `python scripts/run_analysis.py` (the monthly refresh does this automatically).")
        st.stop()
    st.caption("The written report generated by the last data refresh on the full sample. The sidebar window does not "
               "change it.")
    t_key, t_full = st.tabs(["Key results", "Full report"])
    with t_key:
        if key_md.exists():
            st.markdown(key_md.read_text())
    with t_full:
        st.download_button("Download report (Markdown)", full_md.read_text(), file_name="gasoline_demand_report.md")
        chunk = []
        for line in full_md.read_text().splitlines():
            img = line.strip()
            if img.startswith("![") and "](" in img:  # render figures from reports/figures with st.image
                st.markdown("\n".join(chunk), unsafe_allow_html=True)
                chunk = []
                path = REPORTS / img[img.index("](") + 2: img.rindex(")")]
                if path.exists():
                    st.image(str(path), width="stretch")
            else:
                chunk.append(line)
        st.markdown("\n".join(chunk), unsafe_allow_html=True)
