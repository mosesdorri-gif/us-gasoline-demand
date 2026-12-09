"""Generate notebooks/02_credit_stress_test.ipynb: the Murphy USA credit stress test.

Run it with `python scripts/build_credit_notebook.py`, then execute it with jupyter nbconvert (see README). On Colab
the first cell clones the public repo, because the stress test reads the saved forecasts in models/ and the
hand-collected financials in data/credit/.
"""
from pathlib import Path

import nbformat as nbf

ROOT = Path(__file__).resolve().parent.parent
md = nbf.v4.new_markdown_cell
code = nbf.v4.new_code_cell

cells = [
    md("[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/mosesdorri-gif/us-gasoline-demand/blob/main/notebooks/02_credit_stress_test.ipynb)\n\n"
       "# 02 Credit stress test: Murphy USA (S&P: BB+)\n\n"
       "This notebook takes two outputs of the demand project, the **short-run price elasticity** and the "
       "**ARIMA-GARCH forecasts** of the real gasoline price and of consumption, and uses them to stress the credit "
       "ratios of one rated US fuel retailer. It then compares the stressed ratios with the financial risk bands in "
       "S&P Global Ratings' published corporate methodology.\n\n"
       "The model is deliberately small: a handful of stated assumptions, each one marked **Assumption**, so every "
       "number can be traced and defended. The memo built from this notebook is "
       "[reports/credit_memo.md](../reports/credit_memo.md)."),
    md("## 0. Setup"),
    code("import os, sys, subprocess\nfrom pathlib import Path\n\n"
         "root = next((p for p in [Path.cwd(), *Path.cwd().parents] if (p / 'data' / 'credit').exists()), None)\n"
         "if root is None:  # Colab or a bare upload: get the public repo\n"
         "    subprocess.run(['git', 'clone', '-q', 'https://github.com/mosesdorri-gif/us-gasoline-demand'], check=True)\n"
         "    root = Path('us-gasoline-demand').resolve()\n"
         "    # the saved models are pickles, so load them with the exact library versions that wrote them\n"
         "    subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', '-r', str(root / 'requirements.txt')], check=True)\n"
         "os.chdir(root); sys.path.insert(0, str(root))\nprint('working in', root.name)"),
    code("import warnings\nwarnings.filterwarnings('ignore')\nimport joblib, json\nimport numpy as np, pandas as pd\n"
         "import matplotlib.pyplot as plt\nfrom IPython.display import display, Markdown\n"
         "from gasdemand import credit as C, numerics as N, plots as P\n"
         "pd.set_option('display.width', 160)\nFIG = Path('reports/figures'); FIG.mkdir(parents=True, exist_ok=True)"),

    md("## 1. The company and its rating\n\n"
       "**Murphy USA (NYSE: MUSA)** runs 1,800 gas stations with convenience stores in 27 states (Murphy USA, Murphy "
       "Express and QuickChek brands). It sold about 4.8 billion gallons of motor fuel "
       "in 2025 (FY2025 Form 10-K). Fuel is most of its revenue and gross profit, so its credit depends directly on US "
       "gasoline demand, which is what this project models.\n\n"
       "**Rating:** S&P Global Ratings affirmed Murphy USA at **BB+ with a stable outlook** on April 1, 2025 "
       "(S&P rating action, as reported by Cbonds). The FY2025 10-K confirms that its notes are rated below "
       "investment grade by S&P and Moody's. BB+ is the highest speculative-grade rating, one notch below "
       "investment grade (BBB-).\n\n"
       "All sources are listed in [data/credit/SOURCES.md](../data/credit/SOURCES.md)."),

    md("## 2. Three years of public financials\n\n"
       "Every figure below was copied from Murphy USA's Q4 earnings releases (SEC 8-K exhibits) and cross-checked "
       "against the following year's release. Nothing is estimated. The only computed lines are total debt (current + "
       "non-current, both printed on the balance sheet), fuel contribution in dollars (gallons x cents per gallon), "
       "and the effective tax rate."),
    code("fin = C.load_financials()\nshow = ['total_revenue', 'fuel_revenue', 'ebitda', 'adjusted_ebitda', 'cfo', 'interest_expense',\n"
         "        'depreciation_amortization', 'total_debt', 'operating_lease_liab_noncurrent', 'cash',\n"
         "        'retail_gallons', 'fuel_contribution_cpg', 'fuel_contribution', 'merchandise_contribution', 'tax_rate']\n"
         "fin[show].T.round(3)"),
    code("pd.read_csv(C.FINANCIALS_CSV).groupby('metric')['source'].first().to_frame()"),

    md("## 3. The three credit ratios, in plain language\n\n"
       "| Ratio | What it measures | Better when |\n|---|---|---|\n"
       "| **Debt / EBITDA** | How many years of operating earnings it would take to repay all debt. The headline leverage measure. | lower |\n"
       "| **FFO / debt** | Funds from operations (EBITDA minus interest and taxes, i.e. cash the business generates before "
       "working capital and capex) as a % of debt. Shows how fast cash flow could pay down debt. | higher |\n"
       "| **EBITDA / interest** | How many times operating earnings cover the interest bill. | higher |\n\n"
       "**Assumption (FFO):** S&P's FFO uses cash taxes and cash interest. The releases give the income-statement figures, so "
       "here FFO = EBITDA - interest expense - tax, with tax at the year's effective rate on pre-tax income.\n\n"
       "**Assumption (debt):** debt is reported debt (including finance leases). S&P's own adjusted debt also adds "
       "operating lease liabilities and subtracts surplus cash. The last column shows debt/EBITDA with the non-current "
       "operating lease liability added (the current part is not printed in the releases). That overstates leverage a "
       "little, because S&P would also add part of the lease cost back to EBITDA."),
    code("hist = C.historical_ratios(fin)\nhist['indicated_frp'] = [C.indicated_frp(r) for r in hist.to_dict('records')]\nhist.round(2)"),

    md("## 4. How S&P's financial risk table works\n\n"
       "S&P rates a company in two halves. The **business risk profile** (excellent to vulnerable) covers industry, "
       "country and competitive position. The **financial risk profile** (minimal to highly leveraged) comes mainly "
       "from cash flow and leverage ratios. A matrix combines the two into an **anchor**, which modifiers then adjust "
       "into the final rating.\n\n"
       "For the financial half, S&P publishes ratio bands. Most industries, retail included, use the *standard "
       "volatility* table (Corporate Methodology, Table 17). FFO/debt and debt/EBITDA are the core ratios, and EBITDA "
       "interest coverage is a supplementary one. **Simplification:** when the two core ratios fall in different bands, "
       "this notebook takes the weaker one. S&P's analysts weigh the two and use supplementary ratios to break ties."),
    code("bands = pd.DataFrame({\n    'FFO/debt (%)': ['60+', '45-60', '30-45', '20-30', '12-20', '<12'],\n"
         "    'Debt/EBITDA (x)': ['<1.5', '1.5-2', '2-3', '3-4', '4-5', '>5'],\n"
         "    'EBITDA/interest (x)': ['>15', '10-15', '6-10', '3-6', '2-3', '<2']}, index=C.FRP)\n"
         "display(Markdown('**S&P standard volatility table (Corporate Methodology, Table 17)**')); display(bands)\n"
         "display(Markdown('**Anchor matrix: business risk (rows) x financial risk (columns)**')); display(C.ANCHOR)\n"
         "print('Cells that give a bb+ anchor:', C.anchors_for('bb+'))"),
    md("**Reading for Murphy USA.** S&P's full report, with its business and financial risk assessments, is behind a "
       "paywall, so we do not know which cell S&P uses. Two cells give a bb+ anchor that fits these ratios:\n\n"
       "* **Fair business risk, intermediate financial risk.** This matches the reported ratios (FFO/debt 34%, debt/EBITDA 2.2x in FY2025).\n"
       "* **Satisfactory business risk, significant financial risk.** This matches once leases are added. Lease-adjusted debt/EBITDA is about 2.7x and FFO/debt drops below 30%.\n\n"
       "The stress test below is read against both. Either way, **FY2025 FFO/debt of 34% sits only 4 points above the "
       "30% line between intermediate and significant.** That line is where the headroom question lives."),

    md("## 5. Inputs from my own models\n\n"
       "**Elasticity.** The OLS short-run price elasticity of gasoline demand and its moving-block bootstrap 95% "
       "interval, re-computed from the saved regression model. The bootstrap is the same one the main analysis "
       "reports.\n\n"
       "**Forecasts.** The first 24 months of the saved ARIMA forecasts of the real gasoline price and of consumption. Because the "
       "ARCH test rejected constant variance for both, their 95% bands use GARCH(1,1) conditional variance."),
    code("reg = joblib.load('models/regression.joblib')\nelasticity = float(reg['model'].params['ln_p'])\n"
         "boot = N.block_bootstrap(reg['model'])\nelasticity_low = boot['ci_95'][0]\n"
         "print(f'Price elasticity {elasticity:.4f}; block-bootstrap 95% CI [{boot[\"ci_95\"][0]:.4f}, {boot[\"ci_95\"][1]:.4f}]')\n"
         "fp, fq = joblib.load('models/forecast_ln_p.joblib'), joblib.load('models/forecast_ln_q.joblib')\n"
         "meta = json.loads(Path('models/meta.json').read_text())\n"
         "print('Models trained', meta['trained_at'], 'on', meta['sample_start'], 'to', meta['sample_end'])\n"
         "print('ARCH LM p (price, consumption):', round(fp['arch']['LM_p'], 4), round(fq['arch']['LM_p'], 4),\n"
         "      '| GARCH used:', fp['garch'] is not None, fq['garch'] is not None)\n"
         "HORIZON = 24  # the saved forecasts run 36 months; the stress test uses the first 24\nprice_fc, cons_fc = fp['forecast'].iloc[:HORIZON], fq['forecast'].iloc[:HORIZON]\nprice_fc.round(3).head(12)"),
    code("df = pd.read_csv('data/merged_monthly.csv')\ndf['month'] = pd.PeriodIndex(df['month'], freq='M')\ndf = df.set_index('month')\n"
         "price_ref = df.loc['2025-01':'2025-12', 'real_gas_price'].mean()\n"
         "print(f'Average real gasoline price in FY2025: ${price_ref:.3f}/gal (latest-month dollars)')\n"
         "fig, ax = plt.subplots(figsize=(10, 4))\nh = df.loc['2019-01':, 'real_gas_price']\n"
         "ax.plot(h.index.to_timestamp(), h, color=P.INK2, label='Actual')\nx = price_fc.index.to_timestamp()\n"
         "ax.plot(x, price_fc['mean'], color=P.SERIES[0], label='ARIMA mean (base)')\n"
         "ax.fill_between(x, price_fc['lower_95'], price_fc['upper_95'], color=P.SERIES[0], alpha=.15, label='95% band (GARCH)')\n"
         "ax.axhline(price_fc['upper_95'].max(), color=P.SERIES[7], ls='--', lw=1, label='Severe: band peak')\n"
         "ax.set_title('Real gasoline price: history, forecast and scenario paths'); ax.set_ylabel('$/gal'); ax.legend(loc='upper left')\n"
         "fig.savefig(FIG / 'credit_01_price_paths.png'); plt.show()"),

    md("## 6. Three scenarios\n\n"
       "**Price paths** (from the forecast, horizon = the next 12 months):\n"
       "* **Base:** the ARIMA mean path.\n"
       "* **Stress:** the upper edge of the 95% GARCH band in every month.\n"
       "* **Severe:** the single highest upper-band value anywhere in the 24-month horizon, held for a full year.\n\n"
       "**Volume:** start from the consumption forecast's trend (next 12 months vs. the last 12 actual) and move it "
       "by the elasticity: volume factor = (P_scenario / P_base) ^ elasticity. Severe uses the most negative end of "
       "the bootstrap interval instead of the point estimate. **Assumption:** Murphy USA's gallons move with national "
       "demand.\n\n"
       "**Margin**, which matters most. Demand is so inelastic that even a large price shock barely moves "
       "volume. What hurts a fuel retailer is the margin per gallon. When wholesale costs jump, pump prices lag, so "
       "cents per gallon get squeezed. When costs fall, margins widen. The model cannot forecast margins, so each "
       "scenario uses a **margin Murphy USA actually earned** (total fuel contribution, cents per gallon, from its 10-K "
       "statistical summaries). This replays the company's own history and invents no shock:\n"
       "* **Base:** FY2025, 30.7 cpg. **Assumption:** margins stay at last year's level.\n"
       "* **Stress:** FY2021, 26.3 cpg, the weakest year since the 2021 QuickChek acquisition. **Assumption.**\n"
       "* **Severe:** FY2019, 16.1 cpg, the weakest year in the public record used here (2018-2025). **Assumption.** This "
       "is a harsh tail case, because today's store base and costs are larger than in 2019.\n\n"
       "**Held flat at FY2025 (Assumption):** merchandise contribution, store operating costs, D&A, debt ($2,183m) and "
       "interest ($110.9m). No debt-funded buybacks, no cost cuts."),
    code("hist_m = pd.read_csv(C.MARGIN_HISTORY_CSV).set_index('fiscal_year')\n"
         "margins = {'base': hist_m.loc[2025, 'fuel_contribution_cpg'], 'stress': hist_m.loc[2021, 'fuel_contribution_cpg'],\n"
         "           'severe': hist_m['fuel_contribution_cpg'].min()}\n"
         "fig, ax = plt.subplots(figsize=(8, 3.2))\nax.bar(hist_m.index.astype(str), hist_m['fuel_contribution_cpg'], color=P.SERIES[0])\n"
         "for k, c in zip(margins, [P.SERIES[2], P.SERIES[3], P.SERIES[7]]):\n    ax.axhline(margins[k], color=c, ls='--', lw=1, label=f'{k}: {margins[k]} cpg')\n"
         "ax.set_title('Murphy USA total fuel contribution, cents per gallon (10-K)'); ax.legend(loc='upper left', fontsize=8)\n"
         "fig.savefig(FIG / 'credit_02_margin_history.png'); plt.show()\n"
         "scen = C.scenario_inputs(price_fc, cons_fc, df, elasticity, elasticity_low, margins)\nscen.round(4)"),

    md("## 7. Projected revenue, EBITDA and ratios\n\n"
       "One year forward, FY2025 as the base. Revenue scales fuel sales by volume x real price relative to the FY2025 "
       "average (in FY2025 dollars). Revenue does not drive the ratios here: EBITDA moves only through fuel "
       "contribution."),
    code("proj = C.project(fin, scen, price_ref)\nfy = hist.loc[2025]\n"
         "actual = pd.DataFrame({'gallons_m': fin.loc[2025, 'retail_gallons'], 'fuel_contribution': fin.loc[2025, 'fuel_contribution'],\n"
         "    'revenue': fin.loc[2025, 'total_revenue'], 'ebitda': fin.loc[2025, 'ebitda'], 'ffo': fy['ffo'], 'debt': fin.loc[2025, 'total_debt'],\n"
         "    'debt_to_ebitda': fy['debt_to_ebitda'], 'ffo_to_debt': fy['ffo_to_debt'], 'ebitda_interest': fy['ebitda_interest'],\n"
         "    'indicated_frp': fy['indicated_frp']}, index=['FY2025 actual'])\n"
         "table = pd.concat([actual, proj])\n"
         "table[['gallons_m', 'revenue', 'ebitda', 'ffo', 'debt_to_ebitda', 'ffo_to_debt', 'ebitda_interest', 'frp_ffo_to_debt',\n"
         "       'frp_debt_to_ebitda', 'frp_coverage', 'indicated_frp']].round(2)"),
    code("dec = C.decompose(fin, scen)\ndisplay(dec.round(1))\n"
         "fig, ax = plt.subplots(figsize=(7, 3.2))\ny = np.arange(len(dec))\n"
         "ax.barh(y - .2, dec['volume_effect'], .4, color=P.SERIES[0], label='Volume (elasticity)')\n"
         "ax.barh(y + .2, dec['margin_effect'], .4, color=P.SERIES[1], label='Margin (cpg)')\n"
         "ax.set_yticks(y, dec.index); ax.axvline(0, color=P.INK, lw=.8); ax.invert_yaxis()\n"
         "ax.set_title('EBITDA change vs. FY2025, $m: volume vs. margin'); ax.legend(loc='lower left')\n"
         "fig.savefig(FIG / 'credit_03_ebitda_decomposition.png'); plt.show()"),

    md("## 8. Headroom: how far can the margin fall?\n\n"
       "With volume at the base-case level, the fuel margin at which each ratio crosses the next S&P band. The model is "
       "linear in the margin, so these break-evens can be solved exactly."),
    code("vol = scen.loc['base', 'volume_index']\n"
         "be = pd.DataFrame({'threshold': ['FFO/debt 30% (intermediate -> significant)', 'Debt/EBITDA 3.0x (intermediate -> significant)',\n"
         "                                 'FFO/debt 20% (significant -> aggressive)', 'Debt/EBITDA 4.0x (significant -> aggressive)'],\n"
         "    'margin_cpg': [C.breakeven_margin_ffo(fin, 30, vol), C.breakeven_margin(fin, 3.0, vol),\n"
         "                   C.breakeven_margin_ffo(fin, 20, vol), C.breakeven_margin(fin, 4.0, vol)]})\n"
         "be['drop_vs_FY2025_cpg'] = be['margin_cpg'] - margins['base']\nbe['drop_vs_FY2025_pct'] = 100 * be['drop_vs_FY2025_cpg'] / margins['base']\n"
         "display(be.round(2))\n"
         "grid = np.linspace(14, 34, 81)\n"
         "sens = C.project(fin, pd.DataFrame({'real_price': price_fc['mean'].iloc[:12].mean(), 'volume_index': vol, 'margin_cpg': grid},\n"
         "                 index=[f'{m:.2f}' for m in grid]), price_ref)\n"
         "fig, ax = plt.subplots(1, 2, figsize=(11, 3.6))\nfor a, col, cuts, lab in [(ax[0], 'ffo_to_debt', [30, 20, 12], 'FFO/debt (%)'),\n"
         "                                (ax[1], 'debt_to_ebitda', [3, 4, 5], 'Debt/EBITDA (x)')]:\n"
         "    a.plot(grid, sens[col], color=P.SERIES[0])\n    for c in cuts:\n        a.axhline(c, color=P.INK2, ls=':', lw=1)\n"
         "    for k, c in zip(margins, [P.SERIES[2], P.SERIES[3], P.SERIES[7]]):\n        a.axvline(margins[k], color=c, ls='--', lw=1, label=k)\n"
         "    a.set_xlabel('Fuel margin, cents per gallon'); a.set_title(lab)\n"
         "ax[1].set_ylim(0, 10); ax[0].legend(); fig.suptitle('Credit ratios vs. fuel margin (S&P band edges dotted)', x=.02, y=1.04, ha='left', weight='bold')\n"
         "fig.savefig(FIG / 'credit_04_margin_sensitivity.png'); plt.show()"),

    md("## 9. Rating view"),
    code("rows = []\nfor name, r in table.iterrows():\n    frp = r['indicated_frp']\n"
         "    rows.append({'case': name, 'indicated_frp': frp, 'anchor if business risk = fair': C.ANCHOR.loc['fair', frp],\n"
         "                 'anchor if satisfactory (one band weaker financial risk)': C.ANCHOR.loc['satisfactory', C.FRP[min(C.FRP.index(frp) + 1, 5)]]})\n"
         "pd.DataFrame(rows).set_index('case')"),
    md("The second column shifts the financial risk one band weaker. That is what happens to the reported-ratio "
       "reading once operating leases are added. In both readings:\n\n"
       "* **Base:** ratios hold in the band consistent with BB+. No rating pressure from the demand forecast.\n"
       "* **Stress:** FFO/debt slips below 30%, so the indicated financial risk moves one band weaker. Under the "
       "fair/intermediate reading the anchor falls from bb+ to bb, one notch. Headroom is used up, though a single "
       "year at 2021-level margins might be read as temporary if S&P expects recovery.\n"
       "* **Severe:** ratios fall into highly leveraged under both readings. That points to a multi-notch downgrade if "
       "the 2019-level margin persisted.\n\n"
       "**The key finding:** the volume channel is almost irrelevant. Even a 75% real price spike at the bootstrap's "
       "most elastic end cuts gallons by only about 4%. Murphy USA's rating headroom is a bet on **fuel margins**, not "
       "on US gasoline demand."),

    md("## 10. Limitations\n\n"
       "* A one-year snapshot. S&P rates on forward-looking, multi-year weighted ratios, plus its own adjustments and "
       "judgment.\n"
       "* Reported (not S&P-adjusted) debt and EBITDA. Leases are only shown as a sensitivity.\n"
       "* The FFO proxy uses income-statement interest and tax, not cash amounts.\n"
       "* Margins are history replayed, not forecast. Margins tend to rise when prices fall, which this model ignores.\n"
       "* Costs, merchandise, debt and capital allocation are held flat. Management would likely cut buybacks in a stress.\n"
       "* FY2025 is the base. Events in 2026 (e.g. the May 2026 $500m notes offering, partly to refinance 2027 notes) "
       "are not included.\n"
       "* The elasticity is small and statistically insignificant (HAC p = 0.58). That is why the severe case uses the "
       "bootstrap's most negative bound."),
]
nb = nbf.v4.new_notebook(cells=cells, metadata={"colab": {"provenance": []}, "kernelspec": {"name": "python3", "display_name": "Python 3"}})
out = ROOT / "notebooks" / "02_credit_stress_test.ipynb"
nbf.write(nb, out)
print("wrote", out)
