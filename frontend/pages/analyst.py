from __future__ import annotations

import streamlit as st
from frontend.components import page_header, analysis_result


EXAMPLES = [
    "What will Nimbus do next quarter?",
    "Which competitor is becoming our biggest threat?",
    "Who might reduce their subscription prices?",
    "What patterns have emerged over the last six months?",
    "How should our company respond to NovaStack's AI launch?",
    "What has changed since my last analysis?",
]


def render(services) -> None:
    page_header("AI analyst", "Ask about a competitor, compare strategies or identify risks for PulseWork.")

    def pick_question():
        st.session_state.analyst_q = st.session_state.analyst_example
    st.selectbox("Example question", EXAMPLES, key="analyst_example", on_change=pick_question)
    st.session_state.setdefault("analyst_q", EXAMPLES[0])
    with st.form("analyst_form", clear_on_submit=False):
        question = st.text_area("Your question", height=100, key="analyst_q")
        mode = st.radio("Memory mode", ["Memory ON (Hindsight)", "Memory OFF (no history)", "Compare both"], horizontal=True, key="analyst_mode")
        go = st.form_submit_button("Generate analysis", type="primary")

    if go:
        if not question.strip():
            st.warning("Type a question first.")
        else:
            st.session_state.pop("analyst_result", None)
            st.session_state.pop("fb_topic", None)
            st.session_state.pop("fb_comment", None)
            modes = [False, True] if mode == "Compare both" else [mode == "Memory ON (Hindsight)"]

            results = []
            for mem_on in modes:
                with st.spinner("Retrieving evidence and generating analysis…"):
                    res = services.analyst.analyze(question, memory_on=mem_on)
                results.append(res)
            st.session_state.analyst_result = {"question": question, "results": results}

    saved = st.session_state.get("analyst_result")
    if saved:
        st.subheader(saved["question"])
        with st.container(key="boxes"):
            cols = st.columns(len(saved["results"]))
            for col, result in zip(cols, saved["results"]):
                with col:
                    analysis_result(result)
        st.divider()
        if not any(r.memory_on and not r.error for r in saved["results"]):
            if st.button("Clear result", key="clear_only"):
                st.session_state.pop("analyst_result", None)
                st.rerun()
            return
        st.subheader("Save a preference")
        st.caption("Your feedback guides future answers when memory is on.")
        fb1, fb2 = st.columns([3, 2])
        with fb1:
            topic = st.text_input("Topic to remember", value=saved["question"], key="fb_topic")
        with fb2:
            rating = st.selectbox("Rating", ["Important", "Ignore", "Useful", "Not useful", "Incorrect"], key="fb_rating")
        comment = st.text_input("Optional reason", key="fb_comment")
        fb_cols = st.columns(2)
        if fb_cols[0].button("Save feedback", type="primary", width="stretch", key="fb_save"):
            if not topic.strip():
                st.warning("Enter a topic.")
            else:
                ok = services.memory.store_feedback(topic=topic.strip(), rating=rating, comment=comment.strip())
                if ok:
                    st.success("Feedback saved to Hindsight. It can influence future memory-enabled analysis.")
                else:
                    st.error("Could not save feedback. Check Hindsight connection in Settings.")
        if fb_cols[1].button("Clear result", width="stretch", key="fb_clear"):
            st.session_state.pop("analyst_result", None)
            st.rerun()
