# Results

Sample: 2000-09 to 2026-10, 314 months.

## Research question: did geopolitical shocks change how US drivers respond to gas prices?

**Answer.** Partly: the price response differs under one shock measure but not the other. high gpr (top quartile): elasticity 0.013 vs. -0.055 otherwise (difference p = 0.006, significant at 5%); oil-relevant war: elasticity -0.044 vs. -0.042 otherwise (difference p = 0.950, not significant at 5%). Correcting for price endogeneity with 2SLS moves the elasticity from -0.044 (OLS) to -0.042.

### Price elasticity in calm vs. shock months (interaction models, HAC SE)

For the continuous GPR row, 'shock' means one standard deviation above average GPR.

| shock                     |   elasticity_calm |   elasticity_shock |   difference |   difference_se |   p_value |   shock_months |
|:--------------------------|------------------:|-------------------:|-------------:|----------------:|----------:|---------------:|
| High GPR (top quartile)   |           -0.055  |             0.0128 |       0.0678 |          0.0245 |    0.0056 |             79 |
| Oil-relevant war          |           -0.0419 |            -0.0436 |      -0.0017 |          0.0274 |    0.95   |            163 |
| GPR, continuous (z-score) |           -0.0307 |            -0.0017 |       0.0291 |          0.0099 |    0.0032 |            314 |

![rolling](figures/00_rolling_elasticity.png)

Correlation between the rolling elasticity and average GPR: 0.162.

### Endogeneity: IV / 2SLS

Price and quantity are set together, so OLS can be biased. 2SLS instruments ln P with crude oil and GPR.

|                  |     OLS |   2SLS (ln_wti, ln_gpr) |   2SLS (ln_wti) |
|:-----------------|--------:|------------------------:|----------------:|
| price elasticity | -0.0443 |                 -0.0417 |         -0.0418 |
| HAC SE           |  0.0197 |                  0.0206 |          0.0206 |

First stage (instruments: ln_wti, ln_gpr): partial F = 847.9 (p = 7.55e-185), partial R² = 0.914. Rule of thumb: F > 10 means the instruments are not weak.

|        |   coef |       t |
|:-------|-------:|--------:|
| ln_wti | 0.602  | 29.0979 |
| ln_gpr | 0.0067 |  0.6703 |

|                                                   |   stat |   p_value |
|:--------------------------------------------------|-------:|----------:|
| Wu-Hausman (H0: ln P exogenous)                   | 1.2994 |    0.2552 |
| Durbin (H0: ln P exogenous)                       | 1.3364 |    0.2477 |
| Sargan overidentification (H0: instruments valid) | 1.4736 |    0.2248 |
| Wooldridge score overid (robust)                  | 1.3094 |    0.2525 |

Instrument logic. Crude oil (CL=F) is set on a world market, so US gasoline demand moves it only a little; it shifts the retail price through refiners' costs (relevance). Geopolitical risk moves crude through supply fears (relevance). Exclusion requires that neither affects US gasoline consumption except through the pump price. That can fail: crude also rises when the world economy (and US driving) is booming, and geopolitical news could change behaviour directly. Income and seasonality are controlled for, the overidentification test checks the instruments against each other, but it cannot prove both are valid. Treat 2SLS as a robustness check on the direction of OLS bias, not as the final word.

## 1. EDA

|                 |   count |     mean |     std |      min |      25% |      50% |      75% |      max |
|:----------------|--------:|---------:|--------:|---------:|---------:|---------:|---------:|---------:|
| gas_consumption |     314 |    98.37 |    3.45 |    84.23 |    95.9  |    98.22 |   101.13 |   106.44 |
| real_gas_price  |     314 |     3.9  |    0.89 |     2.14 |     3.21 |     3.79 |     4.52 |     6.31 |
| income          |     314 | 13872.5  | 2491.28 | 10110.3  | 12039.5  | 13114.5  | 16036.2  | 20510.3  |
| real_wti        |     314 |    92.57 |   33.93 |    22.01 |    66.26 |    84.79 |   118.39 |   207.98 |
| xle             |     314 |    22.17 |   11.82 |     5.64 |    14.48 |    21.39 |    25.82 |    66.72 |
| gpr             |     314 |   111.87 |   53.42 |    45.06 |    82.74 |    96.72 |   128.44 |   512.53 |
| inflation_yoy   |     302 |     2.56 |    1.76 |    -1.96 |     1.61 |     2.32 |     3.28 |     8.98 |

![overview](figures/01_overview.png)

![seasonality](figures/03_seasonality.png)

## 2. Elasticity regression (log-log OLS)

`ln Q = b0 + b_p ln P + b_y ln Y + seasonality + COVID + GPR + war dummies + market controls`

**Price elasticity: -0.041** (SE 0.008); income elasticity 0.125.

R = 0.6650, R² = 0.4422, adjusted R² = 0.4238, F = 24.0 (p = 3.57e-33), n = 314.

![correlation](figures/05_correlation.png)

### VIF (all candidate regressors)

| variable           |   VIF |
|:-------------------|------:|
| ln_wti             | 17.65 |
| ln_p               | 16.26 |
| ln_xle             | 10.77 |
| war_russia_ukraine |  9.05 |
| ln_y               |  6.96 |
| war_afghanistan    |  4.99 |
| war_israel_gaza    |  3.04 |
| war_iraq           |  2.31 |
| ln_gpr             |  1.72 |
| covid_shock        |  1.35 |
| cos12              |  1.32 |
| sin12              |  1.05 |

Dropped for VIF > 10: ln_wti, ln_xle. Price and income are protected from dropping.

### VIF (final model)

| variable           |   VIF |
|:-------------------|------:|
| war_russia_ukraine |  8.66 |
| war_afghanistan    |  4.71 |
| ln_y               |  3.35 |
| war_israel_gaza    |  2.73 |
| war_iraq           |  1.94 |
| ln_gpr             |  1.64 |
| ln_p               |  1.43 |
| covid_shock        |  1.16 |
| cos12              |  1.09 |
| sin12              |  1.02 |

### Coefficients

<table class="simpletable">
<tr>
           <td></td>             <th>coef</th>     <th>std err</th>      <th>t</th>      <th>P>|t|</th>  <th>[0.025</th>    <th>0.975]</th>  
</tr>
<tr>
  <th>const</th>              <td>    3.4218</td> <td>    0.155</td> <td>   22.029</td> <td> 0.000</td> <td>    3.116</td> <td>    3.727</td>
</tr>
<tr>
  <th>ln_p</th>               <td>   -0.0408</td> <td>    0.008</td> <td>   -5.140</td> <td> 0.000</td> <td>   -0.056</td> <td>   -0.025</td>
</tr>
<tr>
  <th>ln_y</th>               <td>    0.1248</td> <td>    0.016</td> <td>    7.987</td> <td> 0.000</td> <td>    0.094</td> <td>    0.156</td>
</tr>
<tr>
  <th>sin12</th>              <td>   -0.0002</td> <td>    0.002</td> <td>   -0.094</td> <td> 0.925</td> <td>   -0.004</td> <td>    0.004</td>
</tr>
<tr>
  <th>cos12</th>              <td>   -0.0027</td> <td>    0.002</td> <td>   -1.219</td> <td> 0.224</td> <td>   -0.007</td> <td>    0.002</td>
</tr>
<tr>
  <th>covid_shock</th>        <td>   -0.1253</td> <td>    0.015</td> <td>   -8.634</td> <td> 0.000</td> <td>   -0.154</td> <td>   -0.097</td>
</tr>
<tr>
  <th>ln_gpr</th>             <td>    0.0087</td> <td>    0.005</td> <td>    1.581</td> <td> 0.115</td> <td>   -0.002</td> <td>    0.019</td>
</tr>
<tr>
  <th>war_iraq</th>           <td>    0.0107</td> <td>    0.004</td> <td>    2.401</td> <td> 0.017</td> <td>    0.002</td> <td>    0.019</td>
</tr>
<tr>
  <th>war_afghanistan</th>    <td>   -0.0117</td> <td>    0.008</td> <td>   -1.516</td> <td> 0.131</td> <td>   -0.027</td> <td>    0.003</td>
</tr>
<tr>
  <th>war_russia_ukraine</th> <td>    0.0016</td> <td>    0.012</td> <td>    0.137</td> <td> 0.891</td> <td>   -0.021</td> <td>    0.024</td>
</tr>
<tr>
  <th>war_israel_gaza</th>    <td>   -0.0140</td> <td>    0.008</td> <td>   -1.813</td> <td> 0.071</td> <td>   -0.029</td> <td>    0.001</td>
</tr>
</table>

### Partial F tests (nested models)

| block                                                                  |       F |   p_value |   df_num |   df_den |   R2_restricted |   R2_unrestricted |
|:-----------------------------------------------------------------------|--------:|----------:|---------:|---------:|----------------:|------------------:|
| ln_gpr, war_iraq, war_afghanistan, war_russia_ukraine, war_israel_gaza |  2.6907 |    0.0213 |        5 |      303 |          0.4175 |            0.4422 |
| ln_wti, ln_xle                                                         |  8.2704 |    0.0003 |        2 |      301 |          0.4422 |            0.4713 |
| ln_y                                                                   | 63.7947 |    0      |        1 |      303 |          0.3248 |            0.4422 |

### Hessian of the log-likelihood

Negative definite: True (the OLS solution is a strict maximum). Condition number 1.24e+06. Standard errors from (-H)^-1 match the MLE OLS standard errors to within 5.55e-13.

### Normality of residuals

| test                             |   statistic |   p_value_or_crit |
|:---------------------------------|------------:|------------------:|
| Jarque-Bera                      |      6.1305 |            0.0466 |
| Omnibus (D'Agostino K2)          |      6.2719 |            0.0435 |
| Shapiro-Wilk                     |      0.9916 |            0.0712 |
| Anderson-Darling (stat, 5% crit) |      1.0413 |            0.75   |

### Constant variance

| test                           |   statistic |   p_value |
|:-------------------------------|------------:|----------:|
| Breusch-Pagan                  |     45.7579 |    0      |
| White                          |    115.527  |    0      |
| Goldfeld-Quandt (time-ordered) |      1.4115 |    0.0367 |

Durbin-Watson = 0.900 (2 = no first-order autocorrelation). Because monthly residuals are autocorrelated, HAC (Newey-West) standard errors are reported next to the plain ones.

![diagnostics](figures/06_regression_diagnostics.png)

### Leverage and influence

Flagged (influential and either high-leverage or |studentized residual| > 3): 2000-12, 2001-06, 2001-08, 2001-09, 2020-03, 2020-04, 2020-06, 2020-11.

Handling: rather than silently deleting points, the model is refit without them and with a Huber robust regression. If the elasticity barely moves, the flagged months are not driving the result.

|                    |     OLS |   OLS SE |   HAC SE (12 lags) |   HC3 SE |   OLS w/o 8 influential |   Huber RLM |
|:-------------------|--------:|---------:|-------------------:|---------:|------------------------:|------------:|
| const              |  3.4218 |   0.1553 |             0.3369 |   0.1833 |                  3.3164 |      3.3354 |
| ln_p               | -0.0408 |   0.0079 |             0.0195 |   0.0094 |                 -0.044  |     -0.0472 |
| ln_y               |  0.1248 |   0.0156 |             0.0382 |   0.019  |                  0.1351 |      0.1348 |
| sin12              | -0.0002 |   0.0022 |             0.0022 |   0.0021 |                 -0.0008 |     -0.0006 |
| cos12              | -0.0027 |   0.0022 |             0.0028 |   0.0023 |                 -0.0034 |     -0.0021 |
| covid_shock        | -0.1253 |   0.0145 |             0.0198 |   0.0321 |                 -0.1289 |     -0.1186 |
| ln_gpr             |  0.0087 |   0.0055 |             0.0089 |   0.0067 |                  0.0125 |      0.0084 |
| war_iraq           |  0.0107 |   0.0044 |             0.0083 |   0.0044 |                  0.012  |      0.0104 |
| war_afghanistan    | -0.0117 |   0.0077 |             0.0083 |   0.0081 |                 -0.0169 |     -0.0083 |
| war_russia_ukraine |  0.0016 |   0.0115 |             0.0115 |   0.0113 |                 -0.0066 |      0.0034 |
| war_israel_gaza    | -0.014  |   0.0077 |             0.0093 |   0.0064 |                 -0.0159 |     -0.0175 |

### What the tests decided

- Multicollinearity (any VIF > 10): **True**
- Influential points flagged: **True**
- Heteroskedasticity (Breusch-Pagan or White p < 0.05): **True**
- Autocorrelation (Breusch-Godfrey, 12 lags, p = 4.87e-21): **True**
- Non-normal residuals (Jarque-Bera or Shapiro-Wilk p < 0.05): **True**

Remedies applied: VIF screening + Ridge/Lasso comparison; Huber robust regression (RLM) + refit without flagged points; HAC (Newey-West) standard errors; Bootstrap CI for the elasticity (does not rely on normal errors).
Standard errors used for inference: **HAC**.

### Ridge and Lasso (all candidate regressors, time-series CV)

Run because VIF flagged multicollinearity. Coefficients are in original units, so the `ln_p` row is directly comparable to the OLS elasticity.

|                       |      OLS |    Ridge |   Lasso |
|:----------------------|---------:|---------:|--------:|
| ln_p                  |  -0.0942 |  -0.0156 | -0.014  |
| ln_y                  |   0.0661 |   0.0361 |  0.0739 |
| sin12                 |  -0.0014 |  -0.0005 | -0      |
| cos12                 |  -0.0053 |  -0.0004 | -0      |
| covid_shock           |  -0.1098 |  -0.0625 | -0.0786 |
| ln_gpr                |   0.0129 |   0.0055 |  0.0007 |
| war_iraq              |   0.0154 |  -0.0011 | -0      |
| war_afghanistan       |  -0.0184 |  -0.0049 | -0      |
| war_russia_ukraine    |  -0.0073 |   0.0075 |  0.0082 |
| war_israel_gaza       |  -0.0244 |   0.0019 |  0      |
| ln_wti                |   0.0119 |  -0.0057 | -0      |
| ln_xle                |   0.0322 |   0.009  |  0      |
| alpha (penalty)       | nan      | 194.149  |  0.0035 |
| in-sample R2          |   0.4713 |   0.3814 |  0.3833 |
| coefficients set to 0 |   0      |   0      |  7      |

## 2b. Numerical methods

**Linear-algebra solvers** for the same OLS problem. QR and SVD avoid forming X'X, whose condition number is the square of X's, so they lose fewer digits.

| method                        |   max_abs_diff_vs_statsmodels |   cond_X |    cond_XtX |
|:------------------------------|------------------------------:|---------:|------------:|
| Normal equations (X'X)^-1 X'y |                     1.438e-11 |  1113.23 | 1.23927e+06 |
| QR decomposition              |                     3e-14     |  1113.23 | 1.23927e+06 |
| SVD (lstsq)                   |                     2e-14     |  1113.23 | 1.23927e+06 |

**Newton-Raphson** on the log-likelihood (analytic gradient and Hessian), started at zero: converged in 2 iterations, step sizes ['3.4e+00', '1.6e-11'], max difference from OLS 5.8e-15. The first step lands on the OLS solution because the log-likelihood is quadratic in beta; the later steps only confirm convergence.

**BFGS** (quasi-Newton, builds its own Hessian approximation) on the full likelihood in (beta, log sigma): 68 iterations, 'Optimization terminated successfully.', max coefficient difference from OLS 6.5e-09, sigma 0.026306 vs. 0.026306.

**Finite-difference Hessian** vs. analytic: relative Frobenius error 6.3e-05.

**Moving-block bootstrap** of the price elasticity: estimate -0.0408, bootstrap SE 0.0214 (plain OLS SE 0.0079), 95% CI [-0.0812, 0.0034].

![bootstrap](figures/09_bootstrap_elasticity.png)

## 3. High vs. low demand classification

Label: month is *high demand* when de-trended, de-seasonalised consumption is above its median. Features are last month's values (no look-ahead). Time-ordered split: train 226 months, test 75 months from 2020-08.

|                     |   accuracy |       f1 |   roc_auc |
|:--------------------|-----------:|---------:|----------:|
| Logistic regression |   0.56     | 0.547945 |  0.580344 |
| Random forest       |   0.466667 | 0.230769 |  0.585366 |

Majority-class baseline accuracy: 0.453.

Confusion matrices (rows actual low/high, columns predicted low/high):

- Logistic regression: [[22, 12], [21, 20]]
- Random forest: [[29, 5], [35, 6]]

Random forest feature importance:

|               |   importance |
|:--------------|-------------:|
| ln_wti        |        0.164 |
| ln_p          |        0.148 |
| ln_gpr        |        0.135 |
| inflation_yoy |        0.134 |
| ln_xle        |        0.126 |
| ln_y          |        0.109 |
| lag_high      |        0.079 |
| cos12         |        0.057 |
| sin12         |        0.049 |
| covid_shock   |        0     |
| any_war       |        0     |

## 4. K-means + PCA regimes

PCA on standardised year-over-year changes, GPR, inflation and the price gap; PC1+PC2 explain 71%. k = 3 chosen by silhouette.

|    |   silhouette |
|---:|-------------:|
|  2 |        0.38  |
|  3 |        0.441 |
|  4 |        0.386 |
|  5 |        0.384 |
|  6 |        0.382 |

|   regime |   d_ln_p |   d_ln_q |   d_ln_wti |   d_ln_xle |   ln_gpr |   inflation_yoy |   p_gap |   months | name                          |
|---------:|---------:|---------:|-----------:|-----------:|---------:|----------------:|--------:|---------:|:------------------------------|
|        0 |   -0.32  |   -0.018 |     -0.564 |     -0.328 |    4.549 |           0.376 |  -0.274 |       43 | falling prices, weak demand   |
|        1 |    0.221 |    0.005 |      0.344 |      0.31  |    4.707 |           4.175 |   0.187 |       99 | rising prices, high inflation |
|        2 |   -0.03  |    0.006 |     -0.035 |      0.041 |    4.678 |           2.153 |  -0.013 |      160 | steady prices                 |

PCA loadings:

|               |   PC1 |    PC2 |
|:--------------|------:|-------:|
| d_ln_p        | 0.469 | -0.087 |
| d_ln_q        | 0.124 |  0.447 |
| d_ln_wti      | 0.453 | -0.061 |
| d_ln_xle      | 0.442 | -0.019 |
| ln_gpr        | 0.075 |  0.873 |
| inflation_yoy | 0.412 |  0.056 |
| p_gap         | 0.434 | -0.154 |

![regimes](figures/07_regimes.png)

## 5. ARIMA forecasts, ARCH test and GARCH

### Gasoline consumption (real PCE index)

| series           |   ADF stat |   ADF p (H0: unit root) |   KPSS stat |   KPSS p (H0: stationary) |
|:-----------------|-----------:|------------------------:|------------:|--------------------------:|
| level            |     -2.544 |                   0.105 |       1.249 |                      0.01 |
| first difference |    -11.18  |                   0     |       0.025 |                      0.1  |

Selected by AIC: ARIMA(1, 1, 1) x (1, 0, 1)_12. Ljung-Box p (12, 24 lags): [0.135, 0.028].

Engle ARCH LM test (12 lags): LM = 22.21, p = 0.0353 -> **constant variance rejected, GARCH(1,1) added** for the forecast bands.

|          |   coef |   p_value |
|:---------|-------:|----------:|
| omega    | 1.8549 |    0.0001 |
| alpha[1] | 0.2353 |    0.0535 |
| beta[1]  | 0.3459 |    0.0001 |
| nu       | 6.683  |    0.0055 |

Backtest on the last 24 months: ARIMA MAPE 1.16% vs. seasonal-naive 1.85%.

|         |    mean |   lower_95 |   upper_95 |
|:--------|--------:|-----------:|-----------:|
| 2026-11 | 101.812 |     98.265 |    105.487 |
| 2026-12 | 101.219 |     96.963 |    105.661 |
| 2027-01 | 101.326 |     96.668 |    106.209 |
| 2027-02 | 101.657 |     96.711 |    106.856 |
| 2027-03 | 101.684 |     96.526 |    107.116 |
| 2027-04 | 102.129 |     96.772 |    107.782 |
| 2027-05 | 102.666 |     97.124 |    108.525 |
| 2027-06 | 102.173 |     96.513 |    108.166 |
| 2027-07 | 101.717 |     95.946 |    107.835 |
| 2027-08 | 101.842 |     95.934 |    108.114 |
| 2027-09 | 101.467 |     95.456 |    107.857 |
| 2027-10 | 101.989 |     95.825 |    108.55  |

![forecast](figures/08_forecast_ln_q.png)

### Real retail gasoline price ($/gal, latest-month dollars)

| series           |   ADF stat |   ADF p (H0: unit root) |   KPSS stat |   KPSS p (H0: stationary) |
|:-----------------|-----------:|------------------------:|------------:|--------------------------:|
| level            |     -2.436 |                   0.132 |       0.339 |                       0.1 |
| first difference |     -6.235 |                   0     |       0.033 |                       0.1 |

Selected by AIC: ARIMA(2, 1, 0) x (1, 0, 1)_12. Ljung-Box p (12, 24 lags): [0.323, 0.28].

Engle ARCH LM test (12 lags): LM = 11.49, p = 0.4876 -> constant variance not rejected, **no GARCH** needed.

Backtest on the last 24 months: ARIMA MAPE 8.20% vs. seasonal-naive 12.70%.

|         |   mean |   lower_95 |   upper_95 |
|:--------|-------:|-----------:|-----------:|
| 2026-11 |  4.261 |      3.847 |      4.719 |
| 2026-12 |  4.068 |      3.4   |      4.866 |
| 2027-01 |  4.075 |      3.243 |      5.121 |
| 2027-02 |  4.152 |      3.196 |      5.393 |
| 2027-03 |  4.367 |      3.271 |      5.829 |
| 2027-04 |  4.512 |      3.295 |      6.179 |
| 2027-05 |  4.631 |      3.3   |      6.498 |
| 2027-06 |  4.627 |      3.223 |      6.643 |
| 2027-07 |  4.578 |      3.122 |      6.714 |
| 2027-08 |  4.545 |      3.037 |      6.801 |
| 2027-09 |  4.545 |      2.979 |      6.934 |
| 2027-10 |  4.442 |      2.859 |      6.902 |

![forecast](figures/08_forecast_ln_p.png)

## 6. Out-of-sample evaluation (rolling origin)

Honest out-of-sample evaluation with rolling forecast origins.  At each origin the models see only data up to that month, forecast h = 1, 3 and 12 months ahead, and are scored against what actually happened. Benchmarks: naive (last value) and seasonal naive (same month last year). The regression forecast is ex-ante: price and income are held at their last observed value, while the calendar terms and dummies, which are known in advance, are filled in. Diebold-Mariano tests (squared loss, Harvey-Leybourne-Newbold small-sample correction) compare ARIMA with each benchmark.  For the price series, 1-step 95% intervals with and without GARCH are scored for coverage and width.

### Consumption: ARIMA(1, 1, 1) x (1, 0, 1)_12, 59 origins

Errors in % of the actual level.

| model                |   ('RMSE %', 1) |   ('RMSE %', 3) |   ('RMSE %', 12) |   ('MAE %', 1) |   ('MAE %', 3) |   ('MAE %', 12) |
|:---------------------|----------------:|----------------:|-----------------:|---------------:|---------------:|----------------:|
| ARIMA                |           1.618 |           1.757 |            1.908 |          1.265 |          1.379 |           1.503 |
| Naive                |           1.904 |           2.42  |            2.548 |          1.495 |          1.931 |           1.947 |
| Regression (ex-ante) |           2.007 |           1.998 |            1.882 |          1.512 |          1.557 |           1.503 |
| Seasonal naive       |           2.878 |           2.731 |            2.548 |          2.236 |          2.125 |           1.947 |

Diebold-Mariano tests:

|                              |   DM stat |   p_value | verdict                   |
|:-----------------------------|----------:|----------:|:--------------------------|
| (1, 'Naive')                 |   -3.1917 |    0.0023 | ARIMA better              |
| (1, 'Seasonal naive')        |   -3.9972 |    0.0002 | ARIMA better              |
| (1, 'Regression (ex-ante)')  |   -1.9038 |    0.0619 | no significant difference |
| (3, 'Naive')                 |   -3.47   |    0.001  | ARIMA better              |
| (3, 'Seasonal naive')        |   -2.6557 |    0.0103 | ARIMA better              |
| (3, 'Regression (ex-ante)')  |   -1.1288 |    0.2638 | no significant difference |
| (12, 'Naive')                |   -2.5433 |    0.0143 | ARIMA better              |
| (12, 'Seasonal naive')       |   -2.5433 |    0.0143 | ARIMA better              |
| (12, 'Regression (ex-ante)') |    0.0268 |    0.9787 | no significant difference |

### Real gasoline price: ARIMA(2, 1, 0) x (1, 0, 1)_12, 59 origins

Errors in % of the actual level.

| model          |   ('RMSE %', 1) |   ('RMSE %', 3) |   ('RMSE %', 12) |   ('MAE %', 1) |   ('MAE %', 3) |   ('MAE %', 12) |
|:---------------|----------------:|----------------:|-----------------:|---------------:|---------------:|----------------:|
| ARIMA          |           4.97  |           9.497 |           16.765 |          3.796 |          7.156 |          13.845 |
| Naive          |           5.895 |          12.109 |           15.386 |          4.223 |          9.253 |          12.627 |
| Seasonal naive |          17.606 |          17.047 |           15.386 |         14.686 |         14.175 |          12.627 |

Diebold-Mariano tests:

|                        |   DM stat |   p_value | verdict                   |
|:-----------------------|----------:|----------:|:--------------------------|
| (1, 'Naive')           |   -1.8345 |    0.0717 | no significant difference |
| (1, 'Seasonal naive')  |   -6.0403 |    0      | ARIMA better              |
| (3, 'Naive')           |   -2.511  |    0.015  | ARIMA better              |
| (3, 'Seasonal naive')  |   -2.8309 |    0.0064 | ARIMA better              |
| (12, 'Naive')          |    1.6671 |    0.1021 | no significant difference |
| (12, 'Seasonal naive') |    1.6671 |    0.1021 | no significant difference |

### Do GARCH bands earn their place? (1-step 95% intervals, real gasoline price, last 60 months)

|                          |   coverage (target 95%) |   avg width (log points) |
|:-------------------------|------------------------:|-------------------------:|
| ARIMA, constant variance |                  95     |                    0.206 |
| ARIMA + GARCH(1,1)       |                  96.667 |                    0.201 |

Good intervals cover close to 95% of outcomes; narrower is better only once coverage is right.
