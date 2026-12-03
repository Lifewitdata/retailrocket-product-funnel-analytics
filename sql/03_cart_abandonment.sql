-- 03_cart_abandonment.sql
-- Grain: one row per abandonment measure.
-- Cart abandonment is reported three ways because each answers a different
-- question, and quoting only one of them hides the other two:
--   event level   = 1 - transaction events / addtocart events
--                   (how many cart actions never became a purchase action)
--   visitor level = visitors with a cart but no transaction
--                   / visitors with a cart
--                   (how many people carted and never bought)
--   session level = sessions with a cart but no transaction
--                   / sessions with a cart
--                   (how many shopping trips ended at the cart)
-- A visitor can cart in one session and buy in a later one, so the visitor
-- number is lower than the session number. Neither is "wrong".
-- Exact duplicate rows are removed first (460 rows in the raw file).
-- Run from the project root with DuckDB:
--   duckdb -c ".read sql/03_cart_abandonment.sql"
-- PostgreSQL note: replace read_csv('data/events.csv') with a loaded table,
-- and use count(*) filter (where ...) instead of count_if(...).

WITH deduped AS (
    SELECT DISTINCT timestamp, visitorid, event, itemid, transactionid
    FROM read_csv('data/events.csv', header = true)
),
event_level AS (
    SELECT
        'event' AS level,
        count_if(event = 'addtocart') AS n_cart_units,
        count_if(event = 'transaction') AS n_txn_units,
        round(100.0 * (1 - count_if(event = 'transaction')::DOUBLE
                       / NULLIF(count_if(event = 'addtocart'), 0)), 2)
            AS abandonment_pct
    FROM deduped
),
visitor_level AS (
    SELECT
        'visitor' AS level,
        count_if(has_cart) AS n_cart_units,
        count_if(has_cart AND has_txn) AS n_txn_units,
        round(100.0 * count_if(has_cart AND NOT has_txn)
              / NULLIF(count_if(has_cart), 0), 2) AS abandonment_pct
    FROM (
        SELECT visitorid,
               max(event = 'addtocart')   AS has_cart,
               max(event = 'transaction') AS has_txn
        FROM deduped GROUP BY visitorid
    )
),
sessionised AS (
    SELECT
        visitorid, event,
        sum(CASE WHEN gap_min IS NULL OR gap_min > 30 THEN 1 ELSE 0 END)
            OVER (PARTITION BY visitorid ORDER BY ts) AS session_no
    FROM (
        SELECT visitorid, event,
               to_timestamp(timestamp / 1000) AS ts,
               (epoch(to_timestamp(timestamp / 1000))
                - epoch(lag(to_timestamp(timestamp / 1000))
                        OVER (PARTITION BY visitorid ORDER BY timestamp))
               ) / 60.0 AS gap_min
        FROM deduped
    )
),
session_level AS (
    SELECT
        'session' AS level,
        count_if(has_cart) AS n_cart_units,
        count_if(has_cart AND has_txn) AS n_txn_units,
        round(100.0 * count_if(has_cart AND NOT has_txn)
              / NULLIF(count_if(has_cart), 0), 2) AS abandonment_pct
    FROM (
        SELECT visitorid, session_no,
               max(event = 'addtocart')   AS has_cart,
               max(event = 'transaction') AS has_txn
        FROM sessionised GROUP BY visitorid, session_no
    )
)
SELECT * FROM event_level
UNION ALL SELECT * FROM visitor_level
UNION ALL SELECT * FROM session_level;

-- Expected output (computed 2026-12-03 from the real data, after removing
-- the 460 exact-duplicate rows):
--   event    68,966 carts  22,457 txns  abandonment 67.44%
--   visitor  37,722 carts  10,576 buyers abandonment 71.96%
--   session  43,924 carts  11,932 cart+txn sessions  abandonment 72.83%
-- Note: 1,143 buyers never had a cart event and 428 buyers never had a
-- view event, so the funnel is not strictly sequential — see README §9.
