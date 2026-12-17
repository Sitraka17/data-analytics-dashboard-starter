"""GEA module: management accounting for a fictional SME, Vellard Home.

Call render() from a Streamlit page. Every number on the page is computed
from data/gea_monthly.csv, produced by data/make_gea.py (fictional data).
"""

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go

from modules.common import kicker, lesson, present

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "gea_monthly.csv"
COMPANY = "Vellard Home"
ACCENT = "#7a1f2b"
GREY = "#8c8c8c"
LIGHT = "#c9c3bd"
TEMPLATE = "simple_white"


# ---------------------------------------------------------------- data

def _load_raw() -> pd.DataFrame:
    df = pd.read_csv(DATA_FILE, parse_dates=["month"])
    df["year"] = df["month"].dt.year
    return df


def annual_accounts(df: pd.DataFrame) -> pd.DataFrame:
    """Simplified income statement and working capital, one row per year."""
    flows = ["units_sold", "revenue_eur", "cogs_eur", "staff_eur",
             "other_costs_eur", "depreciation_eur", "purchases_eur"]
    a = df.groupby("year")[flows].sum()
    year_end = df.sort_values("month").groupby("year").last()
    a["receivables_eur"] = year_end["receivables_eur"]
    a["inventory_eur"] = year_end["inventory_eur"]
    a["payables_eur"] = year_end["payables_eur"]
    a["headcount"] = year_end["headcount"]

    a["gross_margin_eur"] = a["revenue_eur"] - a["cogs_eur"]
    a["ebitda_eur"] = a["gross_margin_eur"] - a["staff_eur"] - a["other_costs_eur"]
    a["operating_income_eur"] = a["ebitda_eur"] - a["depreciation_eur"]

    a["gross_margin_rate"] = a["gross_margin_eur"] / a["revenue_eur"]
    a["ebitda_margin"] = a["ebitda_eur"] / a["revenue_eur"]
    a["operating_margin"] = a["operating_income_eur"] / a["revenue_eur"]
    a["staff_ratio"] = a["staff_eur"] / a["revenue_eur"]
    a["revenue_per_employee"] = a["revenue_eur"] / a["headcount"]

    a["dso"] = a["receivables_eur"] / a["revenue_eur"] * 365
    a["dio"] = a["inventory_eur"] / a["cogs_eur"] * 365
    a["dpo"] = a["payables_eur"] / a["purchases_eur"] * 365
    a["ccc"] = a["dso"] + a["dio"] - a["dpo"]

    # Break-even model: COGS is the variable cost, everything else is fixed.
    a["fixed_costs_eur"] = a["staff_eur"] + a["other_costs_eur"] + a["depreciation_eur"]
    a["avg_price"] = a["revenue_eur"] / a["units_sold"]
    a["unit_var_cost"] = a["cogs_eur"] / a["units_sold"]
    a["cm_ratio"] = a["gross_margin_eur"] / a["revenue_eur"]
    a["breakeven_revenue"] = a["fixed_costs_eur"] / a["cm_ratio"]
    a["margin_of_safety"] = (a["revenue_eur"] - a["breakeven_revenue"]) / a["revenue_eur"]
    a["operating_leverage"] = a["gross_margin_eur"] / a["operating_income_eur"]
    return a


def breakeven(fixed: float, price: float, unit_cost: float, units: float) -> dict:
    """Break-even in units and EUR, and margin of safety at a given volume."""
    unit_cm = price - unit_cost
    if unit_cm <= 0:
        return {"unit_cm": unit_cm, "be_units": float("inf"),
                "be_revenue": float("inf"), "mos": float("-inf"),
                "profit": units * unit_cm - fixed}
    be_units = fixed / unit_cm
    return {"unit_cm": unit_cm, "be_units": be_units,
            "be_revenue": be_units * price,
            "mos": (units - be_units) / units,
            "profit": units * unit_cm - fixed}


def headline(a: pd.DataFrame) -> str:
    first, last = a.index.min(), a.index.max()
    growth = a.loc[last, "revenue_eur"] / a.loc[first, "revenue_eur"] - 1
    m0, m1 = a.loc[first, "operating_margin"], a.loc[last, "operating_margin"]
    verb = "grew" if growth >= 0 else "fell"
    if m1 < m0:
        link, move = "but its operating margin fell", "from"
    else:
        link, move = "and its operating margin rose", "from"
    return (f"{COMPANY}: revenue {verb} {abs(growth):.0%} between {first} and {last}, "
            f"{link} {move} {m0:.1%} to {m1:.1%}")


# ---------------------------------------------------------------- format

def eur(x: float) -> str:
    return f"EUR {x:,.0f}"


def eur2(x: float) -> str:
    return f"EUR {x:,.2f}"


def eur_k(x: float) -> str:
    return f"EUR {x / 1000:,.0f} k"


def pct(x: float, d: int = 1) -> str:
    return f"{x:.{d}%}"


def _style(fig: go.Figure, height: int = 380) -> go.Figure:
    fig.update_layout(template=TEMPLATE, height=height,
                      margin=dict(l=10, r=10, t=30, b=10),
                      font=dict(size=13), legend=dict(orientation="h", y=-0.15))
    return fig


# ---------------------------------------------------------------- page

def render() -> None:
    import streamlit as st

    load = st.cache_data(_load_raw)
    df = load()
    a = annual_accounts(df)
    years = list(a.index)
    first = years[0]

    kicker(st, f"GEA: MANAGEMENT ACCOUNTING &middot; {COMPANY.upper()} (FICTIONAL COMPANY, FICTIONAL DATA)")
    st.title(headline(a))
    lesson(
        st,
        f"{COMPANY} sells more every year. Is it also earning more on each euro of sales, "
        "and how much cash does its growth absorb?",
        "We rebuild a simplified income statement from 36 months of accounts, then read three things: "
        "the margins (what is left of each euro after each type of cost), the break-even point "
        "(the sales level where profit is zero, assuming the cost of goods is the only variable cost) "
        "and the cash conversion cycle (how many days of activity the company must finance itself). "
        "Every number is computed from the data, so you can redo it in a spreadsheet.",
    )
    st.markdown(
        "**What you will learn:** read a simplified income statement, find the "
        "break-even point, measure the cash tied up in working capital and explain "
        "the key ratios a finance manager watches."
    )

    with st.expander("How to read this page"):
        st.markdown(
            f"""
1. **{COMPANY}** is an invented SME that sells home goods (36 months of fictional data).
2. Pick a **year** below. The scorecards compare it with the year before.
3. Figures and tables are numbered. Each caption says what the chart shows.
4. Amounts are in euros, excluding VAT. Days are computed on a 365-day year
   with **year-end balances**.
5. The break-even section is a simulator: move the sliders and watch the numbers change.
6. Try the exercises at the bottom before opening the answers.
"""
        )

    year = st.selectbox("Year analysed", years, index=len(years) - 1, key="gea_year")
    r = a.loc[year]
    prev = a.loc[year - 1] if (year - 1) in a.index else None

    # ---- scorecards
    st.subheader("1. Scorecards")
    c1, c2, c3, c4 = st.columns(4)

    def delta(col, kind):
        if prev is None:
            return None
        d = r[col] - prev[col]
        if kind == "eur":
            return f"{d / prev[col]:+.1%} vs {year - 1}"
        if kind == "pp":
            return f"{d * 100:+.1f} pts vs {year - 1}"
        return f"{d:+.0f} days vs {year - 1}"

    c1.metric("Revenue", eur_k(r["revenue_eur"]), delta("revenue_eur", "eur"))
    c2.metric("Gross margin rate", pct(r["gross_margin_rate"]), delta("gross_margin_rate", "pp"))
    c3.metric("Operating margin", pct(r["operating_margin"]), delta("operating_margin", "pp"))
    c4.metric("Cash conversion cycle", f"{r['ccc']:.0f} days", delta("ccc", "days"),
              delta_color="inverse")

    # ---- income statement
    st.subheader("2. Simplified income statement")
    lines = [
        ("Revenue", "revenue_eur", 1),
        ("Cost of goods sold (COGS)", "cogs_eur", -1),
        ("Gross margin", "gross_margin_eur", 1),
        ("Staff costs", "staff_eur", -1),
        ("Other operating costs", "other_costs_eur", -1),
        ("EBITDA", "ebitda_eur", 1),
        ("Depreciation", "depreciation_eur", -1),
        ("Operating income (EBIT)", "operating_income_eur", 1),
    ]
    table = pd.DataFrame(
        {str(y): [eur(s * a.loc[y, c]) for _, c, s in lines] for y in years},
        index=[label for label, _, _ in lines],
    )
    table["% of revenue, " + str(year)] = [
        pct(s * r[c] / r["revenue_eur"]) for _, c, s in lines
    ]
    st.dataframe(table, width="stretch")
    st.caption("Table 1. Simplified income statement of Vellard Home by year. "
               "Costs are shown with a minus sign.")

    wf = go.Figure(go.Waterfall(
        orientation="v",
        measure=["absolute", "relative", "total", "relative", "relative",
                 "total", "relative", "total"],
        x=["Revenue", "COGS", "Gross margin", "Staff", "Other costs",
           "EBITDA", "Depreciation", "Operating income"],
        y=[r["revenue_eur"], -r["cogs_eur"], 0, -r["staff_eur"],
           -r["other_costs_eur"], 0, -r["depreciation_eur"], 0],
        text=[eur_k(v) for v in [r["revenue_eur"], -r["cogs_eur"], r["gross_margin_eur"],
                                 -r["staff_eur"], -r["other_costs_eur"], r["ebitda_eur"],
                                 -r["depreciation_eur"], r["operating_income_eur"]]],
        textposition="outside",
        increasing=dict(marker=dict(color=GREY)),
        decreasing=dict(marker=dict(color=LIGHT)),
        totals=dict(marker=dict(color=ACCENT)),
        connector=dict(line=dict(color=LIGHT, width=1)),
    ))
    wf.update_yaxes(title="EUR", tickformat=",.0f")
    st.plotly_chart(_style(wf, 420), width="stretch", key="gea_fig1")
    st.caption(f"Figure 1. From revenue to operating income in {year}. Bar labels are in EUR thousand (k), the axis in EUR. "
               "Dark red bars: revenue and subtotals; light bars: costs.")

    m = df.copy()
    m["gross_margin_rate"] = (m["revenue_eur"] - m["cogs_eur"]) / m["revenue_eur"]
    m["ebitda_margin"] = (m["revenue_eur"] - m["cogs_eur"] - m["staff_eur"]
                          - m["other_costs_eur"]) / m["revenue_eur"]
    tr = go.Figure()
    tr.add_scatter(x=m["month"], y=m["gross_margin_rate"], name="Gross margin rate",
                   mode="lines", line=dict(color=ACCENT, width=2))
    tr.add_scatter(x=m["month"], y=m["ebitda_margin"], name="EBITDA margin",
                   mode="lines", line=dict(color=GREY, width=2))
    tr.update_yaxes(tickformat=".0%", title="% of revenue", rangemode="tozero")
    st.plotly_chart(_style(tr), width="stretch", key="gea_fig2")
    g0 = m.loc[m["year"] == first, "gross_margin_rate"].mean()
    g1 = m.loc[m["year"] == years[-1], "gross_margin_rate"].mean()
    p0, p1 = a.loc[first, "avg_price"], a.loc[years[-1], "avg_price"]
    u0, u1 = a.loc[first, "unit_var_cost"], a.loc[years[-1], "unit_var_cost"]
    why = (f"the unit purchase cost rose {u1 / u0 - 1:+.1%} while the average price moved {p1 / p0 - 1:+.1%}"
           if g1 < g0 else
           f"the average price moved {p1 / p0 - 1:+.1%} and the unit purchase cost {u1 / u0 - 1:+.1%}")
    st.caption(f"Figure 2. Monthly margins, {first} to {years[-1]}. The average monthly "
               f"gross margin rate moves from {pct(g0)} to {pct(g1)}: {why}.")

    # ---- break-even
    st.subheader("3. Break-even point and margin of safety")
    st.markdown(
        "Simplifying assumption: **COGS is the only variable cost**; staff, other "
        "costs and depreciation are treated as fixed for the year. "
        f"Base case: {year} actuals, {r['units_sold']:,.0f} units sold at an average "
        f"price of {eur2(r['avg_price'])} and a unit purchase cost of "
        f"{eur2(r['unit_var_cost'])}."
    )
    base_fixed = float(r["fixed_costs_eur"])
    s1, s2 = st.columns(2)
    fixed_k = s1.slider("Annual fixed costs (EUR k)",
                        min_value=int(base_fixed * 0.6 / 1000),
                        max_value=int(base_fixed * 1.4 / 1000),
                        value=int(round(base_fixed / 1000)), step=10, key="gea_fixed")
    price_chg = s2.slider("Change in average selling price (%)", -20, 20, 0, 1,
                          key="gea_price")
    fixed = fixed_k * 1000.0
    price = r["avg_price"] * (1 + price_chg / 100)
    be = breakeven(fixed, price, r["unit_var_cost"], r["units_sold"])

    b1, b2, b3, b4 = st.columns(4)
    b1.metric("Unit contribution margin", eur2(be["unit_cm"]))
    if be["unit_cm"] > 0:
        b2.metric("Break-even volume", f"{be['be_units']:,.0f} units")
        b3.metric("Break-even revenue", eur_k(be["be_revenue"]))
        b4.metric("Margin of safety", pct(be["mos"]))
    else:
        b2.metric("Break-even volume", "not reachable")
        b3.metric("Break-even revenue", "not reachable")
        b4.metric("Margin of safety", "n/a")
    st.markdown(f"Operating income at the same volume: **{eur(be['profit'])}**. "
                "Volume is kept constant: in real life a price rise would usually cost "
                "some sales.")

    q_max = r["units_sold"] * 1.5
    qs = [q_max * i / 50 for i in range(51)]
    bf = go.Figure()
    bf.add_scatter(x=qs, y=[q * price for q in qs], name="Revenue", mode="lines",
                   line=dict(color=ACCENT, width=2))
    bf.add_scatter(x=qs, y=[fixed + q * r["unit_var_cost"] for q in qs],
                   name="Total costs", mode="lines", line=dict(color=GREY, width=2))
    bf.add_scatter(x=qs, y=[fixed] * len(qs), name="Fixed costs", mode="lines",
                   line=dict(color=LIGHT, width=1.5, dash="dot"))
    bf.add_vline(x=r["units_sold"], line=dict(color="#1a1a1a", width=1, dash="dash"),
                 annotation_text="Actual volume", annotation_position="top left")
    if be["unit_cm"] > 0 and be["be_units"] <= q_max:
        bf.add_scatter(x=[be["be_units"]], y=[be["be_revenue"]], mode="markers",
                       name="Break-even point",
                       marker=dict(color=ACCENT, size=10, symbol="diamond"))
    bf.update_xaxes(title="Units sold per year", tickformat=",.0f")
    bf.update_yaxes(title="EUR", tickformat=",.0f")
    st.plotly_chart(_style(bf, 420), width="stretch", key="gea_fig3")
    st.caption("Figure 3. Break-even chart with your slider values. Profit is the gap "
               "between the revenue line and the total cost line, right of the "
               "break-even point.")

    # ---- working capital
    st.subheader("4. Working capital: how long is cash tied up?")
    st.markdown(
        "**Cash conversion cycle (CCC) = receivable days + inventory days "
        "minus payable days.** It counts the days between paying suppliers and "
        "being paid by customers. The longer it is, the more cash the business needs."
    )
    wc = pd.DataFrame({
        "component": ["Receivable days (DSO)", "Inventory days (DIO)", "Payable days (DPO)"],
        "first": [a.loc[first, "dso"], a.loc[first, "dio"], a.loc[first, "dpo"]],
        "sel": [r["dso"], r["dio"], r["dpo"]],
    }).sort_values("sel", ascending=True)
    wf2 = go.Figure()
    if year != first:
        wf2.add_bar(y=wc["component"], x=wc["first"], orientation="h", name=str(first),
                    marker_color=LIGHT, text=[f"{v:.0f}" for v in wc["first"]],
                    textposition="outside")
    wf2.add_bar(y=wc["component"], x=wc["sel"], orientation="h", name=str(year),
                marker_color=ACCENT, text=[f"{v:.0f}" for v in wc["sel"]],
                textposition="outside")
    wf2.update_layout(barmode="group")
    wf2.update_xaxes(title="Days")
    st.plotly_chart(_style(wf2, 320), width="stretch", key="gea_fig4")
    cash_per_day = r["revenue_eur"] / 365
    st.caption(
        f"Figure 4. Working capital days, {year}"
        + (f" compared with {first}" if year != first else "")
        + f", sorted by length. CCC in {year}: {r['ccc']:.0f} days"
        + (f" against {a.loc[first, 'ccc']:.0f} in {first}" if year != first else "")
        + f". One day of revenue is worth about {eur(cash_per_day)}."
    )

    # ---- ratios
    st.subheader("5. Key ratios with plain definitions")
    ratios = [
        ("Gross margin rate", "gross_margin_rate", "pct",
         "Gross margin / revenue. What is left of each euro of sales after paying for the goods."),
        ("EBITDA margin", "ebitda_margin", "pct",
         "EBITDA / revenue. Operating profit before depreciation: close to the cash produced by the business."),
        ("Operating margin", "operating_margin", "pct",
         "Operating income / revenue. Profit from the core business, after depreciation."),
        ("Staff cost ratio", "staff_ratio", "pct",
         "Staff costs / revenue. Share of sales used to pay the team."),
        ("Revenue per employee", "revenue_per_employee", "eur",
         "Revenue / year-end headcount. A simple productivity measure."),
        ("Margin of safety", "margin_of_safety", "pct",
         "(Revenue minus break-even revenue) / revenue. How much sales can fall before a loss."),
        ("Operating leverage", "operating_leverage", "x",
         "Contribution margin / operating income. A 1% change in sales moves operating income by this many %."),
        ("Cash conversion cycle", "ccc", "days",
         "DSO + DIO minus DPO. Days of activity the business must finance itself."),
    ]

    def fmt(v, kind):
        if kind == "pct":
            return pct(v)
        if kind == "eur":
            return eur(v)
        if kind == "x":
            return f"{v:.2f}x"
        return f"{v:.0f} days"

    rt = pd.DataFrame(
        {**{str(y): [fmt(a.loc[y, c], k) for _, c, k, _ in ratios] for y in years},
         "Definition": [d for _, _, _, d in ratios]},
        index=[n for n, _, _, _ in ratios],
    )
    st.dataframe(rt, width="stretch")
    st.caption("Table 2. Key management ratios of Vellard Home by year.")

    # ---- exercises
    st.subheader("6. Guided exercises")
    last = years[-1]
    L = a.loc[last]

    st.markdown(f"**Exercise 1.** Using Table 1, compute the gross margin rate of {last}. "
                f"Did it improve compared with {first}?")
    with st.expander("Show the answer to exercise 1"):
        st.markdown(
            f"Gross margin = {eur(L['revenue_eur'])} minus {eur(L['cogs_eur'])} = "
            f"{eur(L['gross_margin_eur'])}. Rate = {eur(L['gross_margin_eur'])} / "
            f"{eur(L['revenue_eur'])} = **{pct(L['gross_margin_rate'])}**, against "
            f"{pct(a.loc[first, 'gross_margin_rate'])} in {first}. "
            + ("It deteriorated: purchase costs grew faster than prices."
               if L["gross_margin_rate"] < a.loc[first, "gross_margin_rate"]
               else "It improved.")
        )

    st.markdown(f"**Exercise 2.** In {last}, fixed costs were {eur(L['fixed_costs_eur'])} "
                f"and the contribution margin ratio was {pct(L['cm_ratio'])}. "
                "What is the break-even revenue and the margin of safety?")
    with st.expander("Show the answer to exercise 2"):
        st.markdown(
            f"Break-even revenue = fixed costs / contribution margin ratio = "
            f"{eur(L['fixed_costs_eur'])} / {pct(L['cm_ratio'])} = "
            f"**{eur(L['breakeven_revenue'])}**. Margin of safety = "
            f"({eur(L['revenue_eur'])} minus {eur(L['breakeven_revenue'])}) / "
            f"{eur(L['revenue_eur'])} = **{pct(L['margin_of_safety'])}**. "
            "Check it with the sliders in section 3 (base values)."
        )

    gap_days = L["ccc"] - a.loc[first, "ccc"]
    st.markdown(f"**Exercise 3.** The cash conversion cycle went from "
                f"{a.loc[first, 'ccc']:.0f} days in {first} to {L['ccc']:.0f} days in "
                f"{last}. Roughly how much extra cash does this tie up, and which lever "
                "would you pull first?")
    with st.expander("Show the answer to exercise 3"):
        drivers = {"receivable days": L["dso"] - a.loc[first, "dso"],
                   "inventory days": L["dio"] - a.loc[first, "dio"],
                   "payable days (fewer days hurts)": a.loc[first, "dpo"] - L["dpo"]}
        top = max(drivers, key=drivers.get)
        st.markdown(
            f"Extra days = {gap_days:.0f}. One day of {last} revenue = "
            f"{eur(L['revenue_eur'])} / 365 = {eur(L['revenue_eur'] / 365)}. "
            f"Extra cash tied up is about {gap_days:.0f} x {eur(L['revenue_eur'] / 365)} = "
            f"**{eur(gap_days * L['revenue_eur'] / 365)}** (a rough estimate: inventory "
            "and payables are really valued at cost). "
            + "Change by driver: "
            + ", ".join(f"{k} {v:+.0f}" for k, v in drivers.items())
            + f". The biggest contributor is **{top}**, so start there: "
            "chase late customers, reduce slow-moving stock, renegotiate supplier terms."
        )

    present(st, [
        f"State the finding in one sentence, with numbers: revenue {'grew' if L['revenue_eur'] >= a.loc[first, 'revenue_eur'] else 'fell'} "
        f"{abs(L['revenue_eur'] / a.loc[first, 'revenue_eur'] - 1):.0%} between {first} and {last}, "
        f"and the operating margin went from {pct(a.loc[first, 'operating_margin'])} to {pct(L['operating_margin'])}.",
        "Explain the cause with Figure 2: which moved faster, the selling price or the unit purchase cost?",
        f"Give the cash consequence with Figure 4: the cash conversion cycle is {L['ccc']:.0f} days in {last}; "
        "say which component drives it.",
        "Recommend one action for the finance manager (price, purchasing, stock or customer terms) and say "
        "which ratio you would watch next month to check it works.",
        "Name one limit: the break-even model treats every cost except COGS as fixed.",
    ])
    st.caption("Fictional data for teaching. Vellard Home is an invented company; "
               "any resemblance to a real company is accidental.")
