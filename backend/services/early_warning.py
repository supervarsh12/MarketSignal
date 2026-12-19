"""Early Warning System.

Detects sequences of events that may indicate an upcoming competitor move
(e.g. AI hiring increase followed by infrastructure expansion and AI-related
marketing changes may suggest a future AI launch).

Outputs are clearly labeled as hypotheses with evidence and uncertainty — never
presented as verified forecasts.
"""
from __future__ import annotations

from typing import Optional

from backend.storage.memory import MemoryManager


class EarlyWarning:
    def __init__(self, memory: MemoryManager):
        self.m = memory

    def scan(self, competitor: Optional[str] = None) -> list[dict]:
        """Return early-warning signals derived from recalled history.

        Uses simple, transparent sequence rules over recalled competitor events.
        """
        signals = []
        query = "pricing discounts, product launches, hiring, infrastructure and marketing"
        if competitor:
            query += f" {competitor}"
        memories = self.m.recall_competitor_evidence(query, max_tokens=3000)
        # Group by company.
        by_company: dict[str, list[dict]] = {}
        import re
        for m in memories:
            company = m.metadata.get("company") or next(
                (t.removeprefix("company:") for t in m.tags if t.startswith("company:")), None)
            date = m.metadata.get("date") or m.occurred_start
            if not company or not date or (competitor and company != competitor):
                continue
            category = m.metadata.get("category") or next(
                (t for t in m.tags if t in ("hiring", "marketing", "pricing", "product", "feature")), "")
            by_company.setdefault(company, []).append(
                {"text": m.text, "date": str(date)[:10], "category": category})
        for company, events in by_company.items():
            hire = infra = marketing = cut = None
            for event in sorted(events, key=lambda row: row["date"]):
                text = event["text"].lower()
                ai = re.search(r"\b(ai|inference|machine learning)\b", text)
                category = event["category"]
                if category == "hiring" and ai and not hire:
                    hire = event
                if hire and hire["date"] < event["date"] and not infra and re.search(
                        r"\b(infrastructure|gpu|clusters?)\b", text):
                    infra = event
                if infra and infra["date"] < event["date"] and category == "marketing" and ai:
                    marketing = event
                if category in ("product", "feature") and ai and re.search(r"launch|released|shipped", text):
                    hire = infra = marketing = None
                if category == "pricing" and re.search(r"\b(cut|discounts?|reduced)\b", text):
                    cut = event
            if marketing:
                signals.append({
                    "competitor": company, "signal": "Possible AI product launch", "severity": "high",
                    "evidence": [e["date"] + " · " + e["text"] for e in (hire, infra, marketing)],
                    "uncertainty": "This sequence in recalled evidence does not establish a future launch.",
                })
            if cut:
                signals.append({
                    "competitor": company, "signal": "Pricing change", "severity": "medium",
                    "evidence": [cut["date"] + " · " + cut["text"]],
                    "uncertainty": "A single price change does not establish a trend.",
                })
        # Deterministic ordering.
        signals.sort(key=lambda s: {"high": 0, "medium": 1, "low": 2}.get(s["severity"], 9))
        return signals
