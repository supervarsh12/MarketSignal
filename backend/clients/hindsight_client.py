"""Hindsight persistent memory client.

Uses the official hindsight-client SDK (retain / recall / reflect). All calls are
wrapped with error handling so a missing key, network failure, or bad bank never
crashes the application. Memory banks are isolated: events and user preferences
live in separate banks for a single local analyst profile.

The official SDK documentation: https://hindsight.ai/oss/sdks/python
"""
from __future__ import annotations

import logging
import uuid
from typing import Any, Optional

try:
    from hindsight_client import Hindsight
    from hindsight_client import RecallResponse as _RecallResponse
    from hindsight_client import RetainResponse as _RetainResponse
    from hindsight_client import ReflectResponse as _ReflectResponse

    HINDSIGHT_SDK_AVAILABLE = True
except Exception:  # pragma: no cover - depends on install
    Hindsight = None  # type: ignore
    HINDSIGHT_SDK_AVAILABLE = False

from backend.config import HindsightConfig
from backend.models import HindsightResult, MemoryItem, RecalledMemory

logger = logging.getLogger("marketsignal.hindsight")


class RecallError(RuntimeError):
    """Connection or API error, distinct from an empty search."""


class HindsightClient:
    """Thin wrapper around the official Hindsight Python SDK."""

    def __init__(self, config: HindsightConfig):
        self.config = config
        self._client: Optional[Any] = None
        self._init_error: Optional[str] = None
        if config.offline_mode:
            self._init_error = "Offline mode is on. Hindsight calls are disabled."
        elif config.bank_id == config.feedback_bank_id:
            self._init_error = "Use separate bank IDs for events and preferences."
        elif HINDSIGHT_SDK_AVAILABLE and config.api_key:
            try:
                self._client = Hindsight(
                    base_url=config.base_url,
                    api_key=config.api_key,
                    timeout=120.0,
                    max_attempts=3,
                )
            except Exception as exc:  # noqa: BLE001
                self._init_error = "Failed to initialize Hindsight. Check the SDK and base URL."
                logger.warning(self._init_error)
        elif not HINDSIGHT_SDK_AVAILABLE:
            self._init_error = "hindsight-client package is not installed."
        elif not config.api_key:
            self._init_error = "HINDSIGHT_API_KEY is not configured."

    @property
    def available(self) -> bool:
        return self._client is not None and self._init_error is None

    def init_error(self) -> Optional[str]:
        return self._init_error

    def retain_memories(
        self,
        bank_id: str,
        items: list[MemoryItem],
        *,
        preferences: bool = False,
    ) -> HindsightResult:
        """Retain one or more memories in a bank.

        document_id makes retention idempotent: re-ingesting the same document_id
        replaces the previous document instead of duplicating memories.
        """
        if not self.available:
            return HindsightResult(
                ok=False,
                bank=bank_id,
                error=self._init_error or "Hindsight client not available.",
            )
        if not items:
            return HindsightResult(ok=True, bank=bank_id, items_count=0)

        payload_items = [it.to_dict() for it in items]
        try:
            response: _RetainResponse = self._client.retain_batch(
                bank_id=bank_id,
                items=payload_items,
                retain_async=False,
            )
            ok = (bool(getattr(response, "success", False))
                  and int(getattr(response, "items_count", 0) or 0) == len(items))
            return HindsightResult(
                ok=ok,
                error=None if ok else "Hindsight did not confirm the write.",
                bank=getattr(response, "bank_id", bank_id) or bank_id,
                items_count=int(getattr(response, "items_count", 0) or 0),
                details={
                    "async": bool(getattr(response, "var_async", False)),
                    "operation_id": getattr(response, "operation_id", None),
                },
            )
        except Exception as exc:  # noqa: BLE001
            msg = self._format_error(exc)
            logger.warning("Hindsight retain failed for bank %s: %s", bank_id, msg)
            return HindsightResult(ok=False, bank=bank_id, error=msg)

    def recall_memories(
        self,
        bank_id: str,
        query: str,
        *,
        types: Optional[list[str]] = None,
        tags: Optional[list[str]] = None,
        tags_match: str = "any",
        max_tokens: int = 4096,
        budget: str = "mid",
        prefer_observations: bool = False,
    ) -> list[RecalledMemory]:
        """Return matching memories. An unsuccessful call raises a safe error."""
        if not self.available:
            raise RecallError(self._init_error or "Hindsight unavailable.")
        if not query or not query.strip():
            return []
        try:
            response: _RecallResponse = self._client.recall(
                bank_id=bank_id,
                query=query.strip(),
                types=types,
                max_tokens=max_tokens,
                budget=budget,
                tags=tags,
                tags_match=tags_match,
                prefer_observations=prefer_observations,
                include_entities=True,
            )
            results = getattr(response, "results", None) or []
            memories: list[RecalledMemory] = []
            for r in results:
                memories.append(
                    RecalledMemory(
                        id=getattr(r, "id", "") or "",
                        text=getattr(r, "text", "") or "",
                        type=getattr(r, "type", None),
                        context=getattr(r, "context", None),
                        occurred_start=getattr(r, "occurred_start", None),
                        occurred_end=getattr(r, "occurred_end", None),
                        mentioned_at=getattr(r, "mentioned_at", None),
                        document_id=getattr(r, "document_id", None),
                        tags=list(getattr(r, "tags", None) or []),
                        source_fact_ids=list(getattr(r, "source_fact_ids", None) or []),
                        proof_count=getattr(r, "proof_count", None),
                        metadata=dict(getattr(r, "metadata", None) or {}),
                    )
                )
            return memories
        except Exception as exc:  # noqa: BLE001
            raise RecallError(self._format_error(exc)) from None

    def reflect(
        self,
        bank_id: str,
        query: str,
        *,
        budget: str = "low",
        context: Optional[str] = None,
        max_tokens: Optional[int] = None,
    ) -> Optional[str]:
        """Agentic reflection over a bank. Returns an answer string or None."""
        if not self.available:
            return None
        if not query or not query.strip():
            return None
        try:
            response: _ReflectResponse = self._client.reflect(
                bank_id=bank_id,
                query=query.strip(),
                budget=budget,
                context=context,
                max_tokens=max_tokens,
                include_facts=True,
            )
            return getattr(response, "answer", None) or getattr(response, "text", None)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Hindsight reflect failed for bank %s: %s", bank_id, self._format_error(exc))
            return None

    def test_connection(self) -> HindsightResult:
        """Attempt a lightweight operation to verify the bank is reachable.

        We recall an empty/ benign query; Hindsight returns no results for a
        punctuation-only query, which still proves the endpoint responded.
        """
        if not self.available:
            return HindsightResult(
                ok=False,
                bank=self.config.bank_id,
                error=self._init_error or "Hindsight client not available.",
            )
        try:
            self._client.recall(
                bank_id=self.config.bank_id,
                query="connection check",
                max_tokens=64,
                budget="low",
            )
            return HindsightResult(ok=True, bank=self.config.bank_id, items_count=0)
        except Exception as exc:  # noqa: BLE001
            return HindsightResult(
                ok=False,
                bank=self.config.bank_id,
                error=self._format_error(exc),
            )

    @staticmethod
    def _format_error(exc: Exception) -> str:
        # API exceptions may include authentication headers or the full request.
        status = getattr(exc, "status", None) or getattr(exc, "status_code", None)
        if status in (401, 403):
            return "Hindsight authentication failed. Check your key and bank access."
        if status == 404:
            return "Hindsight bank or endpoint not found. Check the base URL and bank IDs."
        if status == 429:
            return "Hindsight rate limit reached. Wait before retrying."
        if isinstance(status, int) and status > 0:
            return f"Hindsight request failed (HTTP {status})."
        return "Hindsight request failed. Check connectivity and configuration."

    @staticmethod
    def memory_item(
        content: str,
        doc_id: str,
        *,
        timestamp: Optional[str] = None,
        context: Optional[str] = None,
        tags: Optional[list[str]] = None,
        metadata: Optional[dict[str, str]] = None,
    ) -> MemoryItem:
        return MemoryItem(
            content=content,
            document_id=doc_id,
            timestamp=timestamp,
            context=context,
            tags=tags or [],
            metadata=metadata or {},
        )

    @staticmethod
    def new_doc_id(prefix: str) -> str:
        return f"{prefix}-{uuid.uuid4().hex[:12]}"
