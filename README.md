# RetailRocket — where does the product funnel leak?

**Business question:** where does the view → add-to-cart → transaction
funnel leak, and what should product fix first?

**Short answer:** the leak is view → cart, not cart → purchase. Only
**2.69% of viewers ever add to cart**, but **31.07% of carters buy**.
Fix discovery first (search, category pages, product pages) — starting
with the zero-cart categories and the weakest large category, 378 —
and copy whatever category 1224 does (overall conversion 1.905%,
over 4x category 378's 0.438%). Every number in this file was computed
from the real data by the notebook; nothing was copied from articles
about this dataset.

This is a **product-analytics** project, built for a Product Analyst
role (Zepto Product Analyst 1). It is **not** a recommender-system or
machine-learning project, and it does not pretend to be one.

## The dataset

- **Source:** RetailRocket recommender system dataset, Kaggle —
  https://www.kaggle.com/datasets/retailrocket/ecommerce-dataset
- **What it is:** real e-commerce clickstream from a real online store,
  collected 3 May – 18 Sep 2015 (about 4.5 months). Raw data, no
  content transformations, all values hashed for privacy.
- **Licence:** CC BY-NC-SA 4.0.
- **Size:** 2,756,101 events from 1,407,580 visitors, 235,061 distinct
  items seen in events, 17,672 transaction ids. Files total ~987.5 MB.
- **Files:** `events.csv` (2,756,101 rows), `item_properties_part1.csv`
  (10,999,999 rows) + `item_properties_part2.csv` (9,275,903 rows)
  = 20,275,902 rows, `category_tree.csv` (1,669 rows).
- **Verified:** row counts were checked against the Kaggle description
  on 2026-12-03 after downloading from the Hugging Face mirror
  (`DanielKiani/RetailRocket-Recommender-Data`) — every count matched.
  The Kaggle page is the source of truth if the mirror ever disagrees.
  See `data/README.md` for the download steps and the checks.

## Metric definitions (read these before quoting a number)

- **Session:** a run of events from one visitor with no gap longer
  than **30 minutes** between consecutive events. The dataset has no
  session id, so the session is defined, not observed. A different gap
  would move the session counts.
- **View → cart (visitor level):** visitors with at least one
  add-to-cart / visitors with at least one view. A visitor counts for
  a step if they did it at least once anywhere in the window — even in
  a different session from the step before. It does **not** prove they
  walked the steps in one journey.
- **Cart → purchase (visitor level):** visitors with at least one
  transaction / visitors with at least one add-to-cart.
- **Overall conversion:** visitors with a transaction / visitors with
  a view.
- **Cart abandonment:** event level = 1 − transaction events /
  add-to-cart events; visitor level = carters who never bought /
  carters; session level = cart sessions with no transaction in that
  session / cart sessions.
- **Returning / retained visitor:** a visitor active on more than one
  distinct date. No login id exists, so "returning" means "the same
  hashed visitor id came back", nothing stronger.
- **Top-level category:** the latest `categoryid` per item (max
  timestamp in `item_properties`), walked up `category_tree.csv` to
  the root. Category ids are hashed — there are no category names.

## Findings (computed 2026-12-03 — see `outputs/tables/`)

### The funnel

| Grain | View | Add-to-cart | Transaction | View → cart | Cart → purchase | Overall |
| --- | --- | --- | --- | --- | --- | --- |
| Events | 2,664,218 | 68,966 | 22,457 | 2.59% | 32.56% | 0.843% |
| Visitors | 1,404,179 | 37,722 | 11,719 | 2.69% | 31.07% | 0.835% |
| Sessions | 1,755,781 | 43,924 | 14,297 | 2.50% | 32.55% | 0.814% |

Counts are after removing 460 exact duplicate rows (§2). The three
grains agree: the leak is the first step. The stricter same-session
rate — cart and purchase in the *same* session — is 27.17%
(11,932 of 43,924 cart sessions). Either way, view → cart is the leak.

1,761,675 sessions in total (median 1 event, mean 1.56). 78.3% of
sessions are a single event, and about 71% of visitors have exactly
one event. This is mostly anonymous, single-visit traffic.

The funnel is **not** strictly sequential: 1,143 buyers (9.8% of
buyers) never had a cart event, and 428 buyers (3.7%) never had a
view event. They still count as buyers.

### Cart abandonment

| Grain | Carts | Buyers / txn units | Abandonment |
| --- | --- | --- | --- |
| Event | 68,966 | 22,457 | 67.44% |
| Visitor | 37,722 | 10,576 | 71.96% |
| Session | 43,924 | 11,932 | 72.83% |

About 7 in 10 carters never buy — real, but the smaller leak. The
bigger leak is upstream: 97 in 100 viewers never cart at all.

### Categories

- 417,053 items have a category; **90.73% of events** can be put in a
  category, **9.27% cannot** (no `categoryid` row for the item). The
  unknown events stay in the overall funnel and out of this table.
- The top 5 categories hold 75.9% of categorised views.
- **Best converter** among large categories: **1224** — 80,679 views,
  view → cart 4.84%, cart → purchase 39.34%, overall **1.905%**.
- **Weakest functioning** large category by view → cart: **378** —
  33,365 views, view → cart 1.18%, overall **0.438%**.
- **Weakest overall: 431** — 13,280 views, **zero carts**, overall
  0.008% (it still recorded 1 transaction with no cart event — a
  tracking question, not a conversion rate).
- **8 categories had views but zero carts** (431, 1394, 1452, 755,
  803, 1692, 659, 1057).
- 30 category ids in `item_properties` are not in the category tree
  at all (132 items) — counted as their own top level, not dropped.

### Time patterns (timestamps are UTC; the store's timezone is unknown)

- Views peak at **20:00 UTC** (180,879) and trough at **10:00 UTC**
  (16,044). Transactions peak at **17:00 UTC** (2,000) and trough at
  **10:00 UTC** (57). Transactions per 1,000 views peak at 17:00
  (11.6) and trough at 12:00 (3.4).
- Events peak on **Tuesday** (447,006) and are lowest on **Saturday**
  (305,167). Transactions peak on **Wednesday** (4,151, overall
  0.999%) and are lowest on **Saturday** (1,811, overall 0.611%).
- Weekly volume is roughly flat (about 119,000–175,000 events a
  week) for 4.5 months. The leak is structural, not seasonal.

### Repeat behaviour — the honest version

- Only **10.21% of visitors** were active on more than one date.
  71.16% of visitors were active on a single day only.
- Activity span over 30 days: 39,957 visitors (2.84%).
- Only **551 of 11,719 buyers (4.7%)** bought on more than one date.
- Retention cannot be the headline of this project. The data is a
  funnel story, not a retention story — and the notebook proves the
  analyst checked instead of inventing one.

### Data quality audit (notebook §2, `sql/05_data_quality_checks.sql`)

| Check | Result | Decision |
| --- | --- | --- |
| Nulls | Only `transactionid` on non-transaction rows (by design) | Keep |
| Unexpected event values | 0 | — |
| Exact duplicate rows | 460, mostly add-to-cart (366) | **Removed before the funnel** |
| Transaction without id | 0 | — |
| Non-transaction with id | 0 | — |
| Timestamps outside 3 May – 18 Sep 2015 | 0 | — |
| Very active visitor (7,757 events) | 1 visitor, no proof of bot | **Kept, flagged** |
| Items per transaction id | Median 1, mean 1.27 | A transaction id is an order; a transaction event is an item in it |

The duplicate pattern matters: add-to-cart is double-logged far more
than views. Skipping dedup makes the cart step look bigger than it is.

## The one recommendation

**Fix discovery before checkout.** Put the next product sprint on the
view → cart step: search relevance, category-page layout, and product
pages for the biggest categories — starting with the zero-cart
categories (431 first) and category 378, and copying whatever
category 1224 does.

**Trade-off, stated plainly:** checkout work would help the 31% of
carters who already buy, but they are only 2.7% of viewers. Discovery
work is harder to measure — it needs a proper A/B test on the product
page, not a dashboard — and it touches more teams. Even so, it is
where the users are: 97 in 100 viewers never cart.

**What not to do:** do not launch a retention programme on this
evidence (only ~10% of visitors ever return), and do not rebuild
checkout first (cart → purchase already converts at ~31%).

**Next steps:** (1) A/B test the product page for 378 against the
1224 pattern, with an SRM check before reading the result. (2) Fix
the add-to-cart double-logging found in §2. (3) Look at the zero-cart
category pages by hand — broken, out of stock, or wrong items?

## File map

```
retailrocket-product-funnel-analytics/
├── README.md                    this file
├── DATA_DICTIONARY.md           every column, type, meaning, limit
├── requirements.txt             pandas, numpy, matplotlib, duckdb, streamlit, pytest, jupyter
├── .gitignore                   raw data is never committed
├── funnel_logic.py              tested reference implementation (tests + app use it;
│                                the notebook re-implements the same steps inline)
├── app.py                       Streamlit dashboard — reads outputs/tables/, never hard-coded numbers
├── notebooks/
│   └── analysis.ipynb           ONE standalone notebook, 106 cells (84 code, 22 markdown)
│                                §0 setup · §1 load · §2 data-quality audit · §3 sessionisation
│                                §4 funnel · §5 cart abandonment · §6 category funnel
│                                §7 time patterns · §8 repeat/retention · §9 findings
├── sql/
│   ├── 01_funnel_visitor_level.sql
│   ├── 02_funnel_event_level.sql
│   ├── 03_cart_abandonment.sql
│   ├── 04_category_funnel.sql   (reads outputs/tables/item_category_latest.csv — run the notebook first)
│   └── 05_data_quality_checks.sql
├── scripts/
│   └── run_sql.py               run a sql/*.sql file with DuckDB and print the result
├── tests/
│   ├── test_funnel.py           8 pytest tests on a hand-built 15-row sample (8 passed)
│   └── data/sample_events.csv   the hand-built sample
├── data/
│   ├── README.md                download steps + row-count checks (raw files NOT committed)
│   └── .gitignore
├── outputs/
│   └── tables/                  13 CSVs written by the notebook run (funnels, abandonment,
│                                category funnel, hourly, day-of-week, weekly, repeat, summary)
└── visuals/                     8 PNG charts written by the notebook run
```

## How to run it

```bash
# 1. Download the data into data/ (see data/README.md for the checks)
# 2. Install dependencies in a virtual environment
python -m venv .venv
.venv/bin/pip install -r requirements.txt

# 3. Run the notebook (from notebooks/, it takes a few minutes —
#    item_properties is ~900 MB and is read in chunks in §6)
cd notebooks
.venv/bin/jupyter nbconvert --to notebook --execute --inplace \
    --ExecutePreprocessor.timeout=1200 analysis.ipynb

# 4. Run the tests (no data download needed — they use the tiny sample)
.venv/bin/python -m pytest tests/ -v

# 5. Run the SQL checks with DuckDB (from the project root)
python scripts/run_sql.py sql/01_funnel_visitor_level.sql
python scripts/run_sql.py sql/05_data_quality_checks.sql

# 6. Run the dashboard
.venv/bin/streamlit run app.py
```

## Verification log (2026-12-03, this machine)

- Real dataset downloaded from the Hugging Face mirror; row counts
  verified against the Kaggle description: events 2,756,101
  (2,664,312 views / 69,332 carts / 22,457 txns), visitors
  1,407,580, category tree 1,669 rows, item properties 20,275,902
  rows in total.
- Notebook executed end-to-end with nbconvert (exit 0), **106 cells,
  0 error outputs**, final assertion checks passed. All 13 tables in
  `outputs/tables/` and all 8 charts in `visuals/` were written by
  that run.
- `pytest tests/ -v`: **8 passed**.
- SQL files 01, 02, 03, 05 run in DuckDB 2.0.1 and reproduce the
  notebook numbers; 04 runs and reproduces the category table.
  Two bugs were found and fixed during verification: an interval
  division DuckDB rejects in 03, and a date-boundary error in the
  timestamp check in 05 and notebook §2.
- `app.py`: compiles (`py_compile`) and serves HTTP 200 under
  Streamlit 1.68.0 (headless smoke test, 2026-12-03).
- The raw data files were removed from `data/` after the run, as the
  task requires — re-download with `data/README.md` to re-run.

## Limitations — read before quoting any number

- **No revenue, no AOV.** There is no price column. Any rupee or
  dollar figure attached to this project would be invented.
- **No session id.** Sessions are defined by a 30-minute gap. A
  10-minute or 60-minute gap would move the session counts.
- **Timestamps are UTC; the store's timezone is unknown.**
  Hour-of-day findings are directional.
- **Categories are hashed IDs.** No names, no readable product text.
  Recommendations name category IDs.
- **9.27% of events have no category.** They are in the overall
  funnel and out of the category table.
- **Retention is weak by construction.** Mostly anonymous,
  single-visit traffic; about 71% of visitors have one event.
- **Old data.** May–Sep 2015. Behaviour, assortment and the site
  itself have all changed since. The method transfers; the numbers
  do not.
- **No experiment in this data.** Nothing here proves a change
  *caused* a lift. The recommendation is a hypothesis to test, not a
  proven win.

## What is NOT claimed

- No revenue or AOV in money — the data has no price.
- No recommender or machine-learning model was built.
- No Zepto data and no quick-commerce employment — this is a public
  e-commerce dataset used as a stand-in for product-funnel practice.
- No synthetic data is presented as real. The only synthetic data in
  this repo is the 15-row hand-built sample in `tests/data/`, labelled
  as such, used only to test the funnel logic.
- No number in this README or the notebook was copied from a web
  article. Every figure was computed from the downloaded files in the
  2026-12-03 run.
