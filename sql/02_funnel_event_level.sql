-- 02_funnel_event_level.sql
-- Grain: one row per funnel step, counted at EVENT level.
-- This is the simplest funnel: how many events of each type exist.
-- It does NOT say how many people moved between steps — one visitor can
-- produce many views, so event counts are always bigger than visitor counts.
-- Definitions:
--   view_to_cart_pct = addtocart events / view events * 100
--   cart_to_txn_pct  = transaction events / addtocart events * 100
--   overall_pct      = transaction events / view events * 100
-- Exact duplicate rows are removed first (460 rows in the raw file).
-- Run from the project root with DuckDB:
--   duckdb -c ".read sql/02_funnel_event_level.sql"
-- PostgreSQL note: replace read_csv('data/events.csv') with a loaded table.

WITH deduped AS (
    SELECT DISTINCT timestamp, visitorid, event, itemid, transactionid
    FROM read_csv('data/events.csv', header = true)
),
counts AS (
    SELECT
        count_if(event = 'view')        AS n_view,
        count_if(event = 'addtocart')   AS n_cart,
        count_if(event = 'transaction') AS n_txn
    FROM deduped
)
SELECT 'view' AS step, n_view AS events, NULL AS step_conversion_pct FROM counts
UNION ALL
SELECT 'addtocart', n_cart, round(100.0 * n_cart / NULLIF(n_view, 0), 2) FROM counts
UNION ALL
SELECT 'transaction', n_txn, round(100.0 * n_txn / NULLIF(n_cart, 0), 2) FROM counts;

-- Expected output (computed 2026-12-03 from the real data, after removing
-- the 460 exact-duplicate rows — the duplicates are concentrated in
-- addtocart, see notebook §2 and sql/05):
--   view         2,664,218 events
--   addtocart       68,966 events  (2.59% of views)
--   transaction     22,457 events  (32.56% of carts, 0.84% of views)
-- Raw file before dedup: 2,664,312 views, 69,332 addtocarts, 22,457 txns.
