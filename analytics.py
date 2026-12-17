"""Data loading, KPIs, forecast, anomaly detection and reorder logic.

Kept separate from app.py so that each function can be tested without Streamlit.
"""

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression

DATA_DIR = Path(__file__).parent / "data"

DATASETS = {
    "Luxury skincare": {
        "file": "luxe.csv",
        "filters": ["city", "category", "channel"],
        "metrics": {
            "Revenue (EUR)": "revenue_eur",
            "Orders": "orders",
            "Returns": "returns",
            "Stockout days": "stockout_days",
        },
    },
    "Retail purchasing": {
        "file": "retail.csv",
        "filters": ["supplier", "store", "category"],
        "metrics": {
            "Revenue (EUR)": "revenue_eur",
            "Purchase cost (EUR)": "purchase_cost_eur",
            "Units sold": "units_sold",
            "Units ordered": "units_ordered",
            "Stockout days": "stockout_days",
        },
    },
}


def load_dataset(name: str) -> pd.DataFrame:
    df = pd.read_csv(DATA_DIR / DATASETS[name]["file"])
    df.columns = [c.strip() for c in df.columns]
    df["week"] = pd.to_datetime(df["week"])
    return df


def apply_filters(df: pd.DataFrame, selections: dict) -> pd.DataFrame:
    mask = pd.Series(True, index=df.index)
    for col, values in selections.items():
        if values:
            mask &= df[col].isin(values)
    return df[mask]


def safe_div(a, b):
    return float(a) / float(b) if b else float("nan")


def kpis(df: pd.DataFrame, name: str) -> list:
    """Return a list of (label, formatted value) pairs."""
    if df.empty:
        return []
    if name == "Luxury skincare":
        revenue = df["revenue_eur"].sum()
        orders = df["orders"].sum()
        return [
            ("Revenue", f"{revenue:,.0f} EUR"),
            ("Orders", f"{orders:,.0f}"),
            ("Average order value", f"{safe_div(revenue, orders):,.0f} EUR"),
            ("Return rate", f"{safe_div(df['returns'].sum(), orders):.1%}"),
            ("Stockout days", f"{df['stockout_days'].sum():,.0f}"),
        ]
    cost = df["purchase_cost_eur"].sum()
    revenue = df["revenue_eur"].sum()
    return [
        ("Purchase cost", f"{cost:,.0f} EUR"),
        ("Revenue", f"{revenue:,.0f} EUR"),
        ("Gross margin", f"{safe_div(revenue - cost, revenue):.1%}"),
        ("On-time rate", f"{df['on_time'].mean():.1%}"),
        ("Fill rate", f"{safe_div(df['units_received'].sum(), df['units_ordered'].sum()):.1%}"),
        ("Stockout days", f"{df['stockout_days'].sum():,.0f}"),
    ]


def finding(df: pd.DataFrame, name: str) -> str:
    """One sentence computed from the data, used as the page title."""
    if df.empty:
        return "No data matches the current filters."
    if name == "Luxury skincare":
        by_city = df.groupby("city")["revenue_eur"].sum().sort_values(ascending=False)
        share = by_city.iloc[0] / by_city.sum()
        weekly = df.groupby("week")["revenue_eur"].sum()
        half = len(weekly) // 2
        trend = safe_div(weekly.iloc[half:].mean() - weekly.iloc[:half].mean(), weekly.iloc[:half].mean())
        direction = "up" if trend >= 0 else "down"
        if len(by_city) == 1:
            return (f"In {by_city.index[0]}, weekly revenue is {direction} {abs(trend):.0%} "
                    "in the second half of the period.")
        return (
            f"{by_city.index[0]} brings {share:.0%} of revenue, and weekly revenue is "
            f"{direction} {abs(trend):.0%} in the second half of the period."
        )
    by_sup = df.groupby("supplier").agg(on_time=("on_time", "mean"), stockout=("stockout_days", "sum"))
    worst = by_sup["on_time"].idxmin()
    if len(by_sup) == 1:
        return (f"{worst} delivers {by_sup.loc[worst, 'on_time']:.0%} of orders on time, "
                f"with {by_sup.loc[worst, 'stockout']:,.0f} stockout days over the period.")
    return (
        f"{worst} is the least reliable supplier: {by_sup.loc[worst, 'on_time']:.0%} of deliveries "
        f"on time and {by_sup.loc[worst, 'stockout']:,.0f} stockout days."
    )


def weekly(df: pd.DataFrame, metric: str, date_col: str = "week", split: str | None = None) -> pd.DataFrame:
    keys = [pd.Grouper(key=date_col, freq="W-MON")] if split is None else [pd.Grouper(key=date_col, freq="W-MON"), split]
    out = df.groupby(keys)[metric].sum().reset_index()
    return out.rename(columns={date_col: "week"})


def forecast(series: pd.Series, horizon: int = 8) -> pd.DataFrame:
    """Linear regression on week index. 95% band = 1.96 x residual std.

    series: values indexed by weekly dates, in order.
    """
    series = series.dropna()
    y = series.to_numpy(dtype=float)
    x = np.arange(len(y)).reshape(-1, 1)
    model = LinearRegression().fit(x, y)
    resid_std = float(np.std(y - model.predict(x), ddof=1)) if len(y) > 2 else 0.0
    future_x = np.arange(len(y), len(y) + horizon).reshape(-1, 1)
    pred = model.predict(future_x)
    step = series.index[-1] - series.index[-2] if len(series) > 1 else pd.Timedelta(weeks=1)
    dates = [series.index[-1] + step * (i + 1) for i in range(horizon)]
    return pd.DataFrame(
        {
            "week": dates,
            "forecast": pred,
            "lower": pred - 1.96 * resid_std,
            "upper": pred + 1.96 * resid_std,
        }
    )


def anomalies(df: pd.DataFrame, metric: str, name: str | None = None, window: int = 6, z: float = 2.0) -> pd.DataFrame:
    """Weeks where the metric is more than z std away from its rolling mean."""
    s = df.groupby(pd.Grouper(key="week", freq="W-MON"))[metric].sum()
    mean = s.rolling(window, min_periods=window).mean().shift(1)
    # A flat history has no spread: no z-score can be computed, so no alert (avoids infinite scores).
    std = s.rolling(window, min_periods=window).std().shift(1).replace(0, np.nan)
    dev = (s - mean) / std
    flagged = dev[dev.abs() > z].dropna()
    rows = []
    for week, score in flagged.items():
        wk = df[df["week"] == week]
        reasons = []
        if "stockout_days" in df.columns and (metric == "stockout_days" or score < 0):
            so = wk["stockout_days"].sum()
            typical = df.groupby("week")["stockout_days"].sum().median()
            if so > max(typical * 2, 1):
                reasons.append(f"stockout days high that week ({so:.0f} vs {typical:.0f} usually)")
        if "on_time" in df.columns and wk["on_time"].mean() < df["on_time"].mean() - 0.15:
            reasons.append(f"late deliveries ({wk['on_time'].mean():.0%} on time)")
        if "returns" in df.columns and metric != "returns":
            r = safe_div(wk["returns"].sum(), wk["orders"].sum())
            base = safe_div(df["returns"].sum(), df["orders"].sum())
            if r > base * 1.5 and r > 0:
                reasons.append(f"return rate high ({r:.1%} vs {base:.1%})")
        if week.month == 12 and score > 0:
            reasons.append("December gift season")
        if not reasons:
            reasons.append("unusual peak, look for a promotion, event or bulk order" if score > 0 else "unusual dip, look for a supply issue or a holiday")
        rows.append(
            {
                "week": week.date(),
                "value": round(float(s[week]), 1),
                "6-week average": round(float(mean[week]), 1),
                "deviation (std)": round(float(score), 2),
                "likely reason": "; ".join(reasons),
            }
        )
    return pd.DataFrame(rows, columns=["week", "value", "6-week average", "deviation (std)", "likely reason"])


def reorder_suggestions(df: pd.DataFrame, service_z: float = 1.65) -> pd.DataFrame:
    """Per supplier: forecast weekly demand x lead time (weeks) + safety stock."""
    rows = []
    for supplier, g in df.groupby("supplier"):
        demand = g.groupby(pd.Grouper(key="week", freq="W-MON"))["units_sold"].sum()
        if len(demand) < 3:
            continue
        fc = forecast(demand, horizon=1)["forecast"].iloc[0]
        fc = max(fc, 0.0)
        lt_weeks = g["lead_time_days"].mean() / 7
        safety = service_z * demand.std(ddof=1) * np.sqrt(lt_weeks)
        rows.append(
            {
                "supplier": supplier,
                "forecast weekly demand (units)": round(fc),
                "mean lead time (weeks)": round(lt_weeks, 1),
                "safety stock (units)": round(safety),
                "reorder point (units)": round(fc * lt_weeks + safety),
                "on-time rate": f"{g['on_time'].mean():.0%}",
            }
        )
    cols = ["supplier", "forecast weekly demand (units)", "mean lead time (weeks)", "safety stock (units)",
            "reorder point (units)", "on-time rate"]
    if not rows:
        return pd.DataFrame(columns=cols)
    return pd.DataFrame(rows, columns=cols).sort_values("reorder point (units)", ascending=False).reset_index(drop=True)
