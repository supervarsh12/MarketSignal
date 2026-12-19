from __future__ import annotations

import streamlit as st

from frontend.components import page_header, data_table, empty_state


def render(services) -> None:
    page_header("Alerts", "Review open alerts, check Hindsight for warning signs or add a note for your team.")

    st.subheader("Recent alerts")
    alerts = services.db.list_alerts(acknowledged=False)
    if alerts:
        import pandas as pd
        df = pd.DataFrame(alerts)
        show = df[["id", "title", "category", "competitor", "severity", "message", "created_at"]].copy()
        show.columns = ["ID", "Title", "Category", "Competitor", "Severity", "Message", "Created"]
        data_table(show, key="alerts_table")
        st.caption("Dismiss an alert by acknowledging it below.")
        with st.form("ack_form", clear_on_submit=True):
            aid = st.selectbox("Alert to acknowledge", [a["id"] for a in alerts], format_func=lambda k: next(a["title"]+" · "+k for a in alerts if a["id"] == k), key="ack_id")
            if st.form_submit_button("Acknowledge"):
                ok = services.db.acknowledge_alert(aid.strip())
                if ok:
                    st.success("Alert acknowledged.")
                    st.rerun()
                else:
                    st.error("Alert ID not found.")
    else:
        empty_state("No alerts", "Alerts appear here when unusual activity is detected.")

    st.markdown('<hr class="divider">', unsafe_allow_html=True)
    st.subheader("Early warnings")
    if st.button("Scan Hindsight", key="scan_alerts"):
        from backend.clients.hindsight_client import RecallError
        try:
            signals = services.early_warning.scan()
        except RecallError as exc:
            st.error(str(exc))
        else:
            if not signals:
                st.info("No warning patterns found in the returned memories.")
            for signal in signals:
                with st.container(border=True):
                    st.write(signal["competitor"], signal["signal"])
                    for fact in signal["evidence"]:
                        st.text(fact)
                    st.caption(signal["uncertainty"])

    st.subheader("Create an alert")
    with st.form("manual_alert", clear_on_submit=True):
        a1, a2 = st.columns(2)
        with a1:
            title = st.text_input("Alert title", key="alert_title")
            category = st.selectbox("Category", ["Pricing change", "Hiring surge", "Product launch", "Emerging threat", "Unusual activity"], key="alert_cat")
            severity = st.selectbox("Severity", ["low", "medium", "high", "critical"], key="alert_sev")
        with a2:
            competitor = st.text_input("Competitor (optional)", key="alert_comp")
            message = st.text_area("Message", key="alert_msg", height=128)
        if st.form_submit_button("Create alert", type="primary"):
            if not title.strip() or not message.strip():
                st.warning("Title and message are required.")
            else:
                aid = services.db.add_alert(
                    title=title.strip(), category=category, message=message.strip(),
                    competitor=competitor.strip() or None, severity=severity,
                )
                st.success(f"Alert created ({aid}).")
