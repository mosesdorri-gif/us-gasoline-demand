# Key results

_Sample 2000-09 to 2026-09 (313 months). Regenerated automatically on every data refresh._

**Answer to the research question:** No clear evidence: the price response is statistically the same during shocks. high gpr (top quartile): elasticity 0.015 vs. -0.014 otherwise (difference p = 0.388, not significant at 5%); oil-relevant war: elasticity -0.015 vs. 0.003 otherwise (difference p = 0.618, not significant at 5%). Correcting for price endogeneity with 2SLS moves the elasticity from -0.018 (OLS) to -0.010.

| Metric | Value |
|---|---|
| Price elasticity, OLS | -0.016 (HAC SE 0.028, p = 0.58) |
| Price elasticity, block-bootstrap 95% CI | [-0.067, 0.043] |
| Price elasticity without 15 influential months / Huber robust | -0.034 / -0.038 |
| Income elasticity | 0.051 |
| R / R² / adjusted R² | 0.732 / 0.536 / 0.521 |
| Overall F | 34.9 (p = 8.6e-45) |
| Partial F, geopolitical block | 8.41 (p = 0.000) |
| Elasticity change in high-GPR months | +0.029 (p = 0.39) |
| Elasticity change during oil-relevant wars | -0.018 (p = 0.62) |
| 2SLS elasticity (crude + GPR instruments) | -0.010 (HAC SE 0.029) |
| First-stage partial F | 940 |
| Wu-Hausman / Sargan overid p-values | 0.004 / 0.004 |
| Classifier accuracy (logit / random forest / baseline) | 0.44 / 0.49 / 0.49 |
| Classifier ROC AUC (logit / random forest) | 0.58 / 0.51 |
| Regimes (K-means on PCA) | k = 3, silhouette 0.45: falling prices, weak demand (44 mo); rising prices, high inflation (95 mo); steady prices (162 mo) |
| Volatility tests | consumption: ARCH LM p = 0.0002, GARCH(1,1) added; price: ARCH LM p = 0.0003, GARCH(1,1) added |
| 1-step 95% interval coverage, price (ARIMA / ARIMA+GARCH) | 93.3% / 95.0% |

Rolling-origin forecasts (errors in % of the actual level, horizons 1 / 3 / 12 months):

| Series | ARIMA RMSE | ARIMA MAE | LSTM RMSE | Naive RMSE | Seasonal-naive RMSE | Diebold-Mariano (ARIMA vs. benchmark) |
|---|---|---|---|---|---|---|
| Consumption | 2.28 / 2.32 / 2.14 | 1.79 / 1.72 / 1.69 | 2.93 / 2.75 / 2.56 | 3.33 / 4.55 / 2.08 | 3.31 / 2.60 / 2.08 | h=1 vs. lstm: p = 0.070; h=1 vs. naive: p = 0.001; h=1 vs. seasonal naive: p = 0.091; h=3 vs. lstm: p = 0.360; h=3 vs. naive: p = 0.000; h=3 vs. seasonal naive: p = 0.548 |
| Real price | 5.22 / 9.99 / 17.39 | 3.99 / 7.28 / 13.92 | 5.43 / 10.21 / 16.88 | 6.08 / 12.43 / 15.66 | 17.90 / 17.24 / 15.66 | h=1 vs. lstm: p = 0.603; h=1 vs. naive: p = 0.104; h=1 vs. seasonal naive: p = 0.000; h=3 vs. lstm: p = 0.879; h=3 vs. naive: p = 0.021; h=3 vs. seasonal naive: p = 0.007 |
