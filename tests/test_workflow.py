"""Regression tests for the dashboard and memory boundary. All external I/O is simulated."""
import asyncio
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
import pytest
from streamlit.testing.v1 import AppTest
from app import PAGES, Services
from backend.storage import db
from backend.services import reporter
from backend.services.analyst import Analyst
from backend.config import HindsightConfig
from backend.storage.data_loader import DataLoader, timeline_events, read_json
from backend.clients.hindsight_client import HindsightClient
from backend.storage.memory import MemoryManager
from backend.models import HindsightResult, RecalledMemory
from backend.services.patterns import detect_connected_patterns

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.setenv("APP_OFFLINE_MODE", "true")
    monkeypatch.setenv("HINDSIGHT_API_KEY", "example-only")
    monkeypatch.setenv("GROQ_API_KEY", "example-only")
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    monkeypatch.setattr(reporter, "REPORTS_DIR", tmp_path)
    db.init_db()


def render(page):
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=45)
    at.session_state["nav_radio"] = page
    at.run()
    assert not at.exception, [e.message for e in at.exception]
    assert at.radio(key="nav_radio").value == page
    return at


@pytest.mark.parametrize("page", [label for label, _ in PAGES])
def test_every_page(page):
    render(page)


def test_settings_launcher(monkeypatch):
    monkeypatch.setenv("MARKETSIGNAL_START_PAGE", "Settings")
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=45).run()
    assert not at.exception
    assert at.radio(key="nav_radio").value == "Settings"
    assert at.button(key="set_h_test").label == "Test Hindsight connection"
    assert at.button(key="set_g_test").label == "Test Groq (lightweight)"
    at.radio(key="nav_radio").set_value("Overview").run()
    assert not at.exception and at.radio(key="nav_radio").value == "Overview"


def test_offline_blocks_clients_with_keys():
    s = Services()
    assert not s.hindsight.available and not s.groq.available
    assert not s.memory.test_connection().ok
    assert s.analyst.analyze("pricing?", True).error
    assert s.analyst.analyze("pricing?", False).error


def test_baseline_never_reads_or_writes():
    h, m, g = Mock(), Mock(), Mock()
    g.generate.return_value = "No evidence"
    a = Analyst(g, h, m).analyze("pricing?", False)
    assert not a.error and not a.memory_on and not a.evidence
    assert not m.mock_calls and not h.mock_calls


def test_failure_is_not_a_fake_comparison():
    s = Services()
    g = Mock()
    err = Analyst(g, s.hindsight, s.memory).analyze("test", True)
    assert err.error and not err.answer
    g.generate.assert_not_called()


@pytest.fixture
def sdk_loop():
    """Close the loop used by the SDK's synchronous calls before Windows teardown."""
    with asyncio.Runner() as runner:
        yield runner.get_loop()


def test_sdk_request_shape_and_ingestion(monkeypatch, sdk_loop):
    """Run actual SDK serialization up to its HTTP boundary with synthetic data."""
    h = HindsightClient(HindsightConfig("test", "https://example.invalid", "ev", "prefs"))
    assert h.available, h.init_error()
    requests = []

    async def sink(bank, request, **kwargs):
        for item in request.items:
            assert isinstance(item.content.actual_instance, str)
            assert item.document_id and item.tags
            requests.append((bank, item.document_id))
        return SimpleNamespace(success=True, bank_id=bank, items_count=len(request.items))
    monkeypatch.setattr(h._client._memory_api, "retain_memories", sink)
    m = MemoryManager(h)
    summary = DataLoader(h, m).ingest_dataset()
    assert summary["status"] == "ok", summary["errors"]
    assert summary["records_stored"] == len(requests) == len(set(requests))
    assert len([doc for bank, doc in requests if doc.startswith("event-")]) == 150
    assert m.store_feedback(topic="pricing", rating="Important")
    assert requests[-1][0] == "prefs"
    with pytest.raises(ValueError):
        m.store_feedback(topic="pricing", rating="invalid")
    h._client.close()


def test_separate_citations_and_errors():
    h = HindsightClient(HindsightConfig(None, "https://example.invalid", "ev", "prefs"))
    h._init_error = None
    h._client = Mock()
    def recall(**kw):
        tag = kw["tags"][0]
        return SimpleNamespace(results=[SimpleNamespace(
            text=tag, id="1", metadata={"company": "Nimbus"}, tags=[tag])])
    h._client.recall.side_effect = recall
    h._client.retain_batch.return_value = SimpleNamespace(success=True, items_count=1)
    g = Mock()
    g.generate.return_value = "Nimbus [E1]"
    result = Analyst(g, h, MemoryManager(h)).analyze("test", True)
    assert result.retrieved_memories[0].metadata["company"] == "Nimbus"
    prompt = g.generate.call_args.args[1]
    for prefix in "EFIPO":
        assert prompt.count(f"[{prefix}1] [") == 1
    h._client.retain_batch.assert_called_once()
    h._client.recall.side_effect = RuntimeError("sensitive-value")
    result = Analyst(g, h, MemoryManager(h)).analyze("test", True)
    assert result.error and "sensitive-value" not in result.error
    assert g.generate.call_count == 1


def test_csv_is_validated_before_upload():
    s = Services()
    s.hindsight.retain_memories = Mock(return_value=HindsightResult(True, "bank", 1))
    header = b"id,company,date,category,detail,source\n"
    row = b"test1,Example,2026-01-01,pricing,Discounted,CSV\n"
    assert not s.data_loader.import_bytes(header + row + row.replace(b"01-01", b"02-31"))["ok"]
    s.hindsight.retain_memories.assert_not_called()
    first = s.data_loader.import_bytes(header+row+row)
    assert first["records_stored"] == 1 and first["duplicates_skipped"] == 1
    assert s.data_loader.import_bytes(header+row)["duplicates_skipped"] == 1
    assert len(timeline_events()) == 151
    s.hindsight.retain_memories.assert_called_once()


def test_same_day_changes_and_report():
    s = Services()
    s.memory.store_competitor_event = Mock(return_value=True)
    args = dict(company="Company", date_str="2026-03-24", category="pricing")
    a = s.data_loader.add_event(**args, detail="Price A")
    b = s.data_loader.add_event(**args, detail="Price B")
    assert a["event_id"] != b["event_id"]
    assert not s.data_loader.add_event(**args, detail="Price B")["ok"]
    assert len(timeline_events()) == 152
    path = reporter.generate_html_report("<report>")
    report = Path(path).read_text(encoding="utf-8")
    assert "&lt;report&gt;" in report and "152" in report
    assert reporter.list_reports()[0]["path"] == path
    assert "Price B" in Path(reporter.export_csv()).read_text(encoding="utf-8-sig")


def test_pattern_order():
    events = read_json("events.json")
    dates = {e["id"]: e["date"] for e in events}
    for p in detect_connected_patterns(events):
        ds = [dates[i] for i in p["supporting_event_ids"]]
        assert ds == sorted(ds)
        assert "OrbitDesk answered" not in p["description"]


def test_demo_interactions():
    at = render("Memory Comparison")
    s = at.session_state["services"]
    s.groq.generate = Mock(return_value="Analysis")
    s.hindsight._client = Mock()
    s.hindsight._init_error = None
    s.hindsight.recall_memories = Mock(return_value=[RecalledMemory("1", "Nimbus pricing")])
    s.hindsight.retain_memories = Mock(return_value=HindsightResult(True, "bank", 1))
    at.button[0].click().run()
    assert not at.exception and not at.error
    off, on = at.session_state["cmp_result"]["results"]
    assert not off.evidence and on.evidence == ["Nimbus pricing"]
    assert s.hindsight.retain_memories.call_count == 1
    at.radio(key="nav_radio").set_value("AI Analyst").run()
    at.button[0].click().run()
    assert not at.exception and not at.error
    at.text_input(key="fb_topic").set_value("SMB pricing")
    at.button(key="fb_save").click().run()
    assert not at.exception and at.success
    assert s.hindsight.retain_memories.call_args.args[0] == s.memory.feedback_bank()
    at.radio(key="nav_radio").set_value("Reports").run()
    at.button(key="gen_report").click().run()
    assert not at.exception and at.success
    at.button(key="csv_export").click().run()
    assert not at.exception and at.success


def test_resolution_requires_saved_outcome():
    s = Services()
    pid = db.add_prediction(competitor="X", predicted_move="price cut", category="price",
                            timeframe="next quarter", supporting_evidence="X")
    args = dict(pred_id=pid, outcome="confirmed", actual_result="Price cut observed")
    s.hindsight._client = Mock()
    s.hindsight._init_error = None
    s.memory.store_outcome = Mock(side_effect=[False, True])
    assert not s.predictor.resolve(**args)
    assert s.predictor.performance()["resolved"] == 0
    assert s.predictor.resolve(**args)
    assert not s.predictor.resolve(**args)
    assert s.predictor.performance()["resolved"] == 1
