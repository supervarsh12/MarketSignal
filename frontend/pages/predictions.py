from __future__ import annotations

import streamlit as st
from backend.storage.data_loader import timeline_events

from frontend.components import page_header, data_table, empty_state, metric_row, answer_body


def render(services) -> None:
    page_header("Predictions", "Track forecasts and compare them with what actually happened.")
    metrics = st.empty()
    with st.container():
        companies = sorted({e["company"] for e in timeline_events() if "company" in e})
        with st.form("new_pred_form", clear_on_submit=True):
            cols = st.columns(2)
            comp = cols[0].selectbox("Competitor", companies, key="pred_comp")
            timeframe = cols[1].selectbox("Timeframe", ["next month", "next quarter", "next 6 months", "this year"], key="pred_tf")
            q = st.text_area("Custom question (optional)", placeholder="e.g. What will Nimbus do next quarter?", key="pred_q")
            submitted = st.form_submit_button("Generate prediction", type="primary")
            if submitted:
                st.session_state.pop("last_prediction", None)
                res = services.predictor.generate_prediction(competitor=comp, timeframe=timeframe, question=q.strip() or None)
                if res.get("error"):
                    st.error(res["error"])
                else:
                    st.session_state["last_prediction"] = res
                    st.success(f"Prediction recorded for {comp} ({timeframe}).")

        last = st.session_state.get("last_prediction")
        if last:
            if last.get("warning"):
                st.warning(last["warning"])
            st.subheader("Latest prediction")
            st.caption(f'{last["competitor"]} · {last["timeframe"]}')
            answer_body(last["answer"],last["response_ms"],last["evidence"])
            if last.get("retrieved_memories"):
                with st.expander("Supporting evidence (retrieved memories)", expanded=False):
                    for i, m in enumerate(last["retrieved_memories"], 1):
                        st.write(f"[E{i}] {m['text']}")

    with metrics:
        perf = services.predictor.performance()
        rate = perf["confirmation_rate_percent"]
        metric_row([("Total predictions",perf["total_predictions"]),("Pending",perf["pending"]),
                    ("Resolved",perf["resolved"]),("Confirmed among resolved",f"{rate}%" if rate is not None else "—")])

    st.subheader("All predictions")
    rows = services.predictor.list()
    if rows:
        import pandas as pd
        df = pd.DataFrame(rows)
        show_cols = [c for c in ["id", "competitor", "predicted_move", "category", "timeframe", "status", "outcome", "created_at"] if c in df.columns]
        data_table(df[show_cols], key="predictions_table")
        st.markdown("**Resolve a prediction**")
        with st.form("resolve_form"):
            pid = st.text_input("Prediction ID", key="resolve_id")
            outcome = st.selectbox("Outcome", ["confirmed", "incorrect", "partially"], key="resolve_outcome")
            actual = st.text_input("Actual event or result (required)", key="resolve_actual")
            note = st.text_input("Notes (optional)", key="resolve_note")
            if st.form_submit_button("Mark resolved"):
                ok = services.predictor.resolve(pred_id=pid.strip(), outcome=outcome, actual_result=actual.strip() or None, accuracy_note=note.strip() or None)
                if ok:
                    st.success(f"Prediction {pid} marked {outcome} and stored as outcome memory.")
                    st.rerun()
                else:
                    st.error("Check the pending prediction ID, actual result and Hindsight connection. No change saved locally.")
    else:
        empty_state("No predictions yet", "Generate your first prediction above.")
