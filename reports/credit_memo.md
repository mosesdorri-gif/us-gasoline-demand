# Credit memo: Murphy USA Inc. (S&P: BB+/Stable)

**Gasoline price and demand stress test using this project's elasticity and ARIMA-GARCH forecasts**

_Data: Murphy USA FY2023-FY2025 earnings releases and 10-K filings. Models trained on US data through
September 2026. Analysis: [notebooks/02_credit_stress_test.ipynb](../notebooks/02_credit_stress_test.ipynb).
Sources: [data/credit/SOURCES.md](../data/credit/SOURCES.md). This is an independent student exercise, not an S&P
rating opinion._

## Summary

Murphy USA's rating headroom depends on its **fuel margin, not on US gasoline demand**. Demand is too inelastic to
matter. Our elasticity of about -0.016 means that even a 75% real price spike cuts gallons by under 4%. In the base
case, which uses our ARIMA mean price path and FY2025 margins, the ratios stay where they are and are consistent with
BB+. Headroom is thin, though. **FFO/debt (34% in FY2025) falls below S&P's 30% band edge if the fuel margin drops by
just 2.6 cents per gallon (about 9%).** In the stress case (2021-level margins) FFO/debt falls to 27%, and the
indicated financial risk moves one band weaker. In the severe case (2019-level margins) leverage rises to about 8x.

## Company overview

Murphy USA is a US fuel and convenience retailer. It has 1,800 stores in 27 states (Murphy USA, Murphy Express and
QuickChek) and sold 4.8 billion retail gallons in 2025. FY2025 revenue was \$19.4bn, of which \$14.9bn was fuel, and
EBITDA was \$997m. S&P affirmed the company at **BB+, outlook stable**, on April 1, 2025. That is one notch below
investment grade.

## Business risk

- **Strengths:** low-cost, high-volume format; scale in fuel purchasing; growing merchandise contribution (\$869m in
  FY2025, up from \$803m in FY2023). This contribution partly offsets fuel volatility.
- **Weaknesses:** the business is concentrated in one product. Fuel contribution was \$1.49bn in FY2025, more than all
  of EBITDA, so store costs are funded by fuel. Fuel margin per gallon swings widely: it was 16.1 cpg in 2019 and
  34.3 cpg in 2022. The company does not control those swings. Long-run demand faces pressure from fuel efficiency
  and EVs.

## Financial risk (reported figures; S&P adjusts for leases and cash)

| Fiscal year | EBITDA (\$m) | Total debt (\$m) | CFO (\$m) | Debt/EBITDA | FFO/debt | EBITDA/interest |
|---|---|---|---|---|---|---|
| 2023 | 1,054.7 | 1,799.7 | 784.0 | 1.71x | 43.4% | 10.7x |
| 2024 | 990.3 | 1,848.4 | 847.6 | 1.87x | 40.3% | 10.2x |
| 2025 | 996.7 | 2,182.6 | 813.9 | 2.19x | 34.2% | 9.0x |

Leverage has drifted up because debt rose while EBITDA stayed flat. The company bought back \$652m of stock in 2025.
Against S&P's standard volatility table, both core ratios sit in **intermediate** (FFO/debt 30-45%, debt/EBITDA 2-3x).
Adding the non-current operating lease liability (\$535m) lifts debt/EBITDA to 2.7x and lowers FFO/debt to about 27.5%, in the
significant band. A bb+ anchor is consistent with **fair business risk + intermediate financial risk** or with
**satisfactory + significant**. S&P's own split is in its paywalled report.

## Scenarios (one year forward from FY2025)

| | Base | Stress | Severe |
|---|---|---|---|
| Real gasoline price, \$/gal (from ARIMA-GARCH) | 4.34 (12-mo mean path) | 6.04 (upper 95% band) | 7.60 (band peak in 24 mo) |
| Elasticity | -0.016 (OLS) | -0.016 | -0.067 (bootstrap CI low end) |
| Volume vs. FY2025 | +0.6% | +0.05% | -3.2% |
| Fuel margin, cpg (**Assumption**: replayed history) | 30.7 (FY2025) | 26.3 (FY2021) | 16.1 (FY2019) |
| Revenue (\$m) | 24,559 | 32,281 | 38,340 |
| EBITDA (\$m) | 1,005 | 784 | 264 |
| of which: volume effect / margin effect (\$m) | +8 / 0 | +1 / -214 | -47 / -686 |
| Debt/EBITDA | 2.17x | 2.78x | 8.27x |
| FFO/debt | 34.5% | 26.7% | 7.0% |
| EBITDA/interest | 9.1x | 7.1x | 2.4x |
| Indicated financial risk (weaker core ratio) | intermediate | significant | highly leveraged |

Revenue *rises* in the stress cases because pump prices rise. For a fuel retailer, revenue says little about credit.

**Headroom to S&P band edges** (base volume, all else at FY2025):

| Band edge | Fuel margin needed | Change vs. FY2025 |
|---|---|---|
| FFO/debt 30% (intermediate to significant) | 28.1 cpg | -2.6 cpg (-9%) |
| Debt/EBITDA 3.0x (intermediate to significant) | 25.0 cpg | -5.7 cpg (-19%) |
| FFO/debt 20% (significant to aggressive) | 22.3 cpg | -8.4 cpg (-27%) |
| Debt/EBITDA 4.0x (significant to aggressive) | 21.3 cpg | -9.4 cpg (-31%) |

![Credit ratios vs. fuel margin](figures/credit_04_margin_sensitivity.png)

## Rating view

- **Base:** no pressure from the demand and price outlook. The ratios fit the current BB+.
- **Stress:** FFO/debt drops below 30% while debt/EBITDA (2.8x) and coverage (7.1x) stay in intermediate. Under the
  fair/intermediate reading the anchor falls from bb+ to **bb**, one notch. A single year at 2021 margins could be
  treated as temporary if S&P expected margins to recover. If it persisted, or came with continued debt-funded
  buybacks, a negative outlook would be likely.
- **Severe:** both core ratios are highly leveraged (anchor **b** or **b+**), which points to a multi-notch downgrade
  if sustained. History suggests this case is extreme. Margins have not been below 25 cpg since 2019, and the 2019
  margin was earned on a smaller, lower-cost store base.
- **Conclusion:** BB+ holds under the base case, and there is **limited downside headroom**. The rating is more
  exposed to fuel margin compression and to financial policy (buybacks funded with debt) than to gasoline demand.

## Key assumptions (all labeled assumptions, none tuned)

1. EBITDA moves only through fuel contribution (gallons x cpg). Merchandise, store costs and D&A stay at FY2025.
2. Debt (\$2,183m) and interest (\$110.9m) stay at FY2025. There are no buybacks, cost cuts or refinancing.
3. FFO = EBITDA - interest - tax at the FY2025 effective rate (22.8%). This proxies S&P's cash-based FFO.
4. Murphy USA's gallons follow national demand: the consumption forecast trend times (P/P_base)^elasticity.
5. Margins are the company's own FY2025, FY2021 and FY2019 figures. They are history replayed, not a forecast.

## Limitations

- A one-year snapshot. S&P weighs multi-year forecasts and applies its own adjustments (leases, surplus cash) and
  judgment, plus modifiers (financial policy, liquidity) on top of the anchor.
- The elasticity is statistically insignificant (HAC p = 0.58). Using the bootstrap's low end (-0.067) still leaves
  the volume effect small.
- Margins and prices are treated as independent. In practice retail margins often widen when wholesale prices
  fall and compress when they spike.
- FY2025 is the base. 2026 events (for example the May 2026 \$500m notes offering) are not included.
