"""Module "Luxury: clienteling".

Teaching page for Master Luxury students: segments, repeat purchase, time to
repeat, client lifetime value, revenue concentration, the effect of clienteling
actions (with a selection bias lesson) and discount discipline by channel.

All data come from data/luxury_clients.csv and data/luxury_orders.csv, generated
by data/make_luxury.py. Maison Aurele is an invented company.
"""

from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from modules.common import kicker, lesson, present

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

ACCENT = "#7a1f2b"
GREY = "#9a9590"
LIGHT = "#d9d4cf"
SEGMENT_ORDER = ["VIC", "Core", "New"]
SEGMENT_COLORS = {"VIC": ACCENT, "Core": "#5f5a55", "New": "#b8b2ac"}
ACTIONS = {
    "Advisor follow-up": "advisor_followup",
    "Private appointment": "private_appointment",
    "Loyalty programme": "loyalty_member",
}
TEMPLATE = "simple_white"


# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------
def _load_raw():
    clients = pd.read_csv(DATA_DIR / "luxury_clients.csv", parse_dates=["first_purchase_date"])
    orders = pd.read_csv(DATA_DIR / "luxury_orders.csv", parse_dates=["order_date"])
    return clients, orders


def _client_table(clients: pd.DataFrame, orders: pd.DataFrame) -> pd.DataFrame:
    """One row per client with repeat flag, days to repeat and revenue."""
    o = orders.sort_values(["client_id", "order_date"])
    o["rank"] = o.groupby("client_id").cumcount()
    first = o[o["rank"] == 0].set_index("client_id")["order_date"]
    second = o[o["rank"] == 1].set_index("client_id")["order_date"]
    days = (second - first.reindex(second.index)).dt.days

    out = clients.copy()
    out["days_to_repeat"] = out["client_id"].map(days)
    out["repeat_12m"] = (out["days_to_repeat"].notna() & (out["days_to_repeat"] <= 365)).astype(int)
    out["orders"] = out["client_id"].map(o.groupby("client_id").size()).fillna(0).astype(int)
    out["revenue_eur"] = out["client_id"].map(o.groupby("client_id")["net_sales_eur"].sum()).fillna(0)
    return out


def _pct(x: float, digits: int = 0) -> str:
    return f"{x * 100:.{digits}f}%"


def _eur(x: float) -> str:
    return f"EUR {x:,.0f}".replace(",", " ")


def _style(fig, height=360):
    fig.update_layout(
        template=TEMPLATE,
        height=height,
        margin=dict(l=10, r=10, t=30, b=10),
        font=dict(family="Georgia, 'Times New Roman', serif", size=13, color="#1a1a1a"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0, title=None),
    )
    return fig


def _top_share(revenue: pd.Series, share: float = 0.10) -> float:
    r = revenue.sort_values(ascending=False)
    n = max(1, int(round(len(r) * share)))
    total = r.sum()
    return float(r.head(n).sum() / total) if total else 0.0


def _bias_table(df: pd.DataFrame, col: str) -> pd.DataFrame:
    """Repeat rate with and without the action, inside each segment."""
    # reindex both axes: a filter can leave a segment, or a whole group, empty
    t = (df.groupby(["segment", col])["repeat_12m"].mean().unstack(col)
         .reindex(index=SEGMENT_ORDER, columns=[0, 1]))
    t = t.rename(columns={0: "without", 1: "with"})
    t["gap"] = t["with"] - t["without"]
    t["clients"] = df.groupby("segment").size().reindex(SEGMENT_ORDER)
    t["share_with_action"] = df.groupby("segment")[col].mean().reindex(SEGMENT_ORDER)
    return t


def _weighted_gap(t: pd.DataFrame) -> float:
    ok = t.dropna(subset=["gap"])
    return float((ok["gap"] * ok["clients"]).sum() / ok["clients"].sum()) if len(ok) else 0.0


# ---------------------------------------------------------------------------
# Page
# ---------------------------------------------------------------------------
def render() -> None:
    import streamlit as st

    @st.cache_data
    def load():
        clients, orders = _load_raw()
        return _client_table(clients, orders), orders

    clients_all, orders_all = load()

    # Headline computed on the full dataset
    top10_all = _top_share(clients_all["revenue_eur"])
    seg_rate_all = clients_all.groupby("segment")["repeat_12m"].mean()
    ratio = seg_rate_all["VIC"] / seg_rate_all["New"] if seg_rate_all["New"] else 0

    kicker(st, "LUXURY: CLIENTELING &middot; MAISON AURELE (FICTIONAL COMPANY, FICTIONAL DATA)")
    st.title(
        f"The top 10% of Maison Aurele clients bring {_pct(top10_all)} of revenue, "
        f"and VIC clients come back {ratio:.1f} times as often as new clients"
    )
    lesson(
        st,
        "Which clients should Maison Aurele's advisors look after first, and do clienteling actions "
        "(advisor follow-up, private appointments, loyalty programme) really make clients come back?",
        "We follow each client from the first purchase and check whether a second purchase happens within "
        "12 months. We compare segments on that repeat rate and on the revenue each client brings. To judge an "
        "action, we first compare clients with and without it (the naive comparison), then make the same "
        "comparison inside each segment, so that we compare like with like. The difference between the two "
        "results is selection bias.",
    )
    st.markdown(
        "**What you will learn:** how to measure repeat purchase and client value, "
        "how concentrated luxury revenue is, why a naive comparison can overstate the effect "
        "of a clienteling action, and how to check discount discipline by channel."
    )
    st.caption("Fictional data for teaching. Maison Aurele is an invented company.")

    n_clients = f"{len(clients_all):,}".replace(",", " ")
    n_orders = f"{len(orders_all):,}".replace(",", " ")
    with st.expander("How to read this page"):
        st.markdown(
            f"""
- **The business question.** Which clients should Maison Aurele look after, and do clienteling actions really make them come back?
- **The data.** {n_clients} clients who made a first purchase between January 2024 and June 2025, and their {n_orders} orders up to June 2026. Each client has a segment: **VIC** (very important client), **Core** (regular client) or **New** (first purchase recently).
- **Repeat purchase within 12 months** = the client made a second order no more than 365 days after the first one. Every client in the file can be observed for at least 12 months, so the rate is fair for everyone.
- **Client lifetime value (CLV)** here = net sales of the client over the observation window. It is a simple, backward looking proxy, not a forecast.
- **Discount discipline.** In luxury, discounts hurt the brand. We look at the share of orders sold with a discount, by channel.
- **Order of reading.** Scorecards first, then each figure from left to right, then the exercises. Each figure has a number and a caption that says what to look at.
"""
        )

    # ------------------------------------------------------------------ filter
    st.subheader("1. Choose the clients you look at")
    cities = sorted(clients_all["home_city"].unique())
    picked = st.multiselect(
        "Home city of the client (leave empty for all cities)",
        cities,
        default=[],
        key="lux_city",
    )
    clients = clients_all[clients_all["home_city"].isin(picked)] if picked else clients_all
    orders = orders_all[orders_all["client_id"].isin(clients["client_id"])]
    if clients.empty:
        st.info("No client matches this filter.")
        return

    # -------------------------------------------------------------- scorecards
    repeat_rate = clients["repeat_12m"].mean()
    median_days = clients["days_to_repeat"].median()
    clv = clients["revenue_eur"].mean()
    top10 = _top_share(clients["revenue_eur"])

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Clients", f"{len(clients):,}".replace(",", " "))
    c2.metric("Repeat within 12 months", _pct(repeat_rate))
    c3.metric("Median days to repeat", f"{median_days:.0f} days" if pd.notna(median_days) else "n/a")
    c4.metric("Revenue from top 10% clients", _pct(top10))
    st.caption(
        f"Average client lifetime value over the window: {_eur(clv)}. "
        "The scorecards follow the city filter above."
    )

    # ---------------------------------------------------- segments and repeat
    st.subheader("2. Who comes back, and how fast")
    seg = (
        clients.groupby("segment")
        .agg(
            clients=("client_id", "size"),
            repeat_rate=("repeat_12m", "mean"),
            median_days=("days_to_repeat", "median"),
            clv=("revenue_eur", "mean"),
            revenue=("revenue_eur", "sum"),
        )
        .reindex(SEGMENT_ORDER)
        .dropna(subset=["clients"])
    )
    seg["revenue_share"] = seg["revenue"] / seg["revenue"].sum()
    seg["client_share"] = seg["clients"] / seg["clients"].sum()

    left, right = st.columns(2)
    with left:
        s = seg.sort_values("repeat_rate", ascending=True)
        fig = go.Figure(
            go.Bar(
                x=s["repeat_rate"],
                y=s.index,
                orientation="h",
                marker_color=[SEGMENT_COLORS[i] for i in s.index],
                text=[_pct(v) for v in s["repeat_rate"]],
                textposition="outside",
                cliponaxis=False,
            )
        )
        fig.update_xaxes(tickformat=".0%", range=[0, 1], title="Repeat within 12 months")
        st.plotly_chart(_style(fig, 300), width="stretch")
        st.caption(
            "Figure 1. Repeat purchase rate within 12 months by segment, sorted. "
            f"VIC clients: {_pct(seg.loc['VIC', 'repeat_rate'])}, new clients: {_pct(seg.loc['New', 'repeat_rate'])}."
            if {"VIC", "New"} <= set(seg.index)
            else "Figure 1. Repeat purchase rate within 12 months by segment, sorted."
        )
    with right:
        rep = clients[clients["repeat_12m"] == 1]
        fig = px.box(
            rep,
            x="days_to_repeat",
            y="segment",
            color="segment",
            category_orders={"segment": SEGMENT_ORDER},
            color_discrete_map=SEGMENT_COLORS,
            points=False,
        )
        fig.update_layout(showlegend=False)
        fig.update_xaxes(title="Days between first and second order", range=[0, 370])
        fig.update_yaxes(title=None)
        st.plotly_chart(_style(fig, 300), width="stretch")
        st.caption(
            "Figure 2. Time to repeat, for clients who came back. The box holds the middle half of clients, "
            "the line inside is the median. The further left the box sits, the faster the segment returns."
        )

    # ----------------------------------------------------- value and concentration
    st.subheader("3. Where the value is")
    left, right = st.columns(2)
    with left:
        s = seg.sort_values("clv", ascending=True)
        fig = go.Figure(
            go.Bar(
                x=s["clv"],
                y=s.index,
                orientation="h",
                marker_color=[SEGMENT_COLORS[i] for i in s.index],
                text=[_eur(v) for v in s["clv"]],
                textposition="outside",
            )
        )
        fig.update_xaxes(title="Average net sales per client (EUR)", range=[0, s["clv"].max() * 1.3])
        st.plotly_chart(_style(fig, 300), width="stretch")
        lines = ", ".join(
            f"{i}: {_pct(seg.loc[i, 'client_share'])} of clients and {_pct(seg.loc[i, 'revenue_share'])} of revenue"
            for i in seg.index
        )
        st.caption(f"Figure 3. Client lifetime value by segment, sorted. {lines}.")
    with right:
        r = clients["revenue_eur"].sort_values(ascending=False).reset_index(drop=True)
        cum = pd.DataFrame(
            {
                "share_clients": (r.index + 1) / len(r),
                "share_revenue": r.cumsum() / r.sum(),
            }
        )
        fig = go.Figure()
        fig.add_trace(
            go.Scatter(x=cum["share_clients"], y=cum["share_revenue"], mode="lines", line=dict(color=ACCENT, width=2.5), name="Maison Aurele clients")
        )
        fig.add_trace(
            go.Scatter(x=[0, 1], y=[0, 1], mode="lines", line=dict(color=GREY, dash="dot"), name="If every client spent the same")
        )
        fig.add_vline(x=0.10, line=dict(color=LIGHT, width=1))
        fig.add_annotation(x=0.10, y=top10, text=f"Top 10%: {_pct(top10)} of revenue", showarrow=True, arrowhead=0, ax=60, ay=30)
        fig.update_xaxes(tickformat=".0%", title="Share of clients (from best to smallest)")
        fig.update_yaxes(tickformat=".0%", title="Cumulative share of revenue")
        st.plotly_chart(_style(fig, 300), width="stretch")
        st.caption(
            "Figure 4. Revenue concentration curve. The further the red line sits above the dotted line, "
            "the more revenue depends on a few clients."
        )

    # ------------------------------------------------------------ selection bias
    st.subheader("4. Do clienteling actions work? A lesson in selection bias")
    action_label = st.radio("Action to study", list(ACTIONS), horizontal=True, key="lux_action")
    col = ACTIONS[action_label]

    naive = clients.groupby(col)["repeat_12m"].mean().rename({0: "Without the action", 1: "With the action"})
    naive_gap = naive.get("With the action", float("nan")) - naive.get("Without the action", float("nan"))
    if pd.isna(naive_gap):
        st.info(f"Every selected client is in the same group for {action_label.lower()}, "
                "so there is nothing to compare. Add more cities in section 1.")
    table = _bias_table(clients, col)
    within_gap = _weighted_gap(table)

    left, right = st.columns(2)
    with left:
        n = naive.sort_values(ascending=True)
        fig = go.Figure(
            go.Bar(
                x=n.values,
                y=n.index,
                orientation="h",
                marker_color=[ACCENT if i == "With the action" else GREY for i in n.index],
                text=[_pct(v) for v in n.values],
                textposition="outside",
            )
        )
        fig.update_xaxes(tickformat=".0%", range=[0, 1], title="Repeat within 12 months")
        st.plotly_chart(_style(fig, 260), width="stretch")
        st.caption(
            f"Figure 5. Naive comparison for {action_label.lower()}: all clients mixed together. "
            + (f"Gap: {naive_gap * 100:+.1f} points." if pd.notna(naive_gap) else "Gap: n/a.")
        )
    with right:
        long = table[["without", "with"]].reset_index().melt(id_vars="segment", var_name="group", value_name="rate")
        long["group"] = long["group"].map({"without": "Without the action", "with": "With the action"})
        fig = px.bar(
            long,
            x="rate",
            y="segment",
            color="group",
            barmode="group",
            orientation="h",
            category_orders={"segment": SEGMENT_ORDER[::-1], "group": ["Without the action", "With the action"]},
            color_discrete_map={"Without the action": GREY, "With the action": ACCENT},
            text=long["rate"].map(lambda v: _pct(v) if pd.notna(v) else ""),
        )
        fig.update_traces(textposition="outside", cliponaxis=False)
        fig.update_xaxes(tickformat=".0%", range=[0, 1.05], title="Repeat within 12 months")
        fig.update_yaxes(title=None)
        st.plotly_chart(_style(fig, 260), width="stretch")
        st.caption(
            "Figure 6. The same comparison inside each segment. "
            f"Average gap, weighted by the number of clients: {within_gap * 100:+.1f} points."
        )

    share = table["share_with_action"]
    st.markdown(
        "" if pd.isna(naive_gap) else f"""
**Why the two figures disagree.** The naive gap is **{naive_gap * 100:+.1f} points**, the gap inside segments is
**{within_gap * 100:+.1f} points**. The action was not given at random: {_pct(share.get('VIC', 0))} of VIC clients received it,
against {_pct(share.get('New', 0))} of new clients. VIC clients come back often anyway. So the group "with the action" is
mostly made of clients who would have returned without it. This is **selection bias** (biais de sélection): the
difference comes from *who* received the action, not from the action itself.

**What to do with it.** Compare like with like (inside a segment), or better, run a test: pick clients at random,
give the action to half of them, and compare. Only then can you claim an effect.
"""
    )
    show = table.copy()
    show_fmt = pd.DataFrame(
        {
            "Clients": show["clients"].astype("Int64"),
            "Share who got the action": show["share_with_action"].map(_pct),
            "Repeat without": show["without"].map(lambda v: _pct(v, 1) if pd.notna(v) else "n/a"),
            "Repeat with": show["with"].map(lambda v: _pct(v, 1) if pd.notna(v) else "n/a"),
            "Gap (points)": show["gap"].map(lambda v: f"{v * 100:+.1f}" if pd.notna(v) else "n/a"),
        }
    )
    st.dataframe(show_fmt, width="stretch")
    st.caption(f"Table 1. Selection bias check for {action_label.lower()}, by segment.")

    # ---------------------------------------------------------- discount discipline
    st.subheader("5. Price and discount discipline")
    disc = (
        orders.assign(discounted=orders["discount_eur"] > 0)
        .groupby("channel")
        .agg(
            orders=("order_id", "size"),
            share_discounted=("discounted", "mean"),
            discount_eur=("discount_eur", "sum"),
            list_eur=("list_price_eur", "sum"),
        )
    )
    disc["discount_rate"] = disc["discount_eur"] / disc["list_eur"]
    d = disc.sort_values("share_discounted", ascending=True)
    fig = go.Figure(
        go.Bar(
            x=d["share_discounted"],
            y=d.index,
            orientation="h",
            marker_color=[ACCENT if v == d["share_discounted"].max() else GREY for v in d["share_discounted"]],
            text=[_pct(v, 1) for v in d["share_discounted"]],
            textposition="outside",
        )
    )
    fig.add_vline(x=0.10, line=dict(color="#1a1a1a", dash="dot", width=1))
    fig.add_annotation(x=0.10, y=1.08, yref="paper", text="10% internal guideline", showarrow=False, xanchor="left")
    fig.update_xaxes(tickformat=".0%", range=[0, d["share_discounted"].max() * 1.35], title="Share of orders sold with a discount")
    st.plotly_chart(_style(fig, 260), width="stretch")
    worst = disc["share_discounted"].idxmax()
    st.caption(
        f"Figure 7. Share of orders with a discount by channel, sorted. {worst} is the least disciplined channel: "
        f"{_pct(disc.loc[worst, 'share_discounted'], 1)} of its orders carry a discount, "
        f"for {_eur(disc.loc[worst, 'discount_eur'])} given away. The 10% guideline is an invented threshold for the exercise."
    )

    # ---------------------------------------------------------------- exercises
    st.subheader("6. Guided exercises")
    st.markdown("Try each question with the figures above, then open the answer. Answers use all cities.")

    s_all = clients_all.groupby("segment")["repeat_12m"].mean()
    st.markdown(
        "**Exercise 1. Value of a VIC.** Using Figure 3 with no city filter, how many new clients "
        "does it take to bring the same revenue as one VIC client?"
    )
    clv_all = clients_all.groupby("segment")["revenue_eur"].mean()
    with st.expander("Show the answer"):
        st.markdown(
            f"Average CLV of a VIC: {_eur(clv_all['VIC'])}. Average CLV of a new client: {_eur(clv_all['New'])}. "
            f"Ratio: {clv_all['VIC'] / clv_all['New']:.1f}. One VIC weighs as much as about "
            f"{clv_all['VIC'] / clv_all['New']:.0f} new clients. Losing one VIC is a real event; "
            f"their repeat rate ({_pct(s_all['VIC'])}) shows why advisors protect them."
        )

    st.markdown(
        "**Exercise 2. Selection bias.** Select *Loyalty programme* in section 4. A manager says: "
        "\"the loyalty programme raises repeat purchase by more than 20 points\". What do you answer?"
    )
    t_loy = _bias_table(clients_all, "loyalty_member")
    naive_loy = clients_all.groupby("loyalty_member")["repeat_12m"].mean()
    with st.expander("Show the answer"):
        st.markdown(
            f"The naive gap is {(naive_loy[1] - naive_loy[0]) * 100:+.1f} points, but inside segments the "
            f"weighted gap is only {_weighted_gap(t_loy) * 100:+.1f} points. Membership is far more common among the clients "
            f"who come back anyway ({_pct(t_loy.loc['VIC', 'share_with_action'])} of VIC are members, against "
            f"{_pct(t_loy.loc['New', 'share_with_action'])} of new clients). "
            "The programme may help a little, but most of the naive gap is selection bias. "
            "To know the true effect, invite a random half of eligible new clients and compare after 12 months."
        )

    st.markdown(
        "**Exercise 3. Discount discipline.** Which channels break the 10% guideline in Figure 7, "
        "and how much money was given away in discounts across all channels?"
    )
    disc_all = (
        orders_all.assign(discounted=orders_all["discount_eur"] > 0)
        .groupby("channel")
        .agg(share=("discounted", "mean"), discount_eur=("discount_eur", "sum"))
    )
    breaking = disc_all[disc_all["share"] > 0.10].sort_values("share", ascending=False)
    with st.expander("Show the answer"):
        lines = "; ".join(f"{c}: {_pct(r.share, 1)}" for c, r in breaking.iterrows())
        st.markdown(
            f"Channels above 10%: {lines if lines else 'none'}. "
            f"Total discounts given: {_eur(disc_all['discount_eur'].sum())}, of which "
            f"{_eur(breaking['discount_eur'].sum())} in the channels above the guideline. "
            "A luxury house would first review who may grant a discount in those channels, "
            "because every visible markdown teaches clients to wait for the next one."
        )

    present(st, [
        f"Open with concentration: the top 10% of clients bring {_pct(top10_all)} of revenue, so losing a few "
        "of them is a business event.",
        "Show who comes back and how fast (Figures 1 and 2), and the value of one VIC compared with one new client.",
        "Take one clienteling action and give both numbers: the naive gap and the gap inside segments. Explain "
        "in one sentence why they differ.",
        "Recommend a test, not a belief: give the action to a random half of eligible clients and measure the "
        "repeat rate after 12 months.",
        "End with discount discipline: name the channel above the guideline and what you would change.",
    ])
    st.caption("Fictional data for teaching. Maison Aurele is an invented company; "
               "any resemblance to a real company is accidental.")
