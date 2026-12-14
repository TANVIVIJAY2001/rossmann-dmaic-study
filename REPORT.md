# AI-Powered Operational Excellence Analytics: A DMAIC Case Study

**Store sales forecasting and promotion ROI for a multi-store clothing retailer**

Data: Rossmann Store Sales (Kaggle), 1,115 stores, 1,017,209 store-days, Jan 2013 to Jul 2015. Rossmann is a
German drugstore chain; we use it as a stand-in for a Uniqlo-style chain because it has the same planning problem
(many stores, weekly promotions, holiday peaks, local competition). After removing closed and zero-sales days,
844,338 store-days remain. Companion dashboard: `app.py` (Streamlit).

---

## 1. Define

**Problem.** Store managers plan staff and stock six weeks ahead with simple averages, and head office runs
promotions at the same rate in every store. The planning forecast misses by about 15% (RMSPE), and promotion
spend is not targeted at the stores where it pays back.

**Goals.**
1. Reduce six-week store forecast error below the current baseline (target 10% RMSPE).
2. Reallocate promo days so that every added promo day has a positive return.

**CTQs.** Forecast error per store-day (RMSPE), incremental gross profit per promo day, sales per customer.

**Scope.** Open store-days in physical stores. Pricing, online and new stores are out of scope.

## 2. Measure

| Baseline KPI | Value |
|---|---|
| Average daily sales per open store | €6,956 |
| Average customers per day | 763 |
| Average spend per customer | €9.49 |
| Share of open days on promotion | 45% |
| Baseline forecast error, RMSPE (store x weekday x promo average) | 14.7% |
| Baseline MAPE | 10.8% |
| Store-to-store variation in average sales (CV) | 34% |

Sales peak on Mondays and Sundays (Sunday opening is rare, so the few open stores are busy). Promotions run only
Monday to Friday and alternate weekly, which gives the weekly sales line a strong zig-zag.

## 3. Analyze

**Hypothesis tests** (Welch t-test for two-group factors, one-way ANOVA for the rest; all p < 0.001 given the
sample size, so the size of the effect is what matters):

| Factor | Mean with | Mean without | Raw lift |
|---|---|---|---|
| Promo day | €8,229 | €5,930 | +38.8% |
| State holiday (store open) | €8,809 | €6,954 | +26.7% |
| School holiday | €7,201 | €6,897 | +4.4% |
| Promo2 (loyalty) month | €6,493 | €7,052 | -7.9% |
| Store type, assortment, competition distance, weekday | ANOVA significant | | |

**Like-for-like promo lift** (promo vs non-promo days in the same store, same weekday, same month; median across
stores): **+37% sales overall**, of which about +19% is more customers and the rest bigger baskets.

| Segment | Stores | Promo sales lift |
|---|---|---|
| Store type a | 602 | +35% |
| Store type b | 17 | **+16%** |
| Store type c | 148 | +39% |
| Store type d | 348 | **+40%** |
| Assortment b ("extra") | 9 | **+10%** |

**Root causes (fishbone summary).**
- *Method:* promotions are run at the same rate everywhere, though type b / assortment b stores barely respond.
- *System:* the planning forecast is a simple average and ignores promo x weekday x holiday interactions.
- *Measurement:* promo success is judged on total sales, not on incremental profit after the discount.
- *Environment:* Christmas, Easter and school holidays; competitors cluster in busy city sites (stores with a
  competitor within 500 m actually sell the most, €7,611/day vs €6,700-6,900 elsewhere).
- *Caveat:* Promo2 looks negative only because smaller stores joined it (selection bias). It needs a proper
  before/after test before any decision.

## 4. Improve

### 4a. AI sales forecast
Gradient boosting regressor (scikit-learn `HistGradientBoostingRegressor`) on log sales with calendar, promo,
holiday, store type, assortment, competition and store-level averages. Trained up to 19 Jun 2015, tested on the
final 6 weeks (40,282 store-days), the same horizon as the Kaggle competition.

| Metric (6-week holdout) | Baseline | Model |
|---|---|---|
| RMSPE | 14.7% | **13.4%** |
| MAPE | 10.8% | **9.7%** |
| R² | | 0.907 |

The model beats the baseline by about 1.3 points of RMSPE. It does not yet reach the 10% target; adding lagged
sales and external data (weather, local events) is the next step. Top drivers: store size, promo, weekday,
the store's own promo responsiveness, day of month.

**Value.** Cutting MAPE by 1.1 points on about €2.4 bn of yearly sales means roughly 109,000 fewer mis-planned
staff-hours, about **€2.0 m a year** at €18/hour and €250 sales per staff-hour (assumption-driven).

### 4b. Promotion reallocation and ROI
Add 10 promo days per store per year, but only where they pay back.

Assumptions (all adjustable in the dashboard): 50% gross margin (apparel), 20% discount depth, 30% of promo-day
sales are discounted items, €150 fixed cost per store per promo day (flyers, extra staff), lift = measured
like-for-like median.

| Store type | Stores | Lift | Annual cost | Annual net profit | ROI |
|---|---|---|---|---|---|
| a | 602 | 35% | €3.61 m | €2.27 m | 63% |
| b | 17 | 16% | €0.13 m | **-€0.01 m** | **-7%** |
| c | 148 | 39% | €0.88 m | €0.65 m | 74% |
| d | 348 | 40% | €2.09 m | €1.66 m | 79% |
| **Targeted plan (a, c, d)** | 1,098 | | €6.58 m | **€4.59 m** | **70%** |

**Recommendations.**
1. Add promo days in store types d and c first (highest lift and ROI), then a.
2. Do not add promo days in store type b or assortment b stores; test a cheaper lever there (assortment, layout).
3. Replace the average-based plan with the AI forecast for six-week staffing and stock, and retrain weekly.
4. Run a controlled test (half of eligible stores get the extra promo days) for 8 weeks before full rollout,
   because extra promo days may lift less than existing ones (promo fatigue).

## 5. Control

- **I-chart of a weekly sales index** (sales ÷ the store's normal sales for that weekday and promo status;
  limits from the 2013-2014 baseline). 5 of 134 weeks are out of control: the two weeks before Christmas in 2013
  and 2014, and the week before Easter 2015. These are known peaks, so they get their own targets; the rest of
  the time the process is stable.
- **Forecast tracking.** In the holdout, 77 of 1,115 stores (7%) missed forecast by more than 10%; these form the
  weekly review list.
- **Control plan.**

| Monitor | Limit | Frequency | Owner | Reaction |
|---|---|---|---|---|
| Weekly sales index (I-chart) | Inside limits outside planned peaks | Weekly | Ops excellence lead | Root-cause the week |
| Forecast RMSPE, rolling 6 weeks | ≤ 13% | Weekly | Data science | Retrain |
| Net profit per promo day by segment | > 0 | After each promo wave | Marketing | Pull promo days |
| Stores off forecast by > 10% | < 5% of stores | Weekly | Area managers | Store visit |
| Spend per customer | ≥ baseline by store type | Monthly | Merchandising | Review assortment |

## Limitations
- Rossmann is a drugstore chain; apparel margins and promo behaviour differ, so the ROI is illustrative.
- Promo lift is observational, not from a randomised test; the recommended pilot fixes this.
- ROI and staffing figures depend on the stated assumptions, which the dashboard lets you change.
