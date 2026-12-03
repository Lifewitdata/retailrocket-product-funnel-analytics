-- 05_data_quality_checks.sql
-- Grain: one row per check, with the count of rows that fail it.
-- Run this BEFORE trusting any funnel number. Every check below is also
-- done in notebook §2; this file is the SQL version for DuckDB so the
-- same audit can be run without opening the notebook.
-- Run from the project root with DuckDB:
--   duckdb -c ".read sql/05_data_quality_checks.sql"
-- PostgreSQL note: replace read_csv('data/events.csv') with a loaded table.

WITH raw AS (
    SELECT * FROM read_csv('data/events.csv', header = true)
)
SELECT 'total_rows' AS check_name, count(*) AS failing_rows, 'row count, expect 2,756,101' AS note FROM raw
UNION ALL
SELECT 'null_timestamp', count(*) FILTER (WHERE timestamp IS NULL), 'expect 0' FROM raw
UNION ALL
SELECT 'null_visitorid', count(*) FILTER (WHERE visitorid IS NULL), 'expect 0' FROM raw
UNION ALL
SELECT 'null_event', count(*) FILTER (WHERE event IS NULL), 'expect 0' FROM raw
UNION ALL
SELECT 'null_itemid', count(*) FILTER (WHERE itemid IS NULL), 'expect 0' FROM raw
UNION ALL
SELECT 'event_not_in_view_addtocart_transaction', count(*) FILTER (WHERE event NOT IN ('view', 'addtocart', 'transaction')), 'expect 0' FROM raw
UNION ALL
SELECT 'exact_duplicate_rows', count(*) - count(DISTINCT (timestamp, visitorid, event, itemid, transactionid)), 'duplicates, removed before funnel' FROM raw
UNION ALL
SELECT 'transaction_event_missing_transactionid', count(*) FILTER (WHERE event = 'transaction' AND transactionid IS NULL), 'expect 0' FROM raw
UNION ALL
SELECT 'non_transaction_event_with_transactionid', count(*) FILTER (WHERE event <> 'transaction' AND transactionid IS NOT NULL), 'expect 0' FROM raw
UNION ALL
SELECT 'timestamp_before_2015_05_03', count(*) FILTER (WHERE timestamp < 1430610000000), 'expect 0 — window starts 2015-05-03' FROM raw
UNION ALL
SELECT 'timestamp_after_2015_09_18', count(*) FILTER (WHERE timestamp > 1442611200000), 'expect 0 — window ends 2015-09-18 (last event 02:59 UTC that day)' FROM raw
UNION ALL
SELECT 'distinct_transaction_ids', count(DISTINCT transactionid), 'expect 17,672 — fewer than transaction events (22,457) because one order can hold several items' FROM raw
UNION ALL
SELECT 'distinct_visitors', count(DISTINCT visitorid), 'expect 1,407,580' FROM raw
UNION ALL
SELECT 'distinct_items_in_events', count(DISTINCT itemid), 'expect 235,061 — fewer than the 417,053 items in item_properties' FROM raw;

-- Expected output (computed 2026-12-03 from the real data):
--   total_rows 2,756,101 | every null / out-of-range / bad-event check 0
--   exact_duplicate_rows 460 | transaction ids 17,672
--   distinct visitors 1,407,580 | distinct items in events 235,061
