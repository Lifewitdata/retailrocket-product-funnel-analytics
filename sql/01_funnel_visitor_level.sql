-- 01_funnel_visitor_level.sql
-- Grain: one row per funnel step, counted at VISITOR level.
-- A visitor counts for a step if they did that event at least once in the
-- whole 4.5-month window, even if it was in a different session from the
-- step before it. That is the honest visitor definition: it does NOT prove
-- the visitor moved view -> cart -> transaction in one journey.
-- Definitions:
--   view_to_cart_pct  = visitors with addtocart / visitors with view * 100
--   cart_to_txn_pct   = visitors with transaction / visitors with addtocart * 100
--   overall_pct       = visitors with transaction / visitors with view * 100
-- Exact duplicate rows (same timestamp, visitor, event, item) are removed
-- first: 460 such rows exist in the raw file.
-- Run from the project root with DuckDB:
--   duckdb -c ".read sql/01_funnel_visitor_level.sql"
-- PostgreSQL note: replace read_csv('data/events.csv') with a table you
-- loaded with COPY, and replace count_if(x) with count(*) filter (where x).

WITH deduped AS (
    SELECT DISTINCT timestamp, visitorid, event, itemid, transactionid
    FROM read_csv('data/events.csv', header = true)
),
visitor_steps AS (
    SELECT
        visitorid,
        count_if(event = 'view')        AS n_view,
        count_if(event = 'addtocart')   AS n_cart,
        count_if(event = 'transaction') AS n_txn
    FROM deduped
    GROUP BY visitorid
)
SELECT
    'view'        AS step,
    count_if(n_view > 0) AS visitors,
    NULL AS step_conversion_pct
FROM visitor_steps
UNION ALL
SELECT
    'addtocart',
    count_if(n_cart > 0),
    round(100.0 * count_if(n_cart > 0) / NULLIF(count_if(n_view > 0), 0), 2)
FROM visitor_steps
UNION ALL
SELECT
    'transaction',
    count_if(n_txn > 0),
    round(100.0 * count_if(n_txn > 0) / NULLIF(count_if(n_cart > 0), 0), 2)
FROM visitor_steps;

-- Expected output (computed 2026-12-03 from the real data):
--   view         1,404,179 visitors
--   addtocart       37,722 visitors  (2.69% of viewers)
--   transaction     11,719 visitors  (31.07% of carters, 0.83% of viewers)
