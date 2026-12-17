"""Generate the fictional clienteling dataset for the "Luxury: clienteling" module.

Maison Aurele is an invented luxury house. Every client, order and amount below
is generated with a fixed random seed so that the files are reproducible.

Run:  python data/make_luxury.py
Writes: data/luxury_clients.csv and data/luxury_orders.csv

Teaching design (on purpose):
- Repeat purchase depends mostly on the client segment (VIC, Core, New).
- Clienteling actions (advisor follow-up, private appointment, loyalty programme)
  are given mostly to VIC and Core clients. Their true effect is small.
- A naive "with action vs without action" comparison therefore shows a large gap,
  while the comparison inside each segment shows a small one (selection bias).
"""

from pathlib import Path

import numpy as np
import pandas as pd

SEED = 2037
N_CLIENTS = 3000
OUT = Path(__file__).parent

rng = np.random.default_rng(SEED)

SEGMENTS = {
    # share of clients, base 12-month repeat probability, mean days to repeat,
    # median basket (EUR), extra orders after the repeat (Poisson mean)
    "VIC": dict(share=0.08, base=0.72, days=70, basket=3800, extra=4.0),
    "Core": dict(share=0.40, base=0.40, days=130, basket=1300, extra=1.5),
    "New": dict(share=0.52, base=0.14, days=190, basket=650, extra=0.4),
}

# Probability that a client receives each action, by segment (targeting)
TARGETING = {
    "advisor_followup": {"VIC": 0.90, "Core": 0.50, "New": 0.10},
    "private_appointment": {"VIC": 0.75, "Core": 0.25, "New": 0.04},
    "loyalty_member": {"VIC": 0.85, "Core": 0.55, "New": 0.15},
}
# True uplift on the repeat probability (percentage points)
UPLIFT = {"advisor_followup": 0.05, "private_appointment": 0.04, "loyalty_member": 0.02}

CITIES = ["Paris", "Milan", "London", "Geneva", "Dubai", "Tokyo"]
CHANNELS = ["Boutique", "E-commerce", "Travel retail"]
# Channel mix by segment and discount probability by channel
CHANNEL_MIX = {"VIC": [0.80, 0.12, 0.08], "Core": [0.60, 0.25, 0.15], "New": [0.40, 0.35, 0.25]}
DISCOUNT_PROB = {"Boutique": 0.04, "E-commerce": 0.14, "Travel retail": 0.27}
DISCOUNT_RATES = [0.10, 0.15, 0.20, 0.30]

START = pd.Timestamp("2024-01-01")
FIRST_END = pd.Timestamp("2025-06-30")
OBS_END = pd.Timestamp("2026-06-30")


def main() -> None:
    names = list(SEGMENTS)
    seg = rng.choice(names, size=N_CLIENTS, p=[SEGMENTS[s]["share"] for s in names])
    span = (FIRST_END - START).days
    first = START + pd.to_timedelta(rng.integers(0, span + 1, N_CLIENTS), unit="D")

    clients = pd.DataFrame(
        {
            "client_id": [f"C{i:05d}" for i in range(1, N_CLIENTS + 1)],
            "segment": seg,
            "home_city": rng.choice(CITIES, size=N_CLIENTS),
            "first_purchase_date": first,
        }
    )
    for action, probs in TARGETING.items():
        p = clients["segment"].map(probs).to_numpy()
        clients[action] = (rng.random(N_CLIENTS) < p).astype(int)

    p_repeat = clients["segment"].map({s: v["base"] for s, v in SEGMENTS.items()}).to_numpy()
    for action, up in UPLIFT.items():
        p_repeat = p_repeat + up * clients[action].to_numpy()
    repeats = rng.random(N_CLIENTS) < np.clip(p_repeat, 0, 0.98)

    orders = []
    oid = 1

    def add_order(cid, s, date):
        nonlocal oid
        channel = rng.choice(CHANNELS, p=CHANNEL_MIX[s])
        list_price = int(round(rng.lognormal(np.log(SEGMENTS[s]["basket"]), 0.45), -1))
        if rng.random() < DISCOUNT_PROB[channel]:
            discount = int(round(list_price * rng.choice(DISCOUNT_RATES)))
        else:
            discount = 0
        orders.append(
            dict(
                order_id=f"O{oid:06d}",
                client_id=cid,
                order_date=date.date().isoformat(),
                channel=channel,
                list_price_eur=list_price,
                discount_eur=discount,
                net_sales_eur=list_price - discount,
            )
        )
        oid += 1

    for row, rep in zip(clients.itertuples(index=False), repeats):
        s = row.segment
        add_order(row.client_id, s, row.first_purchase_date)
        if not rep:
            continue
        # Second order within 12 months of the first one
        gap = int(min(364, max(7, rng.exponential(SEGMENTS[s]["days"]))))
        d = row.first_purchase_date + pd.Timedelta(days=gap)
        add_order(row.client_id, s, d)
        # Further orders until the end of the observation window
        for _ in range(rng.poisson(SEGMENTS[s]["extra"])):
            d = d + pd.Timedelta(days=int(max(10, rng.exponential(SEGMENTS[s]["days"]))))
            if d > OBS_END:
                break
            add_order(row.client_id, s, d)

    clients["first_purchase_date"] = clients["first_purchase_date"].dt.date.astype(str)
    clients.to_csv(OUT / "luxury_clients.csv", index=False)
    pd.DataFrame(orders).to_csv(OUT / "luxury_orders.csv", index=False)
    print(f"{len(clients)} clients, {len(orders)} orders written to {OUT}")


if __name__ == "__main__":
    main()
