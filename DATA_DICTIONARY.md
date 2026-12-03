# DATA_DICTIONARY.md — RetailRocket recommender system dataset

Source: Kaggle, `retailrocket/ecommerce-dataset`,
https://www.kaggle.com/datasets/retailrocket/ecommerce-dataset
Licence: CC BY-NC-SA 4.0. Collected from a real e-commerce website,
3 May – 18 Sep 2015 (about 4.5 months). All values are hashed for
privacy. Row counts below were verified 2026-12-03 from the downloaded
files (Kaggle page is the source of truth if counts ever disagree).

## events.csv — 2,756,101 rows

One row per event. Grain: one visitor–item interaction.

| Column | Type | Meaning | Known limits |
| --- | --- | --- | --- |
| `timestamp` | int, ms since epoch | When the event happened, UTC | No timezone for the store is published; hour-of-day is directional |
| `visitorid` | int, hashed | Anonymous visitor | Not a logged-in user id; the same person on two devices looks like two visitors; no demographics |
| `event` | string | `view`, `addtocart`, or `transaction` | Only three values; there is no `remove_from_cart`, `search`, or `checkout_start` event |
| `itemid` | int, hashed | Anonymous item | No product name, no product text that can be read |
| `transactionid` | float, nullable | Order id, filled only for `transaction` events | 17,672 distinct ids for 22,457 transaction events — one order can hold several items (median 1 item, mean 1.27); null on every view and cart by design |

Verified: 2,664,312 views, 69,332 add-to-carts, 22,457 transactions
before dedup; 460 exact duplicate rows (366 of them add-to-cart),
removed before the funnel. After dedup: 2,756,101 − 460 = 2,755,641
rows; 2,664,218 views, 68,966 add-to-carts, 22,457 transactions.
1,407,580 unique visitors; 235,061 unique items appear in events.

## item_properties_part1.csv + part2.csv — 20,275,902 rows in total

Long (key–value) format. Grain: one property value for one item at
one point in time. The two files hold different properties for the
same 417,053 items — they are not two halves of the item list.

| Column | Type | Meaning | Known limits |
| --- | --- | --- | --- |
| `timestamp` | int, ms since epoch | When this property value was recorded | Properties change over time; the same item can have several `categoryid` rows |
| `itemid` | int, hashed | Anonymous item | Same hashed id space as `events.itemid` |
| `property` | string | Property name | Mostly hashed numeric codes (`888`, `790`, `6`, `283`, `776`, `678`, …) whose meaning is not published; the readable ones are `categoryid` and `available` |
| `value` | string | Property value | Hashed for text/numeric codes; for `categoryid` it is a category id (integer as text) |

Verified: part 1 has 10,999,999 rows, part 2 has 9,275,903 rows.
`categoryid` rows: 426,305 in part 1 and 361,909 in part 2 (788,214
in total, across 417,053 items — most items changed category or were
re-recorded). This project uses only the **latest** `categoryid` per
item (max timestamp) and ignores every other property, because their
meaning is not published and they cannot be interpreted honestly.

There is **no price property with a usable meaning** in this file.
Do not build revenue or AOV from it.

## category_tree.csv — 1,669 rows

| Column | Type | Meaning | Known limits |
| --- | --- | --- | --- |
| `categoryid` | int | Category id | Hashed; no category names anywhere in the dataset |
| `parentid` | float, nullable | Parent category id; empty for root categories | 25 root categories; a few category ids used in `item_properties` do not appear in this tree at all (orphans — counted in the notebook, not dropped) |

## What is NOT in this dataset

- No price, revenue, cost, or discount — so no AOV, no revenue, no margin.
- No session id — sessions are defined in the notebook (30-minute gap).
- No user demographics, no channel, no device, no geography.
- No experiment or test/control assignment — nothing here proves a
  change *caused* a lift.
- No product names or descriptions that can be read.
- No Zepto or quick-commerce data, and no employment data of any kind.
