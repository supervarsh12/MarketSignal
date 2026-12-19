"""Prediction Center.

Generates, stores and tracks competitor-move predictions. Predictions are grounded
in Hindsight-retrieved evidence. Outcomes (confirmed / incorrect / partial) are
stored back to Hindsight (outcome memory, requirement E) and to SQLite so the
agent can learn from resolved predictions.

Actual performance is calculated ONLY from resolved predictions.
"""
from __future__ import annotations

from typing import Optional

from backend.services.analyst import Analyst
from backend.storage.db import add_prediction, list_predictions, resolve_prediction
from backend.clients.hindsight_client import HindsightClient
from backend.storage.memory import MemoryManager


class Predictor:
    def __init__(self, analyst: Analyst, hindsight: HindsightClient, memory: MemoryManager):
        self.analyst = analyst
        self.h = hindsight
        self.m = memory

    def generate_prediction(
        self,
        *,
        competitor: str,
        timeframe: str,
        question: Optional[str] = None,
    ) -> dict:
        """Only record predictions grounded in retrieved competitor evidence."""
        q = f"What is {competitor} likely to do {timeframe}? Include the specific expected move."
        if question:
            q += " Focus on: " + question.strip()
        result = self.analyst.analyze(q, memory_on=True)
        if not result.error and not (result.memory_on and result.answer.strip() and result.evidence):
            result.error = "No competitor evidence available. No prediction was saved."
        pred_id = add_prediction(
            competitor=competitor,
            predicted_move=result.answer,
            category="prediction",
            timeframe=timeframe,
            supporting_evidence="\n".join(result.evidence) if result.evidence else "(none retrieved)",
            confidence_note=("Memory-enabled" if result.memory_on else "No memory"),
        ) if not result.error else None

        return {
            "prediction_id": pred_id,
            "competitor": competitor,
            "timeframe": timeframe,
            "question": q,
            "memory_on": result.memory_on,
            "answer": result.answer,
            "evidence": result.evidence,
            "retrieved_memories": [
                {"text": m.text, "type": m.type, "date": m.occurred_start, "id": m.id}
                for m in result.retrieved_memories
            ],
            "response_ms": result.response_ms,
            "error": result.error,
            "warning": result.warning,
        }

    def list(self, status: Optional[str] = None):
        return list_predictions(status)

    def resolve(
        self,
        *,
        pred_id: str,
        outcome: str,
        outcome_event_id: Optional[str] = None,
        actual_result: Optional[str] = None,
        accuracy_note: Optional[str] = None,
    ) -> bool:
        """Mark a prediction resolved. Also stores the outcome to Hindsight
        (outcome memory) so future reasoning can learn from it."""
        if outcome not in ("confirmed", "incorrect", "partially") or not self.h.available:
            return False
        actual = (actual_result or outcome_event_id or "").strip()
        row = next((p for p in list_predictions("pending") if p["id"] == pred_id), None)
        if not row or not actual:
            return False
        saved = self.m.store_outcome(
            prediction_id=pred_id, competitor=row["competitor"],
            predicted_move=row["predicted_move"], outcome=outcome, actual_event=actual,
        )
        if not saved:
            return False
        return resolve_prediction(pred_id=pred_id, outcome=outcome, outcome_event_id=outcome_event_id,
                                  actual_result=actual, accuracy_note=accuracy_note)

    def performance(self) -> dict:
        """Calculate actual performance ONLY from resolved predictions."""
        rows = list_predictions()
        resolved = [r for r in rows if r["status"] == "resolved"]
        confirmed = [r for r in resolved if r["outcome"] == "confirmed"]
        incorrect = [r for r in resolved if r["outcome"] == "incorrect"]
        partial = [r for r in resolved if r["outcome"] not in ("confirmed", "incorrect")]
        total = len(resolved)
        rate = (len(confirmed) / total * 100) if total else None
        return {
            "total_predictions": len(rows),
            "pending": len([r for r in rows if r["status"] == "pending"]),
            "resolved": total,
            "confirmed": len(confirmed),
            "incorrect": len(incorrect),
            "partial": len(partial),
            "confirmation_rate_percent": round(rate, 1) if rate is not None else None,
            "note": "Calculated only from resolved predictions. No fabricated metrics.",
        }
