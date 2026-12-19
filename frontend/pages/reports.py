from pathlib import Path
import streamlit as st
from backend.services.reporter import generate_html_report, export_csv
from frontend.components import page_header, panel_title


def render(services):
    page_header("Reports","Download a market briefing or export the events behind the charts.")
    with st.container(border=True):
        panel_title("Reports","Competitive intelligence report","HTML with monthly charts, competitor profiles and patterns from the local timeline.")
        title = st.text_input("Report title",value="MarketSignal | Competitive intelligence report",key="report_title")
        if st.button("Generate HTML report",icon=":material/description:",type="primary",key="gen_report"):
            try:
                st.session_state.last_report = generate_html_report(title.strip() or "MarketSignal",include_charts=True)
                st.success("Report ready to download.")
            except Exception as exc:
                st.error(f"Report generation failed. {exc}")
        path = st.session_state.get("last_report")
        if path and Path(path).is_file():
            st.download_button("Download HTML report",Path(path).read_bytes(),file_name=Path(path).name,
                               mime="text/html",key="dl_report",icon=":material/download:")
    with st.container(border=True):
        panel_title("Intelligence Timeline","Event history","CSV with dates, competitors, categories, descriptions and sources.")
        if st.button("Export events to CSV",icon=":material/table_chart:",key="csv_export"):
            try:
                st.session_state.last_csv = export_csv()
                st.success("CSV ready to download.")
            except Exception as exc:
                st.error(f"CSV export failed. {exc}")
        csv = st.session_state.get("last_csv")
        if csv and Path(csv).is_file():
            st.download_button("Download events.csv",Path(csv).read_bytes(),file_name="marketsignal_events.csv",
                               mime="text/csv",key="dl_csv",icon=":material/download:")
