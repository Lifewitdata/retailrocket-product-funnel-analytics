"""Tests for the funnel logic in funnel_logic.py.

The sample file (tests/data/sample_events.csv) is hand-built, 15 rows,
6 visitors, and covers the edge cases that matter in the real data:
  * visitor 1 — full funnel in one session (view, view, cart, txn)
  * visitor 2 — cart 43 minutes after the view, so a second session;
    carts and never buys (an abandoner)
  * visitor 3 — view only
  * visitor 4 — the same view row twice (an exact duplicate to remove),
    then a cart and no purchase
  * visitor 5 — a transaction with no view and no cart event
  * visitor 6 — active on two days: a view on day 1, then view + cart
    + transaction on day 2 (a returning visitor, two sessions)

Expected values below were counted by hand from that file, not copied
from the real dataset. Run:  pytest tests/ -v
"""

from pathlib import Path

import pandas as pd

from funnel_logic import (
    add_sessions,
    cart_abandonment,
    dedupe_events,
    event_funnel,
    load_events,
    session_funnel,
    visitor_funnel,
)

SAMPLE = Path(__file__).parent / "data" / "sample_events.csv"


def load_sample():
    events = load_events(SAMPLE)
    deduped, _ = dedupe_events(events)
    return events, deduped


def test_dedup_removes_one_exact_duplicate_row():
    events, deduped = load_sample()
    assert len(events) == 15
    assert len(deduped) == 14


def test_sessionisation_30_minute_gap():
    _, deduped = load_sample()
    sess = add_sessions(deduped)
    per_visitor = sess.groupby("visitorid")["session_no"].max()
    assert per_visitor.loc[1] == 1  # all events within 15 minutes
    assert per_visitor.loc[2] == 2  # cart 43 minutes after the view
    assert per_visitor.loc[6] == 2  # second day is a new session
    assert sess["session_no"].notna().all()
    assert sess.groupby(["visitorid", "session_no"]).ngroups == 8


def test_event_funnel_counts():
    _, deduped = load_sample()
    funnel = event_funnel(deduped).set_index("step")
    assert funnel.loc["view", "events"] == 7
    assert funnel.loc["addtocart", "events"] == 4
    assert funnel.loc["transaction", "events"] == 3
    assert funnel.loc["addtocart", "step_conversion_pct"] == 57.14
    assert funnel.loc["transaction", "step_conversion_pct"] == 75.0


def test_visitor_funnel_counts():
    _, deduped = load_sample()
    funnel = visitor_funnel(deduped).set_index("step")
    assert funnel.loc["view", "visitors"] == 5
    assert funnel.loc["addtocart", "visitors"] == 4
    assert funnel.loc["transaction", "visitors"] == 3
    assert funnel.loc["addtocart", "step_conversion_pct"] == 80.0
    assert funnel.loc["transaction", "step_conversion_pct"] == 75.0


def test_session_funnel_counts():
    _, deduped = load_sample()
    sess = add_sessions(deduped)
    funnel = session_funnel(sess).set_index("step")
    assert funnel.loc["view", "sessions"] == 6
    assert funnel.loc["addtocart", "sessions"] == 4
    assert funnel.loc["transaction", "sessions"] == 3


def test_cart_abandonment_all_three_grains():
    _, deduped = load_sample()
    sess = add_sessions(deduped)
    result = cart_abandonment(deduped, sess).set_index("level")
    assert result.loc["event", "abandonment_pct"] == 25.0
    assert result.loc["visitor", "abandonment_pct"] == 50.0
    assert result.loc["session", "abandonment_pct"] == 50.0
    assert result.loc["visitor", "cart_units"] == 4
    assert result.loc["visitor", "txn_units"] == 2


def test_transaction_without_cart_or_view_is_still_counted():
    _, deduped = load_sample()
    funnel = visitor_funnel(deduped).set_index("step")
    # Visitor 5 bought with no view and no cart event. The funnel must
    # count them as a buyer, not drop them for "not following the path".
    assert funnel.loc["transaction", "visitors"] == 3
    assert funnel.loc["view", "visitors"] == 5


def test_load_events_uses_the_documented_columns():
    events, _ = load_sample()
    assert list(events.columns) == [
        "timestamp",
        "visitorid",
        "event",
        "itemid",
        "transactionid",
    ]
    assert events["event"].isin(["view", "addtocart", "transaction"]).all()
