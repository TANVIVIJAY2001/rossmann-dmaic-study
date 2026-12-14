"""Operational Excellence Analytics: a DMAIC case study on store sales and promotion ROI.

Run:  streamlit run app.py
"""
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import analysis as A
import ui
from ui import BLUE, ORANGE, GREY, NAVY, TYPE_COLORS, TYPE_NAMES

st.set_page_config(page_title="Store Sales DMAIC Study", layout="wide")
ui.apply_css()


@st.cache_data(show_spinner="Loading 1 million store-days...")
def load():
    return A.load()


@st.cache_data(show_spinner="Training the sales forecast (first load only, about 15 seconds)...")
def forecast(_df, n):
    return A.train_forecast(_df)


@st.cache_data
def uplift(_df, n, by):
    return A.promo_uplift(_df, by)


@st.cache_data
def tests(_df, n):
    return A.effect_tests(_df)


def table(d, fmt=None):
    st.dataframe(d.style.format(fmt or {}, na_rep="-"), hide_index=True, width="stretch")


df_all = load()
N = len(df_all)

# ---------------- Sidebar ----------------
with st.sidebar:
    st.markdown("<h1>Store Sales DMAIC Study</h1>", unsafe_allow_html=True)
    st.caption("Operational excellence for a multi-store clothing chain")
    st.markdown("#### Filter")
    types = st.multiselect("Store types to include", ["a", "b", "c", "d"], default=["a", "b", "c", "d"],
                           format_func=lambda t: f"Type {t}")
    st.markdown("#### Store type key")
    for t in ["a", "b", "c", "d"]:
        st.markdown(f'<div style="display:flex;gap:.5rem;align-items:center;margin:.15rem 0">'
                    f'<span style="width:12px;height:12px;border-radius:2px;background:{TYPE_COLORS[t]};display:inline-block"></span>'
                    f'<span style="font-size:.9rem">{TYPE_NAMES[t]}</span></div>', unsafe_allow_html=True)
df = df_all[df_all.StoreType.isin(types)]
with st.sidebar:
    st.markdown("#### In view")
    c = st.columns(2)
    c[0].metric("Stores", f"{df.Store.nunique():,}")
    c[1].metric("Store-days", f"{len(df) / 1000:,.0f}k")
    st.markdown("#### About the data")
    st.caption("Rossmann Store Sales (Kaggle): 1,115 stores, daily sales Jan 2013 to Jul 2015. "
               "Used as a stand-in for a Uniqlo-style chain. Closed and zero-sales days are removed.")

ui.hero("home", "DMAIC case study", "How can our stores plan better and promote smarter?",
        "Five steps from problem to lasting fix: Define, Measure, Analyze, Improve, Control. "
        "Use the tabs below in order.", compact=True)

tabs = st.tabs(["Define", "Measure", "Analyze", "Improve", "Control"])

# ======================= DEFINE =======================
with tabs[0]:
    ui.hero("define", "Step 1 of 5 · Define", "What problem are we solving?",
            "Agree the problem, the goal and what counts as success before touching the data.")
    c = st.columns(4)
    c[0].metric("Daily sales per store", f"€{df.Sales.mean():,.0f}")
    c[1].metric("Shoppers per day", f"{df.Customers.mean():,.0f}")
    c[2].metric("Spend per shopper", f"€{df.SalesPerCustomer.mean():.2f}")
    c[3].metric("Days on promotion", f"{df.Promo.mean():.0%}")

    st.markdown("## The problem")
    ui.definitions([
        ("Business context", "A Uniqlo-style chain runs about 1,100 stores. Store managers plan staff and stock six "
                             "weeks ahead using gut feel, and head office runs promotions at the same rate in every store."),
        ("Problem", "Daily sales swing a lot (weekday, promotions, holidays, competitors). The current planning method "
                    "misses by about 15%, and promotions are spread evenly instead of where they pay back most."),
        ("Goal 1", "Cut the six-week forecast error below today's level, aiming for 10%, by next quarter."),
        ("Goal 2", "Move promotion days to the store types where every extra promo day makes a profit."),
        ("Success measures", "Forecast error per store-day · Extra profit per promo day · Spend per shopper"),
        ("In scope", "Open store-days, Jan 2013 to Jul 2015."),
        ("Out of scope", "Pricing, online sales, new store openings."),
    ])
    ui.note("We want two things: a forecast that store managers can trust for staffing and stock, and a promotion "
            "plan that spends money only where it comes back.")

    st.markdown("## Process map (SIPOC)")
    ui.howto("Read each row left to right: who supplies what, which process step uses it, what it produces, and who receives it.")
    table(pd.DataFrame({
        "Supplier": ["Head office marketing", "Merchandising", "Store managers", "Competitors (external)", "Calendar"],
        "Input": ["Promo calendar", "Assortment (basic / extra / extended)", "Staff rota, stock orders",
                  "Distance, opening date", "State and school holidays"],
        "Process step": ["1. Plan promotion", "2. Forecast demand", "3. Staff and stock the store",
                         "4. Serve shoppers", "5. Review results"],
        "Output": ["Promo days", "6-week forecast", "Ready store", "Sales, footfall", "KPI report"],
        "Customer": ["Shoppers", "Store managers", "Shoppers", "Finance", "Leadership"],
    }))

# ======================= MEASURE =======================
with tabs[1]:
    ui.hero("measure", "Step 2 of 5 · Measure", "How are we doing today?",
            "Set the baseline: how much stores sell, when, and how far off today's forecast is.")
    m, _, _ = forecast(df_all, N)
    c = st.columns(3)
    c[0].metric("Today's forecast error (RMSPE)", f"{m['naive_rmspe']:.1%}",
                help="Forecast = the store's own average for that weekday and promo status. Tested on the last 6 weeks.")
    c[1].metric("Average miss per day (MAPE)", f"{m['naive_mape']:.1%}")
    c[2].metric("Spread between stores", f"{df.groupby('Store').Sales.mean().std() / df.groupby('Store').Sales.mean().mean():.0%}",
                help="Coefficient of variation of each store's average daily sales")
    ui.note(f"Today's simple forecast is off by about {m['naive_mape']:.0%} on a typical day. "
            "That gap is what causes too many or too few staff on the shop floor.")

    st.markdown("## Sales over time")
    wk = df.groupby("Week").agg(sales=("Sales", "mean")).reset_index()
    fig = px.line(wk, x="Week", y="sales", labels={"sales": "€ per store per day", "Week": "Week"})
    fig.update_traces(line_color=NAVY, line_width=2, name="Avg daily sales per store")
    st.plotly_chart(ui.style(fig, "Average daily sales per open store, by week"), width="stretch")
    ui.howto("The zig-zag is the promotion cycle: promo weeks and non-promo weeks alternate. "
             "The tall spikes are the weeks before Christmas.")

    st.markdown("## Where and when sales happen")
    c1, c2 = st.columns(2, gap="large")
    with c1:
        dow = df.groupby(["DayOfWeek", "Promo"]).Sales.mean().reset_index()
        dow["Promo"] = dow.Promo.map({0: "No promotion", 1: "Promotion day"})
        dow["Day"] = dow.DayOfWeek.map(dict(enumerate(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"], 1)))
        fig = px.bar(dow, x="Day", y="Sales", color="Promo", barmode="group",
                     color_discrete_map={"No promotion": GREY, "Promotion day": BLUE},
                     labels={"Sales": "€ per store per day", "Day": ""})
        st.plotly_chart(ui.style(fig, "Sales by weekday", "Day type"), width="stretch")
        ui.howto("Promotions run Monday to Friday only. Blue bars are always well above grey.")
    with c2:
        stype = df.groupby("StoreType", observed=True).agg(
            stores=("Store", "nunique"), sales=("Sales", "mean"), customers=("Customers", "mean"),
            spend=("SalesPerCustomer", "mean")).reset_index()
        stype["Store type"] = stype.StoreType.astype(str).map(TYPE_NAMES)
        stype["Type"] = "Type " + stype.StoreType.astype(str)
        fig = px.bar(stype, x="Type", y="sales", color="Type",
                     color_discrete_map={f"Type {k}": v for k, v in TYPE_COLORS.items()},
                     hover_data=["Store type", "stores", "customers", "spend"],
                     labels={"sales": "€ per store per day", "Type": ""})
        st.plotly_chart(ui.style(fig, "Sales by store type", "Store type"), width="stretch")
        ui.howto("Type b stores sell the most per day but only 17 of them exist.")
    table(stype[["Store type", "stores", "sales", "customers", "spend"]].rename(columns={
        "stores": "Stores", "sales": "Avg daily sales (€)", "customers": "Avg shoppers", "spend": "€ per shopper"}),
        {"Avg daily sales (€)": "{:,.0f}", "Avg shoppers": "{:,.0f}", "€ per shopper": "{:.2f}"})

# ======================= ANALYZE =======================
with tabs[2]:
    ui.hero("analyze", "Step 3 of 5 · Analyze", "What really drives sales?",
            "Test each suspected cause with statistics, then measure how much each one matters.")

    st.markdown("## Which factors matter?")
    t = tests(df_all, N)
    for col, f in [("Mean with", "€{:,.0f}"), ("Mean without", "€{:,.0f}"), ("Lift", "{:+.1%}")]:
        t[col] = t[col].map(lambda v: "-" if pd.isna(v) else f.format(v))
    t["p-value"] = t["p-value"].map(lambda p: "< 0.001" if p < 0.001 else f"{p:.3f}")
    table(t.rename(columns={"Mean with": "Avg sales with", "Mean without": "Avg sales without",
                            "Lift": "Difference"}),
          )
    ui.note("Every factor is statistically significant because we have 800,000+ rows, so look at the size of the "
            "difference. Promotions (+39%) are by far the biggest lever. Promo2 looks negative only because "
            "smaller stores joined it, not because it hurts sales.")

    st.markdown("## How much does a promotion lift sales?")
    ui.howto("We compare promo and non-promo days in the same store, on the same weekday, in the same month. "
             "That way store size and weekday don't distort the result.")
    by = st.radio("Group stores by", ["StoreType", "Assortment", "CompetitionBand"], horizontal=True,
                  format_func={"StoreType": "Store type", "Assortment": "Assortment",
                               "CompetitionBand": "Distance to competitor"}.get)
    u = uplift(df_all, N, by)
    lt = u.melt(by, ["sales_lift", "customer_lift"], var_name="Lift", value_name="value")
    lt["Lift"] = lt.Lift.map({"sales_lift": "Sales lift", "customer_lift": "Shopper (footfall) lift"})
    lt[by] = lt[by].astype(str)
    if by != "CompetitionBand":
        lt[by] = ("Type " if by == "StoreType" else "Assortment ") + lt[by]
    fig = px.bar(lt, x=by, y="value", color="Lift", barmode="group",
                 color_discrete_map={"Sales lift": BLUE, "Shopper (footfall) lift": ORANGE},
                 labels={"value": "Lift on promo days", by: ""}, text_auto=".0%")
    fig.update_yaxes(tickformat=".0%")
    fig.update_traces(textposition="outside", cliponaxis=False)
    st.plotly_chart(ui.style(fig, "Median promotion lift by group", "Measure", height=430), width="stretch")
    ui.takeaway("A promotion lifts sales by about 37% in a typical store. About half comes from more shoppers, "
                "half from bigger baskets. Type b stores and assortment b stores barely respond (+10-16%).")

    st.markdown("## Competitors and holidays")
    c1, c2 = st.columns(2, gap="large")
    with c1:
        g = df.groupby("CompetitionBand", observed=True).agg(sales=("Sales", "mean")).reset_index()
        g["CompetitionBand"] = g.CompetitionBand.astype(str)
        fig = px.bar(g, x="CompetitionBand", y="sales", color_discrete_sequence=[BLUE],
                     labels={"sales": "€ per store per day", "CompetitionBand": "Distance to nearest competitor"})
        fig.update_traces(name="Avg daily sales")
        st.plotly_chart(ui.style(fig, "Sales by distance to nearest competitor"), width="stretch")
        ui.howto("Stores with a competitor close by sell the most: competitors open in busy city spots.")
    with c2:
        g = df.groupby(["SchoolHoliday", "Promo"]).Sales.mean().reset_index()
        g["SchoolHoliday"] = g.SchoolHoliday.map({0: "Normal day", 1: "School holiday"})
        g["Promo"] = g.Promo.map({0: "No promotion", 1: "Promotion day"})
        fig = px.bar(g, x="SchoolHoliday", y="Sales", color="Promo", barmode="group",
                     color_discrete_map={"No promotion": GREY, "Promotion day": BLUE},
                     labels={"Sales": "€ per store per day", "SchoolHoliday": ""})
        st.plotly_chart(ui.style(fig, "School holidays and promotions", "Day type"), width="stretch")
        ui.howto("School holidays add a little (about 4%); promotions add far more.")

    st.markdown("## Root causes (fishbone summary)")
    table(pd.DataFrame({
        "Area": ["Method", "System", "People", "Product", "Measurement", "Environment"],
        "Root cause of forecast misses and weak promo return": [
            "Promotions run at the same rate in every store type",
            "Forecast is a simple average; ignores promo, holiday and calendar effects",
            "Managers plan staff by habit; Monday and promo peaks are under-staffed",
            "Assortment b ('extra') stores have small baskets and low promo lift",
            "Promotions judged on total sales, not extra profit after the discount",
            "School and state holidays, Christmas peak, local competition"]}))

# ======================= IMPROVE =======================
with tabs[3]:
    ui.hero("improve", "Step 4 of 5 · Improve", "Fix it: a better forecast and a smarter promo plan",
            "A machine-learning forecast replaces the simple average, and promotion days move to where they pay back.")
    m, test, imp = forecast(df_all, N)

    st.markdown("## 4a. Sales forecast")
    ui.definitions([
        ("Method", "Gradient boosting model (scikit-learn), trained on log sales."),
        ("Inputs", "Weekday, date, promotion, holidays, store type, assortment, competitor distance, store averages."),
        ("Test", f"Trained on data up to {m['cut']:%d %b %Y}; tested on the final 6 weeks "
                 f"({m['n_test']:,} store-days) it had never seen."),
    ])
    c = st.columns(4)
    c[0].metric("New forecast error (RMSPE)", f"{m['rmspe']:.1%}",
                delta=f"{(m['rmspe'] - m['naive_rmspe']) * 100:+.1f} pts vs today", delta_color="inverse")
    c[1].metric("New average miss (MAPE)", f"{m['mape']:.1%}",
                delta=f"{(m['mape'] - m['naive_mape']) * 100:+.1f} pts vs today", delta_color="inverse")
    c[2].metric("Variance explained (R²)", f"{m['r2']:.2f}")
    c[3].metric("Today's error (RMSPE)", f"{m['naive_rmspe']:.1%}")
    ui.note(f"The new forecast is closer to reality than today's method ({m['rmspe']:.1%} vs "
            f"{m['naive_rmspe']:.1%} error). It is better, but not yet at the 10% target.")

    c1, c2 = st.columns([3, 2], gap="large")
    with c1:
        store = st.selectbox("Pick a store to check", sorted(test.Store.unique()), index=0)
        ts = test[test.Store == store].sort_values("Date")
        fig = go.Figure()
        fig.add_scatter(x=ts.Date, y=ts.Sales, name="Actual sales", line=dict(color=NAVY, width=2))
        fig.add_scatter(x=ts.Date, y=ts.Forecast, name="Forecast", line=dict(color=ORANGE, width=2, dash="dash"))
        fig.update_yaxes(title="€ per day")
        st.plotly_chart(ui.style(fig, f"Store {store}: actual vs forecast (last 6 weeks)"), width="stretch")
        ui.howto("The closer the dashed line follows the solid line, the better the forecast.")
    with c2:
        top = imp.head(8).sort_values("MSE increase").assign(feature=lambda x: x.feature.map(ui.FEATURE_NAMES).fillna(x.feature))
        fig = px.bar(top, x="MSE increase", y="feature", orientation="h", color_discrete_sequence=[BLUE],
                     labels={"MSE increase": "Error increase if removed", "feature": ""})
        fig.update_traces(name="Importance")
        st.plotly_chart(ui.style(fig, "What the forecast relies on most"), width="stretch")
        ui.howto("Longer bar = the forecast gets worse without that input.")

    st.markdown("## 4b. Promotion plan and ROI")
    ui.howto("Move the sliders to test your own assumptions. Results are yearly, for the store types picked in the sidebar.")
    a1, a2, a3 = st.columns(3, gap="large")
    with a1:
        st.markdown("**Plan**")
        extra = st.slider("Extra promo days per store per year", 0, 30, 10)
        seg = st.radio("Compare by", ["StoreType", "Assortment"], horizontal=True,
                       format_func={"StoreType": "Store type", "Assortment": "Assortment"}.get)
    with a2:
        st.markdown("**Discount**")
        disc = st.slider("Discount on promo items", 0.05, 0.5, 0.2, 0.05, format="%.2f")
        share = st.slider("Share of promo-day sales that are discounted", 0.1, 1.0, 0.3, 0.05, format="%.2f")
    with a3:
        st.markdown("**Costs and margin**")
        margin = st.slider("Gross margin (apparel is about 50%)", 0.2, 0.7, 0.5, 0.05, format="%.2f")
        fixed = st.number_input("Fixed cost per store per promo day (€)", value=150, step=25)
    useg = A.promo_uplift(df[df.StoreType.isin(types)], seg)
    r = A.promo_roi(useg, extra, margin, disc, share, fixed)
    pos = r[r.net_per_store_day > 0]
    c = st.columns(3)
    c[0].metric("Profit if added everywhere", f"€{r.annual_net.sum() / 1e6:,.2f}m")
    c[1].metric("Profit if only where it pays", f"€{pos.annual_net.sum() / 1e6:,.2f}m")
    c[2].metric("Return on promo spend", f"{pos.annual_net.sum() / pos.annual_cost.sum():.0%}" if len(pos) else "n/a")

    rp = r.copy()
    rp["Group"] = ("Type " if seg == "StoreType" else "Assortment ") + rp[seg].astype(str)
    rp["Result"] = np.where(rp.annual_net > 0, "Makes money", "Loses money")
    fig = px.bar(rp, x="Group", y="annual_net", color="Result",
                 color_discrete_map={"Makes money": BLUE, "Loses money": ORANGE},
                 labels={"annual_net": "Net profit per year (€)", "Group": ""}, hover_data={"ROI": ":.0%"})
    st.plotly_chart(ui.style(fig, "Yearly net profit from the extra promo days", "Result"), width="stretch")
    show = rp[["Group", "stores", "sales_lift", "incr_sales_per_day", "net_per_store_day", "annual_cost", "annual_net", "ROI"]]
    table(show.rename(columns={"stores": "Stores", "sales_lift": "Promo lift", "incr_sales_per_day": "Extra sales per store-day (€)",
                               "net_per_store_day": "Net profit per store-day (€)", "annual_cost": "Yearly cost (€)",
                               "annual_net": "Yearly net profit (€)"}),
          {"Promo lift": "{:.0%}", "Extra sales per store-day (€)": "{:,.0f}", "Net profit per store-day (€)": "{:,.0f}",
           "Yearly cost (€)": "{:,.0f}", "Yearly net profit (€)": "{:,.0f}", "ROI": "{:.0%}"})
    with st.expander("How the ROI is calculated"):
        st.markdown("""
- **Extra gross profit** = normal daily sales × promo lift × gross margin
- **Discount cost** = promo-day sales × share discounted × discount depth
- **Fixed cost** = flyers, signage and extra staff per store per promo day
- **Net profit** = extra gross profit − discount cost − fixed cost

The lift is the measured like-for-like median from 2013-2015. Extra promo days may lift less than existing ones
(promo fatigue), so test before rolling out.
""")

    st.markdown("## 4c. What a better forecast is worth")
    c1, c2 = st.columns(2, gap="large")
    wage = c1.number_input("Labour cost per staff-hour (€)", value=18.0, step=1.0)
    sales_per_hour = c2.number_input("Sales per staff-hour target (€)", value=250.0, step=10.0)
    err_cut = m["naive_mape"] - m["mape"]
    annual_sales = df.groupby("Store").Sales.mean().sum() * 310
    mis_hours = annual_sales * err_cut / sales_per_hour
    ui.takeaway(f"Cutting the daily miss by {err_cut:.1%} on about €{annual_sales / 1e9:,.2f} bn of yearly sales avoids about "
                f"<b>{mis_hours:,.0f} wrongly planned staff-hours, worth about €{mis_hours * wage / 1e6:,.1f}m a year</b>. "
                "This is a simple estimate based on the two inputs above.")

# ======================= CONTROL =======================
with tabs[4]:
    ui.hero("control", "Step 5 of 5 · Control", "Keep the gains",
            "Watch the process every week and react quickly when something drifts.")

    st.markdown("## Weekly control chart")
    ui.howto("1.00 means a normal week for that store, after removing the weekday and promo pattern. "
             "Points outside the dashed lines are unusual weeks that need a reason.")
    d = df[df.Date < "2015-07-27"].copy()
    d["idx"] = d.Sales / d.groupby(["Store", "DayOfWeek", "Promo"]).Sales.transform("mean")
    wk = d.groupby("Week").idx.mean().reset_index()
    base = wk[wk.Week < "2015-01-01"]
    centre = base.idx.mean()
    mr = base.idx.diff().abs().mean()
    ucl, lcl = centre + 2.66 * mr, centre - 2.66 * mr
    out = wk[(wk.idx > ucl) | (wk.idx < lcl)]
    fig = go.Figure()
    fig.add_scatter(x=wk.Week, y=wk.idx, mode="lines+markers", name="Weekly sales index", line=dict(color=NAVY, width=2),
                    marker=dict(size=5))
    fig.add_scatter(x=wk.Week, y=[ucl] * len(wk), name="Control limits (upper / lower)", mode="lines",
                    line=dict(color=GREY, dash="dash", width=1.5))
    fig.add_scatter(x=wk.Week, y=[lcl] * len(wk), name="Lower limit", mode="lines",
                    line=dict(color=GREY, dash="dash", width=1.5))
    fig.add_scatter(x=wk.Week, y=[centre] * len(wk), name="Average", mode="lines", line=dict(color=GREY, width=1))
    fig.add_scatter(x=out.Week, y=out.idx, mode="markers", name="Unusual week",
                    marker=dict(color=ORANGE, size=11, symbol="diamond"))
    fig.update_yaxes(title="Sales index")
    fig = ui.style(fig, "Weekly sales index with control limits (from 2013-2014)", height=430)
    fig.data[2].showlegend = False
    st.plotly_chart(fig, width="stretch")
    ui.takeaway(f"{len(out)} of {len(wk)} weeks are unusual: the two weeks before Christmas each year and the week "
                "before Easter 2015. These are known peaks, so they get their own staffing and stock targets. "
                "Every other week is stable.")

    st.markdown("## Stores to review this week")
    trk = test[test.StoreType.isin(types)].groupby("Store").agg(actual=("Sales", "sum"), forecast=("Forecast", "sum"))
    trk["gap"] = trk.actual / trk.forecast - 1
    flag = trk[trk.gap.abs() > 0.10].sort_values("gap").reset_index()
    ui.note(f"In the last 6 weeks, <b>{len(flag)} of {len(trk)} stores</b> were more than 10% off the forecast. "
            "Area managers check these first (local event, refit, closure, new competitor).", "What this list is")
    table(flag.head(25).rename(columns={"actual": "Actual sales (€)", "forecast": "Forecast (€)", "gap": "Gap"}),
          {"Actual sales (€)": "{:,.0f}", "Forecast (€)": "{:,.0f}", "Gap": "{:+.1%}"})

    st.markdown("## Control plan")
    table(pd.DataFrame({
        "What we watch": ["Weekly sales index (control chart)", "Forecast error, last 6 weeks",
                          "Profit per promo day, by store type", "Stores off forecast by more than 10%", "Spend per shopper"],
        "Target": ["Inside limits, except planned peaks", f"At or below {m['rmspe']:.0%}",
                   "Above zero for every store type", "Fewer than 5% of stores", "At or above baseline"],
        "How often": ["Weekly", "Weekly", "After each promo wave", "Weekly", "Monthly"],
        "Owner": ["Ops excellence lead", "Data science", "Marketing", "Area managers", "Merchandising"],
        "If it goes wrong": ["Find the cause of that week", "Retrain the model", "Remove promo days there",
                             "Visit the store", "Review assortment and prices"],
    }))
