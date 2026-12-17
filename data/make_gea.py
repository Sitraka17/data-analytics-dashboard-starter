"""Generate the fictional monthly accounts of Vellard Home (GEA module).

Vellard Home is an invented home goods SME. All figures are fictional and
produced by a seeded random generator, so the CSV is reproducible:

    python data/make_gea.py

Output: data/gea_monthly.csv, one row per month, amounts in EUR (integers).
"""

from pathlib import Path

import numpy as np
import pandas as pd

SEED = 2026
OUT = Path(__file__).parent / "gea_monthly.csv"


def build() -> pd.DataFrame:
    rng = np.random.default_rng(SEED)
    months = pd.date_range("2024-01-01", "2026-12-01", freq="MS")
    n = len(months)
    t = np.arange(n)

    # Seasonality of a home goods shop: strong in spring and before Christmas.
    season = np.array([0.82, 0.80, 0.95, 1.02, 1.05, 0.98,
                       0.90, 0.85, 1.00, 1.05, 1.20, 1.38])
    seas = season[months.month - 1]

    # Volume grows about 9% a year; average price rises slowly.
    units = 5200 * (1.09 ** (t / 12)) * seas * rng.normal(1, 0.04, n)
    price = 58 * (1.025 ** (t / 12)) * rng.normal(1, 0.01, n)
    revenue = units * price

    # Purchase cost per unit rises faster than price (supplier inflation).
    unit_cost = 31 * (1.045 ** (t / 12)) * rng.normal(1, 0.015, n)
    cogs = units * unit_cost

    # Fixed costs: staff steps up when the team is hired, rent and overheads.
    headcount = np.where(t < 12, 11, np.where(t < 24, 13, 15))
    staff = headcount * 3900 * rng.normal(1, 0.01, n)
    other = (36000 + 0.03 * revenue) * rng.normal(1, 0.03, n)
    depreciation = np.where(t < 18, 6200, 7400).astype(float)

    # Working capital balances at month end.
    dso = np.linspace(28, 41, n) + rng.normal(0, 1.5, n)   # customers pay later
    dio = np.linspace(62, 74, n) + rng.normal(0, 2.0, n)   # more stock
    dpo = np.linspace(45, 40, n) + rng.normal(0, 1.5, n)   # suppliers pay sooner
    receivables = revenue * 12 / 365 * dso
    inventory = cogs * 12 / 365 * dio
    purchases = cogs * rng.normal(1.02, 0.02, n)
    payables = purchases * 12 / 365 * dpo

    df = pd.DataFrame({
        "month": months.strftime("%Y-%m-%d"),
        "units_sold": units,
        "revenue_eur": revenue,
        "cogs_eur": cogs,
        "staff_eur": staff,
        "other_costs_eur": other,
        "depreciation_eur": depreciation,
        "purchases_eur": purchases,
        "receivables_eur": receivables,
        "inventory_eur": inventory,
        "payables_eur": payables,
        "headcount": headcount,
    })
    num = df.columns.drop("month")
    df[num] = df[num].round(0).astype(int)
    return df


if __name__ == "__main__":
    data = build()
    data.to_csv(OUT, index=False)
    print(f"Wrote {len(data)} rows to {OUT}")
