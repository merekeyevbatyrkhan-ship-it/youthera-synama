"""SQLite: взрослые, пробы, заявки и журнал статусов.

adults          — местные взрослые (приватно: имя, контакт для команды, Telegram chat_id)
probes          — пробы: тексты ru/kk в JSON + статус модерации (pending → active / hidden)
contacts        — заявки школьников к взрослым
contact_events  — журнал каждого перехода статуса (основа метрики)
"""
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone

SCHEMA = """
CREATE TABLE IF NOT EXISTS adults (
    id               TEXT PRIMARY KEY,
    name             TEXT NOT NULL,
    lang             TEXT NOT NULL DEFAULT 'ru',
    contact_note     TEXT,
    telegram_chat_id TEXT,
    link_code        TEXT NOT NULL UNIQUE,
    consent_at       TEXT,
    is_test          INTEGER NOT NULL DEFAULT 0,
    ref_code         TEXT,
    referred_by      TEXT,
    created_at       TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS probes (
    id         TEXT PRIMARY KEY,
    adult_id   TEXT NOT NULL REFERENCES adults(id),
    data       TEXT NOT NULL,
    status     TEXT NOT NULL CHECK (status IN ('pending', 'active', 'hidden')),
    is_test    INTEGER NOT NULL DEFAULT 0,
    source     TEXT NOT NULL DEFAULT 'team',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS contacts (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    probe_id         TEXT    NOT NULL,
    adult_id         TEXT    NOT NULL,
    nickname         TEXT    NOT NULL,
    grade            INTEGER NOT NULL,
    lang             TEXT    NOT NULL,
    status           TEXT    NOT NULL,
    student_token    TEXT    NOT NULL UNIQUE,
    adult_token      TEXT    NOT NULL UNIQUE,
    adult_reply      TEXT,
    student_feedback TEXT,
    student_liked    INTEGER,
    notify_channel   TEXT    NOT NULL,
    is_test_probe    INTEGER NOT NULL,
    is_demo          INTEGER NOT NULL DEFAULT 0,
    passport_code    TEXT,
    adult_feedback   TEXT,
    completed_by     TEXT,
    source           TEXT    NOT NULL DEFAULT 'app',
    created_at       TEXT    NOT NULL,
    updated_at       TEXT    NOT NULL
);
CREATE TABLE IF NOT EXISTS contact_events (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    contact_id INTEGER NOT NULL REFERENCES contacts(id),
    status     TEXT    NOT NULL,
    actor      TEXT    NOT NULL,
    note       TEXT,
    at         TEXT    NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_probes_status ON probes(status);
CREATE INDEX IF NOT EXISTS idx_contacts_probe ON contacts(probe_id, status);
CREATE INDEX IF NOT EXISTS idx_events_contact ON contact_events(contact_id);
"""

# Колонки, добавленные после первого запуска: на живой базе добавляем их через ALTER TABLE.
MIGRATIONS = {
    "adults": {"ref_code": "TEXT", "referred_by": "TEXT"},
    "contacts": {"passport_code": "TEXT", "adult_feedback": "TEXT", "completed_by": "TEXT",
                 "source": "TEXT NOT NULL DEFAULT 'app'"},
}
INDEXES = """
CREATE UNIQUE INDEX IF NOT EXISTS idx_adults_ref ON adults(ref_code);
CREATE UNIQUE INDEX IF NOT EXISTS idx_contacts_passport ON contacts(passport_code);
"""


def migrate(conn) -> None:
    for table, cols in MIGRATIONS.items():
        have = {r[1] for r in conn.execute(f"PRAGMA table_info({table})")}
        for col, ddl in cols.items():
            if col not in have:
                conn.execute(f"ALTER TABLE {table} ADD COLUMN {col} {ddl}")
    # У взрослых, созданных до эстафеты, появляется свой код приглашения.
    for (adult_id,) in conn.execute("SELECT id FROM adults WHERE ref_code IS NULL").fetchall():
        conn.execute("UPDATE adults SET ref_code = ? WHERE id = ?", (secrets.token_urlsafe(6), adult_id))
    conn.executescript(INDEXES)


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


class Database:
    def __init__(self, path: str):
        self.path = path
        with self.connect() as conn:
            conn.execute("PRAGMA journal_mode = WAL")  # чтение не блокирует запись
            conn.executescript(SCHEMA)
            migrate(conn)

    @contextmanager
    def connect(self):
        conn = sqlite3.connect(self.path, timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
