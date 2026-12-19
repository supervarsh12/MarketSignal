"""Shared data models for MarketSignal AI 2.0."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class MemoryItem:
    content: str
    document_id: str
    timestamp: Optional[str] = None
    context: Optional[str] = None
    tags: list[str] = field(default_factory=list)
    metadata: dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        d: dict[str, Any] = {
            "content": self.content,
            "document_id": self.document_id,
        }
        if self.timestamp:
            d["timestamp"] = self.timestamp
        if self.context:
            d["context"] = self.context
        if self.tags:
            d["tags"] = self.tags
        if self.metadata:
            d["metadata"] = self.metadata
        return d


@dataclass
class RecalledMemory:
    id: str
    text: str
    type: Optional[str] = None
    context: Optional[str] = None
    occurred_start: Optional[str] = None
    occurred_end: Optional[str] = None
    mentioned_at: Optional[str] = None
    document_id: Optional[str] = None
    tags: list[str] = field(default_factory=list)
    source_fact_ids: list[str] = field(default_factory=list)
    proof_count: Optional[int] = None
    metadata: dict[str, str] = field(default_factory=dict)


@dataclass
class HindsightResult:
    ok: bool
    bank: str
    items_count: int = 0
    error: Optional[str] = None
    details: dict = field(default_factory=dict)


@dataclass
class AnalystAnswer:
    question: str
    memory_on: bool
    answer: str
    evidence: list[str]
    preferences: list[str]
    retrieved_memories: list[RecalledMemory] = field(default_factory=list)
    response_ms: Optional[int] = None
    warning: Optional[str] = None
    error: Optional[str] = None
