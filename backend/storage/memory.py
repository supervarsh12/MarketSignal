"""High-level persistent memory operations built on Hindsight.

Separate event and preference banks for one local analyst profile per installation:

A. Competitor memory   -> HINDSIGHT_BANK_ID  (market-signal-events)
   Historical competitor events, pricing, launches, hiring, partnerships, strategy.
B. User preference     -> HINDSIGHT_FEEDBACK_BANK_ID  (market-signal-preferences)
   Goals, preferred competitors, important / ignored topics, feedback.
C. Interaction memory  -> competitor bank (tagged interaction:session:<id>)
   Previous questions and analysis summaries.
D. Feedback memory     -> feedback bank (tagged feedback:<rating>)
   Useful / Not useful / Important / Ignore / Incorrect.
E. Outcome memory      -> competitor bank (tagged outcome:<prediction-id>)
   Predictions and their confirmed outcomes.
F. Pattern memory      -> competitor bank (tagged pattern:<name>)
   Consolidated recurring behaviors.

Observed facts, user preferences, AI predictions and confirmed outcomes are kept
distinguishable via tags and context labels.
"""
from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone
from typing import Optional

from backend.clients.hindsight_client import HindsightClient, MemoryItem
from backend.models import RecalledMemory

logger = logging.getLogger("marketsignal.memory")

# Tag namespaces
TAG_FEEDBACK_PREFIX = "feedback:"
TAG_INTERACTION = "interaction"
TAG_OUTCOME_PREFIX = "outcome:"
TAG_PATTERN_PREFIX = "pattern:"
TAG_COMPANY_PREFIX = "company:"


class MemoryManager:
    """Coordinates all Hindsight memory operations for the analyst."""

    def __init__(self, hindsight: HindsightClient):
        self.h = hindsight
        self.session_id = uuid.uuid4().hex[:12]

    def bank(self) -> str:
        return self.h.config.bank_id

    def feedback_bank(self) -> str:
        return self.h.config.feedback_bank_id

    def store_competitor_event(
        self,
        *,
        company: str,
        category: str,
        detail: str,
        date_str: str,
        source: str,
        event_id: str,
    ) -> bool:
        content = (
            f"Fictional competitive event dated {date_str}: {company} ({category}): {detail}. "
            f"Source: {source}."
        )
        item = MemoryItem(
            content=content,
            document_id=f"event-{event_id}",
            timestamp=f"{date_str}T12:00:00Z",
            context="competitor-event",
            tags=["competitor-event", f"company:{company}", category, "fictional"],
            metadata={"company": company, "category": category, "date": date_str, "source": source, "event_id": event_id},
        )
        result = self.h.retain_memories(self.bank(), [item])
        if not result.ok:
            logger.warning("Failed to store competitor event %s: %s", event_id, result.error)
        return result.ok

    def store_interaction(
        self,
        *,
        question: str,
        answer_summary: str,
        memory_on: bool,
    ) -> bool:
        if not memory_on:
            return False
        content = (
            f"User question: {question}\n"
            f"Analyst summary: {answer_summary}\n"
            f"Memory-enabled: {memory_on}."
        )
        item = MemoryItem(
            content=content,
            document_id=f"interaction-{uuid.uuid4().hex[:12]}",
            timestamp=datetime.now(timezone.utc).isoformat(),
            context="interaction",
            tags=[TAG_INTERACTION, f"session:{self.session_id}", "fictional"],
            metadata={"question": question[:120], "memory_on": str(memory_on)},
        )
        result = self.h.retain_memories(self.bank(), [item])
        return result.ok

    def store_feedback(
        self,
        *,
        topic: str,
        rating: str,
        comment: str = "",
    ) -> bool:
        """Rating in {Useful, Not useful, Important, Ignore, Incorrect}."""
        allowed = {"Useful", "Not useful", "Important", "Ignore", "Incorrect"}
        if rating not in allowed:
            raise ValueError(f"Invalid feedback rating: {rating}")
        text = (
            f"User marked topic '{topic}' as {rating}. Comment: {comment or 'None'}. "
            "This is a user preference, not competitor evidence."
        )
        item = MemoryItem(
            content=text,
            document_id=f"feedback-{uuid.uuid4().hex[:12]}",
            timestamp=datetime.now(timezone.utc).isoformat(),
            context="user-feedback",
            tags=["feedback", TAG_FEEDBACK_PREFIX + rating.lower().replace(" ", "-"), "preference", "fictional"],
            metadata={"topic": topic, "rating": rating, "comment": comment},
        )
        result = self.h.retain_memories(self.feedback_bank(), [item], preferences=True)
        return result.ok

    def store_outcome(
        self,
        *,
        prediction_id: str,
        competitor: str,
        predicted_move: str,
        outcome: str,  # confirmed / incorrect / partially
        actual_event: str,
    ) -> bool:
        content = (
            f"Prediction {prediction_id}: predicted that {competitor} {predicted_move}. "
            f"Outcome: {outcome}. Actual event: {actual_event}."
        )
        item = MemoryItem(
            content=content,
            document_id=f"outcome-{prediction_id}",
            timestamp=datetime.now(timezone.utc).isoformat(),
            context="prediction-outcome",
            tags=["outcome", TAG_OUTCOME_PREFIX + prediction_id, f"company:{competitor}", "fictional"],
            metadata={"prediction_id": prediction_id, "competitor": competitor, "outcome": outcome},
        )
        result = self.h.retain_memories(self.bank(), [item])
        return result.ok

    def store_pattern(
        self,
        *,
        name: str,
        description: str,
        supporting_events: list[str],
    ) -> bool:
        content = (
            f"Detected pattern '{name}': {description}. "
            f"Supporting historical events: {'; '.join(supporting_events)}."
        )
        item = MemoryItem(
            content=content,
            document_id=f"pattern-{uuid.uuid4().hex[:12]}",
            timestamp=datetime.now(timezone.utc).isoformat(),
            context="pattern",
            tags=["pattern", TAG_PATTERN_PREFIX + name.lower().replace(" ", "-"), "fictional"],
            metadata={"pattern_name": name},
        )
        result = self.h.retain_memories(self.bank(), [item])
        return result.ok

    def store_company_profile(self, *, profile: dict) -> bool:
        content = "Fictional user company profile: " + "; ".join(
            f"{k}: {v}" for k, v in profile.items()
        )
        item = MemoryItem(
            content=content,
            document_id="user-profile",
            timestamp=datetime.now(timezone.utc).isoformat(),
            context="user-profile",
            tags=["profile", "preference", "fictional"],
            metadata={str(k): str(v) for k, v in profile.items()},
        )
        result = self.h.retain_memories(self.feedback_bank(), [item], preferences=True)
        return result.ok

    def recall_competitor_evidence(self, query: str, max_tokens: int = 4096) -> list[RecalledMemory]:
        return self.h.recall_memories(
            self.bank(),
            query,
            types=["world", "experience", "observation"],
            tags=["competitor-event"],
            tags_match="all_strict",
            max_tokens=max_tokens,
            budget="mid",
            prefer_observations=True,
        )

    def recall_preferences(self, query: str, max_tokens: int = 2048) -> list[RecalledMemory]:
        return self.h.recall_memories(
            self.feedback_bank(),
            query,
            types=["world", "experience", "observation"],
            tags=["preference"],
            tags_match="all_strict",
            max_tokens=max_tokens,
            budget="mid",
            prefer_observations=True,
        )

    def recall_interactions(self, query: str, max_tokens: int = 2048) -> list[RecalledMemory]:
        return self.h.recall_memories(
            self.bank(),
            query,
            tags=["interaction"],
            tags_match="all_strict",
            max_tokens=max_tokens,
            budget="low",
        )

    def recall_outcomes(self, competitor: Optional[str] = None, max_tokens: int = 2048) -> list[RecalledMemory]:
        tags = ["outcome"]
        if competitor:
            tags.append(f"company:{competitor}")
        return self.h.recall_memories(
            self.bank(),
            query="prediction outcomes and accuracy",
            tags=tags,
            tags_match="all_strict",
            max_tokens=max_tokens,
            budget="low",
        )

    def recall_patterns(self, max_tokens: int = 2048) -> list[RecalledMemory]:
        return self.h.recall_memories(
            self.bank(),
            query="recurring competitor behavior patterns",
            tags=["pattern"],
            tags_match="all_strict",
            max_tokens=max_tokens,
            budget="low",
        )

    def test_connection(self):
        return self.h.test_connection()
