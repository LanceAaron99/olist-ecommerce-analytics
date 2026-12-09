# Olist E-commerce: Why Are Customers Leaving Bad Reviews?

**An end-to-end analytics case study on 100k real marketplace orders**: SQL, Python, statistics, Excel and Power BI.

> **The short answer:** late deliveries. They are only **6.8%** of orders but produce **32.5%** of all 1-2 star reviews.
> A late order is **6.6x** more likely to get a bad review, and the late rate **doubled** (3.5% to 7.7%) as the
> business grew. Most delay happens **in transit**, concentrated in **Rio de Janeiro** and in **peak seasons**.

![Bad reviews by delivery timing](reports/figures/01_bad_reviews_by_delivery_timing.png)

---

## 1. The business problem

Olist is a Brazilian marketplace that connects small sellers to big online stores. Between Jan-Aug 2017 and
Jan-Aug 2018, GMV grew **2.4x**. But the average review score started slipping.

Review scores matter to a marketplace: they decide seller ranking, buyer trust and conversion.
So the Head of Operations asked:

1. **What is driving bad reviews?**
2. **Where is it happening:** which states, which months, which sellers?
3. **What should we fix first, and what is it worth?**

## 2. Key findings

| # | Finding | Evidence |
|---|---|---|
| 1 | **Lateness drives bad reviews.** 62.9% of late orders get 1-2 stars vs 9.5% of on-time orders. | z-test, p < 0.001; difference 53.3 pp (95% CI 52.2-54.5) |
| 2 | **It holds after controlling for other factors.** Late = 7.8x the odds of a bad review; each extra day late adds ~9%. | Logistic regression, n = 96,203 |
| 3 | **Delivery got worse as volume grew.** Late rate 3.5% (Jan-Aug 2017) to 7.7% (Jan-Aug 2018), with spikes at Black Friday (12%) and Feb-Mar 2018 (19%). | z-test, p < 0.001 |
| 4 | **It is mainly a transit problem.** 72% of late orders were handed to the carrier on time. Rio de Janeiro is late 12.1% of the time vs 4.5% for Sao Paulo, only ~400 km away. | Chi-square across states, p < 0.001 |
| 5 | **Some sellers make it worse.** Missing the handover deadline makes lateness 4x likelier (21.1% vs 5.4%). 46 sellers with poor speed and reviews hold 4% of scored orders but 10% of scored late orders. | Seller scorecard (SQL) |
| 6 | **Revenue is concentrated.** The top 10% of sellers (302) generate 67% of GMV. | Pareto with window functions |
| 7 | **Fixing delivery will not fix retention.** Only 3% of customers ever buy twice, whatever happened on their first order (2.55% after a late first order vs 3.05% after an on-time one). | z-test, p = 0.02: real but small |

<p align="center">
  <img src="reports/figures/02_growth_vs_late_rate.png" width="49%">
  <img src="reports/figures/03_late_orders_by_state.png" width="49%">
</p>
<p align="center">
  <img src="reports/figures/04_seller_handover_effect.png" width="49%">
  <img src="reports/figures/05_seller_concentration.png" width="49%">
</p>

## 3. Recommendations

| Priority | Action | Owner | KPI to track |
|---|---|---|---|
| 1 | **Audit carrier performance on Rio de Janeiro routes** (then BA, ES, CE). RJ has 1,495 late orders, the 2nd most of any state. Bring in a second carrier or renegotiate SLAs. | Logistics | Late rate in RJ, target 6% |
| 2 | **Book extra carrier capacity before peaks** (Black Friday, Feb-Mar) and show customers a wider delivery window during peak weeks. | Logistics + Product | Monthly late rate below 8% at peak |
| 3 | **Enforce a seller handover SLA** using the scorecard: warn "Watch" sellers, lower search ranking for "Action" sellers. | Seller Ops | Handover miss rate, # Action sellers |
| 4 | **Set expectations on multi-seller orders** (they arrive in parts): 47.7% of them get bad reviews vs 14.1% for single-seller orders. | Product / CX | Bad-review rate, multi-seller orders |
| 5 | **Start a separate retention program** (post-purchase email, cross-sell). Delivery fixes protect reviews, not repeat purchase. | Marketing | Repeat rate within 180 days |

**What it is worth:** bringing the late rate from 7.8% to 5% avoids about **1,100 one- and two-star reviews a year**;
back to the 2017 level (3.5%) avoids about **1,700**. Every input can be changed in the Excel *Scenario* sheet.

## 4. Statistical reasoning

Every claim above was tested, not eyeballed. Full write-up: [`reports/stats_results.md`](reports/stats_results.md)

- **Two-proportion z-tests** with 95% confidence intervals for rate differences
- **Mann-Whitney U** as a check, because review scores (1-5) are not normally distributed
- **Logistic regression** to separate the effect of lateness from basket size, price, freight and seller behaviour
- **Chi-square test + Cramer's V** to show lateness depends on the destination state
- **Honest negatives:** the retention test showed the effect is small, so I recommend a separate retention program
  rather than overselling delivery as a retention fix

## 5. Data

- **Source:** [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), real anonymised data
- **Size:** 99,441 orders, 112,650 order items, 3,095 sellers, 32,951 products, 8 linked tables
- **Window:** Jan 2017 - Aug 2018 (full months only; late-2016 and Sep-Oct 2018 are partial)
- **Currency:** Brazilian real (R$). GMV = item prices excluding freight, canceled/unavailable orders removed
- **Data quality:** 7 issues found and fixed, every one logged in [`reports/data_quality_log.md`](reports/data_quality_log.md)
  (e.g. 559 orders with duplicate reviews, 166 carrier dates before purchase, 25,022 zip codes that lost a leading zero)

```mermaid
erDiagram
    CUSTOMERS ||--o{ ORDERS : places
    ORDERS ||--|{ ORDER_ITEMS : contains
    ORDERS ||--o{ PAYMENTS : "paid by"
    ORDERS ||--o| REVIEWS : receives
    PRODUCTS ||--o{ ORDER_ITEMS : "sold as"
    SELLERS ||--o{ ORDER_ITEMS : ships
```

## 6. How it was built

```mermaid
flowchart LR
    A[Raw CSVs<br/>8 tables] --> B[Python<br/>clean.py]
    B --> C[SQL<br/>8 query files]
    C --> D[Python<br/>stats + charts]
    C --> E[Excel<br/>analyst workbook]
    C --> F[Power BI<br/>star schema + DAX]
    D --> G[README story]
    E --> G
    F --> G
```

| Skill | Where to look |
|---|---|
| **SQL** (CTEs, window functions: `LAG`, `RANK`, `NTILE`, `ROW_NUMBER`, running totals; views; data validation) | [`sql/`](sql/) |
| **Python** (pandas, DuckDB, statsmodels, scipy, matplotlib; scripts, not notebooks) | [`src/`](src/) |
| **Statistics** (hypothesis tests, CIs, logistic regression, effect sizes) | [`src/stats_tests.py`](src/stats_tests.py) |
| **Excel** (998 live formulas: `SUMIFS`, `COUNTIFS`, `RANK`, `IF/AND/OR`, rolling rates, editable thresholds, scenario + sensitivity table, chart) | [`excel/olist_analyst_workbook.xlsx`](excel/olist_analyst_workbook.xlsx) |
| **Power BI** (star schema, 25+ DAX measures incl. time intelligence, 4-page report) | [`powerbi/`](powerbi/) |
| **Git / GitHub** (small, descriptive commits; reproducible pipeline) | commit history |

<!-- POWER BI SCREENSHOTS -->

## 7. Repository structure

```
olist-ecommerce-analytics/
├── scripts/download_data.py     # pulls the 8 Olist CSVs, checks row counts
├── src/
│   ├── clean.py                 # data cleaning + data quality log
│   ├── run_sql.py               # runs every SQL file, saves results
│   ├── stats_tests.py           # hypothesis tests, regression, impact sizing
│   ├── charts.py                # README figures
│   ├── build_excel.py           # builds the formula-driven Excel workbook
│   └── export_powerbi.py        # star schema CSVs for Power BI
├── sql/                         # 00 schema (Postgres) + 01-08 analysis queries
├── excel/                       # analyst workbook
├── powerbi/                     # DAX measures, build guide, theme
├── reports/
│   ├── figures/                 # charts
│   ├── sql_outputs/             # every query result as CSV
│   ├── stats_results.md
│   └── data_quality_log.md
├── run_all.py                   # one command runs the whole pipeline
└── requirements.txt
```

## 8. Run it yourself

```bash
git clone https://github.com/LanceAaron99/olist-ecommerce-analytics.git
cd olist-ecommerce-analytics
pip install -r requirements.txt
python run_all.py
```

`run_all.py` downloads the data, cleans it, runs all SQL, the statistics, charts, Excel workbook and Power BI export
(about 1 minute). The SQL runs in **DuckDB** with no setup; to use **PostgreSQL** instead, see
[`sql/00_schema_postgres.sql`](sql/00_schema_postgres.sql).

## 9. Limitations and next steps

- **No cost or margin data**: impact is sized in reviews avoided, not in R$. Next step: join to carrier cost data.
- **Correlation, not proof of cause:** the regression controls for what we can see; an A/B test (e.g. new carrier on
  half of RJ orders) would prove the effect.
- **Review text is in Portuguese** and was not analysed; topic modelling of complaints is a natural extension.
- Data ends in Aug 2018. The method, not the exact numbers, is the point.

---

**Lance Aaron Midzi** · MSc Data Analytics & Visualization, Yeshiva University · [GitHub](https://github.com/LanceAaron99)
