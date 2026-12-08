"""SQLite database connection and schema definition for Activity Tracker."""

from __future__ import annotations

import sqlite3
from pathlib import Path

DEFAULT_DB_NAME = "activity_tracker.sqlite"

SCHEMA = """
CREATE TABLE IF NOT EXISTS activities (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL UNIQUE,
    category TEXT NOT NULL,
    target_value REAL NOT NULL CHECK (target_value > 0),
    unit TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS activity_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    activity_id INTEGER NOT NULL REFERENCES activities(id) ON DELETE CASCADE,
    log_date TEXT NOT NULL,
    actual_value REAL NOT NULL CHECK (actual_value >= 0),
    is_completed INTEGER NOT NULL CHECK (is_completed IN (0, 1)),
    notes TEXT NOT NULL DEFAULT '',
    UNIQUE(activity_id, log_date)
);

CREATE TABLE IF NOT EXISTS backup_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    file_path TEXT NOT NULL,
    activities_count INTEGER NOT NULL CHECK (activities_count >= 0),
    logs_count INTEGER NOT NULL CHECK (logs_count >= 0),
    action TEXT NOT NULL CHECK (action IN ('EXPORT', 'RESTORE'))
);

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    salt TEXT NOT NULL,
    full_name TEXT NOT NULL DEFAULT '',
    age INTEGER DEFAULT NULL,
    weight REAL DEFAULT NULL,
    height REAL DEFAULT NULL,
    gender TEXT DEFAULT NULL,
    personal_goals TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS session (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    active_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS health_sync_config (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    is_connected INTEGER NOT NULL DEFAULT 0,
    auto_sync INTEGER NOT NULL DEFAULT 1,
    last_synced_at TEXT DEFAULT NULL,
    last_sync_status TEXT NOT NULL DEFAULT 'IDLE',
    last_steps_synced INTEGER NOT NULL DEFAULT 0,
    target_activity_id INTEGER REFERENCES activities(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS pedometer_sensor_state (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    sensor_date TEXT NOT NULL,
    last_raw_steps INTEGER NOT NULL DEFAULT 0,
    today_sensor_steps INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ai_coach_settings (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    api_key TEXT NOT NULL DEFAULT '',
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ai_chat_messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
    content TEXT NOT NULL,
    source TEXT NOT NULL DEFAULT 'offline',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS medications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    dosage_note TEXT NOT NULL DEFAULT '',
    intake_times TEXT NOT NULL,
    start_date TEXT NOT NULL,
    end_date TEXT DEFAULT NULL,
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS medication_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    medication_id INTEGER NOT NULL REFERENCES medications(id) ON DELETE CASCADE,
    scheduled_date TEXT NOT NULL,
    scheduled_time TEXT NOT NULL,
    taken_at TEXT NOT NULL,
    UNIQUE(medication_id, scheduled_date, scheduled_time)
);

CREATE INDEX IF NOT EXISTS idx_activity_logs_date ON activity_logs(log_date);
CREATE INDEX IF NOT EXISTS idx_activity_logs_act_date ON activity_logs(activity_id, log_date);
CREATE INDEX IF NOT EXISTS idx_medication_logs_sched ON medication_logs(scheduled_date, medication_id);
"""


def _migrate_schema(db: sqlite3.Connection) -> None:
    """Apply backwards-compatible schema migrations for existing SQLite files."""
    cols = {
        row["name"]
        for row in db.execute("PRAGMA table_info(users)").fetchall()
    }
    if "gender" not in cols:
        db.execute("ALTER TABLE users ADD COLUMN gender TEXT DEFAULT NULL")
        db.commit()


def connect(path: str | Path = ":memory:") -> sqlite3.Connection:
    """Open SQLite connection, enable foreign keys, tune pragmas, and initialize schema."""
    db = sqlite3.connect(str(path), check_same_thread=False)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    if str(path) != ":memory:":
        db.execute("PRAGMA journal_mode = WAL")
    db.execute("PRAGMA synchronous = NORMAL")
    db.execute("PRAGMA temp_store = MEMORY")
    db.executescript(SCHEMA)
    _migrate_schema(db)
    return db
