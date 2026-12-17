"""Generate the fictional purchasing dataset used by modules/purchasing.py.

Buyer: "Brisset Retail", an invented home and fashion retailer.
All supplier names are invented. Fictional data for teaching.

Run:  python data/make_purchasing.py
Outputs (same folder):
    purchasing_suppliers.csv  one row per supplier (master data)
    purchasing_orders.csv     one row per purchase order, Jan to Dec 2026
    purchasing_tco.csv        cost components for 3 competing suppliers
"""

from pathlib import Path

import numpy as np
import pandas as pd

SEED = 20261217
OUT = Path(__file__).parent

# Invented supplier names (checked to avoid well-known brands).
SUPPLIERS = [
    ("Vellard Home", "Home textiles", "Portugal"),
    ("Maison Aurele", "Leather goods", "France"),
    ("Tissages Corbin", "Home textiles", "France"),
    ("Ostrava Glassworks Kolda", "Tableware", "Czechia"),
    ("Lumeira Ceramica", "Tableware", "Portugal"),
    ("Bremond Packaging", "Packaging", "France"),
    ("Kartonaj Yildem", "Packaging", "Turkey"),
    ("Saverno Pelletteria", "Leather goods", "Italy"),
    ("Nordlys Candle Works", "Home fragrance", "Denmark"),
    ("Ferrand et Mazel", "Furniture", "France"),
    ("Hollbeck Timber", "Furniture", "Poland"),
    ("Quanzhou Brightway Textile", "Apparel", "China"),
    ("Dhaka Rivermill Garments", "Apparel", "Bangladesh"),
    ("Anadol Knit", "Apparel", "Turkey"),
    ("Casavel Lighting", "Lighting", "Spain"),
    ("Lumio Brenner", "Lighting", "Germany"),
    ("Pradelle Parfums Sud", "Home fragrance", "France"),
    ("Gessano Marmi", "Tableware", "Italy"),
    ("Tannerie Vauquois", "Leather goods", "France"),
    ("Hanoi Greenleaf Rattan", "Furniture", "Vietnam"),
    ("Mirelle Bijoux", "Accessories", "France"),
    ("Valdoro Accessori", "Accessories", "Italy"),
    ("Shenzhen Kelvio Electronics", "Small electricals", "China"),
    ("Brugmann Elektro", "Small electricals", "Germany"),
    ("Logistica Ferraz", "Transport services", "Spain"),
    ("Transports Ollivet", "Transport services", "France"),
    ("Imprimerie Castagne", "Printed media", "France"),
    ("Druckhaus Wellner", "Printed media", "Germany"),
    ("Linhas Amaral", "Home textiles", "Portugal"),
    ("Sokolov Woodcraft", "Furniture", "Poland"),
    ("Kanpur Loomcraft", "Home textiles", "India"),
    ("Ateliers Roussange", "Accessories", "France"),
    ("Cerámicas Valtierra", "Tableware", "Spain"),
    ("Ecopak Morvan", "Packaging", "France"),
    ("Dongguan Yuehai Plastics", "Packaging", "China"),
    ("Hartwell Cleaning Supplies", "Store supplies", "United Kingdom"),
    ("Fournitures Daubry", "Store supplies", "France"),
    ("Securis Gardiennage Lemaire", "Store services", "France"),
    ("Nettoyage Pradier", "Store services", "France"),
    ("Kolmar Display Systems", "Store fixtures", "Germany"),
]

# Supply risk drivers by category (1 = easy to replace, 10 = hard).
CATEGORY_RISK = {
    "Leather goods": 8, "Home fragrance": 6, "Lighting": 5, "Furniture": 6,
    "Tableware": 5, "Home textiles": 4, "Apparel": 4, "Accessories": 6,
    "Small electricals": 7, "Packaging": 2, "Transport services": 3,
    "Printed media": 2, "Store supplies": 1, "Store services": 2,
    "Store fixtures": 7,
}
FAR_COUNTRIES = {"China", "Bangladesh", "India", "Vietnam"}


def main() -> None:
    rng = np.random.default_rng(SEED)
    n = len(SUPPLIERS)

    # Spend follows a Pareto-like shape: a few suppliers weigh a lot.
    weights = rng.pareto(1.1, n) + 0.05
    weights = weights / weights.sum()
    annual_target = 18_000_000  # EUR, fictional annual purchase budget

    rows = []
    for i, (name, cat, country) in enumerate(SUPPLIERS):
        base = CATEGORY_RISK[cat]
        risk = base + (1.5 if country in FAR_COUNTRIES else 0) + rng.normal(0, 0.8)
        rows.append({
            "supplier_id": f"S{i + 1:02d}",
            "supplier": name,
            "category": cat,
            "country": country,
            "supply_risk_score": int(np.clip(round(risk), 1, 10)),
            "lead_time_days": int(rng.integers(35, 75) if country in FAR_COUNTRIES else rng.integers(5, 25)),
        })
    sup = pd.DataFrame(rows)

    # Purchase orders over 12 months of 2026.
    po_rows = []
    po_id = 1
    for i, s in sup.iterrows():
        target = annual_target * weights[i]
        n_po = int(np.clip(round(target / 60_000), 6, 90))
        on_time_p = float(np.clip(rng.normal(0.88, 0.07), 0.6, 0.99))
        fill_p = float(np.clip(rng.normal(0.96, 0.03), 0.82, 1.0))
        defect_p = float(np.clip(rng.normal(0.012, 0.01), 0.001, 0.06))
        price_drift = float(rng.normal(0.01, 0.025))
        unit_price_cents = int(rng.integers(300, 9000))
        for _ in range(n_po):
            order_date = pd.Timestamp("2026-01-01") + pd.Timedelta(days=int(rng.integers(0, 365)))
            qty = max(10, int(round(target / n_po / (unit_price_cents / 100) * rng.uniform(0.6, 1.4))))
            promised = order_date + pd.Timedelta(days=int(s.lead_time_days))
            late_days = 0 if rng.random() < on_time_p else int(rng.integers(1, 15))
            delivered = promised + pd.Timedelta(days=late_days)
            qty_delivered = qty if rng.random() < fill_p else int(qty * rng.uniform(0.7, 0.98))
            qty_defective = int(rng.binomial(qty_delivered, defect_p))
            invoiced = int(round(unit_price_cents * (1 + price_drift + rng.normal(0, 0.01))))
            po_rows.append({
                "po_id": f"PO{po_id:05d}",
                "supplier_id": s.supplier_id,
                "order_date": order_date.date().isoformat(),
                "promised_date": promised.date().isoformat(),
                "delivery_date": delivered.date().isoformat(),
                "qty_ordered": qty,
                "qty_delivered": qty_delivered,
                "qty_defective": qty_defective,
                "unit_price_agreed_cents": unit_price_cents,
                "unit_price_invoiced_cents": invoiced,
                "spend_eur": int(round(qty_delivered * invoiced / 100)),
            })
            po_id += 1
    po = pd.DataFrame(po_rows).sort_values(["order_date", "po_id"]).reset_index(drop=True)

    # Total cost of ownership: one cushion cover, 3 competing suppliers,
    # cost components per 1,000 units delivered to the warehouse (EUR).
    tco = pd.DataFrame([
        {"supplier": "Kanpur Loomcraft", "purchase_price": 2350, "transport": 420,
         "customs_duties": 280, "quality_inspection": 160, "defect_cost": 190,
         "inventory_holding": 230, "admin_and_travel": 120},
        {"supplier": "Linhas Amaral", "purchase_price": 3050, "transport": 110,
         "customs_duties": 0, "quality_inspection": 60, "defect_cost": 70,
         "inventory_holding": 90, "admin_and_travel": 70},
        {"supplier": "Vellard Home", "purchase_price": 2780, "transport": 140,
         "customs_duties": 0, "quality_inspection": 80, "defect_cost": 110,
         "inventory_holding": 110, "admin_and_travel": 80},
    ])

    sup.to_csv(OUT / "purchasing_suppliers.csv", index=False)
    po.to_csv(OUT / "purchasing_orders.csv", index=False)
    tco.to_csv(OUT / "purchasing_tco.csv", index=False)
    print(f"{len(sup)} suppliers, {len(po)} purchase orders, spend {po.spend_eur.sum():,} EUR")


if __name__ == "__main__":
    main()
