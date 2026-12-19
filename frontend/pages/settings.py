import streamlit as st
from backend.storage.data_loader import read_json
from frontend.components import info_rows, page_header, panel_title


def connection(services, memory):
    diag = services.diagnostics
    client = services.hindsight if memory else services.groq
    status_key = "ms_h_result" if memory else "ms_g_result"
    status = "Configured" if client.available else ("Offline" if services.config.offline_mode else "Unavailable")
    name = "Hindsight" if memory else "Groq"
    previous = st.session_state.get(status_key)
    if previous:
        status = "Connected" if previous[0] else "Failed"
    header = st.empty()
    if memory:
        info_rows([("Endpoint",diag["hindsight_base_url"].removeprefix("https://")),
                   ("Events",diag["hindsight_bank"]),("Preferences",diag["feedback_bank"])])
    else:
        info_rows([("Model",diag["groq_model"]),("API key","Present" if diag["groq_configured"] else "Missing"),
                   ("Mode","Offline" if diag["offline_mode"] else "Online requests enabled")])
    label, key = ("Test Hindsight connection","set_h_test") if memory else ("Test Groq (lightweight)","set_g_test")
    if st.button(label,key=key,icon=":material/bolt:",width="stretch"):
        with st.spinner(f"Checking {name}…"):
            if memory:
                check = services.memory.test_connection()
                previous = (check.ok, "Event bank responded." if check.ok else check.error)
            else:
                try:
                    services.groq.test_connection()
                    previous = (True,"Your model is available on Groq.")
                except RuntimeError as exc:
                    previous = (False,str(exc))
        st.session_state[status_key] = previous
        status = "Connected" if previous[0] else "Failed"
    with header:
        panel_title("Memory Explorer" if memory else "groq", name,
                    "Persistent memory" if memory else "Language model",status)
    if previous:
        (st.success if previous[0] else st.error)(previous[1])


def render(services):
    page_header("Settings", "Check your AI services and manage the events available to your analyst.")
    if services.config.offline_mode:
        st.info("Offline mode is on. Network requests are disabled.")
    st.subheader("Service connections")
    with st.container(key="boxes"):
        left,right = st.columns(2)
        with left:
            connection(services,True)
        with right:
            connection(services,False)
    st.caption("Configured means a key is present. Run each test to verify access. Keys stay hidden.")
    st.subheader("Data management")
    demo,uploads = st.tabs(["Demo dataset","Import CSV"])
    with demo:
        with st.container(border=True):
            data,action = st.columns([2.35,1],vertical_alignment="center")
            with data:
                panel_title("Intelligence Timeline","Competitor history",
                            f'{len(read_json("events.json"))} fictional events across {len(read_json("competitors.json"))} companies')
            with action:
                ingest = st.button("Ingest dataset",type="primary",icon=":material/cloud_upload:",key="set_ingest",width="stretch")
            st.caption("This sends the sample records to Hindsight and uses credits. Run once or after changing the dataset.")
            if ingest:
                if not services.hindsight.available:
                    st.error("Check the Hindsight connection before loading data.")
                else:
                    with st.spinner("Saving events to Hindsight…"):
                        summary = services.data_loader.ingest_dataset()
                    if summary["errors"]:
                        st.warning(f'{summary["records_stored"]} records saved. Review the errors below.')
                        for msg in summary["errors"]:
                            st.error(msg)
                    else:
                        st.success(f'{summary["records_stored"]} records saved, including profiles and sample feedback.')
    with uploads:
        with st.container(border=True):
            st.caption("Use fictional events and ISO dates (YYYY-MM-DD). Required columns appear below.")
            st.code("id,company,date,category,detail,source",language=None)
            up = st.file_uploader("Choose a CSV file",type=["csv"],key="set_csv")
            if up is not None and st.button("Import CSV",type="primary",key="set_csv_import"):
                if not services.hindsight.available:
                    st.error("Check your Hindsight connection first.")
                else:
                    with st.spinner("Importing events…"):
                        result = services.data_loader.import_bytes(up.getvalue())
                    if result["ok"]:
                        st.success(f'Imported {result["records_stored"]} events. Skipped {result["duplicates_skipped"]} duplicates.')
                    else:
                        for err in result["errors"]:
                            st.error(err)
