"""Exercise the actual Groq SDK against a local, non-networked HTTP transport."""
import json
from unittest.mock import Mock

import httpx
import pytest
from groq import Groq

from backend.services.analyst import Analyst
from backend.config import load_config
from backend.clients.groq_client import GroqClient
from backend.models import RecalledMemory

QUESTION = "What will Nimbus do next quarter?"


@pytest.fixture
def recalled():
    memory = Mock()
    events = [RecalledMemory(str(i), f"Event {i}: " + "AI pricing " * 95,
                             occurred_start="2026-10-01", metadata={"company": "ApexFlow"})
              for i in range(100)]
    nimbus = RecalledMemory("nimbus", "Nimbus cut the price from $24 to $19.",
                             occurred_start="2026-09-19",tags=["company:Nimbus"])
    memory.recall_competitor_evidence.return_value = events + [nimbus,nimbus]
    memory.recall_preferences.return_value = [RecalledMemory("pref","Prioritize pricing.")] + events
    memory.recall_interactions.return_value = events
    memory.recall_outcomes.return_value = events
    memory.recall_patterns.return_value = events
    return memory


def run_case(memory, codes, enabled=True):
    bodies = []
    def respond(request):
        bodies.append(json.loads(request.content))
        status = codes[len(bodies)-1]
        if status != 200:
            return httpx.Response(status,json={"error":{"message":"sensitive test data"}})
        return httpx.Response(200,json={"id":"synthetic","model":"test","object":"chat.completion",
            "created":1,"choices":[{"index":0,"finish_reason":"stop",
                "message":{"role":"assistant","content":"Example analysis [E1]"}}]})
    cfg = load_config()
    cfg.offline_mode = True
    g = GroqClient(cfg)
    with Groq(api_key="test-only", base_url="https://test.invalid/v1", max_retries=0,
              http_client=httpx.Client(transport=httpx.MockTransport(respond))) as sdk:
        g._client = sdk
        g._init_error = None
        result = Analyst(g, Mock(available=True), memory).analyze(QUESTION, enabled)
    return result,bodies


def test_compare_nimbus_retry_and_citations(recalled):
    off, baseline = run_case(recalled, [200], enabled=False)
    assert not off.error and not recalled.mock_calls
    on, requests = run_case(recalled, [413,200])
    assert on.memory_on and on.answer and not on.error
    assert len(requests) == 2
    first, retry = requests
    assert first["messages"][0] == retry["messages"][0] == baseline[0]["messages"][0]
    assert retry["max_completion_tokens"] < first["max_completion_tokens"]
    large, small = [r["messages"][1]["content"] for r in requests]
    assert len(small.encode()) < 1600 and len(large.encode()) < 3800
    assert len(small) < len(large)
    assert QUESTION in small and "Prioritize pricing." in small
    assert small.count("Nimbus cut") == 1 and "[E1] [2026-09-19] Nimbus cut" in small
    assert len(on.evidence) == small.count("[E")
    assert all(text in small for text in on.evidence+on.preferences)
    assert all(m.text in small for m in on.retrieved_memories)
    recalled.recall_competitor_evidence.assert_called_once()
    recalled.store_interaction.assert_called_once()


def test_double_rejection_stops_and_retains_evidence(recalled):
    result, requests = run_case(recalled, [413,413])
    assert len(requests)==2 and result.error and not result.answer
    assert result.memory_on and result.evidence
    assert "sensitive test data" not in result.error
    recalled.store_interaction.assert_not_called()


def test_auth_failure_does_not_retry_as_size_error(recalled):
    result, requests = run_case(recalled, [401])
    assert len(requests)==1 and "authentication failed" in result.error
    recalled.store_interaction.assert_not_called()


def test_unicode_and_large_metadata(recalled):
    recalled.recall_competitor_evidence.return_value = [
        RecalledMemory("test", "తెలుగు" * 3000, metadata={"date":"x"*20000})]
    result, requests = run_case(recalled, [413,200])
    assert not result.error
    assert result.evidence[0].endswith("...") and len(result.evidence[0].encode()) <= 320
    assert len(requests[1]["messages"][1]["content"].encode()) <= 1600
