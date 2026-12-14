"""Data loading, statistics, forecast model and ROI maths for the Rossmann DMAIC app.

Kept separate from app.py so the same numbers can be reproduced outside Streamlit.
"""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.ensemble import HistGradientBoostingRegressor

HERE = Path(__file__).resolve().parent
# Works whether the CSVs sit in a data/ folder or next to this file (e.g. a flat GitHub repo).
DATA = HERE / "data" if (HERE / "data" / "train.csv.gz").exists() else HERE


def load() -> pd.DataFrame:
    """Open store-days with sales > 0, merged with store attributes and derived features."""
    tr = pd.read_csv(DATA / "train.csv.gz", parse_dates=["Date"], dtype={"StateHoliday": str},
                     low_memory=False)
    st = pd.read_csv(DATA / "store.csv")
    df = tr[(tr.Open == 1) & (tr.Sales > 0)].merge(st, on="Store", how="left")
    df["StateHoliday"] = df.StateHoliday.replace({"0": "none", "a": "public", "b": "easter", "c": "christmas"})
    df["Year"] = df.Date.dt.year
    df["Month"] = df.Date.dt.month
    df["Day"] = df.Date.dt.day
    df["WeekOfYear"] = df.Date.dt.isocalendar().week.astype(int)
    df["Week"] = df.Date.dt.to_period("W").dt.start_time
    df["SalesPerCustomer"] = df.Sales / df.Customers.replace(0, np.nan)
    df["CompetitionDistance"] = df.CompetitionDistance.fillna(df.CompetitionDistance.max() * 2)
    comp_open = (df.Year - df.CompetitionOpenSinceYear) * 12 + (df.Month - df.CompetitionOpenSinceMonth)
    df["CompetitionOpenMonths"] = comp_open.clip(lower=0).fillna(0)
    df["CompetitionBand"] = pd.cut(df.CompetitionDistance, [-1, 500, 2000, 5000, 15000, 1e7],
                                   labels=["<0.5 km", "0.5-2 km", "2-5 km", "5-15 km", "15+ km"])
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sept", "Oct", "Nov", "Dec"]
    mon = df.Month.map(lambda m: months[m - 1])
    df["Promo2Active"] = [int(p2 == 1 and isinstance(iv, str) and m in iv.split(","))
                          for p2, iv, m in zip(df.Promo2, df.PromoInterval, mon)]
    for c in ["StoreType", "Assortment"]:
        df[c] = df[c].astype("category")
    return df


def effect_tests(df: pd.DataFrame) -> pd.DataFrame:
    """Welch t-tests on daily sales per store for binary factors, ANOVA for multi-level ones."""
    rows = []
    for col, a, b, label in [("Promo", 1, 0, "Promo day vs not"),
                             ("SchoolHoliday", 1, 0, "School holiday vs not"),
                             ("Promo2Active", 1, 0, "Promo2 (loyalty) month vs not")]:
        x, y = df.loc[df[col] == a, "Sales"], df.loc[df[col] == b, "Sales"]
        t, p = stats.ttest_ind(x, y, equal_var=False)
        rows.append(dict(Factor=label, Test="Welch t-test", **{"Mean with": x.mean(), "Mean without": y.mean(),
                    "Lift": x.mean() / y.mean() - 1, "p-value": p}))
    hol = df[df.StateHoliday != "none"].Sales
    non = df[df.StateHoliday == "none"].Sales
    rows.append(dict(Factor="State holiday (open) vs normal day", Test="Welch t-test", **{"Mean with": hol.mean(),
                "Mean without": non.mean(), "Lift": hol.mean() / non.mean() - 1,
                "p-value": stats.ttest_ind(hol, non, equal_var=False).pvalue}))
    for col in ["StoreType", "Assortment", "CompetitionBand", "DayOfWeek"]:
        groups = [g.Sales.values for _, g in df.groupby(col, observed=True)]
        rows.append(dict(Factor=f"{col} (all levels)", Test="One-way ANOVA", **{"Mean with": np.nan,
                    "Mean without": np.nan, "Lift": np.nan, "p-value": stats.f_oneway(*groups).pvalue}))
    return pd.DataFrame(rows)


def promo_uplift(df: pd.DataFrame, by: str = "StoreType") -> pd.DataFrame:
    """Like-for-like promo lift: compare promo vs non-promo days within the same store,
    weekday and month (weekdays only, since Promo never runs on weekends), then average."""
    d = df[df.DayOfWeek <= 5]
    cell = d.groupby(["Store", "Year", "Month", "DayOfWeek", "Promo"]).agg(
        Sales=("Sales", "mean"), Customers=("Customers", "mean")).unstack("Promo")
    cell = cell.dropna()
    lift = pd.DataFrame({
        "sales_lift": cell[("Sales", 1)] / cell[("Sales", 0)] - 1,
        "cust_lift": cell[("Customers", 1)] / cell[("Customers", 0)] - 1,
        "base_sales": cell[("Sales", 0)],
    }).reset_index()
    attrs = df.drop_duplicates("Store").set_index("Store")[[by]] if by != "All" else None
    if attrs is not None:
        lift = lift.join(attrs, on="Store")
        g = lift.groupby(by, observed=True)
    else:
        lift["All"] = "All stores"
        g = lift.groupby("All")
    out = g.agg(stores=("Store", "nunique"), sales_lift=("sales_lift", "median"),
                customer_lift=("cust_lift", "median"), base_daily_sales=("base_sales", "median")).reset_index()
    return out


FEATURES = ["Store", "DayOfWeek", "Promo", "SchoolHoliday", "StateHoliday", "StoreType", "Assortment",
            "CompetitionDistance", "CompetitionOpenMonths", "Promo2", "Promo2Active", "Year", "Month", "Day",
            "WeekOfYear"]


def features(df: pd.DataFrame) -> pd.DataFrame:
    X = df[FEATURES].copy()
    X["StateHoliday"] = X.StateHoliday.astype("category")
    # store-level average from the training window acts as a store "size" signal
    return X


def train_forecast(df: pd.DataFrame, holdout_weeks: int = 6):
    """Gradient boosting on log sales. Train on everything before the last `holdout_weeks`,
    test on the last `holdout_weeks` (same set-up as the Kaggle competition)."""
    cut = df.Date.max() - pd.Timedelta(weeks=holdout_weeks)
    tr, te = df[df.Date <= cut], df[df.Date > cut]
    store_mean = tr.groupby("Store").Sales.mean().rename("StoreMeanSales")
    store_cust = tr.groupby("Store").Customers.mean().rename("StoreMeanCustomers")
    store_promo = tr.groupby(["Store", "Promo"]).Sales.mean().unstack()
    store_promo_ratio = (store_promo[1] / store_promo[0]).rename("StorePromoRatio")

    def X_of(d):
        X = features(d).join(store_mean, on="Store").join(store_cust, on="Store").join(store_promo_ratio, on="Store")
        return X.drop(columns=["Store"])

    model = HistGradientBoostingRegressor(max_iter=400, learning_rate=0.1, max_leaf_nodes=63,
                                          categorical_features="from_dtype", random_state=0)
    model.fit(X_of(tr), np.log1p(tr.Sales))
    pred = np.expm1(model.predict(X_of(te)))
    y = te.Sales.values
    naive = te.join(tr.groupby(["Store", "DayOfWeek", "Promo"]).Sales.mean().rename("naive"),
                    on=["Store", "DayOfWeek", "Promo"]).naive.fillna(te.Store.map(store_mean)).values

    def rmspe(y, p):
        return float(np.sqrt(np.mean(((y - p) / y) ** 2)))

    metrics = dict(
        rmspe=rmspe(y, pred), mape=float(np.mean(np.abs(y - pred) / y)),
        r2=float(1 - np.sum((y - pred) ** 2) / np.sum((y - y.mean()) ** 2)),
        naive_rmspe=rmspe(y, naive), naive_mape=float(np.mean(np.abs(y - naive) / y)),
        cut=cut, n_train=len(tr), n_test=len(te),
    )
    test = te[["Store", "Date", "Week", "Sales", "StoreType", "Promo"]].assign(Forecast=pred)
    # permutation importance on a sample
    rng = np.random.default_rng(0)
    Xs = X_of(te).sample(min(20000, len(te)), random_state=0)
    ys = np.log1p(te.loc[Xs.index, "Sales"].values)
    base = np.mean((model.predict(Xs) - ys) ** 2)
    imp = []
    for c in Xs.columns:
        Xp = Xs.copy()
        Xp[c] = rng.permutation(Xp[c].values)
        imp.append((c, np.mean((model.predict(Xp) - ys) ** 2) - base))
    imp = pd.DataFrame(imp, columns=["feature", "MSE increase"]).sort_values("MSE increase", ascending=False)
    return metrics, test, imp


def promo_roi(uplift: pd.DataFrame, extra_promo_days: int, gross_margin: float, discount_rate: float,
              discount_share: float, fixed_cost_per_store_day: float, n_stores_col="stores"):
    """ROI of adding `extra_promo_days` promo days per store per year, by segment.

    Incremental gross profit = base sales x lift x margin
    Discount cost            = promo-day sales x share of sales on discounted items x discount rate
    Fixed cost               = flyers / staff / signage per store per promo day
    """
    u = uplift.copy()
    promo_sales = u.base_daily_sales * (1 + u.sales_lift)
    u["incr_sales_per_day"] = u.base_daily_sales * u.sales_lift
    u["incr_gp_per_day"] = u.incr_sales_per_day * gross_margin
    u["discount_cost_per_day"] = promo_sales * discount_share * discount_rate
    u["net_per_store_day"] = u.incr_gp_per_day - u.discount_cost_per_day - fixed_cost_per_store_day
    u["annual_net"] = u.net_per_store_day * extra_promo_days * u[n_stores_col]
    cost = (u.discount_cost_per_day + fixed_cost_per_store_day) * extra_promo_days * u[n_stores_col]
    u["annual_cost"] = cost
    u["ROI"] = u.annual_net / cost
    return u
