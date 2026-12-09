# Tableau dashboard

The CSVs in this folder are rebuilt by `scripts/run_analysis.py` on every monthly data refresh, so they always
match the report and the Streamlit app. This guide builds a three-page dashboard in Tableau Public (free) or
Tableau Desktop. It takes about 45 minutes the first time.

## The extracts

| File | Grain | Use it for |
|---|---|---|
| `monthly.csv` | one row per month | the main data source: prices, consumption, income, CPI, crude, XLE, GPR, war flags and names, K-means regime, high/low demand label |
| `monthly_long.csv` | month x series | a single line chart that switches series with a parameter |
| `forecasts.csv` | month x series x model | actuals plus ARIMA and LSTM forecasts with 95% bands |
| `forecast_scores.csv` | series x model x horizon | RMSE and MAE (% of actual) from the rolling-origin evaluation |
| `diebold_mariano.csv` | series x horizon x benchmark | DM statistic, p-value and verdict, ARIMA vs. each benchmark (including the LSTM) |
| `rolling_origin_forecasts.csv` | series x origin x horizon x model | every out-of-sample forecast and its % error |
| `war_periods.csv` | one row per war | start, end, ongoing, oil-relevant |
| `rolling_elasticity.csv` | one row per month | rolling 60-month price elasticity with its 95% band and the 60-month average GPR |

Dates are `YYYY-MM-01`. Tableau reads them as dates; if it reads them as strings, click the `Abc` icon on the
field and pick **Date**.

## 1. Connect the data

**Option A, simplest (Tableau Public or Desktop).** Download the folder (or clone the repo), then
**Connect > Text file > `monthly.csv`**. Add every other CSV as its **own data source** the same way
(Data > New Data Source). Do not join them: each sheet below uses one source.

**Option B, refreshes itself (Tableau Public).** Tableau Public can keep a Google Sheet in sync, and the repo is
public, so:
1. In a new Google Sheet, cell A1: `=IMPORTDATA("https://raw.githubusercontent.com/mosesdorri-gif/us-gasoline-demand/main/tableau/monthly.csv")`.
   Make one tab per CSV the same way.
2. In Tableau Public: **Connect > Google Sheets**, pick the sheet, and tick **Keep data in sync** when you save.

## 2. Calculated fields

Create these on the `monthly.csv` source (right-click in the Data pane > Create Calculated Field):

| Name | Formula |
|---|---|
| `Real price YoY %` | `(SUM([Real Gas Price]) / LOOKUP(SUM([Real Gas Price]), -12) - 1) * 100` (table calculation: compute along Month) |
| `Consumption YoY %` | `(SUM([Gas Consumption]) / LOOKUP(SUM([Gas Consumption]), -12) - 1) * 100` |
| `Period` | `IF [Oil War] = 1 THEN "Oil-relevant war" ELSEIF [Gpr High] = 1 THEN "High GPR, no war" ELSE "Calm" END` |
| `Demand class` | `IF [High Demand] = 1 THEN "High demand" ELSEIF [High Demand] = 0 THEN "Low demand" END` |

On `monthly_long.csv`, create a string parameter **Series** with the list of values from the `series` field,
then a calculated field `Selected` = `[Series] = [Parameters].[Series]` and drag it to Filters (keep True).

On `forecasts.csv`, create `Is forecast` = `[Model] <> "Actual"`.

## 3. Sheets

Make each sheet, then name it as shown.

1. **KPI tiles** (`monthly.csv`). Put `MAX(Month)` on Filters as *Latest* (Top 1 by Month). Text marks with
   `Gas Consumption`, `Real Gas Price`, `Gpr`, `Real Price YoY %`. Format as big numbers, one tile per measure.
2. **Price and consumption over time** (`monthly.csv`). Month (continuous, month) on Columns, `Real Gas Price`
   and `Gas Consumption` on Rows as **two separate panes** (not a dual axis). Colour by `Period`; use amber for
   *Oil-relevant war*, grey for *Calm*, blue for *High GPR, no war*.
3. **War shading** (`war_periods.csv`). Gantt bar: `Start` on Columns, `War` on Rows, size = `DATEDIFF('month', [Start], [End])`. Filter `Oil Relevant` = True.
4. **Geopolitical risk** (`monthly.csv`). Month on Columns, `Gpr` on Rows, a reference line at the 75th
   percentile (Analytics pane > Reference Line > Percentile 75), label it "High-GPR threshold".
5. **Elasticity over time** (`rolling_elasticity.csv`). Month on Columns, Measure Values with `Elasticity`,
   `Lower 95`, `Upper 95` on Rows; make the band lines light grey, the elasticity line dark. Add a constant
   reference line at 0.
6. **Regimes** (`monthly.csv`). Scatter of `Pc1` vs. `Pc2`, colour by `Regime`, detail = Month, tooltip with
   month, real price, consumption and GPR.
7. **Demand class by month** (`monthly.csv`). Month (discrete, month name) on Columns, Year on Rows, colour by
   `Demand class`: a calendar heat map of high/low demand.
8. **Forecasts** (`forecasts.csv`). Month on Columns, `Value` on Rows, colour by `Model`
   (Actual = blue, ARIMA = orange, LSTM = green, dashed). Add `Series` as a single-value filter shown as a
   dropdown. Bands: drag `Lower 95` and `Upper 95` to Rows, **Dual Axis** is acceptable here only because both
   use the same scale; tick **Synchronize Axis**, then mark type Area with 20% opacity. Filter Month to the last
   six years so the forecast is readable.
9. **Which model forecasts better?** (`forecast_scores.csv`). `Model` on Rows, `Horizon` on Columns, `Rmse Pct`
   as text and colour (sequential, light = better). Add `Series` as a filter.
10. **Diebold-Mariano** (`diebold_mariano.csv`). Table with `Series`, `Horizon`, `Benchmark` on Rows and
    `Dm Stat`, `P Value`, `Verdict` as text. Colour `Verdict`: "ARIMA better" blue, "benchmark better" orange,
    "no significant difference" grey.
11. **Out-of-sample errors** (`rolling_origin_forecasts.csv`). `Target` on Columns, `Error Pct` on Rows,
    colour by `Model`, filter `Horizon` = 1 and `Series`. Shows when each model missed, e.g. COVID.

## 4. Dashboards

Size: **Automatic** for Tableau Public, or Fixed 1400 x 900.

- **Overview**: KPI tiles across the top; Price and consumption over time; War shading under it (share the
  Month axis range); Geopolitical risk on the right.
- **Elasticity and regimes**: Elasticity over time (top), Regimes scatter and Demand class heat map (bottom).
  Add a text box with the research answer from `reports/key_results.md`.
- **Forecasts: ARIMA vs. LSTM**: Forecasts (top, full width), Which model forecasts better and Diebold-Mariano
  side by side, Out-of-sample errors at the bottom. Use the Forecasts sheet's `Series` filter as a dashboard
  filter applied to all sheets that use related sources (Filter menu > Apply to Worksheets > Selected).

Add a dashboard action (Dashboard > Actions > Highlight) on the Overview so hovering a `Period` highlights the
same months in every chart.

## 5. Publish

Tableau Public: **File > Save to Tableau Public**, sign in with your own account. Then copy the share link into
the main README under "Tableau dashboard".

When the data refreshes each month: with Option B nothing to do; with Option A, download the new CSVs and use
**Data > Refresh** (or replace the data sources), then save again.
