"""Automated tests for MarketSignal AI 2.0.

These tests avoid live Hindsight/Groq network calls where possible by
instantiating services with missing or offline configuration, and by testing
pure-logic modules (DNA, patterns, data validation, DB).
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from backend.config import load_config, redact_key, connection_diagnostics  # noqa: E402
from backend.services.patterns import build_dna, detect_connected_patterns, DNA_LABELS  # noqa: E402
from backend.storage.data_loader import read_json  # noqa: E402
from backend.storage.memory import MemoryManager  # noqa: E402


@pytest.fixture
def events():
    return read_json("events.json")


@pytest.fixture
def competitors():
    return read_json("competitors.json")


def test_redact_key_hides_secret():
    masked = redact_key("abcd1234efgh5678")
    assert "abcd1234efgh5678" not in masked
    assert "abcd" in masked and "5678" in masked
    assert redact_key(None) == "not set"
    assert redact_key("") == "not set"


def test_load_config_no_crash():
    cfg = load_config()
    assert cfg.env in ("development", "production", "test")
    assert isinstance(cfg.hindsight_ready, bool)
    assert isinstance(cfg.groq_ready, bool)


def test_events_count_and_categories(events):
    assert len(events) >= 150, f"expected >=150 events, got {len(events)}"
    companies = {e["company"] for e in events}
    assert len(companies) >= 5, f"expected >=5 competitors, got {len(companies)}"
    categories = {e["category"] for e in events}
    assert {"pricing", "product", "hiring", "marketing", "partnership", "expansion", "strategy", "feature"} <= categories


def test_events_have_required_fields(events):
    for e in events:
        for field in ("id", "company", "date", "category", "detail", "source"):
            assert field in e, f"missing {field} in {e}"
        assert e.get("fictional") is not False  # dataset-level fictional label exists in competitors


def test_competitors_labeled_fictional(competitors):
    assert len(competitors) >= 5
    for c in competitors:
        assert c.get("fictional") is True


def test_dna_profiles(events):
    dna = build_dna(events)
    assert "profiles" in dna
    companies = {e["company"] for e in events}
    for company in companies:
        assert company in dna["profiles"]
        prof = dna["profiles"][company]
        assert "trait_scores" in prof
        assert "dominant_trait" in prof
        assert prof["event_count"] > 0


def test_dna_labels_stable():
    assert "Aggressive pricing" in DNA_LABELS
    assert "AI-first product strategy" in DNA_LABELS
    assert "Enterprise-focused expansion" in DNA_LABELS


def test_connected_patterns_found(events):
    patterns = detect_connected_patterns(events)
    assert len(patterns) >= 2, "expected at least 2 connected patterns in demo data"
    for p in patterns:
        assert "name" in p and "description" in p and "supporting_event_ids" in p
        assert len(p["supporting_event_ids"]) >= 1


def test_feedback_rating_validation():
    with pytest.raises(ValueError):
        MemoryManager(None).store_feedback(topic="pricing", rating="BadRating")


def test_db_init_creates_file(tmp_path, monkeypatch):
    import backend.storage.db as dbmod
    # point DB at a temp file
    monkeypatch.setattr(dbmod, "DB_PATH", tmp_path / "test.db")
    dbmod.init_db()
    assert (tmp_path / "test.db").exists()


def test_prediction_crud(tmp_path, monkeypatch):
    import backend.storage.db as dbmod
    monkeypatch.setattr(dbmod, "DB_PATH", tmp_path / "test2.db")
    dbmod.init_db()
    pid = dbmod.add_prediction(
        competitor="Nimbus",
        predicted_move="will cut prices",
        category="pricing",
        timeframe="next quarter",
        supporting_evidence="price cut event nimbus-18",
    )
    assert pid.startswith("pred-")
    rows = dbmod.list_predictions()
    assert any(r["id"] == pid for r in rows)
    ok = dbmod.resolve_prediction(pred_id=pid, outcome="confirmed", actual_result="Nimbus cut prices")
    assert ok is True
    perf = None
    # use predictor performance via db directly
    resolved = [r for r in dbmod.list_predictions() if r["status"] == "resolved"]
    assert len(resolved) == 1
    assert resolved[0]["outcome"] == "confirmed"


def test_alerts_crud(tmp_path, monkeypatch):
    import backend.storage.db as dbmod
    monkeypatch.setattr(dbmod, "DB_PATH", tmp_path / "test3.db")
    dbmod.init_db()
    aid = dbmod.add_alert(title="Test alert", category="Pricing change", message="Price dropped", severity="high")
    assert aid.startswith("alert-")
    unacked = dbmod.list_alerts(acknowledged=False)
    assert any(r["id"] == aid for r in unacked)
    assert dbmod.acknowledge_alert(aid) is True
    acked = dbmod.list_alerts(acknowledged=True)
    assert any(r["id"] == aid for r in acked)


def test_connection_diagnostics_shape():
    cfg = load_config()
    d = connection_diagnostics(cfg)
    assert d["offline_mode"] is cfg.offline_mode
    assert d["hindsight_configured"] is bool(cfg.hindsight.api_key)
    assert d["groq_configured"] is bool(cfg.groq.api_key)
