"""Data analytics dashboard starter.

Run locally:  streamlit run app.py
All bundled data is fictional and made for teaching.
"""

import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import streamlit as st

from analytics import (
    DATASETS,
    anomalies,
    apply_filters,
    finding,
    forecast,
    kpis,
    load_dataset,
    reorder_suggestions,
    weekly,
)

ACCENT = "#7a1f2b"
PALETTE = ["#7a1f2b", "#1f3a5f", "#5b6b3a", "#8a6d3b", "#4a4a4a", "#9c6b7a", "#2f6f73"]

st.set_page_config(page_title="Data analytics dashboard starter", layout="wide")


def style(fig, height=380):
    fig.update_layout(
        template="simple_white",
        height=height,
        margin=dict(l=10, r=10, t=10, b=10),
        font=dict(family="Helvetica, Arial, sans-serif", size=13, color="#1a1a1a"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, title=None),
        colorway=PALETTE,
    )
    return fig


def caption(n, text):
    st.caption(f"**Figure {n}.** {text}")


@st.cache_data
def cached(name):
    return load_dataset(name)


def forecast_figure(history: pd.Series, fc: pd.DataFrame, label: str):
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=list(fc["week"]) + list(fc["week"][::-1]),
        y=list(fc["upper"]) + list(fc["lower"][::-1]),
        fill="toself", fillcolor="rgba(122,31,43,0.12)", line=dict(width=0),
        name="95% band", hoverinfo="skip",
    ))
    fig.add_trace(go.Scatter(x=history.index, y=history.values, mode="lines",
                             line=dict(color="#1a1a1a", width=2), name="History"))
    # Dotted prediction line, joined to the last real week so the eye reads one continuous story.
    fx = [history.index[-1]] + list(fc["week"])
    fy = [history.values[-1]] + list(fc["forecast"])
    fig.add_trace(go.Scatter(x=fx, y=fy, mode="lines+markers",
                             line=dict(color=ACCENT, width=3, dash="dot"),
                             marker=dict(size=6, color=ACCENT), name="Prediction"))
    fig.add_vline(x=history.index[-1], line=dict(color="#888888", width=1, dash="dot"))
    fig.update_yaxes(title=label)
    return style(fig)


# Sidebar ------------------------------------------------------------------
st.sidebar.markdown("### Dataset")
name = st.sidebar.radio("Choose a dataset", list(DATASETS), label_visibility="collapsed")
cfg = DATASETS[name]
df_all = cached(name)

st.sidebar.markdown("### Filters")
selections = {}
for col in cfg["filters"]:
    options = sorted(df_all[col].unique())
    selections[col] = st.sidebar.multiselect(col.capitalize(), options, placeholder="All")
df = apply_filters(df_all, selections)

st.sidebar.markdown("### Chart settings")
metric_label = st.sidebar.selectbox("Weekly metric", list(cfg["metrics"]))
metric = cfg["metrics"][metric_label]
split = st.sidebar.selectbox("Split Figure 1 by", cfg["filters"])

st.sidebar.markdown("---")
st.sidebar.caption("All bundled data is fictional, generated for teaching. Any resemblance to a real company is accidental.")

# Header -------------------------------------------------------------------
st.markdown(f"<p style='color:{ACCENT};margin-bottom:0;font-size:0.9rem;letter-spacing:0.05em'>"
            f"{name.upper()} &middot; FICTIONAL DATA</p>", unsafe_allow_html=True)
st.title(finding(df, name))

if df.empty:
    st.warning("No rows match the filters. Clear a filter in the sidebar.")
    st.stop()

period = f"{df['week'].min():%d %b %Y} to {df['week'].max():%d %b %Y}"
st.caption(f"Period: {period}. {len(df):,} rows after filters.")

# KPIs ---------------------------------------------------------------------
cols = st.columns(len(kpis(df, name)))
for c, (label, value) in zip(cols, kpis(df, name)):
    c.metric(label, value)

st.divider()

# Figure 1 -----------------------------------------------------------------
st.subheader("Weekly trend")
w = weekly(df, metric, split=split)
fig1 = px.line(w, x="week", y=metric, color=split, labels={metric: metric_label, "week": ""})
# Dotted 8-week prediction for each line, in the same colour as its history.
colours = {tr.name: tr.line.color for tr in fig1.data}
for key, part in w.groupby(split):
    hist_s = part.set_index("week")[metric].sort_index()
    if len(hist_s) >= 4:
        f = forecast(hist_s, horizon=8)
        fig1.add_trace(go.Scatter(
            x=[hist_s.index[-1]] + list(f["week"]), y=[hist_s.values[-1]] + list(f["forecast"]),
            mode="lines", line=dict(color=colours.get(str(key)), width=2, dash="dot"),
            name=f"{key} (prediction)", showlegend=False))
st.plotly_chart(style(fig1), width="stretch")
caption(1, f"Weekly {metric_label.lower()} by {split}; dotted lines are an 8-week prediction (linear trend). "
           f"Source: fictional {name.lower()} dataset.")

# Figures 2 and 3 ----------------------------------------------------------
left, right = st.columns(2)
if name == "Luxury skincare":
    a = df.groupby("category")["revenue_eur"].sum().sort_values()
    b = df.groupby("city").apply(lambda g: g["returns"].sum() / g["orders"].sum(), include_groups=False).sort_values()
    t2, t3 = "Revenue by category (EUR)", "Return rate by city"
    fmt3 = ".1%"
else:
    a = (df.groupby("supplier")["revenue_eur"].sum() - df.groupby("supplier")["purchase_cost_eur"].sum()).sort_values()
    b = df.groupby("supplier")["on_time"].mean().sort_values()
    t2, t3 = "Gross margin by supplier (EUR)", "On-time delivery rate by supplier"
    fmt3 = ".0%"

with left:
    st.subheader(t2)
    fig2 = go.Figure(go.Bar(x=a.values, y=a.index, orientation="h", marker_color=ACCENT,
                            text=[f"{v:,.0f}" for v in a.values], textposition="outside"))
    st.plotly_chart(style(fig2, 320), width="stretch")
    caption(2, f"{t2}, sorted. Filters applied.")
with right:
    st.subheader(t3)
    fig3 = go.Figure(go.Bar(x=b.values, y=b.index, orientation="h", marker_color="#1f3a5f",
                            text=[format(v, fmt3) for v in b.values], textposition="outside"))
    fig3.update_xaxes(tickformat=fmt3)
    st.plotly_chart(style(fig3, 320), width="stretch")
    caption(3, f"{t3}, sorted. Filters applied.")

st.divider()

# Prediction and AI --------------------------------------------------------
st.header("Prediction and AI")
st.markdown(
    "Three simple models that a business team can explain in a meeting. "
    "They are a starting point: question them, test them, improve them."
)

st.subheader("a. 8-week forecast")
hist = weekly(df, metric).set_index("week")[metric]
fc = forecast(hist, horizon=8)
st.plotly_chart(forecast_figure(hist, fc, metric_label), width="stretch")
caption(4, f"Weekly {metric_label.lower()} with an 8-week linear forecast. Shaded area: 95% band "
           "(plus or minus 1.96 times the standard deviation of past errors).")
with st.expander("How it works"):
    st.markdown(
        "A linear regression is fitted on the week number (1, 2, 3, ...). "
        "The line is extended 8 weeks ahead. The band shows how far past weeks were from the line. "
        "Limits: no seasonality, no promotions, no price effects."
    )

st.subheader("b. Anomaly detection")
an = anomalies(df, metric, name)
if an.empty:
    st.info(f"No week deviates more than 2 standard deviations from its 6-week rolling mean for {metric_label.lower()}.")
else:
    st.dataframe(an, hide_index=True, width="stretch")
st.caption(f"**Table 1.** Weeks where {metric_label.lower()} is more than 2 standard deviations away "
           "from the mean of the 6 previous weeks, with a likely reason read from the same data.")

if name == "Retail purchasing":
    st.subheader("c. Reorder suggestion per supplier")
    ro = reorder_suggestions(df)
    st.dataframe(ro, hide_index=True, width="stretch")
    st.caption("**Table 2.** Reorder point = forecast weekly demand x mean lead time in weeks + safety stock. "
               "Safety stock = 1.65 x std of weekly demand x square root of lead time in weeks "
               "(about 95% service level).")

st.divider()

# Use your own data --------------------------------------------------------
st.header("Use your own data")
st.markdown("Upload a CSV with at least a date column and a numeric column. Nothing is stored.")
up = st.file_uploader("CSV file", type=["csv"])
if up is not None:
    try:
        raw = pd.read_csv(up, sep=None, engine="python")
    except Exception as exc:  # noqa: BLE001
        st.error(f"Could not read the file: {exc}")
        st.stop()
    st.dataframe(raw.head(10), width="stretch")
    numeric_cols = raw.select_dtypes("number").columns.tolist()
    if not numeric_cols:
        st.error("No numeric column found.")
        st.stop()
    c1, c2, c3 = st.columns(3)
    date_col = c1.selectbox("Date column", raw.columns.tolist())
    num_col = c2.selectbox("Numeric metric", numeric_cols)
    cat_col = c3.selectbox("Category column (optional)", ["(none)"] + raw.columns.tolist())
    data = raw.copy()
    data[date_col] = pd.to_datetime(data[date_col], errors="coerce", dayfirst=False)
    data = data.dropna(subset=[date_col])
    if data.empty:
        st.error("The date column could not be read as dates.")
        st.stop()
    split_col = None if cat_col == "(none)" else cat_col
    wu = weekly(data, num_col, date_col=date_col, split=split_col)
    figu = px.line(wu, x="week", y=num_col, color=split_col, labels={"week": ""})
    st.plotly_chart(style(figu), width="stretch")
    caption(5, f"Weekly sum of {num_col}" + (f" by {split_col}" if split_col else "") + ". Source: your file.")
    hu = weekly(data, num_col, date_col=date_col).set_index("week")[num_col]
    if len(hu) >= 4:
        st.plotly_chart(forecast_figure(hu, forecast(hu, 8), num_col), width="stretch")
        caption(6, f"8-week linear forecast of {num_col} with 95% band. Source: your file.")
    else:
        st.info("At least 4 weeks of data are needed for a forecast.")

st.markdown("---")
st.caption("Teaching starter. Fictional data. Fork it, swap the CSV, and make it yours.")
