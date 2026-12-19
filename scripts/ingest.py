"""Run once after configuring .env. Ingest the fictional demo dataset into Hindsight.

Stable document IDs make re-ingestion idempotent: Hindsight replaces the existing
document instead of duplicating memories. Safe to re-run after dataset updates.

This is a thin wrapper around backend.storage.data_loader.DataLoader.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.config import load_config
from backend.clients.hindsight_client import HindsightClient
from backend.storage.memory import MemoryManager
from backend.storage.data_loader import DataLoader


def ingest() -> None:
    config = load_config()
    hindsight = HindsightClient(config.hindsight)
    memory = MemoryManager(hindsight)
    loader = DataLoader(hindsight, memory)

    if not hindsight.available:
        raise RuntimeError(
            "Hindsight client not available. Check HINDSIGHT_API_KEY and "
            "HINDSIGHT_BASE_URL in .env, and your internet connection."
        )

    summary = loader.ingest_dataset()
    print(f"Ingestion source: {summary['source']}")
    print(f"Records submitted: {summary['records_submitted']}")
    print(f"Records stored: {summary['records_stored']}")
    print(f"Duplicates skipped: {summary['duplicates_skipped']}")
    print(f"Status: {summary['status']}")
    if summary["errors"]:
        print("Errors:")
        for e in summary["errors"]:
            print(f"  - {e}")
        raise SystemExit(1)
    print("Memory ingestion complete.")


if __name__ == "__main__":
    ingest()
