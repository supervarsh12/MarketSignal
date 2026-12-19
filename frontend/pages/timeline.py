from __future__ import annotations

import pandas as pd
import streamlit as st

from backend.storage.data_loader import timeline_events
from frontend.components import page_header, data_table, empty_state


def render(services) -> None:
    page_header("Intelligence timeline", "Filter the event history by company, category and date.")

    events = timeline_events()
    df = pd.DataFrame(events)
    df["date"] = pd.to_datetime(df["date"])

    with st.container(border=True):
        c1, c2, c3 = st.columns([1,1,1.15])
        companies = c1.multiselect("Competitors", sorted(df["company"].unique()), placeholder="All competitors", key="tl_companies")
        cats = c2.multiselect("Categories", sorted(df["category"].unique()), placeholder="All categories", key="tl_cats")
        date_range = c3.date_input("Date range", value=[df["date"].min().date(), df["date"].max().date()], key="tl_dates")
    mask = df["company"].isin(companies or df["company"]) & df["category"].isin(cats or df["category"])
    if len(date_range) == 2:
        start = pd.Timestamp(date_range[0]); end = pd.Timestamp(date_range[1]) + pd.Timedelta(days=1)
        mask = mask & (df["date"] >= start) & (df["date"] < end)

    filtered = df[mask].sort_values("date", ascending=False)
    st.caption(f"{len(filtered)} events match the current filters.")

    if not filtered.empty:
        show = filtered[["date", "company", "category", "detail", "source"]].copy()
        show["date"] = show["date"].dt.strftime("%Y-%m-%d")
        show.columns = ["Date", "Competitor", "Category", "Detail", "Source"]
        data_table(show, key="timeline_table")
    else:
        empty_state("No events match", "Try broadening your filters.")

    st.subheader("Activity by category")
    cat_counts = filtered["category"].value_counts()
    if not cat_counts.empty:
        import plotly.graph_objects as go
        fig = go.Figure(data=[go.Bar(
            x=cat_counts.index.tolist(), y=cat_counts.values.tolist(),
            marker_color="#A695FF",
        )])
        fig.update_layout(
            template="plotly_dark", paper_bgcolor="#0B0E16", plot_bgcolor="#0B0E16",
            font=dict(color="#F8FAFC"), height=300,
            margin=dict(t=20, b=40, l=40, r=20),
            yaxis_title="Events", yaxis_gridcolor="#30374a",
        )
        st.plotly_chart(fig, width="stretch",theme=None)
