# Results

Sample: 2000-09 to 2026-09, 313 months.

## Research question: did geopolitical shocks change how US drivers respond to gas prices?

**Answer.** No clear evidence: the price response is statistically the same during shocks. high gpr (top quartile): elasticity 0.015 vs. -0.014 otherwise (difference p = 0.388, not significant at 5%); oil-relevant war: elasticity -0.015 vs. 0.003 otherwise (difference p = 0.618, not significant at 5%). Correcting for price endogeneity with 2SLS moves the elasticity from -0.018 (OLS) to -0.010.

### Price elasticity in calm vs. shock months (interaction models, HAC SE)

For the continuous GPR row, 'shock' means one standard deviation above average GPR.

| shock                     |   elasticity_calm |   elasticity_shock |   difference |   difference_se |   p_value |   shock_months |
|:--------------------------|------------------:|-------------------:|-------------:|----------------:|----------:|---------------:|
| High GPR (top quartile)   |           -0.0141 |             0.0149 |       0.029  |          0.0336 |    0.3882 |             78 |
| Oil-relevant war          |            0.0031 |            -0.015  |      -0.0181 |          0.0362 |    0.6176 |            162 |
| GPR, continuous (z-score) |            0.002  |             0.009  |       0.0071 |          0.0154 |    0.6454 |            313 |

![rolling](figures/00_rolling_elasticity.png)

Correlation between the rolling elasticity and average GPR: -0.015.

### Endogeneity: IV / 2SLS

Price and quantity are set together, so OLS can be biased. 2SLS instruments ln P with crude oil and GPR.

|                  |     OLS |   2SLS (ln_wti, ln_gpr) |   2SLS (ln_wti) |
|:-----------------|--------:|------------------------:|----------------:|
| price elasticity | -0.0179 |                 -0.0098 |         -0.01   |
| HAC SE           |  0.0261 |                  0.0294 |          0.0293 |

First stage (instruments: ln_wti, ln_gpr): partial F = 940.3 (p = 6.58e-205), partial R² = 0.923. Rule of thumb: F > 10 means the instruments are not weak.

|        |   coef |       t |
|:-------|-------:|--------:|
| ln_wti | 0.6103 | 30.5947 |
| ln_gpr | 0.004  |  0.4525 |

|                                                   |   stat |   p_value |
|:--------------------------------------------------|-------:|----------:|
| Wu-Hausman (H0: ln P exogenous)                   | 8.2208 |    0.0044 |
| Durbin (H0: ln P exogenous)                       | 8.2678 |    0.004  |
| Sargan overidentification (H0: instruments valid) | 8.1602 |    0.0043 |
| Wooldridge score overid (robust)                  | 8.6881 |    0.0032 |

Instrument logic. Crude oil (CL=F) is set on a world market, so US gasoline demand moves it only a little; it shifts the retail price through refiners' costs (relevance). Geopolitical risk moves crude through supply fears (relevance). Exclusion requires that neither affects US gasoline consumption except through the pump price. That can fail: crude also rises when the world economy (and US driving) is booming, and geopolitical news could change behaviour directly. Income and seasonality are controlled for, the overidentification test checks the instruments against each other, but it cannot prove both are valid. Treat 2SLS as a robustness check on the direction of OLS bias, not as the final word.

## 1. EDA

|                 |   count |           mean |           std |            min |            25% |            50% |            75% |            max |
|:----------------|--------:|---------------:|--------------:|---------------:|---------------:|---------------:|---------------:|---------------:|
| gas_consumption |     313 | 8961.5         | 417.47        | 5866           | 8766           | 9011           | 9229           | 9834           |
| real_gas_price  |     313 |    3.83        |   0.89        |    2.06        |    3.17        |    3.71        |    4.51        |    6.27        |
| income          |     313 |    1.38579e+07 |   2.48168e+06 |    1.01103e+07 |    1.20351e+07 |    1.31124e+07 |    1.59003e+07 |    2.05103e+07 |
| real_wti        |     313 |   92.23        |  33.87        |   21.93        |   66           |   84.45        |  118.05        |  207.25        |
| xle             |     313 |   22.02        |  11.57        |    5.64        |   14.48        |   21.38        |   25.8         |   63.49        |
| gpr             |     313 |  111.72        |  53.44        |   45.06        |   82.72        |   96.64        |  127.06        |  512.53        |
| inflation_yoy   |     301 |    2.56        |   1.76        |   -1.96        |    1.61        |    2.32        |    3.25        |    8.98        |

![overview](figures/01_overview.png)

![seasonality](figures/03_seasonality.png)

## 2. Elasticity regression (log-log OLS)

`ln Q = b0 + b_p ln P + b_y ln Y + seasonality + COVID + GPR + war dummies + market controls`

**Price elasticity: -0.016** (SE 0.010); income elasticity 0.051.

R = 0.7321, R² = 0.5360, adjusted R² = 0.5206, F = 34.9 (p = 8.63e-45), n = 313.

![correlation](figures/05_correlation.png)

### VIF (all candidate regressors)

| variable           |   VIF |
|:-------------------|------:|
| ln_wti             | 19.12 |
| ln_p               | 18.25 |
| ln_xle             | 10.75 |
| war_russia_ukraine |  8.92 |
| ln_y               |  6.91 |
| war_afghanistan    |  4.89 |
| war_israel_gaza    |  3.04 |
| war_iraq           |  2.31 |
| ln_gpr             |  1.7  |
| cos12              |  1.36 |
| covid_shock        |  1.36 |
| sin12              |  1.04 |

Dropped for VIF > 10: ln_wti, ln_xle. Price and income are protected from dropping.

### VIF (final model)

| variable           |   VIF |
|:-------------------|------:|
| war_russia_ukraine |  8.49 |
| war_afghanistan    |  4.67 |
| ln_y               |  3.32 |
| war_israel_gaza    |  2.7  |
| war_iraq           |  1.93 |
| ln_gpr             |  1.64 |
| ln_p               |  1.45 |
| covid_shock        |  1.16 |
| cos12              |  1.09 |
| sin12              |  1.02 |

### Coefficients

<table class="simpletable">
<tr>
           <td></td>             <th>coef</th>     <th>std err</th>      <th>t</th>      <th>P>|t|</th>  <th>[0.025</th>    <th>0.975]</th>  
</tr>
<tr>
  <th>const</th>              <td>    8.2075</td> <td>    0.334</td> <td>   24.562</td> <td> 0.000</td> <td>    7.550</td> <td>    8.865</td>
</tr>
<tr>
  <th>ln_p</th>               <td>   -0.0156</td> <td>    0.010</td> <td>   -1.550</td> <td> 0.122</td> <td>   -0.035</td> <td>    0.004</td>
</tr>
<tr>
  <th>ln_y</th>               <td>    0.0512</td> <td>    0.020</td> <td>    2.572</td> <td> 0.011</td> <td>    0.012</td> <td>    0.090</td>
</tr>
<tr>
  <th>sin12</th>              <td>   -0.0152</td> <td>    0.003</td> <td>   -5.537</td> <td> 0.000</td> <td>   -0.021</td> <td>   -0.010</td>
</tr>
<tr>
  <th>cos12</th>              <td>   -0.0302</td> <td>    0.003</td> <td>  -10.593</td> <td> 0.000</td> <td>   -0.036</td> <td>   -0.025</td>
</tr>
<tr>
  <th>covid_shock</th>        <td>   -0.2405</td> <td>    0.019</td> <td>  -12.995</td> <td> 0.000</td> <td>   -0.277</td> <td>   -0.204</td>
</tr>
<tr>
  <th>ln_gpr</th>             <td>    0.0096</td> <td>    0.007</td> <td>    1.370</td> <td> 0.172</td> <td>   -0.004</td> <td>    0.023</td>
</tr>
<tr>
  <th>war_iraq</th>           <td>    0.0159</td> <td>    0.006</td> <td>    2.817</td> <td> 0.005</td> <td>    0.005</td> <td>    0.027</td>
</tr>
<tr>
  <th>war_afghanistan</th>    <td>    0.0302</td> <td>    0.010</td> <td>    3.084</td> <td> 0.002</td> <td>    0.011</td> <td>    0.050</td>
</tr>
<tr>
  <th>war_russia_ukraine</th> <td>    0.0065</td> <td>    0.015</td> <td>    0.446</td> <td> 0.656</td> <td>   -0.022</td> <td>    0.035</td>
</tr>
<tr>
  <th>war_israel_gaza</th>    <td>   -0.0039</td> <td>    0.010</td> <td>   -0.394</td> <td> 0.694</td> <td>   -0.023</td> <td>    0.016</td>
</tr>
</table>

### Partial F tests (nested models)

| block                                                                  |       F |   p_value |   df_num |   df_den |   R2_restricted |   R2_unrestricted |
|:-----------------------------------------------------------------------|--------:|----------:|---------:|---------:|----------------:|------------------:|
| ln_gpr, war_iraq, war_afghanistan, war_russia_ukraine, war_israel_gaza |  8.4118 |    0      |        5 |      302 |          0.4714 |            0.536  |
| ln_wti, ln_xle                                                         | 42.013  |    0      |        2 |      300 |          0.536  |            0.6375 |
| ln_y                                                                   |  6.6159 |    0.0106 |        1 |      302 |          0.5258 |            0.536  |

### Hessian of the log-likelihood

Negative definite: True (the OLS solution is a strict maximum). Condition number 8.91e+06. Standard errors from (-H)^-1 match the MLE OLS standard errors to within 8.84e-13.

### Normality of residuals

| test                             |   statistic |   p_value_or_crit |
|:---------------------------------|------------:|------------------:|
| Jarque-Bera                      |    544.876  |              0    |
| Omnibus (D'Agostino K2)          |    103.248  |              0    |
| Shapiro-Wilk                     |      0.9183 |              0    |
| Anderson-Darling (stat, 5% crit) |      3.8434 |              0.75 |

### Constant variance

| test                           |   statistic |   p_value |
|:-------------------------------|------------:|----------:|
| Breusch-Pagan                  |    128.447  |         0 |
| White                          |    263.964  |         0 |
| Goldfeld-Quandt (time-ordered) |      3.1269 |         0 |

Durbin-Watson = 1.156 (2 = no first-order autocorrelation). Because monthly residuals are autocorrelated, HAC (Newey-West) standard errors are reported next to the plain ones.

![diagnostics](figures/06_regression_diagnostics.png)

### Leverage and influence

Flagged (influential and either high-leverage or |studentized residual| > 3): 2000-12, 2001-09, 2001-10, 2003-03, 2020-03, 2020-04, 2020-06, 2020-07, 2020-11, 2020-12, 2021-01, 2021-02, 2021-11, 2021-12, 2022-01.

Handling: rather than silently deleting points, the model is refit without them and with a Huber robust regression. If the elasticity barely moves, the flagged months are not driving the result.

|                    |     OLS |   OLS SE |   HAC SE (12 lags) |   HC3 SE |   OLS w/o 15 influential |   Huber RLM |
|:-------------------|--------:|---------:|-------------------:|---------:|-------------------------:|------------:|
| const              |  8.2075 |   0.3341 |             0.8971 |   0.4451 |                   7.2964 |      7.2637 |
| ln_p               | -0.0156 |   0.0101 |             0.0284 |   0.0121 |                  -0.0345 |     -0.0381 |
| ln_y               |  0.0512 |   0.0199 |             0.0585 |   0.0277 |                   0.1077 |      0.1125 |
| sin12              | -0.0152 |   0.0027 |             0.0019 |   0.0026 |                  -0.0141 |     -0.0154 |
| cos12              | -0.0302 |   0.0029 |             0.0025 |   0.0028 |                  -0.0296 |     -0.0304 |
| covid_shock        | -0.2405 |   0.0185 |             0.0365 |   0.0862 |                  -0.2779 |     -0.253  |
| ln_gpr             |  0.0096 |   0.007  |             0.0114 |   0.008  |                   0.0132 |      0.0035 |
| war_iraq           |  0.0159 |   0.0057 |             0.0095 |   0.0048 |                   0.0219 |      0.0212 |
| war_afghanistan    |  0.0302 |   0.0098 |             0.0091 |   0.011  |                   0.0267 |      0.0302 |
| war_russia_ukraine |  0.0065 |   0.0147 |             0.0129 |   0.016  |                  -0.0106 |     -0.0059 |
| war_israel_gaza    | -0.0039 |   0.0099 |             0.0102 |   0.0068 |                  -0.0125 |     -0.0115 |

### What the tests decided

- Multicollinearity (any VIF > 10): **True**
- Influential points flagged: **True**
- Heteroskedasticity (Breusch-Pagan or White p < 0.05): **True**
- Autocorrelation (Breusch-Godfrey, 12 lags, p = 3.61e-24): **True**
- Non-normal residuals (Jarque-Bera or Shapiro-Wilk p < 0.05): **True**

Remedies applied: VIF screening + Ridge/Lasso comparison; Huber robust regression (RLM) + refit without flagged points; HAC (Newey-West) standard errors; Bootstrap CI for the elasticity (does not rely on normal errors).
Standard errors used for inference: **HAC**.

### Ridge and Lasso (all candidate regressors, time-series CV)

Run because VIF flagged multicollinearity. Coefficients are in original units, so the `ln_p` row is directly comparable to the OLS elasticity.

|                       |      OLS |   Ridge |   Lasso |
|:----------------------|---------:|--------:|--------:|
| ln_p                  |  -0.1558 | -0.022  |  0      |
| ln_y                  |  -0.1041 | -0.0082 |  0      |
| sin12                 |  -0.0182 | -0.0134 | -0.0069 |
| cos12                 |  -0.037  | -0.0245 | -0.0203 |
| covid_shock           |  -0.2007 | -0.1805 | -0.1727 |
| ln_gpr                |   0.0196 |  0.0131 |  0      |
| war_iraq              |   0.0288 |  0.014  |  0      |
| war_afghanistan       |   0.0143 |  0.0177 |  0.0057 |
| war_russia_ukraine    |  -0.0194 | -0.0062 | -0      |
| war_israel_gaza       |  -0.0326 | -0.0064 | -0      |
| ln_wti                |   0.0301 |  0.0014 |  0      |
| ln_xle                |   0.0862 |  0.0226 |  0      |
| alpha (penalty)       | nan      | 65.0968 |  0.006  |
| in-sample R2          |   0.6375 |  0.5561 |  0.4413 |
| coefficients set to 0 |   0      |  0      |  8      |

## 2b. Numerical methods

**Linear-algebra solvers** for the same OLS problem. QR and SVD avoid forming X'X, whose condition number is the square of X's, so they lose fewer digits.

| method                        |   max_abs_diff_vs_statsmodels |   cond_X |   cond_XtX |
|:------------------------------|------------------------------:|---------:|-----------:|
| Normal equations (X'X)^-1 X'y |                     9.547e-11 |  2984.78 | 8.9089e+06 |
| QR decomposition              |                     2e-14     |  2984.78 | 8.9089e+06 |
| SVD (lstsq)                   |                     9e-14     |  2984.78 | 8.9089e+06 |

**Newton-Raphson** on the log-likelihood (analytic gradient and Hessian), started at zero: converged in 2 iterations, step sizes ['8.2e+00', '1.0e-10'], max difference from OLS 5.7e-14. The first step lands on the OLS solution because the log-likelihood is quadratic in beta; the later steps only confirm convergence.

**BFGS** (quasi-Newton, builds its own Hessian approximation) on the full likelihood in (beta, log sigma): 98 iterations, 'Optimization terminated successfully.', max coefficient difference from OLS 1.5e-09, sigma 0.033490 vs. 0.033490.

**Finite-difference Hessian** vs. analytic: relative Frobenius error 1.0e-04.

**Moving-block bootstrap** of the price elasticity: estimate -0.0156, bootstrap SE 0.0293 (plain OLS SE 0.0101), 95% CI [-0.0674, 0.0427].

![bootstrap](figures/09_bootstrap_elasticity.png)

## 3. High vs. low demand classification

Label: month is *high demand* when de-trended, de-seasonalised consumption is above its median. Features are last month's values (no look-ahead). Time-ordered split: train 225 months, test 75 months from 2020-07.

|                     |   accuracy |       f1 |   roc_auc |
|:--------------------|-----------:|---------:|----------:|
| Logistic regression |   0.44     | 0.603774 |  0.578947 |
| Random forest       |   0.493333 | 0.634615 |  0.514225 |

Majority-class baseline accuracy: 0.493.

Confusion matrices (rows actual low/high, columns predicted low/high):

- Logistic regression: [[1, 36], [6, 32]]
- Random forest: [[4, 33], [5, 33]]

Random forest feature importance:

|               |   importance |
|:--------------|-------------:|
| inflation_yoy |        0.154 |
| ln_wti        |        0.132 |
| ln_y          |        0.13  |
| ln_p          |        0.129 |
| ln_gpr        |        0.127 |
| ln_xle        |        0.124 |
| sin12         |        0.117 |
| cos12         |        0.063 |
| lag_high      |        0.023 |
| covid_shock   |        0     |
| any_war       |        0     |

## 4. K-means + PCA regimes

PCA on standardised year-over-year changes, GPR, inflation and the price gap; PC1+PC2 explain 73%. k = 3 chosen by silhouette.

|    |   silhouette |
|---:|-------------:|
|  2 |        0.385 |
|  3 |        0.445 |
|  4 |        0.356 |
|  5 |        0.37  |
|  6 |        0.387 |

|   regime |   d_ln_p |   d_ln_q |   d_ln_wti |   d_ln_xle |   ln_gpr |   inflation_yoy |   p_gap |   months | name                          |
|---------:|---------:|---------:|-----------:|-----------:|---------:|----------------:|--------:|---------:|:------------------------------|
|        0 |   -0.315 |   -0.032 |     -0.553 |     -0.327 |    4.544 |           0.399 |  -0.271 |       44 | falling prices, weak demand   |
|        1 |    0.218 |    0.009 |      0.343 |      0.32  |    4.688 |           4.224 |   0.188 |       95 | rising prices, high inflation |
|        2 |   -0.025 |    0.006 |     -0.027 |      0.041 |    4.689 |           2.168 |  -0.011 |      162 | steady prices                 |

PCA loadings:

|               |   PC1 |    PC2 |
|:--------------|------:|-------:|
| d_ln_p        | 0.463 | -0.129 |
| d_ln_q        | 0.178 |  0.582 |
| d_ln_wti      | 0.454 | -0.06  |
| d_ln_xle      | 0.442 |  0.007 |
| ln_gpr        | 0.075 |  0.774 |
| inflation_yoy | 0.404 |  0.024 |
| p_gap         | 0.428 | -0.204 |

![regimes](figures/07_regimes.png)

## 5. ARIMA forecasts, ARCH test and GARCH

### Gasoline consumption (thousand barrels/day)

| series           |   ADF stat |   ADF p (H0: unit root) |   KPSS stat |   KPSS p (H0: stationary) |
|:-----------------|-----------:|------------------------:|------------:|--------------------------:|
| level            |     -3.278 |                   0.016 |        0.13 |                       0.1 |
| first difference |     -6.819 |                   0     |        0.04 |                       0.1 |

Selected by AIC: ARIMA(0, 1, 2) x (1, 0, 1)_12. Ljung-Box p (12, 24 lags): [0.469, 0.87].

Engle ARCH LM test (12 lags): LM = 26.54, p = 0.0090 -> **constant variance rejected, GARCH(1,1) added** for the forecast bands.

|          |   coef |   p_value |
|:---------|-------:|----------:|
| omega    | 1.0043 |    0.711  |
| alpha[1] | 0.3803 |    0.2305 |
| beta[1]  | 0.4649 |    0.5908 |
| nu       | 4.4017 |    0.0011 |

Backtest on the last 24 months: ARIMA MAPE 2.03% vs. seasonal-naive 1.69%.

|         |    mean |   lower_95 |   upper_95 |
|:--------|--------:|-----------:|-----------:|
| 2026-10 | 8914.92 |    8555.47 |    9289.48 |
| 2026-11 | 8754.97 |    8294.83 |    9240.64 |
| 2026-12 | 8732.44 |    8235.57 |    9259.29 |
| 2027-01 | 8349.19 |    7840.93 |    8890.39 |
| 2027-02 | 8594.68 |    8039.83 |    9187.83 |
| 2027-03 | 8750.18 |    8155.15 |    9388.63 |
| 2027-04 | 8699.87 |    8080.02 |    9367.26 |
| 2027-05 | 8903.18 |    8241.47 |    9618.01 |
| 2027-06 | 9074.98 |    8373.94 |    9834.72 |
| 2027-07 | 9043.16 |    8319.26 |    9830.05 |
| 2027-08 | 9111.59 |    8357.74 |    9933.44 |
| 2027-09 | 8827.57 |    8074.4  |    9651    |

![forecast](figures/08_forecast_ln_q.png)

### Real retail gasoline price ($/gal, latest-month dollars)

| series           |   ADF stat |   ADF p (H0: unit root) |   KPSS stat |   KPSS p (H0: stationary) |
|:-----------------|-----------:|------------------------:|------------:|--------------------------:|
| level            |     -2.434 |                   0.132 |       0.355 |                     0.096 |
| first difference |     -6.23  |                   0     |       0.049 |                     0.1   |

Selected by AIC: ARIMA(1, 1, 2) x (1, 0, 1)_12. Ljung-Box p (12, 24 lags): [0.379, 0.47].

Engle ARCH LM test (12 lags): LM = 36.60, p = 0.0003 -> **constant variance rejected, GARCH(1,1) added** for the forecast bands.

|          |    coef |   p_value |
|:---------|--------:|----------:|
| omega    | 13.8938 |    0.0153 |
| alpha[1] |  0.3431 |    0.0057 |
| beta[1]  |  0.1631 |    0.4993 |
| nu       |  8.3612 |    0.0166 |

Backtest on the last 24 months: ARIMA MAPE 7.57% vs. seasonal-naive 13.07%.

|         |   mean |   lower_95 |   upper_95 |
|:--------|-------:|-----------:|-----------:|
| 2026-10 |  4.373 |      3.927 |      4.87  |
| 2026-11 |  4.222 |      3.496 |      5.099 |
| 2026-12 |  4.066 |      3.197 |      5.171 |
| 2027-01 |  4.069 |      3.074 |      5.387 |
| 2027-02 |  4.129 |      3.018 |      5.649 |
| 2027-03 |  4.334 |      3.08  |      6.1   |
| 2027-04 |  4.451 |      3.085 |      6.421 |
| 2027-05 |  4.553 |      3.087 |      6.716 |
| 2027-06 |  4.544 |      3.02  |      6.838 |
| 2027-07 |  4.489 |      2.93  |      6.878 |
| 2027-08 |  4.455 |      2.86  |      6.941 |
| 2027-09 |  4.439 |      2.806 |      7.021 |

![forecast](figures/08_forecast_ln_p.png)

## 6. Out-of-sample evaluation (rolling origin)

Honest out-of-sample evaluation with rolling forecast origins.  At each origin the models see only data up to that month, forecast h = 1, 3 and 12 months ahead, and are scored against what actually happened. Benchmarks: naive (last value) and seasonal naive (same month last year). The regression forecast is ex-ante: price and income are held at their last observed value, while the calendar terms and dummies, which are known in advance, are filled in. Diebold-Mariano tests (squared loss, Harvey-Leybourne-Newbold small-sample correction) compare ARIMA with each benchmark.  For the price series, 1-step 95% intervals with and without GARCH are scored for coverage and width.

### Consumption: ARIMA(1, 1, 2) x (1, 0, 1)_12, 59 origins

Errors in % of the actual level.

| model                |   ('RMSE %', 1) |   ('RMSE %', 3) |   ('RMSE %', 12) |   ('MAE %', 1) |   ('MAE %', 3) |   ('MAE %', 12) |
|:---------------------|----------------:|----------------:|-----------------:|---------------:|---------------:|----------------:|
| ARIMA                |           2.261 |           2.292 |            2.097 |          1.771 |          1.718 |           1.618 |
| Naive                |           3.329 |           4.552 |            2.083 |          2.725 |          3.581 |           1.685 |
| Regression (ex-ante) |           2.627 |           2.686 |            2.378 |          1.968 |          2.022 |           1.827 |
| Seasonal naive       |           3.307 |           2.597 |            2.083 |          2.266 |          1.945 |           1.685 |

Diebold-Mariano tests:

|                              |   DM stat |   p_value | verdict                   |
|:-----------------------------|----------:|----------:|:--------------------------|
| (1, 'Naive')                 |   -3.3452 |    0.0014 | ARIMA better              |
| (1, 'Seasonal naive')        |   -1.7392 |    0.0873 | no significant difference |
| (1, 'Regression (ex-ante)')  |   -1.0259 |    0.3092 | no significant difference |
| (3, 'Naive')                 |   -5.2843 |    0      | ARIMA better              |
| (3, 'Seasonal naive')        |   -0.6572 |    0.5137 | no significant difference |
| (3, 'Regression (ex-ante)')  |   -0.7427 |    0.4608 | no significant difference |
| (12, 'Naive')                |    0.1706 |    0.8652 | no significant difference |
| (12, 'Seasonal naive')       |    0.1706 |    0.8652 | no significant difference |
| (12, 'Regression (ex-ante)') |   -0.9255 |    0.3594 | no significant difference |

### Real gasoline price: ARIMA(0, 1, 1) x (1, 0, 1)_12, 59 origins

Errors in % of the actual level.

| model          |   ('RMSE %', 1) |   ('RMSE %', 3) |   ('RMSE %', 12) |   ('MAE %', 1) |   ('MAE %', 3) |   ('MAE %', 12) |
|:---------------|----------------:|----------------:|-----------------:|---------------:|---------------:|----------------:|
| ARIMA          |           5.231 |          10.009 |           17.361 |          3.99  |          7.303 |          13.895 |
| Naive          |           6.085 |          12.433 |           15.656 |          4.409 |          9.374 |          12.848 |
| Seasonal naive |          17.901 |          17.241 |           15.656 |         15.002 |         14.432 |          12.848 |

Diebold-Mariano tests:

|                        |   DM stat |   p_value | verdict                   |
|:-----------------------|----------:|----------:|:--------------------------|
| (1, 'Naive')           |   -1.6379 |    0.1069 | no significant difference |
| (1, 'Seasonal naive')  |   -6.0314 |    0      | ARIMA better              |
| (3, 'Naive')           |   -2.3838 |    0.0205 | ARIMA better              |
| (3, 'Seasonal naive')  |   -2.7708 |    0.0076 | ARIMA better              |
| (12, 'Naive')          |    1.5282 |    0.1332 | no significant difference |
| (12, 'Seasonal naive') |    1.5282 |    0.1332 | no significant difference |

### Do GARCH bands earn their place? (1-step 95% intervals, real gasoline price, last 60 months)

|                          |   coverage (target 95%) |   avg width (log points) |
|:-------------------------|------------------------:|-------------------------:|
| ARIMA, constant variance |                  93.333 |                    0.205 |
| ARIMA + GARCH(1,1)       |                  95     |                    0.199 |

Good intervals cover close to 95% of outcomes; narrower is better only once coverage is right.
