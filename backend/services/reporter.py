from __future__ import annotations

import html
import uuid
from datetime import datetime, timezone

import pandas as pd
import plotly.io as pio

from backend.config import ROOT
from backend.storage.db import add_report, list_reports
from backend.storage.data_loader import timeline_events
from backend.services.patterns import build_dna, detect_connected_patterns

REPORTS_DIR = ROOT / "reports"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

CHART_COLORS = ["#6366F1", "#22D3EE", "#10B981", "#F59E0B", "#EF4444"]


def _escape(s: str) -> str:
    return html.escape(str(s or ""))


def _activity_chart(df: pd.DataFrame) -> str:
    df = df.copy()
    df["date"] = pd.to_datetime(df["date"])
    df["month"] = df["date"].dt.to_period("M").astype(str)
    pivot = df.groupby(["month", "company"]).size().unstack(fill_value=0)
    import plotly.graph_objects as go

    fig = go.Figure()
    for i, company in enumerate(pivot.columns):
        fig.add_trace(go.Bar(
            name=company,
            x=pivot.index.astype(str),
            y=pivot[company].values,
            marker_color=CHART_COLORS[i % len(CHART_COLORS)],
        ))
    fig.update_layout(
        barmode="stack",
        title="Competitor Activity by Month (synthetic demo data)",
        xaxis_title="Month",
        yaxis_title="Events",
        template="plotly_dark",
        paper_bgcolor="#080B12",
        plot_bgcolor="#080B12",
        font=dict(color="#F8FAFC"),
        height=360,
        margin=dict(t=60, b=40, l=60, r=20),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    return pio.to_html(fig, full_html=False, include_plotlyjs=True)


def generate_html_report(title: str, include_charts: bool = True) -> str:
    """Generate a full competitive intelligence report as HTML. Returns the file path."""

    events = timeline_events()
    df = pd.DataFrame(events)

    dna = build_dna(events)
    connected = detect_connected_patterns(events)

    html_rows = ""
    for comp in sorted(df["company"].unique()):
        sub = df[df["company"] == comp]
        profile = dna["profiles"].get(comp, {})
        categories = ", ".join(sorted(sub["category"].unique()))
        html_rows += (
            "<tr>"
            f"<td>{_escape(comp)}</td>"
            f"<td>{len(sub)}</td>"
            f"<td>{_escape(categories)}</td>"
            f"<td>{_escape(sub['date'].min())}</td>"
            f"<td>{_escape(sub['date'].max())}</td>"
            f"<td>{_escape(profile.get('dominant_trait','—'))}</td>"
            "</tr>"
        )

    chart_html = _activity_chart(df) if include_charts else ""

    connected_html = ""
    for p in connected:
        connected_html += (
            "<li><strong>{name}</strong>: {desc}<br>"
            "<em>Evidence events:</em> {ids}<br>"
            "<em>Confidence:</em> {conf}</li>"
        ).format(
            name=_escape(p["name"]),
            desc=_escape(p["description"]),
            ids=_escape(", ".join(p["supporting_event_ids"])),
            conf=_escape(p["confidence"]),
        )

    report_id = f"report-{uuid.uuid4().hex[:10]}"
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{_escape(title)}</title>
<style>
  body {{ font-family: Inter, system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
         background:#080B12; color:#F8FAFC; margin:0; padding:24px; }}
  .header {{ border-bottom:1px solid #263747; padding-bottom:16px; margin-bottom:24px; }}
  h1 {{ color:#6366F1; margin:0 0 4px 0; font-size:26px; }}
  .sub {{ color:#94A3B8; font-size:14px; }}
  table {{ border-collapse:collapse; width:100%; margin:16px 0; background:#131927; }}
  th, td {{ border:1px solid #263747; padding:8px 10px; text-align:left; font-size:13px; }}
  th {{ background:#0D111B; color:#22D3EE; }}
  tr:nth-child(even) td {{ background:#0F141F; }}
  .card {{ background:#131927; border:1px solid #263747; border-radius:10px;
          padding:16px; margin:16px 0; }}
  .badge {{ display:inline-block; background:#1F2A3A; color:#6366F1;
            border:1px solid #2D3B56; padding:2px 8px; border-radius:6px;
            font-size:12px; margin-right:6px; }}
  .note {{ color:#94A3B8; font-size:12px; font-style:italic; }}
  .chart {{ margin:20px 0; }}
  ul.patterns {{ padding-left:18px; color:#E2E8F0; }}
  ul.patterns li {{ margin:8px 0; }}
  .section-title {{ color:#22D3EE; font-size:17px; margin:18px 0 6px 0;
                    border-bottom:1px solid #263747; padding-bottom:4px; }}
</style>
</head>
<body>
<div class="header">
  <h1>{_escape(title)}</h1>
  <div class="sub">MarketSignal AI 2.0 — Competitive Intelligence Report<br>
  Generated {ts} | All companies and events are fictional demonstration data.</div>
</div>

<div class="card">
  <div class="section-title">Executive Overview</div>
  <p>This report summarizes competitive activity across {df["company"].nunique()} tracked
  competitors and {len(events)} recorded historical events (synthetic demo data).
  Use it to support strategy discussions, not as a verified market forecast.</p>
</div>

<div class="card">
  <div class="section-title">Competitor DNA (Behavioral Profiles)</div>
  <table>
    <thead><tr>
      <th>Competitor</th><th>Events</th><th>Categories</th><th>First event</th><th>Last event</th><th>Dominant trait</th>
    </tr></thead>
    <tbody>{html_rows}</tbody>
  </table>
</div>

<div class="card">
  <div class="section-title">Patterns in the local event timeline</div>
  <ul class="patterns">{connected_html or "<li>No connected patterns detected.</li>"}</ul>
  <p class="note">Patterns are hypotheses derived from local event records, not verified facts.</p>
</div>

<div class="card">
  <div class="section-title">Competitor Activity Trends</div>
  <div class="chart">{chart_html}</div>
</div>

<div class="card">
  <div class="section-title">How to use this report</div>
  <ul>
    <li>Review each competitor's dominant trait before planning a response.</li>
    <li>Use connected patterns to anticipate likely next moves.</li>
    <li>Cross-check any recommendation against the Memory Explorer's retrieved evidence.</li>
    <li>Remember: all data is fictional and created for hackathon demonstration.</li>
  </ul>
</div>

<p class="note">End of report. MarketSignal AI 2.0 — "Remember the Market. Anticipate the Next Move."</p>
</body>
</html>"""

    path = REPORTS_DIR / f"{report_id}.html"
    path.write_text(html_doc, encoding="utf-8")
    try:
        add_report(report_id=report_id, title=title, fmt="html", path=str(path))
    except Exception:
        pass
    return str(path)


def export_csv() -> str:
    """Export all events to CSV. Returns the file path."""
    events = timeline_events()
    path = REPORTS_DIR / f"events-{uuid.uuid4().hex[:8]}.csv"
    def safe_cell(value):
        if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
            return "'" + value
        return value
    pd.DataFrame(events).map(safe_cell).to_csv(path, index=False, encoding="utf-8-sig")
    return str(path)
