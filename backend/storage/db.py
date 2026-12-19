"""Local SQLite storage for predictions, alerts, ingestion history and reports."""
from __future__ import annotations

import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

ROOT = Path(__file__).resolve().parent.parent.parent
DB_PATH = ROOT / "marketsignal.db"


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db() -> None:
    """Create tables if they do not exist. Safe to run on every startup."""
    with closing(get_connection()) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS timeline_events (
                id TEXT PRIMARY KEY,
                company TEXT NOT NULL,
                date TEXT NOT NULL,
                category TEXT NOT NULL,
                detail TEXT NOT NULL,
                source TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS predictions (
                id TEXT PRIMARY KEY,
                competitor TEXT NOT NULL,
                predicted_move TEXT NOT NULL,
                category TEXT NOT NULL,
                timeframe TEXT NOT NULL,
                supporting_evidence TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                confidence_note TEXT,
                created_at TEXT NOT NULL,
                resolved_at TEXT,
                outcome TEXT,
                outcome_event_id TEXT,
                actual_result TEXT,
                accuracy_note TEXT
            );
            CREATE TABLE IF NOT EXISTS alerts (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                category TEXT NOT NULL,
                competitor TEXT,
                severity TEXT NOT NULL DEFAULT 'medium',
                message TEXT NOT NULL,
                acknowledged INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                source_event_id TEXT
            );
            CREATE TABLE IF NOT EXISTS ingestion_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source TEXT NOT NULL,
                records_submitted INTEGER NOT NULL DEFAULT 0,
                records_stored INTEGER NOT NULL DEFAULT 0,
                duplicates_skipped INTEGER NOT NULL DEFAULT 0,
                status TEXT NOT NULL,
                error TEXT,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS reports (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                format TEXT NOT NULL,
                path TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            """
        )
        conn.commit()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def add_prediction(
    *,
    competitor: str,
    predicted_move: str,
    category: str,
    timeframe: str,
    supporting_evidence: str,
    confidence_note: Optional[str] = None,
) -> str:
    import uuid

    pid = f"pred-{uuid.uuid4().hex[:12]}"
    with closing(get_connection()) as conn:
        conn.execute(
            """
            INSERT INTO predictions
            (id, competitor, predicted_move, category, timeframe, supporting_evidence,
             status, confidence_note, created_at)
            VALUES (?, ?, ?, ?, ?, ?, 'pending', ?, ?)
            """,
            (
                pid,
                competitor,
                predicted_move,
                category,
                timeframe,
                supporting_evidence,
                confidence_note,
                _now(),
            ),
        )
        conn.commit()
        return pid


def list_predictions(status: Optional[str] = None) -> list[dict[str, Any]]:
    with closing(get_connection()) as conn:
        if status:
            rows = conn.execute(
                "SELECT * FROM predictions WHERE status=? ORDER BY created_at DESC",
                (status,),
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM predictions ORDER BY created_at DESC").fetchall()
        return [dict(r) for r in rows]


def resolve_prediction(
    *,
    pred_id: str,
    outcome: str,  # 'confirmed' | 'incorrect' | 'partially'
    outcome_event_id: Optional[str] = None,
    actual_result: Optional[str] = None,
    accuracy_note: Optional[str] = None,
) -> bool:
    with closing(get_connection()) as conn:
        cur = conn.execute(
            """
            UPDATE predictions
            SET status='resolved', resolved_at=?, outcome=?, outcome_event_id=?,
                actual_result=?, accuracy_note=?
            WHERE id=? AND status='pending'
            """,
            (_now(), outcome, outcome_event_id, actual_result, accuracy_note, pred_id),
        )
        conn.commit()
        return cur.rowcount > 0


def add_alert(
    *,
    title: str,
    category: str,
    message: str,
    competitor: Optional[str] = None,
    severity: str = "medium",
    source_event_id: Optional[str] = None,
) -> str:
    import uuid

    aid = f"alert-{uuid.uuid4().hex[:12]}"
    with closing(get_connection()) as conn:
        conn.execute(
            """
            INSERT INTO alerts
            (id, title, category, competitor, severity, message, acknowledged, created_at, source_event_id)
            VALUES (?, ?, ?, ?, ?, ?, 0, ?, ?)
            """,
            (aid, title, category, competitor, severity, message, _now(), source_event_id),
        )
        conn.commit()
        return aid


def list_alerts(acknowledged: Optional[bool] = None) -> list[dict[str, Any]]:
    with closing(get_connection()) as conn:
        if acknowledged is None:
            rows = conn.execute("SELECT * FROM alerts ORDER BY created_at DESC").fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM alerts WHERE acknowledged=? ORDER BY created_at DESC",
                (1 if acknowledged else 0,),
            ).fetchall()
        return [dict(r) for r in rows]


def acknowledge_alert(alert_id: str) -> bool:
    with closing(get_connection()) as conn:
        cur = conn.execute(
            "UPDATE alerts SET acknowledged=1 WHERE id=?", (alert_id,)
        )
        conn.commit()
        return cur.rowcount > 0


def record_ingestion(
    *,
    source: str,
    records_submitted: int,
    records_stored: int,
    duplicates_skipped: int,
    status: str,
    error: Optional[str] = None,
) -> None:
    with closing(get_connection()) as conn:
        conn.execute(
            """
            INSERT INTO ingestion_history
            (source, records_submitted, records_stored, duplicates_skipped, status, error, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (source, records_submitted, records_stored, duplicates_skipped, status, error, _now()),
        )
        conn.commit()


def last_ingestion() -> Optional[dict[str, Any]]:
    with closing(get_connection()) as conn:
        row = conn.execute(
            "SELECT * FROM ingestion_history ORDER BY id DESC LIMIT 1"
        ).fetchone()
        return dict(row) if row else None


def add_report(*, report_id: str, title: str, fmt: str, path: str) -> None:
    with closing(get_connection()) as conn:
        conn.execute(
            "INSERT INTO reports (id, title, format, path, created_at) VALUES (?, ?, ?, ?, ?)",
            (report_id, title, fmt, path, _now()),
        )
        conn.commit()


def list_reports() -> list[dict[str, Any]]:
    with closing(get_connection()) as conn:
        rows = conn.execute("SELECT * FROM reports ORDER BY created_at DESC").fetchall()
        return [dict(r) for r in rows]


def index_events(rows):
    """Index confirmed uploads locally so charts and exports reflect new events."""
    with closing(get_connection()) as conn:
        with conn:
            conn.executemany("""
                INSERT INTO timeline_events (id, company, date, category, detail, source)
                VALUES (:id, :company, :date, :category, :detail, :source)
                ON CONFLICT(id) DO UPDATE SET company=excluded.company, date=excluded.date,
                    category=excluded.category, detail=excluded.detail, source=excluded.source
            """, rows)


def indexed_events():
    with closing(get_connection()) as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM timeline_events ORDER BY date, id")]
