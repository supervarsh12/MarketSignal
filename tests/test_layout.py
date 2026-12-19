"""Visual data, navigation and user actions tested without online API access."""
from pathlib import Path
from unittest.mock import Mock

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from backend.storage import db
from backend.storage.data_loader import read_json
from backend.models import HindsightResult
from frontend.pages.overview import feed, stats, categories, activity


@pytest.fixture()
def ui(tmp_path,monkeypatch):
    monkeypatch.setattr(db,"DB_PATH",tmp_path/"ui.db")
    monkeypatch.setenv("APP_OFFLINE_MODE","true")
    monkeypatch.setenv("MARKETSIGNAL_START_PAGE","Overview")
    return AppTest.from_file(str(Path(__file__).resolve().parents[1]/"app.py"),default_timeout=40).run()


def test_overview_data_and_escaping():
    df = pd.DataFrame(read_json("events.json"))
    df["date"]=pd.to_datetime(df.date)
    df["month"]=df.date.dt.to_period("M")
    months=pd.period_range(df.month.min(),df.month.max(),freq="M")
    cards=stats(df,months)
    for n in [150,53,19,25]:
        assert f'class="ms-big">{n}<' in cards
    assert activity(df,months).count('role="img"') == len(months)
    assert categories(df).count('class="ms-category"') == 6
    df.loc[df.date.idxmax(),"detail"]="<script>bad()</script>"
    assert "<script>" not in feed(df)
    assert "&lt;script&gt;" in feed(df)


def test_period_switch(ui):
    assert not ui.exception
    assert ui.radio(key="nav_radio").value=="Overview"
    ui.segmented_control(key="ov_window").set_value("3 months").run()
    assert not ui.exception
    html = "".join(element.proto.body for element in ui.get("html"))
    assert 'class="ms-big">49<' in html
    assert "Latest 6 of 49 events" in html
    assert 'role="img" aria' not in html
    assert "Nov 2026" in html


def test_settings_status_survives_rerun(ui):
    ui.radio(key="nav_radio").set_value("Settings").run()
    services=ui.session_state["services"]
    services.memory.test_connection=Mock(return_value=HindsightResult(True,"test"))
    services.groq.test_connection=Mock(side_effect=RuntimeError("Model unavailable"))
    ui.button(key="set_h_test").click().run()
    ui.button(key="set_g_test").click().run()
    assert not ui.exception
    assert len(ui.success)==1 and len(ui.error)==1
    assert ui.error[0].value=="Model unavailable"


def test_timeline_filters(ui):
    ui.radio(key="nav_radio").set_value("Intelligence Timeline").run()
    assert len(ui.dataframe[0].value)==150
    ui.multiselect(key="tl_companies").select("Nimbus").run()
    assert len(ui.dataframe[0].value)==30
    ui.multiselect(key="tl_cats").select("pricing").run()
    assert len(ui.dataframe[0].value)==6
