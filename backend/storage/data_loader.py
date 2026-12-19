"""Dataset ingestion into Hindsight with duplicate prevention.

Reads data/competitors.json and data/events.json, converts each record to a
Hindsight memory item with a stable document_id, and retains them. Because each
item carries a stable document_id, re-running ingestion is idempotent: Hindsight
replaces the existing document instead of duplicating memories.

Also supports CSV import of new competitor events and manual single-event entry.
"""
from __future__ import annotations

import csv
import hashlib
import io
import re
from backend.storage import db
import json
from datetime import datetime
from pathlib import Path
from typing import Any

from backend.clients.hindsight_client import HindsightClient, MemoryItem
from backend.storage.memory import MemoryManager

ROOT = Path(__file__).resolve().parent.parent.parent
DATA_DIR = ROOT / "data"


def read_json(name: str) -> Any:
    return json.loads((DATA_DIR / name).read_text(encoding="utf-8"))


def timeline_events():
    """Dashboard source only. AI analysis always retrieves from Hindsight."""
    db.init_db()
    return sorted(read_json("events.json") + db.indexed_events(), key=lambda e: (e["date"], e["id"]))


class DataLoader:
    """Loads the demo dataset and user-provided events into Hindsight."""

    def __init__(self, hindsight: HindsightClient, memory: MemoryManager):
        self.h = hindsight
        self.m = memory

    def ingest_dataset(self) -> dict[str, Any]:
        """Ingest the bundled fictional dataset into Hindsight.

        Returns a summary dict with submitted/stored/duplicate counts.
        """
        events = read_json("events.json")
        competitors = read_json("competitors.json")
        profile = read_json("company_profile.json")
        feedback = read_json("feedback.json")

        submitted = 0
        stored = 0
        skipped = 0
        errors: list[str] = []

        # Company records (stable IDs -> idempotent).
        company_items: list[MemoryItem] = []
        for c in competitors:
            submitted += 1
            content = (
                f"Fictional competitor {c['name']}: {c.get('description','')}, "
                f"segment {c.get('segment','')}, product {c.get('product','')}."
            )
            company_items.append(
                MemoryItem(
                    content=content,
                    document_id=f"company-{c['name'].lower()}",
                    context="company-profile",
                    tags=["company", f"company:{c['name']}", "fictional"],
                    metadata={"name": c["name"], "segment": c.get("segment", ""), "product": c.get("product", "")},
                )
            )
        res = self.h.retain_memories(self.m.bank(), company_items)
        if res.ok:
            stored += res.items_count
        else:
            errors.append(f"companies: {res.error}")

        # Competitor events.
        event_items: list[MemoryItem] = []
        for e in events:
            submitted += 1
            item = MemoryItem(
                content=(
                    f"Fictional scenario {e['id']} dated {e['date']}: {e['company']} "
                    f"({e['category']}): {e['detail']}"
                ),
                document_id=f"event-{e['id']}",
                timestamp=f"{e['date']}T12:00:00Z",
                context="competitor-event",
                tags=["competitor-event", f"company:{e['company']}", e["category"], "fictional"],
                metadata={
                    "company": e["company"],
                    "category": e["category"],
                    "date": e["date"],
                    "source": e.get("source", "Fictional hackathon scenario"),
                    "event_id": e["id"],
                },
            )
            event_items.append(item)

        # Retain in batches so a single failure does not lose everything.
        batch_size = 8
        for start in range(0, len(event_items), batch_size):
            batch = event_items[start:start + batch_size]
            res = self.h.retain_memories(self.m.bank(), batch)
            if res.ok:
                stored += res.items_count
            else:
                errors.append(f"events batch starting {batch[0].document_id}: {res.error}")

        # User profile + seed feedback into the feedback bank.
        pref_items: list[MemoryItem] = []
        submitted += 1
        pref_items.append(
            MemoryItem(
                content="Fictional user profile: " + str(profile),
                document_id="user-profile",
                context="user-profile",
                tags=["profile", "preference", "fictional"],
                metadata={str(k): str(v) for k, v in profile.items()},
            )
        )
        for f in feedback:
            submitted += 1
            pref_items.append(
                MemoryItem(
                    content=f"Sample feedback: Priya marked {f['topic']} as {f['rating']}. {f.get('comment','')}",
                    document_id=f["id"],
                    context="user-feedback",
                    tags=["feedback", f"feedback:{f['rating'].lower().replace(' ', '-')}", "preference", "fictional"],
                    metadata={"topic": f["topic"], "rating": f["rating"], "comment": f.get("comment", "")},
                )
            )
        res = self.h.retain_memories(self.m.feedback_bank(), pref_items, preferences=True)
        if res.ok:
            stored += res.items_count
        else:
            errors.append(f"preferences: {res.error}")

        summary = {
            "source": "bundled dataset",
            "records_submitted": submitted,
            "records_stored": stored,
            "duplicates_skipped": skipped,
            "unconfirmed": submitted - stored,
            "errors": errors,
            "status": "ok" if not errors else "completed_with_errors",
        }
        return summary

    def import_csv(self, file_path):
        """Validate the complete CSV before submitting any records to Hindsight."""
        try:
            return self.import_bytes(Path(file_path).read_bytes())
        except OSError:
            return {"ok": False, "errors": ["Unable to read the selected file."]}

    def import_bytes(self, data):
        fields = ("id", "company", "date", "category", "detail", "source")
        try:
            reader = csv.DictReader(io.StringIO(data.decode("utf-8-sig")), strict=True)
            headers = reader.fieldnames or []
            if set(headers) != set(fields) or len(headers) != len(fields):
                raise ValueError("Expected exactly these columns: " + ", ".join(fields))
            rows = {}
            skipped = 0
            existing = {e["id"]: e for e in timeline_events()}
            for line, raw in enumerate(reader, 2):
                row = {f: (raw.get(f) or "").strip() for f in fields}
                if None in raw or not all(row.values()):
                    raise ValueError(f"Row {line} has missing or extra values.")
                eid = row["id"]
                if not re.fullmatch(r"[A-Za-z0-9_-]{1,96}", eid):
                    raise ValueError(f"Invalid ID on row {line}. Use letters, numbers, - or _.")
                try:
                    dt = datetime.strptime(row["date"], "%Y-%m-%d")
                    if not 1900 <= dt.year <= 2200 or dt.date().isoformat() != row["date"]:
                        raise ValueError
                except ValueError:
                    raise ValueError(f"Invalid date on row {line}. Use YYYY-MM-DD.") from None
                prev = rows.get(eid) or existing.get(eid)
                if prev:
                    if any(row[f] != prev[f] for f in fields):
                        raise ValueError(f"Conflicting ID on row {line}. Choose a new event ID.")
                    skipped += 1
                else:
                    rows[eid] = row
            if not rows and not skipped:
                raise ValueError("No event rows found.")
        except (UnicodeError, ValueError, csv.Error) as exc:
            return {"ok": False, "errors": [str(exc)]}
        events = list(rows.values())
        stored = 0
        errors = []
        for start in range(0, len(events), 8):
            batch = events[start:start+8]
            items = [MemoryItem(
                content=f"Imported demo event {r['date']}: {r['company']} ({r['category']}): {r['detail']}",
                document_id="event-import-" + r["id"], timestamp=r["date"]+"T12:00:00Z",
                context="competitor-event",
                tags=["competitor-event", "company:"+r["company"], r["category"], "imported", "fictional"],
                metadata={**{k: r[k] for k in fields if k not in ("id", "detail")}, "event_id": r["id"]},
            ) for r in batch]
            result = self.h.retain_memories(self.m.bank(), items)
            if not result.ok or result.items_count != len(batch):
                errors.append(result.error or "Incomplete batch. Retry using the same IDs.")
                break
            db.index_events(batch)
            stored += len(batch)
        return {"ok": not errors, "source": "csv", "records_submitted": len(events),
                "records_stored": stored, "duplicates_skipped": skipped, "errors": errors}

    def add_event(self, *, company, category, detail, date_str, source="Manual entry", event_id=None):
        row = dict(company=company.strip(), category=category.strip(), date=date_str,
                   detail=detail.strip(), source=source.strip() or "Manual entry")
        if not all(row.values()):
            return {"ok": False, "error": "Enter the company, date, category and event."}
        try:
            dt = datetime.strptime(date_str, "%Y-%m-%d")
            if not 1900 <= dt.year <= 2200:
                raise ValueError
        except ValueError:
            return {"ok": False, "error": "Use a valid date from 1900 through 2200."}
        fingerprint = hashlib.sha256(json.dumps(row, sort_keys=True).encode()).hexdigest()[:20]
        eid = event_id or "manual-" + fingerprint
        if any(r["id"] == eid for r in timeline_events()):
            return {"ok": False, "event_id": eid, "error": "This event ID is already recorded."}
        ok = self.m.store_competitor_event(company=row["company"], category=row["category"],
            detail=row["detail"], date_str=row["date"], source=row["source"], event_id=eid)
        if ok:
            db.index_events([{**row, "id": eid}])
        return {"ok": ok, "event_id": eid, "error": None if ok else "Hindsight did not confirm this event. Check Settings."}
