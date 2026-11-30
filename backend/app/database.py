"""SQLite persistence. Plain sqlite3 keeps the prototype dependency-free."""
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone

from . import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS machines (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    type TEXT NOT NULL,
    location TEXT NOT NULL,
    aliases TEXT NOT NULL            -- JSON list of spoken names
);

CREATE TABLE IF NOT EXISTS documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    machine_id TEXT NOT NULL REFERENCES machines(id),
    name TEXT NOT NULL,
    revision TEXT NOT NULL,
    filename TEXT NOT NULL,
    pages INTEGER NOT NULL,
    uploaded_at TEXT NOT NULL,
    is_sample INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS chunks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    document_id INTEGER NOT NULL REFERENCES documents(id),
    machine_id TEXT NOT NULL,
    page INTEGER NOT NULL,
    section TEXT NOT NULL,
    text TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS fault_cards (
    id TEXT PRIMARY KEY,
    machine_id TEXT NOT NULL REFERENCES machines(id),
    alarm_code TEXT,                 -- may be NULL for symptom-only faults
    symptoms TEXT NOT NULL,          -- JSON list of canonical symptom ids
    title TEXT NOT NULL,             -- JSON {te,hi,en}
    likely_cause TEXT NOT NULL,      -- JSON {te,hi,en}
    warning TEXT NOT NULL,           -- JSON {te,hi,en}
    steps TEXT NOT NULL,             -- JSON list of step objects
    source_doc TEXT,
    source_revision TEXT,
    source_page INTEGER,
    status TEXT NOT NULL,            -- APPROVED | PROPOSED | REJECTED
    origin TEXT NOT NULL,            -- MANUAL | ENGINEER_FIX
    origin_incident_id TEXT,
    proposed_by TEXT,
    approved_by TEXT,
    approved_at TEXT,
    review_note TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS incidents (
    id TEXT PRIMARY KEY,
    machine_id TEXT NOT NULL REFERENCES machines(id),
    reporter TEXT NOT NULL,
    shift TEXT NOT NULL,
    language TEXT NOT NULL,
    transcript TEXT NOT NULL,
    transcript_source TEXT NOT NULL, -- browser | sarvam | manual
    spoken_language TEXT,            -- te | hi | en | mixed (detected from script)
    alarm_code TEXT,
    symptoms TEXT NOT NULL,          -- JSON list
    severity TEXT NOT NULL,          -- normal | safety_critical
    production_impact TEXT,
    fault_card_id TEXT,
    procedure_step INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL,
    diagnosis TEXT,
    corrective_action TEXT,
    follow_up TEXT,
    resolved_by TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS checks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    incident_id TEXT NOT NULL REFERENCES incidents(id),
    step_id TEXT NOT NULL,
    step_text TEXT NOT NULL,
    kind TEXT NOT NULL,              -- check | gate | final
    answer TEXT NOT NULL,            -- yes | no | confirmed | refused
    utterance TEXT,
    actor TEXT NOT NULL,
    at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS audit (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    incident_id TEXT NOT NULL,
    from_status TEXT,
    to_status TEXT NOT NULL,
    actor TEXT NOT NULL,
    role TEXT NOT NULL,
    note TEXT,
    code TEXT,                       -- machine-readable reason, localised by the UI
    meta TEXT,                       -- JSON details (card id, trigger words, step id)
    at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS handovers (
    id TEXT PRIMARY KEY,
    shift TEXT NOT NULL,
    shift_date TEXT NOT NULL,
    language TEXT NOT NULL,
    generated_by TEXT NOT NULL,
    content TEXT NOT NULL,           -- JSON structured handover
    incident_ids TEXT NOT NULL,      -- JSON list
    acknowledged_by TEXT,
    acknowledged_at TEXT,
    created_at TEXT NOT NULL
);
"""


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def connect() -> sqlite3.Connection:
    config.DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(config.DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def db():
    conn = connect()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# Columns added after the first release; added in place for older databases.
MIGRATIONS = {
    "fault_cards": {"approved_at": "TEXT", "review_note": "TEXT"},
    "incidents": {"spoken_language": "TEXT"},
    "audit": {"code": "TEXT", "meta": "TEXT"},
}
TABLES = ["handovers", "audit", "checks", "incidents", "fault_cards", "chunks", "documents", "machines"]


def init_db() -> None:
    with db() as conn:
        conn.executescript(SCHEMA)
        for table, cols in MIGRATIONS.items():
            have = {r[1] for r in conn.execute(f"PRAGMA table_info({table})")}
            for col, typ in cols.items():
                if col not in have:
                    conn.execute(f"ALTER TABLE {table} ADD COLUMN {col} {typ}")


def wipe() -> None:
    """Delete every row (demo reset). Tables are kept."""
    with db() as conn:
        for t in TABLES:
            conn.execute(f"DELETE FROM {t}")


JSON_FIELDS = {"meta", "aliases", "symptoms", "title", "likely_cause", "warning", "steps", "content", "incident_ids"}


def row_to_dict(row: sqlite3.Row | None) -> dict | None:
    if row is None:
        return None
    out = dict(row)
    for k in JSON_FIELDS & out.keys():
        if isinstance(out[k], str):
            out[k] = json.loads(out[k])
    return out


def rows(cursor) -> list[dict]:
    return [row_to_dict(r) for r in cursor.fetchall()]
