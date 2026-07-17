"""
db/database.py
Lightweight SQLite wrapper for the job tracker.
Swap out for Postgres later by replacing this module's internals —
the function signatures are the contract the rest of the app relies on.
"""
from __future__ import annotations  # lets `str | None` etc. run on Python 3.9

import sqlite3
import json
from pathlib import Path
from datetime import datetime, timezone

DB_PATH = Path(__file__).parent / "job_tracker.db"
SCHEMA_PATH = Path(__file__).parent / "schema.sql"


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_connection()
    with open(SCHEMA_PATH) as f:
        conn.executescript(f.read())
    conn.commit()
    conn.close()


def insert_job(job: dict) -> int | None:
    """Insert a scraped job. Returns the new row id, or None if it's a duplicate (same URL)."""
    conn = get_connection()
    try:
        cur = conn.execute(
            """INSERT INTO jobs (source, external_id, title, company, location, url,
                                  description, posted_date)
               VALUES (:source, :external_id, :title, :company, :location, :url,
                       :description, :posted_date)""",
            job,
        )
        conn.commit()
        job_id = cur.lastrowid
        log_event(job_id, "scraped", f"Ingested from {job.get('source')}")
        return job_id
    except sqlite3.IntegrityError:
        return None  # duplicate URL, already tracked
    finally:
        conn.close()


def update_match(job_id: int, score: float, details: dict):
    conn = get_connection()
    conn.execute(
        "UPDATE jobs SET match_score = ?, match_details = ?, status = ? WHERE id = ?",
        (score, json.dumps(details), "matched", job_id),
    )
    conn.commit()
    conn.close()
    log_event(job_id, "matched", f"Score: {score}")


def update_status(job_id: int, status: str, apply_method: str | None = None, notes: str | None = None):
    conn = get_connection()
    fields = ["status = ?"]
    values = [status]
    if apply_method:
        fields.append("apply_method = ?")
        values.append(apply_method)
    if status == "applied":
        fields.append("applied_at = ?")
        values.append(datetime.now(timezone.utc).isoformat())
    if notes:
        fields.append("notes = ?")
        values.append(notes)
    values.append(job_id)
    conn.execute(f"UPDATE jobs SET {', '.join(fields)} WHERE id = ?", values)
    conn.commit()
    conn.close()
    log_event(job_id, "status_change", status)


def log_event(job_id: int, event: str, detail: str = ""):
    conn = get_connection()
    conn.execute(
        "INSERT INTO application_log (job_id, event, detail) VALUES (?, ?, ?)",
        (job_id, event, detail),
    )
    conn.commit()
    conn.close()


def get_jobs(status: str | None = None, min_score: float | None = None):
    conn = get_connection()
    query = "SELECT * FROM jobs WHERE 1=1"
    params = []
    if status:
        query += " AND status = ?"
        params.append(status)
    if min_score is not None:
        query += " AND match_score >= ?"
        params.append(min_score)
    query += " ORDER BY match_score DESC NULLS LAST, scraped_at DESC"
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_active_filters():
    conn = get_connection()
    rows = conn.execute("SELECT * FROM search_filters WHERE active = 1").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def add_filter(name: str, keywords: str, location: str, source: str):
    conn = get_connection()
    conn.execute(
        "INSERT INTO search_filters (name, keywords, location, source) VALUES (?, ?, ?, ?)",
        (name, keywords, location, source),
    )
    conn.commit()
    conn.close()


if __name__ == "__main__":
    init_db()
    print(f"Database initialized at {DB_PATH}")
