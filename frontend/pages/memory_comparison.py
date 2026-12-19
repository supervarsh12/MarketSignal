import streamlit as st
from frontend.components import page_header, panel_title, analysis_result


def render(services):
    page_header("Memory comparison","Ask the same question twice to see what changes when the analyst can recall earlier events.")
    with st.form("compare_form"):
        question = st.text_area("Question",value="What will Nimbus do next quarter?",height=95,key="cmp_question")
        go = st.form_submit_button("Run comparison",icon=":material/compare_arrows:",type="primary")
    if go:
        st.session_state.pop("cmp_result",None)
        if not question.strip():
            st.warning("Enter a question first.")
        else:
            results = []
            for enabled in (False,True):
                with st.spinner("Recalling evidence from Hindsight…" if enabled else "Preparing the baseline answer…"):
                    results.append(services.analyst.analyze(question,memory_on=enabled))
            st.session_state.cmp_result = {"question":question,"results":results}
    saved = st.session_state.get("cmp_result")
    if saved:
        st.subheader(saved["question"])
    with st.container(key="boxes"):
        for i, col in enumerate(st.columns(2)):
            with col:
                if saved:
                    analysis_result(saved["results"][i])
                elif i:
                    panel_title("Memory Explorer","Memory on","Adds historical events and saved feedback.")
                else:
                    panel_title("AI Analyst","Memory off","Uses the current question alone.")
    if saved:
        off,on = saved["results"]
        if off.error or on.error:
            st.warning("Comparison incomplete. Review the error above before trying again.")
        else:
            st.caption(f"The analyst received {len(on.evidence)} event records and {len(on.preferences)} preferences. The baseline made no memory requests.")
