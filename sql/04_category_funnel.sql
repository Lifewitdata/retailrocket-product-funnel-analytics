-- 04_category_funnel.sql
-- Grain: one row per top-level category, event level.
-- Categories are anonymised integer IDs in this dataset — there are no
-- category names, so the output is "category 1224", not "shoes".
-- How the category is found (same rule as notebook §6):
--   1. item_properties (both parts, 20,275,902 rows) holds time-varying
--      properties. Take the LATEST categoryid per item by max timestamp.
--   2. Walk category_tree.csv up through parentid until the root.
--      25 categories have no parent; a few categoryids are not in the
--      tree at all and stay as their own top level — they are reported
--      as-is and counted in the notebook, not silently dropped.
--   3. Items with no categoryid row at all (9.27% of events) are
--      'unknown' and are excluded from this table but kept in the
--      overall funnel. The coverage is reported, not hidden.
-- This query reads outputs/tables/item_category_latest.csv, which the
-- notebook writes in §6. Run the notebook before this file, or build the
-- mapping with the notebook's §6 code first.
-- Run from the project root with DuckDB:
--   duckdb -c ".read sql/04_category_funnel.sql"
-- PostgreSQL note: load events.csv, item_category_latest.csv and
-- category_tree.csv as tables first, then replace read_csv(...) with the
-- table names.

WITH deduped AS (
    SELECT DISTINCT timestamp, visitorid, event, itemid, transactionid
    FROM read_csv('data/events.csv', header = true)
),
item_cat AS (
    SELECT itemid, categoryid, top_categoryid
    FROM read_csv('outputs/tables/item_category_latest.csv', header = true)
),
joined AS (
    SELECT d.event, c.top_categoryid
    FROM deduped d
    LEFT JOIN item_cat c USING (itemid)
)
SELECT
    top_categoryid,
    count_if(event = 'view')        AS views,
    count_if(event = 'addtocart')   AS carts,
    count_if(event = 'transaction') AS transactions,
    round(100.0 * count_if(event = 'addtocart')
          / NULLIF(count_if(event = 'view'), 0), 2) AS view_to_cart_pct,
    round(100.0 * count_if(event = 'transaction')
          / NULLIF(count_if(event = 'addtocart'), 0), 2) AS cart_to_txn_pct,
    round(100.0 * count_if(event = 'transaction')
          / NULLIF(count_if(event = 'view'), 0), 3) AS overall_pct
FROM joined
WHERE top_categoryid IS NOT NULL
GROUP BY top_categoryid
ORDER BY views DESC;

-- Expected output (computed 2026-12-03 from the real data):
--   Top by views: 140 (696,264 views, overall 1.086%),
--   1600 (327,267, 0.838%), 1532 (324,362, 0.870%),
--   1482 (271,104, 0.802%), 395 (209,650, 0.799%).
--   Best converter among the large categories: 1224
--   (80,679 views, view->cart 4.84%, overall 1.905%).
--   Weakest functioning large category by view->cart: 378
--   (33,365 views, view->cart 1.18%, overall 0.438%).
--   Weakest overall: 431 (13,280 views, 0 carts, overall 0.008% —
--   1 transaction with no cart event).
--   Categories 431, 1394, 1452, 755, 803, 1692, 659, 1057
--   had views but zero carts (431 also had 1 transaction with no cart).
