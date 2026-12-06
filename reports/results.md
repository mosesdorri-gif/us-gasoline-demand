# Results

Sample: 2000-09 to 2026-09, 313 months.

## Research question: did geopolitical shocks change how US drivers respond to gas prices?

**Answer.** No clear evidence: the price response is statistically the same during shocks. high gpr (top quartile): elasticity 0.014 vs. -0.015 otherwise (difference p = 0.394, not significant at 5%); oil-relevant war: elasticity -0.019 vs. 0.002 otherwise (difference p = 0.557, not significant at 5%). Correcting for price endogeneity with 2SLS moves the elasticity from -0.019 (OLS) to -0.010.

### Price elasticity in calm vs. shock months (interaction models, HAC SE)

For the continuous GPR row, 'shock' means one standard deviation above average GPR.

| shock                     |   elasticity_calm |   elasticity_shock |   difference |   difference_se |   p_value |   shock_months |
|:--------------------------|------------------:|-------------------:|-------------:|----------------:|----------:|---------------:|
| High GPR (top quartile)   |           -0.0155 |             0.0135 |       0.029  |          0.034  |    0.3939 |             78 |
| Oil-relevant war          |            0.0016 |            -0.0195 |      -0.0211 |          0.036  |    0.5574 |            162 |
| GPR, continuous (z-score) |           -0.0005 |             0.0042 |       0.0047 |          0.0162 |    0.7715 |            313 |

![rolling](figures/00_rolling_elasticity.png)

Correlation between the rolling elasticity and average GPR: -0.005.

### Endogeneity: IV / 2SLS

Price and quantity are set together, so OLS can be biased. 2SLS instruments ln P with crude oil and GPR.

|                  |     OLS |   2SLS (ln_wti, ln_gpr) |   2SLS (ln_wti) |
|:-----------------|--------:|------------------------:|----------------:|
| price elasticity | -0.0185 |                 -0.0099 |         -0.0102 |
| HAC SE           |  0.0268 |                  0.0299 |          0.0298 |

First stage (instruments: ln_wti, ln_gpr): partial F = 843.4 (p = 7.04e-184), partial R² = 0.914. Rule of thumb: F > 10 means the instruments are not weak.

|        |   coef |       t |
|:-------|-------:|--------:|
| ln_wti | 0.6014 | 29.0213 |
| ln_gpr | 0.0063 |  0.6371 |

|                                                   |   stat |   p_value |
|:--------------------------------------------------|-------:|----------:|
| Wu-Hausman (H0: ln P exogenous)                   | 8.1642 |    0.0046 |
| Durbin (H0: ln P exogenous)                       | 8.2123 |    0.0042 |
| Sargan overidentification (H0: instruments valid) | 8.1824 |    0.0042 |
| Wooldridge score overid (robust)                  | 8.7406 |    0.0031 |

Instrument logic. Crude oil (CL=F) is set on a world market, so US gasoline demand moves it only a little; it shifts the retail price through refiners' costs (relevance). Geopolitical risk moves crude through supply fears (relevance). Exclusion requires that neither affects US gasoline consumption except through the pump price. That can fail: crude also rises when the world economy (and US driving) is booming, and geopolitical news could change behaviour directly. Income and seasonality are controlled for, the overidentification test checks the instruments against each other, but it cannot prove both are valid. Treat 2SLS as a robustness check on the direction of OLS bias, not as the final word.

## 1. EDA

|                 |   count |     mean |     std |      min |      25% |      50% |      75% |      max |
|:----------------|--------:|---------:|--------:|---------:|---------:|---------:|---------:|---------:|
| gas_consumption |     313 |  8961.5  |  417.47 |  5866    |  8766    |  9011    |  9229    |  9834    |
| real_gas_price  |     313 |     3.88 |    0.89 |     2.13 |     3.2  |     3.78 |     4.51 |     6.29 |
| income          |     313 | 13857.9  | 2481.68 | 10110.3  | 12035.1  | 13112.5  | 15900.3  | 20510.3  |
| real_wti        |     313 |    92.23 |   33.87 |    21.93 |    66    |    84.45 |   118.05 |   207.25 |
| xle             |     313 |    22.02 |   11.57 |     5.64 |    14.48 |    21.38 |    25.8  |    63.49 |
| gpr             |     313 |   111.72 |   53.44 |    45.06 |    82.72 |    96.64 |   127.06 |   512.53 |
| inflation_yoy   |     301 |     2.56 |    1.76 |    -1.96 |     1.61 |     2.32 |     3.25 |     8.98 |

![overview](figures/01_overview.png)

![seasonality](figures/03_seasonality.png)

## 2. Elasticity regression (log-log OLS)

`ln Q = b0 + b_p ln P + b_y ln Y + seasonality + COVID + GPR + war dummies + market controls`

**Price elasticity: -0.016** (SE 0.010); income elasticity 0.051.

R = 0.7322, R² = 0.5361, adjusted R² = 0.5207, F = 34.9 (p = 8.46e-45), n = 313.

![correlation](figures/05_correlation.png)

### VIF (all candidate regressors)

| variable           |   VIF |
|:-------------------|------:|
| ln_wti             | 17.7  |
| ln_p               | 16.28 |
| ln_xle             | 10.64 |
| war_russia_ukraine |  8.93 |
| ln_y               |  6.91 |
| war_afghanistan    |  4.94 |
| war_israel_gaza    |  2.98 |
| war_iraq           |  2.31 |
| ln_gpr             |  1.71 |
| covid_shock        |  1.35 |
| cos12              |  1.33 |
| sin12              |  1.05 |

Dropped for VIF > 10: ln_wti, ln_xle. Price and income are protected from dropping.

### VIF (final model)

| variable           |   VIF |
|:-------------------|------:|
| war_russia_ukraine |  8.53 |
| war_afghanistan    |  4.66 |
| ln_y               |  3.31 |
| war_israel_gaza    |  2.69 |
| war_iraq           |  1.93 |
| ln_gpr             |  1.63 |
| ln_p               |  1.44 |
| covid_shock        |  1.16 |
| cos12              |  1.09 |
| sin12              |  1.02 |

### Coefficients

<table class="simpletable">
<tr>
           <td></td>             <th>coef</th>     <th>std err</th>      <th>t</th>      <th>P>|t|</th>  <th>[0.025</th>    <th>0.975]</th>  
</tr>
<tr>
  <th>const</th>              <td>    8.5633</td> <td>    0.198</td> <td>   43.297</td> <td> 0.000</td> <td>    8.174</td> <td>    8.952</td>
</tr>
<tr>
  <th>ln_p</th>               <td>   -0.0158</td> <td>    0.010</td> <td>   -1.563</td> <td> 0.119</td> <td>   -0.036</td> <td>    0.004</td>
</tr>
<tr>
  <th>ln_y</th>               <td>    0.0511</td> <td>    0.020</td> <td>    2.566</td> <td> 0.011</td> <td>    0.012</td> <td>    0.090</td>
</tr>
<tr>
  <th>sin12</th>              <td>   -0.0152</td> <td>    0.003</td> <td>   -5.545</td> <td> 0.000</td> <td>   -0.021</td> <td>   -0.010</td>
</tr>
<tr>
  <th>cos12</th>              <td>   -0.0302</td> <td>    0.003</td> <td>  -10.599</td> <td> 0.000</td> <td>   -0.036</td> <td>   -0.025</td>
</tr>
<tr>
  <th>covid_shock</th>        <td>   -0.2404</td> <td>    0.018</td> <td>  -13.005</td> <td> 0.000</td> <td>   -0.277</td> <td>   -0.204</td>
</tr>
<tr>
  <th>ln_gpr</th>             <td>    0.0097</td> <td>    0.007</td> <td>    1.386</td> <td> 0.167</td> <td>   -0.004</td> <td>    0.023</td>
</tr>
<tr>
  <th>war_iraq</th>           <td>    0.0160</td> <td>    0.006</td> <td>    2.821</td> <td> 0.005</td> <td>    0.005</td> <td>    0.027</td>
</tr>
<tr>
  <th>war_afghanistan</th>    <td>    0.0300</td> <td>    0.010</td> <td>    3.069</td> <td> 0.002</td> <td>    0.011</td> <td>    0.049</td>
</tr>
<tr>
  <th>war_russia_ukraine</th> <td>    0.0068</td> <td>    0.015</td> <td>    0.466</td> <td> 0.642</td> <td>   -0.022</td> <td>    0.036</td>
</tr>
<tr>
  <th>war_israel_gaza</th>    <td>   -0.0038</td> <td>    0.010</td> <td>   -0.384</td> <td> 0.701</td> <td>   -0.023</td> <td>    0.016</td>
</tr>
</table>

### Partial F tests (nested models)

| block                                                                  |       F |   p_value |   df_num |   df_den |   R2_restricted |   R2_unrestricted |
|:-----------------------------------------------------------------------|--------:|----------:|---------:|---------:|----------------:|------------------:|
| ln_gpr, war_iraq, war_afghanistan, war_russia_ukraine, war_israel_gaza |  8.3988 |    0      |        5 |      302 |          0.4715 |            0.5361 |
| ln_wti, ln_xle                                                         | 39.7233 |    0      |        2 |      300 |          0.5361 |            0.6332 |
| ln_y                                                                   |  6.5863 |    0.0108 |        1 |      302 |          0.5259 |            0.5361 |

### Hessian of the log-likelihood

Negative definite: True (the OLS solution is a strict maximum). Condition number 1.24e+06. Standard errors from (-H)^-1 match the MLE OLS standard errors to within 6.32e-14.

### Normality of residuals

| test                             |   statistic |   p_value_or_crit |
|:---------------------------------|------------:|------------------:|
| Jarque-Bera                      |    545.309  |              0    |
| Omnibus (D'Agostino K2)          |    103.443  |              0    |
| Shapiro-Wilk                     |      0.918  |              0    |
| Anderson-Darling (stat, 5% crit) |      3.8635 |              0.75 |

### Constant variance

| test                           |   statistic |   p_value |
|:-------------------------------|------------:|----------:|
| Breusch-Pagan                  |    128.574  |         0 |
| White                          |    265.213  |         0 |
| Goldfeld-Quandt (time-ordered) |      3.1384 |         0 |

Durbin-Watson = 1.156 (2 = no first-order autocorrelation). Because monthly residuals are autocorrelated, HAC (Newey-West) standard errors are reported next to the plain ones.

![diagnostics](figures/06_regression_diagnostics.png)

### Leverage and influence

Flagged (influential and either high-leverage or |studentized residual| > 3): 2000-12, 2001-09, 2001-10, 2003-03, 2020-03, 2020-04, 2020-06, 2020-07, 2020-11, 2020-12, 2021-01, 2021-02, 2021-11, 2021-12, 2022-01.

Handling: rather than silently deleting points, the model is refit without them and with a Huber robust regression. If the elasticity barely moves, the flagged months are not driving the result.

|                    |     OLS |   OLS SE |   HAC SE (12 lags) |   HC3 SE |   OLS w/o 15 influential |   Huber RLM |
|:-------------------|--------:|---------:|-------------------:|---------:|-------------------------:|------------:|
| const              |  8.5633 |   0.1978 |             0.4914 |   0.2548 |                   8.0448 |      8.0427 |
| ln_p               | -0.0158 |   0.0101 |             0.029  |   0.0123 |                  -0.0353 |     -0.039  |
| ln_y               |  0.0511 |   0.0199 |             0.0583 |   0.0277 |                   0.1073 |      0.1124 |
| sin12              | -0.0152 |   0.0027 |             0.0019 |   0.0026 |                  -0.0141 |     -0.0155 |
| cos12              | -0.0302 |   0.0028 |             0.0025 |   0.0028 |                  -0.0296 |     -0.0304 |
| covid_shock        | -0.2404 |   0.0185 |             0.0365 |   0.0862 |                  -0.2782 |     -0.2531 |
| ln_gpr             |  0.0097 |   0.007  |             0.0114 |   0.008  |                   0.0133 |      0.0037 |
| war_iraq           |  0.016  |   0.0057 |             0.0095 |   0.0048 |                   0.0219 |      0.0213 |
| war_afghanistan    |  0.03   |   0.0098 |             0.0091 |   0.011  |                   0.0264 |      0.0298 |
| war_russia_ukraine |  0.0068 |   0.0147 |             0.0128 |   0.0161 |                  -0.0097 |     -0.0051 |
| war_israel_gaza    | -0.0038 |   0.0099 |             0.0101 |   0.0067 |                  -0.0123 |     -0.0114 |

### What the tests decided

- Multicollinearity (any VIF > 10): **True**
- Influential points flagged: **True**
- Heteroskedasticity (Breusch-Pagan or White p < 0.05): **True**
- Autocorrelation (Breusch-Godfrey, 12 lags, p = 3.22e-24): **True**
- Non-normal residuals (Jarque-Bera or Shapiro-Wilk p < 0.05): **True**

Remedies applied: VIF screening + Ridge/Lasso comparison; Huber robust regression (RLM) + refit without flagged points; HAC (Newey-West) standard errors; Bootstrap CI for the elasticity (does not rely on normal errors).
Standard errors used for inference: **HAC**.

### Ridge and Lasso (all candidate regressors, time-series CV)

Run because VIF flagged multicollinearity. Coefficients are in original units, so the `ln_p` row is directly comparable to the OLS elasticity.

|                       |      OLS |   Ridge |   Lasso |
|:----------------------|---------:|--------:|--------:|
| ln_p                  |  -0.1375 | -0.0225 |  0      |
| ln_y                  |  -0.1028 | -0.0082 |  0      |
| sin12                 |  -0.0181 | -0.0134 | -0.0069 |
| cos12                 |  -0.0361 | -0.0245 | -0.0203 |
| covid_shock           |  -0.2036 | -0.1805 | -0.1727 |
| ln_gpr                |   0.02   |  0.0132 |  0      |
| war_iraq              |   0.0289 |  0.014  |  0      |
| war_afghanistan       |   0.0133 |  0.0174 |  0.0057 |
| war_russia_ukraine    |  -0.0165 | -0.0059 | -0      |
| war_israel_gaza       |  -0.0299 | -0.0062 | -0      |
| ln_wti                |   0.0193 |  0.0014 |  0      |
| ln_xle                |   0.0841 |  0.0226 |  0      |
| alpha (penalty)       | nan      | 65.0968 |  0.006  |
| in-sample R2          |   0.6332 |  0.5562 |  0.4413 |
| coefficients set to 0 |   0      |  0      |  8      |

## 2b. Numerical methods

**Linear-algebra solvers** for the same OLS problem. QR and SVD avoid forming X'X, whose condition number is the square of X's, so they lose fewer digits.

| method                        |   max_abs_diff_vs_statsmodels |   cond_X |    cond_XtX |
|:------------------------------|------------------------------:|---------:|------------:|
| Normal equations (X'X)^-1 X'y |                      9.31e-12 |  1111.41 | 1.23523e+06 |
| QR decomposition              |                      1.8e-13  |  1111.41 | 1.23523e+06 |
| SVD (lstsq)                   |                      6e-14    |  1111.41 | 1.23523e+06 |

**Newton-Raphson** on the log-likelihood (analytic gradient and Hessian), started at zero: converged in 2 iterations, step sizes ['8.6e+00', '5.3e-12'], max difference from OLS 1.1e-14. The first step lands on the OLS solution because the log-likelihood is quadratic in beta; the later steps only confirm convergence.

**BFGS** (quasi-Newton, builds its own Hessian approximation) on the full likelihood in (beta, log sigma): 46 iterations, 'Optimization terminated successfully.', max coefficient difference from OLS 3.1e-10, sigma 0.033488 vs. 0.033488.

**Finite-difference Hessian** vs. analytic: relative Frobenius error 1.3e-04.

**Moving-block bootstrap** of the price elasticity: estimate -0.0158, bootstrap SE 0.0298 (plain OLS SE 0.0101), 95% CI [-0.0678, 0.0428].

![bootstrap](figures/09_bootstrap_elasticity.png)

## 3. High vs. low demand classification

Label: month is *high demand* when de-trended, de-seasonalised consumption is above its median. Features are last month's values (no look-ahead). Time-ordered split: train 225 months, test 75 months from 2020-07.

|                     |   accuracy |       f1 |   roc_auc |
|:--------------------|-----------:|---------:|----------:|
| Logistic regression |   0.426667 | 0.590476 |  0.58037  |
| Random forest       |   0.493333 | 0.627451 |  0.509246 |

Majority-class baseline accuracy: 0.493.

Confusion matrices (rows actual low/high, columns predicted low/high):

- Logistic regression: [[1, 36], [7, 31]]
- Random forest: [[5, 32], [6, 32]]

Random forest feature importance:

|               |   importance |
|:--------------|-------------:|
| inflation_yoy |        0.162 |
| ln_wti        |        0.13  |
| ln_y          |        0.129 |
| ln_gpr        |        0.128 |
| ln_p          |        0.127 |
| ln_xle        |        0.122 |
| sin12         |        0.118 |
| cos12         |        0.061 |
| lag_high      |        0.023 |
| covid_shock   |        0     |
| any_war       |        0     |

## 4. K-means + PCA regimes

PCA on standardised year-over-year changes, GPR, inflation and the price gap; PC1+PC2 explain 73%. k = 3 chosen by silhouette.

|    |   silhouette |
|---:|-------------:|
|  2 |        0.383 |
|  3 |        0.446 |
|  4 |        0.364 |
|  5 |        0.374 |
|  6 |        0.385 |

|   regime |   d_ln_p |   d_ln_q |   d_ln_wti |   d_ln_xle |   ln_gpr |   inflation_yoy |   p_gap |   months | name                          |
|---------:|---------:|---------:|-----------:|-----------:|---------:|----------------:|--------:|---------:|:------------------------------|
|        0 |   -0.317 |   -0.034 |     -0.553 |     -0.33  |    4.517 |           0.364 |  -0.272 |       43 | falling prices, weak demand   |
|        1 |    0.219 |    0.009 |      0.343 |      0.319 |    4.684 |           4.204 |   0.189 |       96 | rising prices, high inflation |
|        2 |   -0.026 |    0.006 |     -0.033 |      0.038 |    4.698 |           2.165 |  -0.012 |      162 | steady prices                 |

PCA loadings:

|               |   PC1 |    PC2 |
|:--------------|------:|-------:|
| d_ln_p        | 0.463 | -0.122 |
| d_ln_q        | 0.178 |  0.586 |
| d_ln_wti      | 0.451 | -0.059 |
| d_ln_xle      | 0.442 |  0.001 |
| ln_gpr        | 0.078 |  0.773 |
| inflation_yoy | 0.408 |  0.009 |
| p_gap         | 0.428 | -0.2   |

![regimes](figures/07_regimes.png)

## 5. ARIMA forecasts, ARCH test and GARCH

### Gasoline consumption (thousand barrels/day)

| series           |   ADF stat |   ADF p (H0: unit root) |   KPSS stat |   KPSS p (H0: stationary) |
|:-----------------|-----------:|------------------------:|------------:|--------------------------:|
| level            |     -3.278 |                   0.016 |        0.13 |                       0.1 |
| first difference |     -6.819 |                   0     |        0.04 |                       0.1 |

Selected by AIC: ARIMA(0, 1, 2) x (1, 0, 1)_12. Ljung-Box p (12, 24 lags): [0.461, 0.852].

Engle ARCH LM test (12 lags): LM = 27.04, p = 0.0076 -> **constant variance rejected, GARCH(1,1) added** for the forecast bands.

|          |   coef |   p_value |
|:---------|-------:|----------:|
| omega    | 0.4782 |    0.6687 |
| alpha[1] | 0.3323 |    0.3004 |
| beta[1]  | 0.6214 |    0.19   |
| nu       | 4.5731 |    0.0021 |

Backtest on the last 24 months: ARIMA MAPE 2.03% vs. seasonal-naive 1.69%.

|         |    mean |   lower_95 |   upper_95 |
|:--------|--------:|-----------:|-----------:|
| 2026-10 | 8917.1  |    8500.46 |    9354.17 |
| 2026-11 | 8752.41 |    8223.35 |    9315.51 |
| 2026-12 | 8732.09 |    8168.56 |    9334.5  |
| 2027-01 | 8339.64 |    7769.07 |    8952.1  |
| 2027-02 | 8587.66 |    7968.33 |    9255.14 |
| 2027-03 | 8745.79 |    8083.99 |    9461.75 |
| 2027-04 | 8698.19 |    8010.29 |    9445.18 |
| 2027-05 | 8905.85 |    8172.15 |    9705.42 |
| 2027-06 | 9078.95 |    8302.02 |    9928.58 |
| 2027-07 | 9049.88 |    8247.44 |    9930.4  |
| 2027-08 | 9118.84 |    8282.88 |   10039.2  |
| 2027-09 | 8823.07 |    7988.42 |    9744.93 |

![forecast](figures/08_forecast_ln_q.png)

### Real retail gasoline price ($/gal, latest-month dollars)

| series           |   ADF stat |   ADF p (H0: unit root) |   KPSS stat |   KPSS p (H0: stationary) |
|:-----------------|-----------:|------------------------:|------------:|--------------------------:|
| level            |     -2.43  |                   0.133 |       0.34  |                       0.1 |
| first difference |     -6.193 |                   0     |       0.033 |                       0.1 |

Selected by AIC: ARIMA(2, 1, 0) x (1, 0, 1)_12. Ljung-Box p (12, 24 lags): [0.335, 0.301].

Engle ARCH LM test (12 lags): LM = 11.58, p = 0.4800 -> constant variance not rejected, **no GARCH** needed.

Backtest on the last 24 months: ARIMA MAPE 7.05% vs. seasonal-naive 12.44%.

|         |   mean |   lower_95 |   upper_95 |
|:--------|-------:|-----------:|-----------:|
| 2026-10 |  4.466 |      4.035 |      4.944 |
| 2026-11 |  4.292 |      3.591 |      5.128 |
| 2026-12 |  4.103 |      3.267 |      5.153 |
| 2027-01 |  4.109 |      3.161 |      5.342 |
| 2027-02 |  4.184 |      3.128 |      5.596 |
| 2027-03 |  4.397 |      3.202 |      6.038 |
| 2027-04 |  4.543 |      3.227 |      6.396 |
| 2027-05 |  4.663 |      3.236 |      6.72  |
| 2027-06 |  4.661 |      3.165 |      6.865 |
| 2027-07 |  4.613 |      3.068 |      6.935 |
| 2027-08 |  4.582 |      2.988 |      7.024 |
| 2027-09 |  4.583 |      2.934 |      7.16  |

![forecast](figures/08_forecast_ln_p.png)

## 6. Out-of-sample evaluation (rolling origin)

Honest out-of-sample evaluation with rolling forecast origins.  At each origin the models see only data up to that month, forecast h = 1, 3 and 12 months ahead, and are scored against what actually happened. Benchmarks: naive (last value) and seasonal naive (same month last year). The regression forecast is ex-ante: price and income are held at their last observed value, while the calendar terms and dummies, which are known in advance, are filled in. Diebold-Mariano tests (squared loss, Harvey-Leybourne-Newbold small-sample correction) compare ARIMA with each benchmark.  For the price series, 1-step 95% intervals with and without GARCH are scored for coverage and width.

### Consumption: ARIMA(1, 1, 2) x (1, 0, 1)_12, 59 origins

Errors in % of the actual level.

| model                |   ('RMSE %', 1) |   ('RMSE %', 3) |   ('RMSE %', 12) |   ('MAE %', 1) |   ('MAE %', 3) |   ('MAE %', 12) |
|:---------------------|----------------:|----------------:|-----------------:|---------------:|---------------:|----------------:|
| ARIMA                |           2.256 |           2.286 |            2.136 |          1.784 |          1.699 |           1.652 |
| Naive                |           3.329 |           4.552 |            2.083 |          2.725 |          3.581 |           1.685 |
| Regression (ex-ante) |           2.623 |           2.682 |            2.38  |          1.967 |          2.021 |           1.829 |
| Seasonal naive       |           3.307 |           2.597 |            2.083 |          2.266 |          1.945 |           1.685 |

Diebold-Mariano tests:

|                              |   DM stat |   p_value | verdict                   |
|:-----------------------------|----------:|----------:|:--------------------------|
| (1, 'Naive')                 |   -3.3563 |    0.0014 | ARIMA better              |
| (1, 'Seasonal naive')        |   -1.741  |    0.087  | no significant difference |
| (1, 'Regression (ex-ante)')  |   -1.0406 |    0.3024 | no significant difference |
| (3, 'Naive')                 |   -5.3313 |    0      | ARIMA better              |
| (3, 'Seasonal naive')        |   -0.6726 |    0.504  | no significant difference |
| (3, 'Regression (ex-ante)')  |   -0.7649 |    0.4475 | no significant difference |
| (12, 'Naive')                |    0.3264 |    0.7456 | no significant difference |
| (12, 'Seasonal naive')       |    0.3264 |    0.7456 | no significant difference |
| (12, 'Regression (ex-ante)') |   -0.7144 |    0.4785 | no significant difference |

### Real gasoline price: ARIMA(2, 1, 0) x (1, 0, 1)_12, 59 origins

Errors in % of the actual level.

| model          |   ('RMSE %', 1) |   ('RMSE %', 3) |   ('RMSE %', 12) |   ('MAE %', 1) |   ('MAE %', 3) |   ('MAE %', 12) |
|:---------------|----------------:|----------------:|-----------------:|---------------:|---------------:|----------------:|
| ARIMA          |           4.992 |           9.46  |           16.363 |          3.836 |          7.006 |          13.443 |
| Naive          |           5.899 |          12.076 |           15.036 |          4.24  |          9.157 |          12.309 |
| Seasonal naive |          17.935 |          17.107 |           15.036 |         14.88  |         14.215 |          12.309 |

Diebold-Mariano tests:

|                        |   DM stat |   p_value | verdict                   |
|:-----------------------|----------:|----------:|:--------------------------|
| (1, 'Naive')           |   -1.7947 |    0.0779 | no significant difference |
| (1, 'Seasonal naive')  |   -5.7237 |    0      | ARIMA better              |
| (3, 'Naive')           |   -2.5236 |    0.0145 | ARIMA better              |
| (3, 'Seasonal naive')  |   -2.8167 |    0.0067 | ARIMA better              |
| (12, 'Naive')          |    1.4184 |    0.1627 | no significant difference |
| (12, 'Seasonal naive') |    1.4184 |    0.1627 | no significant difference |

### Do GARCH bands earn their place? (1-step 95% intervals, real gasoline price, last 60 months)

|                          |   coverage (target 95%) |   avg width (log points) |
|:-------------------------|------------------------:|-------------------------:|
| ARIMA, constant variance |                      95 |                    0.207 |
| ARIMA + GARCH(1,1)       |                      95 |                    0.2   |

Good intervals cover close to 95% of outcomes; narrower is better only once coverage is right.
