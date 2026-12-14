"""Matplotlib figures used by the report script and the notebook."""
from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
from matplotlib.colors import LinearSegmentedColormap

SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
DIVERGING = LinearSegmentedColormap.from_list("div", ["#1757ac", "#84b9f3", "#efefef", "#f6a57c", "#c4501b"])
WAR_SHADE = "#f2a600"

plt.rcParams.update({
    "figure.dpi": 110, "savefig.dpi": 140, "savefig.bbox": "tight", "font.size": 10,
    "axes.edgecolor": GRID, "axes.labelcolor": INK2, "axes.titlecolor": INK, "axes.titlesize": 11,
    "axes.titleweight": "bold", "axes.titlelocation": "left", "axes.grid": True, "grid.color": GRID,
    "grid.linewidth": 0.6, "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False,
    "axes.spines.right": False, "lines.linewidth": 1.8, "legend.frameon": False,
    "axes.prop_cycle": plt.cycler(color=SERIES),
})

LABELS = {
    "gas_consumption": "Gasoline consumption (thousand barrels/day)", "real_gas_price": "Real gasoline price ($/gal)",
    "income": "Real disposable income ($bn)", "cpi": "CPI-U", "real_wti": "Real WTI crude ($/bbl)",
    "xle": "XLE energy ETF ($)", "gpr": "Geopolitical Risk Index", "vmt": "Vehicle miles traveled",
}


def _ts(idx):
    return idx.to_timestamp() if isinstance(idx, pd.PeriodIndex) else idx


def shade_wars(ax, df: pd.DataFrame, cols=("war_iraq", "war_russia_ukraine", "war_israel_gaza")):
    for c in cols:
        if c not in df:
            continue
        on = df[c].astype(bool)
        if on.any():
            ax.axvspan(_ts(df.index[on])[0], _ts(df.index[on])[-1], color=WAR_SHADE, alpha=0.12, lw=0)


def overview(df: pd.DataFrame, cols=None, synthetic: bool = False):
    cols = cols or ["gas_consumption", "real_gas_price", "income", "real_wti", "xle", "gpr"]
    fig, axes = plt.subplots(len(cols) // 2, 2, figsize=(12, 2.4 * len(cols) // 2), sharex=True)
    for ax, c in zip(axes.ravel(), cols):
        shade_wars(ax, df)
        ax.plot(_ts(df.index), df[c], color=SERIES[0])
        ax.set_title(LABELS.get(c, c))
    fig.suptitle("Monthly series (shaded: Iraq, Russia-Ukraine, Israel-Gaza wars)"
                 + ("  [SYNTHETIC DATA]" if synthetic else ""), x=0.01, ha="left", color=INK)
    fig.tight_layout()
    return fig


def correlation_heatmap(corr: pd.DataFrame, title: str = "Correlation matrix"):
    fig, ax = plt.subplots(figsize=(1 + 0.55 * len(corr), 0.6 + 0.5 * len(corr)))
    im = ax.imshow(corr.values, cmap=DIVERGING, vmin=-1, vmax=1)
    ax.set_xticks(range(len(corr)), corr.columns, rotation=60, ha="right")
    ax.set_yticks(range(len(corr)), corr.index)
    for i in range(len(corr)):
        for j in range(len(corr)):
            v = corr.values[i, j]
            ax.text(j, i, f"{v:.2f}", ha="center", va="center", fontsize=7, color="#ffffff" if abs(v) > 0.7 else INK)
    ax.grid(False)
    fig.colorbar(im, ax=ax, shrink=0.7)
    ax.set_title(title)
    return fig


def distributions(df: pd.DataFrame, cols=("ln_q", "ln_p", "ln_y", "ln_wti", "ln_xle", "ln_gpr")):
    fig, axes = plt.subplots(2, 3, figsize=(12, 5.5))
    for ax, c in zip(axes.ravel(), cols):
        ax.hist(df[c].dropna(), bins=30, color=SERIES[0], edgecolor="#ffffff", linewidth=0.8)
        ax.set_title(c)
    fig.tight_layout()
    return fig


def seasonality(df: pd.DataFrame):
    fig, ax = plt.subplots(figsize=(9, 3.6))
    cyc = df["ln_q"] - df["ln_q"].rolling(13, center=True, min_periods=7).mean()
    data = [cyc[df.index.month == m].dropna() * 100 for m in range(1, 13)]
    ax.boxplot(data, tick_labels=list("JFMAMJJASOND"), patch_artist=True,
               boxprops={"facecolor": "#cce3fd", "color": SERIES[0]}, medianprops={"color": INK})
    ax.set_title("Seasonal pattern: consumption vs. 13-month trend (%)")
    return fig


def price_scatter(df: pd.DataFrame):
    fig, ax = plt.subplots(figsize=(6, 4.5))
    sc = ax.scatter(df["ln_p"], df["ln_q"], c=df.index.year, cmap="Blues", s=14, edgecolor="none")
    fig.colorbar(sc, ax=ax, label="year")
    ax.set_xlabel("ln real price"), ax.set_ylabel("ln consumption")
    ax.set_title("Price vs. quantity (raw, not ceteris paribus)")
    return fig


def regression_diagnostics(res, infl: pd.DataFrame):
    fig, axes = plt.subplots(2, 2, figsize=(11, 8))
    sm.qqplot(res.resid, line="45", fit=True, ax=axes[0, 0], markerfacecolor=SERIES[0], markeredgecolor="none",
              markersize=4)
    axes[0, 0].lines[-1].set_color(SERIES[1])
    axes[0, 0].set_title("Normal QQ plot of residuals")
    axes[0, 1].scatter(res.fittedvalues, res.resid, s=10, color=SERIES[0])
    axes[0, 1].axhline(0, color=INK2, lw=1)
    axes[0, 1].set_title("Residuals vs. fitted (constant variance check)")
    axes[0, 1].set_xlabel("fitted ln Q")
    ax = axes[1, 0]
    flag = infl["influential"] & (infl["outlier"] | infl["high_leverage"])
    ax.scatter(infl["leverage"], infl["student_resid"], s=8 + 400 * infl["cooks_d"], color=SERIES[0], alpha=0.6)
    ax.scatter(infl.loc[flag, "leverage"], infl.loc[flag, "student_resid"], s=30, color=SERIES[1], label="flagged")
    for i in infl.index[flag]:
        ax.annotate(str(i), (infl.loc[i, "leverage"], infl.loc[i, "student_resid"]), fontsize=7, color=INK2)
    n, k = int(res.nobs), int(res.df_model) + 1
    ax.axvline(2 * k / n, color=INK2, ls="--", lw=1)
    ax.axhline(3, color=INK2, ls="--", lw=1), ax.axhline(-3, color=INK2, ls="--", lw=1)
    ax.set_xlabel("leverage (hat value)"), ax.set_ylabel("studentized residual")
    ax.set_title("Influence plot (size = Cook's D)")
    ax.legend()
    ax = axes[1, 1]
    ax.vlines(_ts(infl.index), 0, infl["cooks_d"], color=SERIES[0], lw=1)
    ax.axhline(4 / n, color=SERIES[1], ls="--", lw=1, label="4/n")
    ax.set_title("Cook's distance over time")
    ax.legend()
    fig.tight_layout()
    return fig


def regime_plots(reg: dict, df: pd.DataFrame):
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.5), gridspec_kw={"width_ratios": [1, 1.6]})
    pcs, lab = reg["pcs"], reg["labels"]
    for g in sorted(lab.unique()):
        m = lab == g
        axes[0].scatter(pcs.loc[m, "PC1"], pcs.loc[m, "PC2"], s=14, color=SERIES[g], label=f"{g}: {reg['names'][g]}")
    ev = reg["explained_variance"]
    axes[0].set_xlabel(f"PC1 ({ev[0]:.0%})"), axes[0].set_ylabel(f"PC2 ({ev[1]:.0%})")
    axes[0].set_title(f"K-means regimes in PCA space (k={reg['k']})")
    axes[0].legend(fontsize=7, loc="best")
    ax = axes[1]
    p = df.loc[lab.index, "real_gas_price"]
    ax.plot(_ts(p.index), p, color=INK2, lw=1)
    for g in sorted(lab.unique()):
        m = lab == g
        ax.scatter(_ts(p.index[m]), p[m], s=12, color=SERIES[g])
    ax.set_title("Regimes over time, on the real gasoline price")
    fig.tight_layout()
    return fig


def forecast_plot(ts: dict, df: pd.DataFrame, history_start=None, ax=None):
    col = ts["series"]
    hist = np.exp(df[col])
    if history_start is not None:
        hist = hist[hist.index >= pd.Period(history_start, "M")]
    fc = ts["forecast"]
    if ax is None:
        _, ax = plt.subplots(figsize=(11, 4))
    ax.plot(_ts(hist.index), hist, color=SERIES[0], label="history")
    ax.plot(_ts(fc.index), fc["mean"], color=SERIES[1], label="forecast")
    ax.fill_between(_ts(fc.index), fc["lower_95"], fc["upper_95"], color=SERIES[1], alpha=0.18, lw=0, label="95% band")
    vol = "ARIMA + GARCH(1,1) bands" if ts["garch"] is not None else "ARIMA bands (constant variance)"
    ax.set_title(f"{ts['label']}: ARIMA{ts['order']}x{ts['seasonal_order'][:3]}_12, {vol}")
    ax.legend()
    return ax.figure


def lstm_plot(lt: dict, ts: dict, df: pd.DataFrame, history_start=None, ax=None):
    """History, the ARIMA forecast and the LSTM forecast with its approximate 95% band."""
    col = lt["series"]
    hist = np.exp(df[col])
    if history_start is not None:
        hist = hist[hist.index >= pd.Period(history_start, "M")]
    fa, fl = ts["forecast"], lt["forecast"]
    if ax is None:
        _, ax = plt.subplots(figsize=(11, 4))
    ax.plot(_ts(hist.index), hist, color=SERIES[0], label="history")
    ax.plot(_ts(fa.index), fa["mean"], color=SERIES[1], label="ARIMA")
    ax.plot(_ts(fl.index), fl["mean"], color=SERIES[2], label="LSTM")
    ax.fill_between(_ts(fl.index), fl["lower_95"], fl["upper_95"], color=SERIES[2], alpha=0.15, lw=0,
                    label="LSTM approx. 95% band")
    ax.set_title(f"{ts['label']}: LSTM vs. ARIMA forecasts")
    ax.legend()
    return ax.figure
