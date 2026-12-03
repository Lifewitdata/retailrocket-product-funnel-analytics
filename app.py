# RetailRocket product funnel — Streamlit dashboard
#
# Reads the tables the notebook writes to outputs/tables/. If those are
# missing (notebook not run yet) it computes the same funnel straight from
# data/events.csv with funnel_logic.py, so the app never shows hard-coded
# numbers. No revenue or AOV is shown anywhere: the dataset has no price
# column, so there is no revenue to show.
#
# Run:  streamlit run app.py

from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).parent
TABLES = ROOT / "outputs" / "tables"
DATA = ROOT / "data" / "events.csv"

st.set_page_config(page_title="RetailRocket product funnel", layout="wide")
st.title("RetailRocket — where does the funnel leak?")
st.caption(
    "Real clickstream, 3 May – 18 Sep 2015 (4.5 months). "
    "View → add-to-cart → transaction. All IDs are hashed; there is no "
    "price column, so no revenue or AOV is shown. Session = 30-minute "
    "inactivity gap (the dataset has no session id)."
)


@st.cache_data
def load_table(name):
    path = TABLES / name
    if path.exists():
        return pd.read_csv(path)
    return None


@st.cache_data
def compute_from_raw():
    from funnel_logic import (
        add_sessions,
        cart_abandonment,
        dedupe_events,
        event_funnel,
        load_events,
        session_funnel,
        visitor_funnel,
    )

    events = load_events(DATA)
    events, n_dup = dedupe_events(events)
    sessions = add_sessions(events)
    return {
        "event": event_funnel(events),
        "visitor": visitor_funnel(events),
        "session": session_funnel(sessions),
        "abandonment": cart_abandonment(events, sessions),
        "n_dup": n_dup,
        "n_rows": len(events),
    }


def kpi_cards(event_f, visitor_f):
    views = int(event_f.set_index("step").loc["view", "events"])
    carts = int(event_f.set_index("step").loc["addtocart", "events"])
    txns = int(event_f.set_index("step").loc["transaction", "events"])
    viewers = int(visitor_f.set_index("step").loc["view", "visitors"])
    buyers = int(visitor_f.set_index("step").loc["transaction", "visitors"])
    cols = st.columns(5)
    cols[0].metric("Visitors", f"{viewers:,}")
    cols[1].metric("Views", f"{views:,}")
    cols[2].metric("Add-to-carts", f"{carts:,}")
    cols[3].metric("Transactions", f"{txns:,}")
    cols[4].metric("Buyers", f"{buyers:,}")
    cols = st.columns(3)
    cols[0].metric("View → cart (visitors)", f"{100 * int(visitor_f.set_index('step').loc['addtocart', 'visitors']) / viewers:.2f}%")
    cols[1].metric("Cart → purchase (visitors)", f"{100 * buyers / int(visitor_f.set_index('step').loc['addtocart', 'visitors']):.2f}%")
    cols[2].metric("Overall (visitors)", f"{100 * buyers / viewers:.3f}%")


event_f = load_table("funnel_event.csv")
visitor_f = load_table("funnel_visitor.csv")
session_f = load_table("funnel_session.csv")
abandon = load_table("cart_abandonment.csv")
category_f = load_table("category_funnel_top_level.csv")
hourly = load_table("hourly.csv")
dow = load_table("day_of_week.csv")
weekly = load_table("weekly.csv")

if event_f is None or visitor_f is None:
    st.warning(
        "Notebook outputs not found in outputs/tables/ — computing the "
        "funnel live from data/events.csv instead. Run the notebook to "
        "save the tables."
    )
    computed = compute_from_raw()
    event_f, visitor_f, session_f, abandon = (
        computed["event"],
        computed["visitor"],
        computed["session"],
        computed["abandonment"],
    )
    st.info(f"Rows after removing {computed['n_dup']} exact duplicates: {computed['n_rows']:,}")

kpi_cards(event_f, visitor_f)

st.subheader("Funnel — three grains, same leak")
tab1, tab2, tab3 = st.tabs(["Event level", "Visitor level", "Session level"])
with tab1:
    st.dataframe(event_f, use_container_width=True)
    st.bar_chart(event_f.set_index("step")["events"])
with tab2:
    st.dataframe(visitor_f, use_container_width=True)
    st.bar_chart(visitor_f.set_index("step")["visitors"])
with tab3:
    if session_f is not None:
        st.dataframe(session_f, use_container_width=True)
        st.bar_chart(session_f.set_index("step")["sessions"])
    else:
        st.write("Run the notebook to generate the session-level funnel.")

st.subheader("Cart abandonment")
if abandon is not None:
    st.dataframe(abandon, use_container_width=True)
    st.write(
        "Read it this way: about 7 in 10 visitors who cart never buy, and "
        "about 7 in 10 cart sessions end without a purchase in that session. "
        "The leak is view → cart, not cart → purchase."
    )

st.subheader("Category funnel (top-level categories, anonymised IDs)")
if category_f is not None:
    top = category_f.sort_values("view", ascending=False).head(10)
    st.dataframe(top, use_container_width=True)
    st.bar_chart(top.set_index("top_categoryid")["overall_pct"])
    st.write(
        "Categories are hashed IDs, not names. Category 1224 converts "
        "best among the large categories; 378 converts worst. Several "
        "small categories had views and zero carts."
    )
else:
    st.write("Run the notebook §6 to generate the category funnel.")

st.subheader("When do people browse and buy? (timestamps are UTC)")
col_a, col_b = st.columns(2)
with col_a:
    if hourly is not None:
        st.write("Views and transactions by hour of day")
        st.bar_chart(hourly.set_index("hour")[["views", "transactions"]])
with col_b:
    if dow is not None:
        st.write("Events and transactions by day of week")
        st.dataframe(dow, use_container_width=True)

if weekly is not None:
    st.subheader("Weekly trend — roughly flat, no strong growth or collapse")
    st.line_chart(weekly.set_index("week_start")["events"])

st.divider()
st.caption(
    "Source: RetailRocket recommender system dataset, Kaggle "
    "(CC BY-NC-SA 4.0), 3 May – 18 Sep 2015. No revenue, no AOV, no "
    "recommender model — this is a funnel analysis, not a prediction "
    "project. See README.md §10 for everything that is NOT claimed."
)
