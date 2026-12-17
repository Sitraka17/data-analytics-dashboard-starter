"""Real companies: public figures.

Every number on this page comes from data/real_companies.csv, which holds figures
taken from each company's published annual results, with the source link of every row.
This is the only page of the app with real data.
"""

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go

from modules.common import kicker, lesson, present

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "real_companies.csv"
ACCENT = "#7a1f2b"
GREY = "#b9b9b9"

# Sector family from the first word of the sector column.
FAMILY = {
    "Luxury": "Luxury",
    "Beauty": "Beauty",
    "Retail": "Retail",
    "Supplier": "Supplier (manufacturer)",
}


def _family(sector: str) -> str:
    for key, label in FAMILY.items():
        if sector.startswith(key):
            return label
    return "Other"


def load() -> pd.DataFrame:
    df = pd.read_csv(DATA_FILE)
    df["family"] = df["sector"].map(_family)
    df["label"] = df["company"] + " (" + df["fiscal_year"].str.extract(r"(FY\s?\d+|\d{4})", expand=False).fillna("") + ")"
    df["revenue_per_employee_k_eur"] = df["revenue_m_eur"] * 1000 / df["employees"]
    df["revenue_per_store_m_eur"] = df["revenue_m_eur"] / df["stores"]
    df["net_margin_pct"] = df["net_income_m_eur"] / df["revenue_m_eur"] * 100
    return df


def _style(fig, height=420):
    fig.update_layout(
        template="simple_white",
        height=height,
        margin=dict(l=10, r=10, t=10, b=10),
        font=dict(family="Helvetica, Arial, sans-serif", size=13, color="#1a1a1a"),
        showlegend=False,
    )
    return fig


def _hbar(s: pd.Series, fmt, highlight=None, height=420):
    s = s.dropna().sort_values()
    colours = [ACCENT if (highlight is None or i in highlight) else GREY for i in s.index]
    fig = go.Figure(go.Bar(x=s.values, y=s.index, orientation="h", marker_color=colours,
                           text=[fmt(v) for v in s.values], textposition="outside", cliponaxis=False))
    lo = min(0, s.min())
    fig.update_xaxes(visible=False, range=[lo * 1.3, s.max() * 1.25])
    return _style(fig, height)


def render() -> None:
    import streamlit as st

    def caption(n, text):
        st.caption(f"**Figure {n}.** {text}")

    df = load()

    kicker(st, "REAL COMPANIES &middot; PUBLISHED ANNUAL RESULTS, EACH ROW SOURCED")

    top_rev = df.loc[df["revenue_m_eur"].idxmax()]
    top_m = df.loc[df["operating_margin_pct"].idxmax()]
    low_m = df.loc[df["operating_margin_pct"].idxmin()]
    st.title(f"{top_m['company']} earns {top_m['operating_margin_pct']:.0f} cents of operating profit per euro of sales; "
             f"{low_m['company']} earns {low_m['operating_margin_pct']:.1f} cents")

    st.info("These figures are real. Each one comes from the company's published annual results, and the "
            "link to the source document is in Table 1. Everything else in this app is fictional.")
    lesson(
        st,
        "Why does a luxury house such as Hermès keep about 41 cents of operating profit on each euro of sales "
        "while a food retailer such as Carrefour keeps under 3, and what does each business model need "
        "(people, stores, stock) to make its revenue?",
        "We take figures exactly as each company published them, convert nothing except H&M (from SEK), and "
        "compute only simple ratios: net margin = net income / revenue, revenue per employee, revenue per store. "
        "Fiscal years and definitions differ between companies (recurring operating income, EBIT, operating "
        "result from activity), so read the note of each row before you compare two numbers.",
    )
    st.markdown(
        f"{len(df)} companies: luxury groups, beauty, retailers and one supplier. "
        "Fiscal years do not all end on 31 December (Richemont ends in March, Inditex in January, "
        "H&M in November, IKEA in August), so the fiscal year is shown next to every company. "
        "Compare orders of magnitude and business models, not exact rankings."
    )

    families = ["All"] + sorted(df["family"].unique())
    fam = st.radio("Filter: sector", families, horizontal=True, key="real_family")
    d = df if fam == "All" else df[df["family"] == fam]
    if fam != "All":
        top_rev = d.loc[d["revenue_m_eur"].idxmax()]
        dm = d.dropna(subset=["operating_margin_pct"])
        if not dm.empty:
            top_m = dm.loc[dm["operating_margin_pct"].idxmax()]
            low_m = dm.loc[dm["operating_margin_pct"].idxmin()]

    c1, c2, c3 = st.columns(3)
    c1.metric("Largest revenue", f"{top_rev['revenue_m_eur'] / 1000:,.1f} bn EUR")
    c1.caption(f"{top_rev['company']}, {top_rev['fiscal_year']}")
    c2.metric("Highest operating margin", f"{top_m['operating_margin_pct']:.1f} %")
    c2.caption(f"{top_m['company']}, {top_m['fiscal_year']}")
    c3.metric("Lowest operating margin", f"{low_m['operating_margin_pct']:.1f} %")
    c3.caption(f"{low_m['company']}, {low_m['fiscal_year']}")

    st.divider()

    # Figure 1: revenue ----------------------------------------------------
    st.subheader("Revenue")
    s = d.set_index("label")["revenue_m_eur"] / 1000
    st.plotly_chart(_hbar(s, lambda v: f"{v:,.1f} bn", height=40 * len(s) + 80), width="stretch")
    caption(1, "Revenue in billion EUR, sorted, with the fiscal year in brackets. "
               "H&M reports in SEK: converted at about 11.13 SEK per EUR. Source: annual results, links in Table 1.")

    # Figure 2: margins ----------------------------------------------------
    st.subheader("Operating margin and net margin")
    m = d.dropna(subset=["operating_margin_pct"]).sort_values("operating_margin_pct")
    fig2 = go.Figure()
    fig2.add_trace(go.Bar(y=m["label"], x=m["operating_margin_pct"], orientation="h", name="Operating margin",
                          marker_color=ACCENT, text=[f"{v:.1f} %" for v in m["operating_margin_pct"]],
                          textposition="outside", cliponaxis=False))
    fig2.add_trace(go.Bar(y=m["label"], x=m["net_margin_pct"], orientation="h", name="Net margin",
                          marker_color=GREY, text=[f"{v:.1f} %" for v in m["net_margin_pct"]],
                          textposition="outside", cliponaxis=False))
    fig2.update_layout(barmode="group", showlegend=True,
                       legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, title=None))
    hi = max(m["operating_margin_pct"].max(), m["net_margin_pct"].max())
    fig2.update_xaxes(title="% of revenue", range=[min(0, m["net_margin_pct"].min()) * 1.6, hi * 1.25])
    _style(fig2, height=55 * len(m) + 100)
    fig2.update_layout(showlegend=True)
    st.plotly_chart(fig2, width="stretch")
    missing = d[d["operating_margin_pct"].isna()]["company"].tolist()
    caption(2, "Operating margin (operating income / revenue, as published) and net margin "
               "(net income / revenue, computed here), sorted by operating margin. "
               + (f"Not shown: {', '.join(missing)} (no operating income published). " if missing else "")
               + "Net income includes one-off items, which is why it can differ a lot from operating income.")

    # Figure 3: productivity -----------------------------------------------
    left, right = st.columns(2)
    with left:
        st.subheader("Revenue per employee")
        e = d.set_index("label")["revenue_per_employee_k_eur"].dropna()
        if e.empty:
            st.info("No headcount published for the companies of this filter.")
        else:
            st.plotly_chart(_hbar(e, lambda v: f"{v:,.0f} k", height=40 * len(e) + 80), width="stretch")
            no_e = d[d["employees"].isna()]["company"].tolist()
            caption(3, "Revenue per employee in thousand EUR = revenue / employees. "
                       "H&M counts full-time equivalents (94,744), not people. "
                       + (f"No headcount published: {', '.join(no_e)}." if no_e else ""))
    with right:
        st.subheader("Revenue per store")
        p = d.set_index("label")["revenue_per_store_m_eur"].dropna()
        if p.empty:
            st.info("No store count published for the companies of this filter.")
        else:
            st.plotly_chart(_hbar(p, lambda v: f"{v:,.1f} m", height=40 * len(p) + 80), width="stretch")
            caption(4, "Revenue per store in million EUR = total revenue / number of stores. "
                       "Total revenue includes online and wholesale sales, so this overstates what one store sells. "
                       "Store counts are not defined the same way everywhere (franchised stores, other formats).")

    st.divider()

    # Table 1 ----------------------------------------------------------------
    st.subheader("All figures with their sources")
    t = d[["company", "sector", "fiscal_year", "revenue_m_eur", "operating_margin_pct", "net_income_m_eur",
           "employees", "stores", "source_url", "note"]].sort_values("revenue_m_eur", ascending=False)
    st.dataframe(
        t, hide_index=True, width="stretch",
        column_config={
            "company": "Company",
            "sector": "Sector",
            "fiscal_year": "Fiscal year",
            "revenue_m_eur": st.column_config.NumberColumn("Revenue (m EUR)", format="%,.0f"),
            "operating_margin_pct": st.column_config.NumberColumn("Operating margin (%)", format="%.1f"),
            "net_income_m_eur": st.column_config.NumberColumn("Net income (m EUR)", format="%,.0f"),
            "employees": st.column_config.NumberColumn("Employees", format="%,.0f"),
            "stores": st.column_config.NumberColumn("Stores", format="%,.0f"),
            "source_url": st.column_config.LinkColumn("Source", display_text="Open the report"),
            "note": st.column_config.TextColumn("Note", width="large"),
        },
    )
    st.caption("**Table 1.** Published annual results, one row per company. Empty cells: the figure is not "
               "in the published results. The note explains each number and gives one fact to remember.")

    st.divider()

    # Exercises --------------------------------------------------------------
    st.header("Exercises")
    h = df.set_index("company")
    herm, car = h.loc["Hermès"], h.loc["Carrefour"]
    st.markdown(
        f"**Exercise 1. Why is the Hermès margin so high?** Hermès earns an operating margin of "
        f"{herm['operating_margin_pct']:.1f} % ({herm['fiscal_year']}), Carrefour "
        f"{car['operating_margin_pct']:.2f} % ({car['fiscal_year']}). "
        "Give three reasons, using the words price, scarcity and distribution. "
        "Then compute how much operating profit each company makes on a sale of 1,000 EUR."
    )
    with st.expander("Hint and answer"):
        st.markdown(
            f"On 1,000 EUR of sales: Hermès {herm['operating_margin_pct'] * 10:,.0f} EUR, "
            f"Carrefour {car['operating_margin_pct'] * 10:,.1f} EUR. "
            "Luxury sells at a price far above the cost of making the product, keeps supply scarce "
            "(waiting lists, no discounts) and sells mostly in its own stores. A food retailer sells "
            "branded goods that customers can buy elsewhere, so it competes on price and lives on volume. "
            "See the notes in Table 1 for gross margins (Inditex 58.3 %, Carrefour 19.5 %)."
        )

    ps = df.dropna(subset=["stores"]).set_index("company")["revenue_per_store_m_eur"].sort_values(ascending=False)
    st.markdown(
        "**Exercise 2. Revenue per store.** Using Figure 4, rank the companies by revenue per store. "
        "Why does a luxury group with fewer stores not always come first? "
        "Which numbers would you need to compare like with like?"
    )
    with st.expander("Hint and answer"):
        st.markdown(
            "Ranking (million EUR per store): "
            + ", ".join(f"{c} {v:,.1f}" for c, v in ps.items()) + ". "
            "The ratio mixes very different things: IKEA stores are huge warehouses, Fnac Darty counts "
            "franchised stores, LVMH revenue includes wines, spirits and perfumes sold in other shops, and "
            "Prada's year-end store count includes 220 Versace stores whose sales are in revenue for one month only. "
            "To compare like with like you need sales made in own stores only, and sales area in square metres "
            "(sales per square metre, as on the Retail page)."
        )

    present(st, [
        "Pick two companies with different business models (for example Hermès and Carrefour, or Inditex and H&M) "
        "and give both margins with their fiscal year.",
        "Explain the gap with the business model: price level, scarcity, own stores or not, gross margin "
        "(read the notes in Table 1).",
        "Add one productivity ratio (revenue per employee or per store) and say what it hides.",
        "Cite your source: company, document and fiscal year, as in Table 1. Never compare two figures "
        "without checking that they measure the same thing.",
    ])
