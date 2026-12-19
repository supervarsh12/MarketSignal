from html import escape
from math import ceil

import pandas as pd
import streamlit as st

from backend.storage.data_loader import timeline_events
from frontend.components import (COLORS, answer_body, empty_state, icon, page_header,
                           panel_title, memory_evidence_list)

COMPANY_COLORS = dict(zip(["Nimbus", "ApexFlow", "OrbitDesk", "NovaStack", "Vaultora"], COLORS))
TAGS = {"pricing":"gold", "hiring":"mint", "marketing":"rose", "partnership":"mint",
        "product":"lilac", "feature":"lilac", "expansion":"gold", "strategy":"gray"}


def month_counts(df, months):
    return df.groupby("month").size().reindex(months, fill_value=0).to_list()


def spark(values, color):
    peak = max(max(values), 1)
    coords = " ".join(f"{i*98/max(1,len(values)-1):.2f},{29-v*25/peak:.2f}"
                      for i,v in enumerate(values))
    return (f'<svg class="ms-spark" aria-hidden="true" viewBox="0 0 98 32" preserveAspectRatio="none">'
            f'<polygon points="0,32 {coords} 98,32" fill="{color}" fill-opacity=".08"/>'
            f'<polyline points="{coords}" fill="none" stroke="{color}" stroke-width="2" '
            'stroke-linecap="round" stroke-linejoin="round"/></svg>') if len(values)>1 else ""


def stats(df, months):
    stats = [
        ("Events tracked","Intelligence Timeline",df),
        ("Product updates","product",df[df.category.isin(["product","feature"])]),
        ("Pricing changes","price",df[df.category=="pricing"]),
        ("Hiring updates","team",df[df.category=="hiring"]),
    ]
    cards = []
    for (title, glyph, subset), color in zip(stats, COLORS):
        cards.append(f'<div class="ms-metric"><div class="ms-topline">'
                     f'<span class="ms-icon" style="color:{color}">{icon(glyph,17)}</span>{title}</div>'
                     f'<div class="ms-split"><strong class="ms-big">{len(subset):,}</strong>'
                     f'{spark(month_counts(subset, months),color)}</div></div>')
    return '<div class="ms-metrics">' + "".join(cards) + '</div>'


def activity(df, months):
    values = month_counts(df,months)
    step = max(1,ceil(max(values)/4))
    positions = [(100*i/(len(values)-1) if len(values)>1 else 50, 100-v*25/step)
                 for i,v in enumerate(values)]
    points = " ".join(f"{x:.2f},{y:.2f}" for x,y in positions)
    grid = "".join(f'<div class="ms-gridline" style="bottom:{i*25}%"><span>{i*step}</span></div>'
                   for i in range(5))
    svg = (f'<svg aria-hidden="true" class="ms-line" viewBox="0 0 100 100" preserveAspectRatio="none">'
           '<defs><linearGradient id="ms-shade" x1="0" y1="0" x2="0" y2="1">'
           '<stop offset="0%" stop-color="#977dff" stop-opacity=".38"/>'
           '<stop offset="100%" stop-color="#977dff" stop-opacity=".01"/></linearGradient></defs>'
           f'<polygon points="0,100 {points} 100,100" fill="url(#ms-shade)"/>'
           f'<polyline points="{points}" fill="none" stroke="#aa95ff" stroke-width="2.8" '
           'stroke-linejoin="round" vector-effect="non-scaling-stroke"/></svg>') if len(values)>1 else ""
    labels, dots = [], []
    stride = max(1,ceil(len(months)/12))
    for i, (month, value, (x,y)) in enumerate(zip(months, values, positions)):
        if i%stride==0:
            short = month.strftime("%b") if len(months)<=12 else month.strftime("%b %y")
            hide = "hide-small" if (i//stride)%2 and len(months)>6 else ""
            labels.append(f'<span class="ms-x {hide}" style="left:{x:.2f}%">{short}</span>')
        side = "first" if x<12 else ("last" if x>88 else "")
        dots.append(f'<span class="ms-point {side}" role="img" tabindex="0" '
                    f'aria-label="{month.strftime("%b %Y")} · {value} events" '
                    f'style="top:{y:.2f}%;left:{x:.2f}%"></span>')
    return ('<div class="ms-card"><div class="ms-chart-title"><strong>Market activity</strong>'
            '<span>Events per month</span></div><div class="ms-graph">'
            +grid+svg+"".join(labels+dots)+'</div></div>')


def categories(df):
    counts = df.category.value_counts()
    items = list(counts.items())
    if len(items)>6:
        items = items[:5]+[("Other",sum(v for _,v in items[5:]))]
    bars = []
    largest = max(v for _,v in items)
    for (name,n),color in zip(items,COLORS):
        bars.append(f'<div class="ms-category"><span>{escape(str(name).capitalize())}</span>'
                    f'<i><b style="background:{color};width:{100*n/largest:.2f}%"></b></i>'
                    f'<strong>{n}</strong></div>')
    return ('<div class="ms-card"><div class="ms-chart-title"><strong>Event categories</strong>'
            f'<span>{len(counts)} categories</span></div><div class="ms-bars">'
            + "".join(bars) + '</div></div>')


def feed(df, limit=6):
    rows = []
    for event in df.sort_values("date", ascending=False, kind="stable").head(limit).itertuples():
        color = COMPANY_COLORS.get(event.company, COLORS[-1])
        tone = TAGS.get(event.category, "gray")
        rows.append(f'<div class="ms-event"><div class="ms-company">'
                    f'<i style="color:{color}">{escape(event.company[:1])}</i>{escape(event.company)}</div>'
                    f'<div><span class="ms-tag {tone}">{escape(event.category.capitalize())}</span></div>'
                    f'<span>{escape(event.detail)}</span><time>{event.date.strftime("%d %b %Y")}</time></div>')
    return ('<div class="ms-card ms-feed"><div class="ms-chart-title"><strong>Recent activity</strong>'
            f'<span>Latest {len(rows)} of {len(df)} events</span></div><div class="ms-event ms-label">'
            '<div>Competitor</div><div>Category</div><span>What changed</span><span>Date</span></div>'
            + "".join(rows) + '</div>')


def render(services):
    df = pd.DataFrame(timeline_events())
    if df.empty:
        page_header("Market overview", "Track competitor activity over time.")
        empty_state("No activity yet", "Add your first event under Competitors.")
        return
    df["date"] = pd.to_datetime(df.date)
    df["month"] = df.date.dt.to_period("M")
    selected = st.session_state.get("ov_window") or "All activity"
    end = df.month.max()
    start = df.month.min()
    if selected!="All activity":
        start = max(start,end-(5 if selected=="6 months" else 2))
    current = df[df.month >= start]
    first, last = current.date.min(), current.date.max()
    page_header("Market overview", f"Tracking {current.company.nunique()} competitors across {current.category.nunique()} event categories.",
                f"{first:%d %b %Y} – {last:%d %b %Y}")
    tools, action = st.columns([2.2,1],vertical_alignment="center")
    with tools:
        period = st.segmented_control("Activity window", ["All activity", "6 months", "3 months"],
                                      default="All activity", required=True, key="ov_window", label_visibility="collapsed")
    with action:
        generate = st.button("Generate briefing", icon=":material/auto_awesome:", type="primary",
                             key="exec_briefing", width="stretch")
    months = pd.period_range(start,end,freq="M")
    if len(months)>24:
        months = months[-24:]
        st.caption("Monthly charts show the latest 24 months. Totals cover the selected period.")
    st.html(stats(current,months))
    if generate:
        question = (f"Summarize competitive threats and opportunities for PulseWork from {start} to {end}. "
                    "Give three prioritized actions and identify any gaps in the retrieved evidence.")
        with st.spinner("Preparing your briefing…"):
            st.session_state.overview_brief = (period,services.analyst.analyze(question,memory_on=True))
    if st.session_state.get("overview_brief", [None])[0] == period:
        result = st.session_state.overview_brief[1]
        with st.container(border=True):
            panel_title("AI Analyst","Executive briefing", "Based on the records retrieved from Hindsight")
            if result.warning:
                st.warning(result.warning)
            if result.error:
                st.error(result.error)
            else:
                answer_body(result.answer,result.response_ms,result.retrieved_memories)
                with st.expander("Supporting evidence"):
                    memory_evidence_list([vars(m) for m in result.retrieved_memories])
            if st.button("Dismiss briefing",key="ov_dismiss"):
                st.session_state.pop("overview_brief")
                st.rerun()
    st.html('<div class="ms-grid">'+activity(current,months)+categories(current)+'</div>')
    st.html(feed(current))
    with st.expander("Strategic risks and opportunities"):
        for category, focus, action_text in [
            ("pricing", "Pricing pressure", "Compare the effective monthly cost against PulseWork’s small-team plan."),
            ("product", "Product competition", "Check whether this capability appears in customer requests."),
            ("expansion", "Market expansion", "Look for underserved segments before targeting the same market."),
        ]:
            subset = current[current.category==category].sort_values("date")
            if not subset.empty:
                latest = subset.iloc[-1]
                st.html(f'<div class="ms-fact"><b>{focus}</b><div>{latest.date:%d %b %Y} · '
                        f'{escape(latest.company)} — {escape(latest.detail)}</div>'
                        f'<div class="ms-muted">{escape(action_text)}</div></div>')
    with st.expander("Compare monthly activity by competitor"):
        import plotly.graph_objects as go
        wide = current.groupby(["month","company"]).size().unstack(fill_value=0).reindex(months,fill_value=0)
        fig = go.Figure()
        for name in wide.columns:
            fig.add_bar(x=wide.index.astype(str).tolist(),y=wide[name].tolist(),name=name,
                        marker_color=COMPANY_COLORS.get(name,COLORS[-1]))
        fig.update_layout(barmode="stack",height=335,paper_bgcolor="rgba(0,0,0,0)",
                          plot_bgcolor="rgba(0,0,0,0)",font_color="#bac4da",hovermode="x unified",
                          margin=dict(t=8,b=12,r=12,l=8),legend=dict(orientation="h",y=-.2),
                          yaxis=dict(gridcolor="#303747",rangemode="tozero"))
        st.plotly_chart(fig,width="stretch",theme=None)
