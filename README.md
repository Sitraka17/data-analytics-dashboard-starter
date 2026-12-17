# Data analytics dashboard starter

A Streamlit dashboard for a business-school data analytics course. Project groups fork it, replace the data with their own, and publish a live dashboard for free.

All bundled data is **fictional**, generated for teaching. Any resemblance to a real company is accidental.

## What is inside

Two example datasets, weekly, about one year each:

| File | Case | Columns |
|---|---|---|
| `data/luxe.csv` | Luxury skincare brand, four cities (Paris, Lille, Marseille, Milan), boutique and online | week, category, city, channel, orders, revenue_eur, avg_price_eur, returns, stockout_days |
| `data/retail.csv` | Retail purchasing, five suppliers, several stores | week, category, supplier, store, units_ordered, units_received, units_sold, unit_cost_eur, unit_price_eur, purchase_cost_eur, revenue_eur, lead_time_days, on_time, stockout_days |

The dashboard (`app.py`) shows:

1. A title that states one finding computed from the data.
2. Key figures (KPIs). Luxury: revenue, orders, average order value, return rate, stockout days. Retail: purchase cost, revenue, gross margin, on-time rate, fill rate (received / ordered), stockout days.
3. Figure 1: weekly trend split by a dimension you choose. Figures 2 and 3: sorted bar charts.
4. **Prediction and AI**
   - 8-week forecast: linear regression on the week number, with a 95% band.
   - Anomaly detection: weeks more than 2 standard deviations away from the 6-week rolling mean, with a likely reason in plain language.
   - Retail only: reorder point per supplier = forecast weekly demand x mean lead time (weeks) + safety stock, where safety stock = 1.65 x standard deviation of weekly demand x square root of lead time (weeks).
5. **Use your own data**: upload any CSV, pick a date column, a numeric metric and an optional category column, and get the same trend chart and forecast.

The calculations live in `analytics.py`, the page layout in `app.py`.

## Run it on your computer

You need Python 3.10 or later.

```bash
git clone https://github.com/<your-account>/data-analytics-dashboard-starter.git
cd data-analytics-dashboard-starter
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

Your browser opens at http://localhost:8501.

## Make it yours (for project groups)

1. Click **Fork** at the top of this page on GitHub. You now have your own copy.
2. Put your CSV in the `data/` folder. One row per week (or per day) and per category works best. Use a date column in the format `YYYY-MM-DD`.
3. In `analytics.py`, add your dataset to the `DATASETS` dictionary: the file name, the columns to filter on, and the metrics to plot.
4. Adapt `kpis()` and `finding()` to your business question. Keep the KPIs that a manager would act on.
5. Commit and push. If the app is deployed (see below), it updates by itself in about a minute.

Tip: before writing code, try your file in the **Use your own data** section of the live app.

## Publish it for free on Streamlit Community Cloud

1. Go to https://share.streamlit.io and sign in with your GitHub account.
2. Click **Create app** (or **New app**), then choose **Deploy a public app from GitHub**.
3. Repository: your fork. Branch: `main`. Main file path: `app.py`.
4. Optionally choose a short URL, then click **Deploy**.
5. Wait a few minutes for the first build. Share the link in your final presentation.

The app goes to sleep after a few days without visitors. Anyone who opens the link can wake it up with one click.

## Good practice

- Say where each number comes from. Every figure has a caption with its source.
- Never upload personal or confidential data to a public repository.
- A forecast is a hypothesis, not a promise. Explain its limits.

## Licence

MIT. Reuse freely for teaching and learning.
