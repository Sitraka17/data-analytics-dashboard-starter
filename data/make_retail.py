"""Generate the fictional store dataset for the "Retail: stores" module.

Maison Lorient is an invented fashion chain (12 stores in France and Italy).
Every number is simulated with a fixed seed, so the file is identical each run.

Run:  python data/make_retail.py
Writes: data/retail_stores.csv (one row per store) and
        data/retail_weekly.csv (one row per store and week, 52 weeks).
"""

from pathlib import Path

import numpy as np
import pandas as pd

SEED = 2026
OUT = Path(__file__).parent

# store_id, store, city, country, format, sales area (m2),
# base weekly footfall, base conversion, base basket (EUR), units per transaction,
# shrinkage rate, stock depth (weeks of cover target), markdown appetite
STORES = [
    ("S01", "Paris Marais", "Paris", "France", "Flagship", 420, 9800, 0.205, 118, 1.85, 0.011, 9, 0.16),
    ("S02", "Paris Saint-Lazare", "Paris", "France", "City", 310, 11800, 0.150, 84, 1.70, 0.019, 8, 0.21),
    ("S03", "Lyon Bellecour", "Lyon", "France", "City", 290, 6900, 0.190, 96, 1.80, 0.012, 10, 0.18),
    ("S04", "Bordeaux Sainte-Catherine", "Bordeaux", "France", "City", 260, 6400, 0.175, 92, 1.75, 0.014, 11, 0.19),
    ("S05", "Lille Grand Place", "Lille", "France", "City", 240, 6100, 0.165, 86, 1.72, 0.016, 12, 0.22),
    ("S06", "Nantes Graslin", "Nantes", "France", "City", 220, 4700, 0.185, 90, 1.78, 0.010, 10, 0.17),
    ("S07", "Marseille Prado", "Marseille", "France", "Mall", 350, 7600, 0.140, 78, 1.66, 0.024, 14, 0.27),
    ("S08", "Nice Massena", "Nice", "France", "City", 230, 5600, 0.170, 104, 1.70, 0.015, 11, 0.18),
    ("S09", "Milano Brera", "Milan", "Italy", "Flagship", 380, 8700, 0.215, 126, 1.90, 0.010, 9, 0.14),
    ("S10", "Roma Via del Corso", "Rome", "Italy", "City", 330, 10200, 0.160, 98, 1.74, 0.018, 10, 0.20),
    ("S11", "Torino Centro", "Turin", "Italy", "City", 250, 5000, 0.180, 94, 1.80, 0.013, 12, 0.19),
    ("S12", "Bologna Fiera Outlet", "Bologna", "Italy", "Outlet", 400, 6800, 0.230, 66, 2.20, 0.017, 16, 0.38),
]

COST_RATIO = 0.42  # cost of goods / sales at full price, a typical fashion margin


def seasonality(week_idx: np.ndarray) -> np.ndarray:
    """Weekly footfall index: January and July sales, a spring lift, a strong December."""
    w = week_idx
    idx = 1.0 + 0.08 * np.sin(2 * np.pi * (w - 10) / 52)
    idx += 0.22 * np.exp(-((w - 1) ** 2) / 6) + 0.20 * np.exp(-((w - 27) ** 2) / 6)  # sales periods
    idx += 0.45 * np.exp(-((w - 50) ** 2) / 4)  # Christmas
    return idx


def markdown_season(week_idx: np.ndarray) -> np.ndarray:
    """Extra markdown share during the January and summer sales."""
    w = week_idx
    return 0.25 * np.exp(-((w - 2) ** 2) / 8) + 0.25 * np.exp(-((w - 28) ** 2) / 8)


def main():
    rng = np.random.default_rng(SEED)
    weeks = pd.date_range("2026-01-05", periods=52, freq="W-MON")
    w_idx = np.arange(1, 53)
    season = seasonality(w_idx)
    md_season = markdown_season(w_idx)

    stores = pd.DataFrame(
        [s[:6] for s in STORES],
        columns=["store_id", "store", "city", "country", "format", "sales_area_m2"],
    )

    rows = []
    for (sid, name, city, country, fmt, area, foot, conv, basket, upt, shrink, cover, md) in STORES:
        footfall = foot * season * rng.normal(1.0, 0.06, 52)
        conversion = np.clip(conv * rng.normal(1.0, 0.05, 52) - 0.015 * (season - 1), 0.05, 0.45)
        transactions = np.round(footfall * conversion)
        units = np.round(transactions * upt * rng.normal(1.0, 0.03, 52))
        md_share = np.clip(md + md_season + rng.normal(0, 0.02, 52), 0.02, 0.85)
        # markdown lowers the average price paid
        basket_w = basket * rng.normal(1.0, 0.04, 52) * (1 - 0.35 * (md_share - md))
        sales = np.round(transactions * basket_w)
        markdown_sales = np.round(sales * md_share)
        full_price_equiv = sales + markdown_sales * 0.45  # sales value before discount
        cogs = np.round(full_price_equiv * COST_RATIO)
        shrinkage = np.round(sales * np.clip(shrink * rng.normal(1.0, 0.18, 52), 0.002, 0.06))
        avg_unit_cost = cogs / np.maximum(units, 1)
        stock_units = np.round(units * cover * rng.normal(1.0, 0.07, 52) * (1.25 - 0.25 * season))
        stock_cost = np.round(stock_units * avg_unit_cost)
        for i in range(52):
            rows.append(
                {
                    "week": weeks[i].date().isoformat(),
                    "store_id": sid,
                    "footfall": int(footfall[i]),
                    "transactions": int(transactions[i]),
                    "units_sold": int(units[i]),
                    "sales_eur": int(sales[i]),
                    "markdown_sales_eur": int(markdown_sales[i]),
                    "cogs_eur": int(cogs[i]),
                    "shrinkage_eur": int(shrinkage[i]),
                    "stock_units": int(stock_units[i]),
                    "stock_cost_eur": int(stock_cost[i]),
                }
            )

    weekly = pd.DataFrame(rows)
    stores.to_csv(OUT / "retail_stores.csv", index=False)
    weekly.to_csv(OUT / "retail_weekly.csv", index=False)
    print(f"Wrote {len(stores)} stores and {len(weekly)} store-weeks.")


if __name__ == "__main__":
    main()
