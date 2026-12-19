import streamlit as st
from backend.clients.hindsight_client import RecallError
from frontend.components import page_header, panel_title, empty_state, memory_evidence_list


def render(services):
    page_header("Memory explorer","Search Hindsight for source events or the preferences you have saved.")
    with st.container(border=True):
        a,b = st.columns([2,1],vertical_alignment="center")
        with a:
            panel_title("Memory Explorer", "Hindsight", "Event and preference banks",
                        "Configured" if services.hindsight.available else "Unavailable")
        with b:
            check = st.button("Test Hindsight connection",width="stretch",key="mem_test")
        if check:
            result = services.memory.test_connection()
            if result.ok:
                st.success("The event bank responded.")
            else:
                st.error(result.error)
    with st.form("explorer_form"):
        q,source,submit = st.columns([2.25,1.55,1],vertical_alignment="bottom")
        query = q.text_input("Search memories",placeholder="Nimbus pricing, AI launches…",key="mem_query")
        bank = source.selectbox("Memory bank",["Competitor events","User preferences"],key="mem_bank")
        go = submit.form_submit_button("Search",type="primary",key="mem_search",icon=":material/search:",width="stretch")
    if go:
        st.session_state.pop("found_memories",None)
        if not query.strip():
            st.warning("Enter a search term.")
        else:
            recall = services.memory.recall_competitor_evidence if bank=="Competitor events" else services.memory.recall_preferences
            try:
                with st.spinner("Searching Hindsight…"):
                    st.session_state.found_memories = (query,bank,recall(query))
            except RecallError as exc:
                st.error(str(exc))
    if "found_memories" in st.session_state:
        term,bank,items = st.session_state.found_memories
        st.caption(f"{bank}  ·  {len(items)} results for {term}")
        if items:
            memory_evidence_list([vars(m) for m in items],key_prefix="pref" if bank=="User preferences" else "ev")
        else:
            empty_state("No results","Try another term or check the event bank in Settings.")
    with st.expander("What does the analyst remember?"):
        st.write("Competitor events include pricing changes, launches, hiring and partnerships. The analyst can also recall earlier interactions and recorded prediction outcomes.")
        st.write("Preferences include your company profile and feedback. These guide the analysis and stay separate from competitor evidence.")
