import streamlit as st
from frontend.components import page_header, memory_evidence_list, answer_body

EXAMPLES = [
    "What might happen if we reduce our subscription price by 15%?",
    "What if we launch an AI add-on before our competitors?",
    "What might ApexFlow do if we enter the regulated finance vertical?",
    "How might OrbitDesk respond if we bundle AI credits with our growth tier?",
]


def render(services):
    page_header("Strategy simulator","Explore how competitors might respond to a hypothetical business decision.")
    def select_example():
        st.session_state.sim_scenario = st.session_state.sim_example
    st.selectbox("Example scenario",EXAMPLES,key="sim_example",on_change=select_example)
    st.session_state.setdefault("sim_scenario",EXAMPLES[0])
    with st.form("simulation"):
        scenario = st.text_area("Your scenario",height=120,key="sim_scenario")
        run = st.form_submit_button("Run simulation",type="primary",key="sim_run",icon=":material/science:")
    if run:
        st.session_state.pop("simulation_result",None)
        if not scenario.strip():
            st.warning("Describe a scenario first.")
        else:
            with st.spinner("Checking past competitor behavior…"):
                st.session_state.simulation_result = services.simulator.simulate(scenario.strip())
    res = st.session_state.get("simulation_result")
    if res:
        if res.get("warning"):
            st.warning(res["warning"])
        if res.get("error"):
            st.error(res["error"])
        else:
            with st.container(border=True):
                st.subheader("Hypothetical outcome")
                answer_body(res["answer"],res["response_ms"],res["evidence"])
                with st.expander("Supporting evidence"):
                    memory_evidence_list(res["retrieved_memories"])
