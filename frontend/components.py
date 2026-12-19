"""Shared visual language for the local MarketSignal workspace."""
from __future__ import annotations

from html import escape
from pathlib import Path
from urllib.parse import quote

import streamlit as st

# All glyphs have the same view box and stroke weight, including the sidebar icons.
PATHS = {
    "Overview": "M3 3h7v9H3zM14 3h7v5h-7zM14 12h7v9h-7zM3 16h7v5H3z",
    "Competitors": "M3 21V6l10-3v18M13 9h8v12M7 9h2M7 13h2M7 17h2M17 13h1M17 17h1M2 21h20",
    "Intelligence Timeline": "M2 12h5l3-8 4 16 3-8h5",
    "AI Analyst": "M10 3q1 8 8 9-7 1-8 9-1-8-8-9 7-1 8-9zM19 2v6M16 5h6",
    "Predictions": "M3 18l6-6 4 4 8-10M14 6h7v7",
    "Strategy Simulator": "M7 3h10M9 3v7L3 19q-1 2 2 2h14q3 0 2-2l-6-9V3M7 14h10",
    "Memory Explorer": "M4 6a8 3 0 1 0 16 0 8 3 0 1 0-16 0M4 6v12a8 3 0 0 0 16 0V6M4 12a8 3 0 0 0 16 0",
    "Memory Comparison": "M4 7h16l-4-4M20 17H4l4 4M20 7l-4 4M4 17l4-4",
    "Alerts": "M4 18h16l-2-4v-4a6 6 0 0 0-12 0v4zM10 21h4M12 2v2",
    "Reports": "M5 3h9l5 5v13H5zM14 3v6h5M9 13h6M9 17h6",
    "Settings": "M3 7h4m4 0h10M3 17h10m4 0h4M7 7a2 2 0 1 0 4 0 2 2 0 1 0-4 0M13 17a2 2 0 1 0 4 0 2 2 0 1 0-4 0",
    "calendar": "M4 5h16v16H4zM8 3v4M16 3v4M4 10h16M8 14h2M14 14h2M8 17h2",
    "price": "M3 3h9l10 10-9 9L3 12zM8 8h.01",
    "product": "M12 2l9 5v10l-9 5-9-5V7zM3 7l9 5 9-5M12 12v10M7.5 4.5l9 5",
    "team": "M14 21v-2a5 5 0 0 0-5-5H7a5 5 0 0 0-5 5v2M4 7a4 4 0 1 0 8 0 4 4 0 1 0-8 0M16 4a4 4 0 0 1 0 7M17 15a5 5 0 0 1 5 5",
    "groq": "M13 2L4 14h7l-1 8L20 10h-8z",
}
COLORS = ["#A695FF", "#42D6BD", "#6EB3FF", "#FFB96B", "#F191C2", "#8191AA"]
CSS = (Path(__file__).resolve().parent / "styles" / "theme.css").read_text(encoding="utf-8")


def _mask(name):
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" '
           'stroke="black" fill="none" stroke-linejoin="round" stroke-linecap="round" '
           f'stroke-width="1.8"><path d="{PATHS[name]}"/></svg>')
    return "url(data:image/svg+xml," + quote(svg, safe="") + ")"


def icon(name, size=18):
    return (f'<span aria-hidden="true" style="display:inline-block;width:{size}px;height:{size}px;'
            f'background:currentColor;mask:{_mask(name)} center/contain no-repeat"></span>')


def inject_css(labels):
    rules = []
    for i, name in enumerate(labels, 1):
        rules.append(f'.st-key-nav_radio label:has(input[value="{i-1}"])::before'
                     '{mask-image:' + _mask(name) + '}')
    st.html("<style>" + CSS + "".join(rules) + "</style>")


def sidebar(services, labels):
    with st.sidebar:
        st.html('<div class="ms-brand"><div class="ms-mark"><i></i><i></i><i></i><i></i></div>'
                '<div>MarketSignal<span>AI</span></div></div><div class="ms-kicker">Workspace</div>')
        page = st.radio("Navigation", labels, key="nav_radio", label_visibility="collapsed")
        offline = services.config.offline_mode
        lines = []
        for name, client in [("Hindsight", services.hindsight), ("Groq", services.groq)]:
            state = "Offline" if offline else ("Configured" if client.available else "Unavailable")
            lines.append(f'<div class="ms-state"><span>{name}</span>{pill(state)}</div>')
        st.html('<div class="ms-services"><div class="ms-kicker">Services</div>'
                + "".join(lines) + '<small>Test connections in Settings.</small></div>')
    return page


def pill(state):
    tone = {"Connected": "mint", "Configured": "lilac", "Failed": "rose",
            "Unavailable": "gold"}.get(state, "gray")
    return f'<span class="ms-pill {tone}">{escape(state)}</span>'


def page_header(title: str, subtitle: str, period=""):
    meta = (f'<div class="ms-date">{icon("calendar",16)}{escape(period)}</div>' if period else "")
    st.html(f'<div class="ms-heading"><div><div class="ms-title" role="heading" aria-level="1">'
            f'{escape(title)}</div><div class="ms-sub">{escape(subtitle)}</div></div>'
            f'<div class="ms-head-meta">{meta}<span class="ms-demo">Demo data</span></div></div>')


def panel_title(name, title, description="", state=None):
    status = pill(state) if state else ""
    st.html(f'<div class="ms-panel"><span class="ms-icon">{icon(name,20)}</span>'
            f'<div class="ms-grow"><strong>{escape(title)}</strong>'
            f'<div class="ms-muted">{escape(description)}</div></div>{status}</div>')


def info_rows(rows):
    st.html('<dl class="ms-list">' + "".join(
        f'<div><dt>{escape(str(k))}</dt><dd>{escape(str(v))}</dd></div>' for k, v in rows
    ) + '</dl>')


def metric_row(metrics):
    cells = "".join(f'<div class="ms-metric"><span>{escape(str(k))}</span>'
                    f'<strong>{escape(str(v))}</strong></div>' for k, v in metrics)
    st.html(f'<div class="ms-metrics">{cells}</div>')


def memory_evidence_list(memories, label="Retrieved evidence", key_prefix="ev"):
    if not memories:
        st.caption("No matching memories.")
        return
    prefix = "F" if "pref" in key_prefix else "E"
    for i, m in enumerate(memories, 1):
        date = m.get("date") or m.get("occurred_start")
        meta = " · ".join(str(v) for v in (m.get("type"), str(date)[:10] if date else None) if v)
        st.html(f'<div class="ms-fact"><b>[{prefix}{i}]</b> <small>{escape(meta)}</small>'
                f'<div>{escape(str(m.get("text", "")))}</div></div>')


def answer_body(answer, elapsed, evidence):
    # Use native Markdown for headings/lists. Never interpret model output as HTML.
    st.markdown(answer.replace("$", r"\$"), unsafe_allow_html=False)
    st.caption(f"{len(evidence)} supporting records  ·  {elapsed or 0:,} ms")


def data_table(df, key="table", height="auto"):
    if df is None or df.empty:
        st.info("No data to display.")
        return
    widths = {"Date":108, "Competitor":135, "Category":128, "Detail":360,
              "Source":215, "Type":125, "Message":285, "predicted_move":350}
    config = {k: st.column_config.TextColumn(k.replace("_"," ").capitalize(), width=v)
              for k, v in widths.items() if k in df.columns}
    st.dataframe(df, width="stretch", hide_index=True, key=key, height=height,
                 column_config=config, row_height=40)


def empty_state(title, message):
    st.html(f'<div class="ms-empty"><strong>{escape(title)}</strong>'
            f'<div class="ms-muted">{escape(message)}</div></div>')


def analysis_result(result):
    enabled = result.memory_on
    panel_title("Memory Explorer" if enabled else "AI Analyst",
                "Memory on" if enabled else "Memory off",
                "Hindsight context" if enabled else "Question only")
    if result.warning:
        st.warning(result.warning)
    if result.error:
        st.error(result.error)
        if enabled and result.retrieved_memories:
            with st.expander("Retrieved events · no AI answer", expanded=True):
                memory_evidence_list([vars(m) for m in result.retrieved_memories])
        return
    answer_body(result.answer,result.response_ms,result.retrieved_memories)
    if enabled:
        with st.expander(f"Competitor evidence ({len(result.evidence)})"):
            memory_evidence_list([vars(m) for m in result.retrieved_memories])
        with st.expander(f"User preferences ({len(result.preferences)})"):
            memory_evidence_list([{"text":t} for t in result.preferences],key_prefix="pref")
