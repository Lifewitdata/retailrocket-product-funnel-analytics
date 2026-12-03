"""funnel_logic.py — tested reference implementation of the funnel logic.

The notebook (notebooks/analysis.ipynb) re-implements these same steps
inline, cell by cell, so it stays standalone with no imports from here.
This module exists so the logic can be unit-tested (tests/) and reused
by the Streamlit app (app.py) without copy-pasting code.

Rules (identical in the notebook, the SQL files and this module):
  * Exact duplicate rows (same timestamp, visitor, event, item,
    transactionid) are removed before any count. The raw file has 460.
  * A session is a run of events from one visitor with no gap longer
    than SESSION_GAP_MINUTES (30) between consecutive events. The
    dataset has no session id, so the session is defined, not observed.
  * Cart abandonment (visitor level) = visitors with a cart but no
    transaction / visitors with a cart. Event and session versions use
    the same idea at their own grain.
"""

import pandas as pd

SESSION_GAP_MINUTES = 30

EVENT_ORDER = ["view", "addtocart", "transaction"]


def load_events(path):
    """Read events.csv with the documented dtypes."""
    return pd.read_csv(
        path,
        dtype={
            "timestamp": "int64",
            "visitorid": "int64",
            "event": "category",
            "itemid": "int64",
            "transactionid": "float64",
        },
    )


def dedupe_events(events):
    """Drop exact duplicate rows. Returns (deduped_frame, n_removed)."""
    before = len(events)
    deduped = events.drop_duplicates().reset_index(drop=True)
    return deduped, before - len(deduped)


def add_sessions(events, gap_minutes=SESSION_GAP_MINUTES):
    """Add session columns. Input must have timestamp (ms) and visitorid.

    Returns a copy sorted by visitor then time, with:
      ts          — timestamp as datetime (UTC)
      gap_min     — minutes since the visitor's previous event (NaN first)
      new_session — True when the event starts a new session
      session_no  — 1, 2, 3, ... per visitor
    """
    out = events.copy()
    out["ts"] = pd.to_datetime(out["timestamp"], unit="ms", utc=True)
    out = out.sort_values(["visitorid", "ts"]).reset_index(drop=True)
    out["prev_ts"] = out.groupby("visitorid")["ts"].shift(1)
    out["gap_min"] = (out["ts"] - out["prev_ts"]).dt.total_seconds() / 60
    out["new_session"] = out["gap_min"].isna() | (out["gap_min"] > gap_minutes)
    out["session_no"] = out.groupby("visitorid")["new_session"].cumsum()
    return out


def event_funnel(events):
    """Event-level funnel. Returns a DataFrame with one row per step."""
    counts = events["event"].value_counts()
    views = int(counts.get("view", 0))
    carts = int(counts.get("addtocart", 0))
    txns = int(counts.get("transaction", 0))
    return pd.DataFrame(
        [
            {"step": "view", "events": views, "step_conversion_pct": None},
            {
                "step": "addtocart",
                "events": carts,
                "step_conversion_pct": round(100 * carts / views, 2) if views else None,
            },
            {
                "step": "transaction",
                "events": txns,
                "step_conversion_pct": round(100 * txns / carts, 2) if carts else None,
            },
        ]
    )


def _steps_present(event_series):
    """Set of event types present in one group (visitor or session)."""
    return set(event_series)


def visitor_funnel(events):
    """Visitor-level funnel. One row per step; a visitor counts for a step
    if they did it at least once anywhere in the window."""
    grouped = events.groupby("visitorid")["event"].apply(_steps_present)
    viewers = sum("view" in s for s in grouped)
    carters = sum("addtocart" in s for s in grouped)
    buyers = sum("transaction" in s for s in grouped)
    return pd.DataFrame(
        [
            {"step": "view", "visitors": viewers, "step_conversion_pct": None},
            {
                "step": "addtocart",
                "visitors": carters,
                "step_conversion_pct": round(100 * carters / viewers, 2) if viewers else None,
            },
            {
                "step": "transaction",
                "visitors": buyers,
                "step_conversion_pct": round(100 * buyers / carters, 2) if carters else None,
            },
        ]
    )


def session_funnel(events_with_sessions):
    """Session-level funnel. Needs the session_no column from add_sessions."""
    grouped = events_with_sessions.groupby(["visitorid", "session_no"])["event"].apply(
        _steps_present
    )
    viewers = sum("view" in s for s in grouped)
    carters = sum("addtocart" in s for s in grouped)
    buyers = sum("transaction" in s for s in grouped)
    return pd.DataFrame(
        [
            {"step": "view", "sessions": viewers, "step_conversion_pct": None},
            {
                "step": "addtocart",
                "sessions": carters,
                "step_conversion_pct": round(100 * carters / viewers, 2) if viewers else None,
            },
            {
                "step": "transaction",
                "sessions": buyers,
                "step_conversion_pct": round(100 * buyers / carters, 2) if carters else None,
            },
        ]
    )


def cart_abandonment(events, events_with_sessions=None):
    """Abandonment at event, visitor and (if sessions supplied) session grain.

    Returns a DataFrame with level, cart_units, txn_units, abandonment_pct.
    """
    rows = []
    counts = events["event"].value_counts()
    carts = int(counts.get("addtocart", 0))
    txns = int(counts.get("transaction", 0))
    rows.append(
        {
            "level": "event",
            "cart_units": carts,
            "txn_units": txns,
            "abandonment_pct": round(100 * (1 - txns / carts), 2) if carts else None,
        }
    )
    grouped = events.groupby("visitorid")["event"].apply(_steps_present)
    carters = sum("addtocart" in s for s in grouped)
    cart_buyers = sum("addtocart" in s and "transaction" in s for s in grouped)
    rows.append(
        {
            "level": "visitor",
            "cart_units": carters,
            "txn_units": cart_buyers,
            "abandonment_pct": round(100 * (1 - cart_buyers / carters), 2)
            if carters
            else None,
        }
    )
    if events_with_sessions is not None:
        sgrouped = events_with_sessions.groupby(["visitorid", "session_no"])[
            "event"
        ].apply(_steps_present)
        scart = sum("addtocart" in s for s in sgrouped)
        scart_buy = sum("addtocart" in s and "transaction" in s for s in sgrouped)
        rows.append(
            {
                "level": "session",
                "cart_units": scart,
                "txn_units": scart_buy,
                "abandonment_pct": round(100 * (1 - scart_buy / scart), 2)
                if scart
                else None,
            }
        )
    return pd.DataFrame(rows)
