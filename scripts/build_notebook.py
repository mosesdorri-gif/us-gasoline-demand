"""Generate notebooks/gasoline_demand_colab.ipynb.

The notebook is self-contained: it writes the gasdemand package into the Colab runtime with %%writefile
cells, so it runs from a private repo or a plain upload without cloning anything.
"""
from pathlib import Path

import nbformat as nbf

ROOT = Path(__file__).resolve().parent.parent
LSTM_DOC = (ROOT / "gasdemand" / "lstm.py").read_text().split('"""')[1].strip()
MODULES = ["__init__", "data", "regression", "numerics", "research", "segments", "timeseries", "lstm", "evaluation",
           "plots", "tableau"]

md = nbf.v4.new_markdown_cell
code = nbf.v4.new_code_cell
cells = [
    md("[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/mosesdorri-gif/us-gasoline-demand/blob/main/notebooks/gasoline_demand_colab.ipynb)\n\n"
       "# US gasoline demand: elasticity, regimes and forecasts\n\n"
       "Monthly data from EIA (gasoline price and consumption), BLS (CPI), BEA (real disposable income), yfinance (CL=F crude, XLE) and the "
       "Caldara-Iacoviello Geopolitical Risk Index, with war dummies. Cleaned and merged with pandas.\n\n"
       "No API keys are needed. **Run all cells in order** (Runtime > Run all). The first cells install packages and write the project code "
       "into this runtime, so nothing else needs to be uploaded."),
    md("## 0. Setup"),
    code("# Colab already has pandas, statsmodels and scikit-learn; this adds the rest (a no-op where installed)\n"
         "%pip install -q arch==9.0.0 linearmodels==7.1 yfinance xlrd openpyxl tabulate"),
]
for m in MODULES:
    src = (ROOT / "gasdemand" / f"{m}.py").read_text()
    cells.append(code(f"%%writefile gasdemand/{m}.py\n{src}"))
cells[3:3] = [code("import os\nos.makedirs('gasdemand', exist_ok=True)\nos.makedirs('data', exist_ok=True)")]

cells += [
    code("import os, warnings\nwarnings.filterwarnings('ignore')\nimport numpy as np, pandas as pd\n"
         "import matplotlib.pyplot as plt\nfrom IPython.display import display, Markdown\n"
         "from gasdemand import data as D, regression as R, numerics as N, research as Q, segments as S, timeseries as T, evaluation as E, plots as P, lstm as LS, tableau as TB\n"
         "pd.set_option('display.width', 160)"),
    md("## 1. Data: download, clean with pandas, merge\n\n"
       "Each series goes through `clean_series`: numeric coercion, duplicate months dropped, a complete monthly "
       "index, non-positive values removed (logs need them positive), and gaps of up to two months interpolated. "
       "Sources are then aligned on a monthly `PeriodIndex` and trimmed to months where every core series exists."),
    code("df = D.load()\nSYNTH = bool(df.attrs.get('synthetic'))\n"
         "if SYNTH:\n    display(Markdown('**Live download failed, using SYNTHETIC data. Results below are not real.**'))\n"
         "print('\\n'.join(df.attrs.get('cleaning_log', [])))\n"
         "print(f'{len(df)} months: {df.index.min()} to {df.index.max()}')\n"
         "D.save(df, D.MERGED_CSV)\ndf.tail()"),
    code("# war dummies: months covered by each\ndf[[c for c in df if c.startswith('war_')] + ['any_war', 'covid_shock']].sum()"),
    md("## Research question\n\n**Did geopolitical shocks change how US drivers respond to gas prices?** "
       "The price elasticity is allowed to differ in high-GPR months and during oil-relevant wars (interaction terms, "
       "HAC standard errors), tracked over time with a rolling 60-month window, and re-estimated with 2SLS to deal "
       "with price endogeneity."),
    code("rq = Q.run_all(df)\ndisplay(Markdown('**Answer.** ' + rq['answer']))\nrq['interactions']['table'].round(4)"),
    code("ro = rq['rolling']\nfig, ax = plt.subplots(2, 1, figsize=(11, 6), sharex=True)\nx = ro.index.to_timestamp()\n"
         "ax[0].plot(x, ro['elasticity']); ax[0].fill_between(x, ro['elasticity']-1.96*ro['se'], ro['elasticity']+1.96*ro['se'], alpha=.15)\n"
         "ax[0].set_title('Rolling 60-month price elasticity'); ax[1].plot(x, ro['gpr_avg'], color=P.SERIES[1]); ax[1].set_title('GPR, 60-month average')\nplt.show()"),
    md("### IV / 2SLS"),
    code("iv = rq['iv']\ndisplay(pd.concat([iv['compare'], rq['iv_wti_only']['compare'].iloc[:, 1:]], axis=1).round(4))\n"
         "print(iv['first_stage'])\ndisplay(iv['first_stage_coefs'])\ndisplay(iv['tests'])\nprint(rq['iv_note'])\nprint(iv['iv'].summary)"),
    md("## 2. Exploratory data analysis"),
    code("display(df[['gas_consumption','real_gas_price','income','real_wti','xle','gpr','inflation_yoy']].describe().T.round(2))\n"
         "P.overview(df, synthetic=SYNTH); plt.show()"),
    code("P.distributions(df); plt.show()\nP.seasonality(df); plt.show()\nP.price_scatter(df); plt.show()"),
    md("## 3. Elasticity regression\n\n"
       "$\\ln Q_t = \\beta_0 + \\beta_p \\ln P_t + \\beta_y \\ln Y_t + \\text{seasonality} + \\text{COVID} + "
       "\\text{GPR} + \\text{war dummies} + \\text{market controls} + \\varepsilon_t$\n\n"
       "$\\beta_p$ is the price elasticity: the % change in consumption for a 1% change in the real price."),
    code("reg = R.run_all(df)\nP.correlation_heatmap(reg['corr']); plt.show()\n"
         "print('VIF, all candidates'); display(reg['vif_full'].round(2))\n"
         "print('Dropped for VIF > 10:', reg['dropped']); display(reg['vif_final'].round(2))"),
    code("print(reg['model'].summary())\npd.Series(reg['summary']).round(4)"),
    code("print('Partial F tests'); display(reg['partial_f'].round(4))"),
    code("h = reg['hessian']\nprint('Negative definite:', h['negative_definite'], '| condition number:', f\"{h['condition_number']:.3g}\")\n"
         "print('SE from (-H)^-1 vs MLE OLS SE, max diff:', h['max_abs_diff_vs_ols_mle_se'])\nh['hessian'].round(1)"),
    code("dg = reg['diagnostics']\nprint('Normality'); display(dg.normality.round(4))\n"
         "print('Constant variance'); display(dg.heteroskedasticity.round(4))\nprint('Durbin-Watson:', round(dg.durbin_watson, 3))\n"
         "P.regression_diagnostics(reg['model'], reg['influence']); plt.show()"),
    md("### Leverage, influence and the remedies the tests chose"),
    code("print('Flagged months:', [str(x) for x in reg['flagged']])\n"
         "display(reg['influence'].loc[reg['flagged']].round(4))\nd = reg['decisions']\n"
         "for k in ['multicollinearity','outliers_or_influence','heteroskedasticity','autocorrelation','non_normal']:\n"
         "    print(f'{k:24s} {d[k]}')\nprint('Remedies:', d['remedies'])\nprint('Inference SE:', d['inference_se'])\n"
         "reg['comparison'].round(4)"),
    code("# Ridge / Lasso only run when VIF flags multicollinearity\nreg['penalized'].round(4) if reg['penalized'] is not None else 'not needed'"),
    md("## 4. Numerical methods"),
    code("num = N.run_all(reg['model'])\ndisplay(num['solvers'])\nprint('Newton-Raphson:', {k: v for k, v in num['newton'].items()})\n"
         "print('BFGS:', num['bfgs'])\nprint('Finite-difference vs analytic Hessian, relative error:', num['hessian_check']['rel_frobenius_diff'])\n"
         "b = num['bootstrap']\nprint(f\"Block bootstrap elasticity {b['estimate']:.4f}, SE {b['boot_se']:.4f}, 95% CI {b['ci_95']}\")\n"
         "plt.hist(b['draws'], bins=40); plt.axvline(b['estimate'], color='k'); plt.title('Bootstrap price elasticity'); plt.show()"),
    md("## 5. High vs. low demand classification"),
    code("cls = S.classify(df)\ndisplay(cls['metrics'])\nprint('Baseline accuracy:', round(cls['baseline_accuracy'], 3))\n"
         "cls['importance'].plot.barh(title='Random forest importance'); plt.show()"),
    md("## 6. K-means + PCA regimes"),
    code("rg = S.regimes(df)\nprint('Silhouette by k:'); display(rg['silhouette'].round(3))\n"
         "display(rg['loadings'].round(3)); display(rg['profile'].round(3))\nP.regime_plots(rg, df); plt.show()"),
    md("## 7. ARIMA, ARCH test, GARCH if needed"),
    code("HORIZON = 24\nfor col in ['ln_q', 'ln_p']:\n    ts = T.analyse(df, col, horizon=HORIZON)\n    a = ts['arch']\n"
         "    print(f\"\\n=== {ts['label']} ===\")\n    display(ts['stationarity'].round(4))\n"
         "    print('ARIMA', ts['order'], 'x', ts['seasonal_order'][:3], '| Ljung-Box p:', ts['ljung_box']['lb_pvalue'].round(3).tolist())\n"
         "    print(f\"ARCH LM p = {a['LM_p']:.4f} ->\", 'GARCH(1,1) added' if a['reject_constant_variance'] else 'no GARCH')\n"
         "    if ts['garch'] is not None:\n        print(ts['garch'].summary())\n"
         "    bt = T.backtest(df, col)\n    print(f\"Backtest MAPE: ARIMA {bt['arima_mape']:.2f}% vs seasonal naive {bt['seasonal_naive_mape']:.2f}%\")\n"
         "    P.forecast_plot(ts, df, history_start='2015-01'); plt.show()\n    display(ts['forecast'].head(12).round(3))"),
    md("## 7b. LSTM (NumPy, from scratch)\n\n" + LSTM_DOC),
    code("print('Gradient check, max relative error:', LS.gradient_check())\nLSTM, TS = {}, {}\n"
         "for col in ['ln_q', 'ln_p']:\n    TS[col] = T.analyse(df, col, horizon=24)\n    LSTM[col] = LS.analyse(df, col, horizon=24)\n"
         "    h = LSTM[col]['history'][0]\n    fig, ax = plt.subplots(1, 2, figsize=(13, 3.5))\n"
         "    ax[0].plot(h['train_mse'], label='train'); ax[0].plot(h['val_mse'], label='validation'); ax[0].legend(); ax[0].set_title(f'{col}: training curve, seed 0')\n"
         "    P.lstm_plot(LSTM[col], TS[col], df, history_start='2018-01', ax=ax[1]); plt.show()\n"
         "    display(pd.DataFrame({'ARIMA': TS[col]['forecast']['mean'], 'LSTM': LSTM[col]['forecast']['mean']}).head(12).round(3))"),
    md("## 8. Out-of-sample evaluation\n\nRolling forecast origins: each model sees only the past, forecasts 1, 3 and 12 "
       "months ahead, and is scored against what happened, with Diebold-Mariano tests of ARIMA against the LSTM and "
       "the naive benchmarks. Takes a few minutes."),
    code("EV = {}\nfor col in ['ln_q', 'ln_p']:\n    ev = EV[col] = E.rolling_origin(df, col)\n    print(f'\\n=== {col}: ARIMA{ev[\"order\"]} ===')\n"
         "    display(ev['scores']); display(ev['dm'].round(4))\nprint('GARCH vs constant-variance 1-step 95% intervals:')\nE.interval_check(df, 'ln_p')"),
    md("## 9. Tableau extracts\n\nTidy CSVs for the Tableau dashboard (build guide: `tableau/README.md` in the repo)."),
    code("os.makedirs('tableau', exist_ok=True)\npaths = TB.export(df, rq, rg, cls, TS, LSTM, EV, out_dir=__import__('pathlib').Path('tableau'))\nfor p in paths:\n    print(p, pd.read_csv(p).shape)"),
    md("## 10. Save the merged data\n\n`data/merged_monthly.csv` is what the Streamlit app reads. Download it and commit it to the repo "
       "if you want the app to start without re-downloading."),
    code("try:\n    from google.colab import files\n    files.download('data/merged_monthly.csv')\nexcept ImportError:\n    print('Not on Colab; file is at data/merged_monthly.csv')"),
]
nb = nbf.v4.new_notebook(cells=cells, metadata={"colab": {"provenance": []}, "kernelspec": {"name": "python3", "display_name": "Python 3"}})
out = ROOT / "notebooks" / "gasoline_demand_colab.ipynb"
nbf.write(nb, out)
print("wrote", out)
