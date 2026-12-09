"""Credit stress test of Murphy USA (S&P: BB+) driven by this project's own price forecast and elasticity.

The model is deliberately small. EBITDA moves only through fuel contribution (gallons x cents per gallon);
everything else (merchandise contribution, store costs, D&A, debt, interest) is held at its FY2025 value.

    gallons  = FY2025 gallons x (ARIMA consumption forecast / last 12 months actual) x (P_scenario / P_base) ** elasticity
    EBITDA   = FY2025 EBITDA + gallons x margin - FY2025 gallons x FY2025 margin
    FFO      = EBITDA - interest - tax, tax = FY2025 effective rate x (EBITDA - D&A - interest)

Ratios are mapped onto the financial risk bands in S&P's Corporate Methodology (standard volatility table) and
combined with a business risk profile in S&P's anchor matrix. All sources are listed in data/credit/SOURCES.md.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

CREDIT_DIR = Path(__file__).resolve().parent.parent / "data" / "credit"
FINANCIALS_CSV = CREDIT_DIR / "murphy_usa_financials.csv"
MARGIN_HISTORY_CSV = CREDIT_DIR / "murphy_usa_fuel_margin_history.csv"

FRP = ["minimal", "modest", "intermediate", "significant", "aggressive", "highly leveraged"]
BRP = ["excellent", "strong", "satisfactory", "fair", "weak", "vulnerable"]

# S&P Corporate Methodology (Jan 7, 2024), Table 17 (standard volatility) and Table 18 (medial volatility).
# Lower bound of each band, from minimal to highly leveraged. Debt/EBITDA bands are upper bounds instead.
THRESHOLDS = {
    "standard": {"ffo_to_debt": [60, 45, 30, 20, 12], "debt_to_ebitda": [1.5, 2, 3, 4, 5],
                 "ebitda_interest": [15, 10, 6, 3, 2]},
    "medial": {"ffo_to_debt": [50, 35, 23, 13, 9], "debt_to_ebitda": [1.75, 2.5, 3.5, 4.5, 5.5],
               "ebitda_interest": [14, 9, 5, 2.75, 1.75]},
}

# S&P "How We Rate Nonfinancial Corporate Entities", Table 1: anchor by business (rows) x financial (columns) risk.
ANCHOR = pd.DataFrame(
    [["aaa/aa+", "aa", "a+/a", "a-", "bbb", "bbb-/bb+"],
     ["aa/aa-", "a+/a", "a-/bbb+", "bbb", "bb+", "bb"],
     ["a/a-", "bbb+", "bbb/bbb-", "bbb-/bb+", "bb", "b+"],
     ["bbb/bbb-", "bbb-", "bb+", "bb", "bb-", "b"],
     ["bb+", "bb+", "bb", "bb-", "b+", "b/b-"],
     ["bb-", "bb-", "bb-/b+", "b+", "b", "b-"]],
    index=BRP, columns=FRP)


def load_financials(path: Path = FINANCIALS_CSV) -> pd.DataFrame:
    """Long source file -> one row per fiscal year, one column per metric, plus total debt."""
    long = pd.read_csv(path)
    wide = long.pivot(index="fiscal_year", columns="metric", values="value").sort_index()
    wide["total_debt"] = wide["debt_current"] + wide["debt_noncurrent"]
    wide["fuel_contribution"] = wide["retail_gallons"] * wide["fuel_contribution_cpg"] / 100  # USD m
    wide["tax_rate"] = wide["income_tax_expense"] / (wide["net_income"] + wide["income_tax_expense"])
    return wide


def ffo(ebitda, interest, da, tax_rate):
    """Funds from operations: EBITDA less interest and tax. Tax is the effective rate on pre-tax income (>= 0)."""
    pretax = np.asarray(ebitda) - da - interest
    return np.asarray(ebitda) - interest - tax_rate * np.maximum(pretax, 0)


def ratios(ebitda, debt, interest, ffo_value) -> dict:
    return {"debt_to_ebitda": debt / ebitda, "ffo_to_debt": 100 * ffo_value / debt,
            "ebitda_interest": ebitda / interest}


def historical_ratios(fin: pd.DataFrame) -> pd.DataFrame:
    """Reported (not S&P-adjusted) credit ratios for each fiscal year."""
    f = ffo(fin["ebitda"], fin["interest_expense"], fin["depreciation_amortization"], fin["tax_rate"])
    out = pd.DataFrame(ratios(fin["ebitda"], fin["total_debt"], fin["interest_expense"], f), index=fin.index)
    out.insert(0, "ffo", f)
    lease_debt = fin["total_debt"] + fin["operating_lease_liab_noncurrent"]
    out["debt_to_ebitda_with_leases"] = lease_debt / fin["ebitda"]
    return out


def classify(metric: str, value: float, table: str = "standard") -> str:
    """Map one ratio onto S&P's financial risk bands."""
    cuts = THRESHOLDS[table][metric]
    if metric == "debt_to_ebitda":  # lower is better
        for name, cut in zip(FRP, cuts):
            if value < cut:
                return name
    else:  # higher is better
        for name, cut in zip(FRP, cuts):
            if value >= cut:
                return name
    return FRP[-1]


def indicated_frp(r: dict, table: str = "standard") -> str:
    """Financial risk profile from the two core ratios. When they disagree we take the weaker one (our
    simplification; S&P's analysts weigh the two and use supplementary ratios as a tiebreaker)."""
    a, b = classify("ffo_to_debt", r["ffo_to_debt"], table), classify("debt_to_ebitda", r["debt_to_ebitda"], table)
    return FRP[max(FRP.index(a), FRP.index(b))]


def anchors_for(rating: str) -> list[tuple[str, str]]:
    """(business risk, financial risk) cells of the anchor matrix that contain a given anchor, e.g. 'bb+'."""
    return [(b, f) for b in BRP for f in FRP if rating in ANCHOR.loc[b, f].split("/")]


def scenario_inputs(price_fc: pd.DataFrame, cons_fc: pd.DataFrame, history: pd.DataFrame,
                    elasticity: float, elasticity_low: float, margins: dict, months: int = 12,
                    horizon: int = 24) -> pd.DataFrame:
    """Price, volume and margin for base / stress / severe.

    price_fc, cons_fc: ARIMA(-GARCH) forecast levels with columns mean, lower_95, upper_95.
    history: merged monthly data with real_gas_price and gas_consumption.
    Base   = mean price path over the next `months` months, point elasticity.
    Stress = upper 95% band over the same months, point elasticity.
    Severe = the highest upper-95% value in the first `horizon` months, held for a year, and the most
             negative end of the elasticity confidence interval.
    """
    p_base = price_fc["mean"].iloc[:months].mean()
    paths = {"base": (p_base, elasticity), "stress": (price_fc["upper_95"].iloc[:months].mean(), elasticity),
             "severe": (price_fc["upper_95"].iloc[:horizon].max(), elasticity_low)}
    q_trend = cons_fc["mean"].iloc[:months].mean() / history["gas_consumption"].iloc[-months:].mean()
    rows = []
    for name, (price, eps) in paths.items():
        rows.append({"scenario": name, "real_price": price, "price_vs_base_pct": 100 * (price / p_base - 1),
                     "elasticity": eps, "demand_trend_pct": 100 * (q_trend - 1),
                     "volume_vs_trend_pct": 100 * ((price / p_base) ** eps - 1),
                     "volume_index": q_trend * (price / p_base) ** eps, "margin_cpg": margins[name]})
    return pd.DataFrame(rows).set_index("scenario")


def project(fin: pd.DataFrame, scen: pd.DataFrame, price_ref: float, base_year: int = 2025) -> pd.DataFrame:
    """One-year projection of revenue, EBITDA, FFO and ratios for each scenario.

    price_ref: average real price in the base year (same units as the forecast), used to scale fuel revenue.
    """
    b = fin.loc[base_year]
    gallons = b["retail_gallons"] * scen["volume_index"]
    fuel_contrib = gallons * scen["margin_cpg"] / 100
    ebitda = b["ebitda"] + fuel_contrib - b["fuel_contribution"]
    fuel_rev = b["fuel_revenue"] * scen["volume_index"] * scen["real_price"] / price_ref
    revenue = b["total_revenue"] - b["fuel_revenue"] + fuel_rev
    f = ffo(ebitda, b["interest_expense"], b["depreciation_amortization"], b["tax_rate"])
    out = pd.DataFrame({"gallons_m": gallons, "fuel_contribution": fuel_contrib, "revenue": revenue,
                        "ebitda": ebitda, "ffo": f, "debt": b["total_debt"]}, index=scen.index)
    out = out.join(pd.DataFrame(ratios(ebitda, b["total_debt"], b["interest_expense"], f), index=scen.index))
    out["frp_ffo_to_debt"] = [classify("ffo_to_debt", v) for v in out["ffo_to_debt"]]
    out["frp_debt_to_ebitda"] = [classify("debt_to_ebitda", v) for v in out["debt_to_ebitda"]]
    out["frp_coverage"] = [classify("ebitda_interest", v) for v in out["ebitda_interest"]]
    out["indicated_frp"] = [indicated_frp(r) for r in out[["ffo_to_debt", "debt_to_ebitda"]].to_dict("records")]
    return out


def breakeven_margin(fin: pd.DataFrame, max_leverage: float = 3.0, volume_index: float = 1.0,
                     base_year: int = 2025) -> float:
    """Fuel margin (cpg) at which debt/EBITDA reaches `max_leverage`, all else at base-year values."""
    b = fin.loc[base_year]
    ebitda_needed = b["total_debt"] / max_leverage
    gallons = b["retail_gallons"] * volume_index
    return 100 * (ebitda_needed - b["ebitda"] + b["fuel_contribution"]) / gallons


def breakeven_margin_ffo(fin: pd.DataFrame, min_ffo_to_debt: float = 30.0, volume_index: float = 1.0,
                         base_year: int = 2025) -> float:
    """Fuel margin (cpg) at which FFO/debt falls to `min_ffo_to_debt` percent (FFO is linear in EBITDA here)."""
    b = fin.loc[base_year]
    t, i, da = b["tax_rate"], b["interest_expense"], b["depreciation_amortization"]
    ffo_needed = min_ffo_to_debt / 100 * b["total_debt"]
    ebitda_needed = (ffo_needed + i - t * (da + i)) / (1 - t)  # FFO = E - i - t(E - da - i), pre-tax > 0
    gallons = b["retail_gallons"] * volume_index
    return 100 * (ebitda_needed - b["ebitda"] + b["fuel_contribution"]) / gallons


def decompose(fin: pd.DataFrame, scen: pd.DataFrame, base_year: int = 2025) -> pd.DataFrame:
    """Split each scenario's EBITDA change vs. the base year into a volume part and a margin part (they add up).

    volume effect = (scenario gallons - base gallons) x base margin
    margin effect = scenario gallons x (scenario margin - base margin)
    """
    b = fin.loc[base_year]
    gallons = b["retail_gallons"] * scen["volume_index"]
    vol = (gallons - b["retail_gallons"]) * b["fuel_contribution_cpg"] / 100
    mar = gallons * (scen["margin_cpg"] - b["fuel_contribution_cpg"]) / 100
    return pd.DataFrame({"volume_effect": vol, "margin_effect": mar, "total_change": vol + mar}, index=scen.index)
