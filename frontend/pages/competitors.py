from __future__ import annotations

import pandas as pd
import streamlit as st

from backend.storage.data_loader import read_json, timeline_events
from frontend.components import page_header, data_table, metric_row, empty_state


def render(services) -> None:
    page_header("Competitors", "Review a company’s history or record a new event.")

    competitors = read_json("competitors.json")
    events = timeline_events()
    df = pd.DataFrame(events)

    names = sorted(df["company"].unique())
    chosen = st.selectbox("Select a competitor", names, key="comp_select")
    comp = next((c for c in competitors if c["name"] == chosen), {})

    sub = df[df["company"] == chosen].sort_values("date", ascending=False)

    first, last = (pd.Timestamp(sub["date"].min()), pd.Timestamp(sub["date"].max()))
    metric_row([("Segment",comp.get("segment") or "Unspecified"),
                ("Product",comp.get("product") or "Unspecified"),
                ("Events recorded",len(sub)),("Tracked period",f"{first:%b %Y} – {last:%b %Y}")])
    if comp.get("description"):
        st.caption(comp["description"])

    tabs = st.tabs(["History", "Pricing", "Product", "Hiring", "Other moves"])

    category = sub["category"]
    views = [
        ("history", sub, "Category", "events"),
        ("pricing", sub[category == "pricing"], None, "pricing changes"),
        ("product", sub[category.isin(["product", "feature"])], "Type", "product or feature launches"),
        ("hiring", sub[category == "hiring"], None, "hiring activity"),
        ("mkt", sub[~category.isin(["pricing", "product", "feature", "hiring"])], "Type", "other moves"),
    ]
    for tab, (key, events, label, description) in zip(tabs, views):
        with tab:
            if events.empty:
                empty_state(f"No {description}", f"No recorded {description} for {chosen}.")
                continue
            columns = {"date": "Date"}
            if label:
                columns["category"] = label
            columns.update(detail="Detail", source="Source")
            data_table(events[list(columns)].rename(columns=columns), key=f"comp_{key}")

    st.markdown('<hr class="divider">', unsafe_allow_html=True)
    st.subheader("Add a new competitor event")
    if message := st.session_state.pop("event_success", None):
        st.success(message)
    with st.form("add_event_form", clear_on_submit=False):
        e1, e2 = st.columns(2)
        with e1:
            new_company = st.selectbox("Competitor", names, index=names.index(chosen), key="new_company", accept_new_options=True)
            new_category = st.selectbox("Category", ["pricing", "product", "feature", "hiring", "marketing", "partnership", "expansion", "strategy"], key="new_category")
            new_date = st.date_input("Date", key="new_date")
        with e2:
            new_detail = st.text_area("What happened", key="new_detail", height=128)
            new_source = st.text_input("Source", value="Manual entry", key="new_source")
        submitted = st.form_submit_button("Record event", type="primary")
        if submitted:
            if not new_detail.strip():
                st.warning("Please describe what happened.")
            else:
                res = services.data_loader.add_event(
                    company=new_company or "", category=new_category, detail=new_detail.strip(),
                    date_str=str(new_date), source=new_source.strip() or "Manual entry",
                )
                if res["ok"]:
                    st.session_state.event_success = f"Saved {new_company} event to Hindsight and the timeline."
                    st.rerun()
                else:
                    st.error(res["error"])
