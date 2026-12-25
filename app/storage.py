"""SQLite storage. Simple on purpose: tech debt DEBT-2 (replace after the MVP)."""

import sqlite3
from datetime import UTC, datetime

SCHEMA = """
CREATE TABLE IF NOT EXISTS inquiries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    channel TEXT NOT NULL,
    name TEXT,
    email TEXT NOT NULL,
    phone TEXT,
    subject TEXT,
    message TEXT NOT NULL,
    category TEXT,
    confidence REAL,
    queue TEXT,
    needs_human INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS outbox (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    inquiry_id INTEGER NOT NULL REFERENCES inquiries(id),
    to_address TEXT NOT NULL,
    kind TEXT NOT NULL,
    created_at TEXT NOT NULL
);
"""


class Store:
    def __init__(self, path: str):
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)

    def add_inquiry(self, channel, email, message, name=None, phone=None, subject=None) -> int:
        cur = self.conn.execute(
            "INSERT INTO inquiries (channel, name, email, phone, subject, message, created_at)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)",
            (channel, name, email, phone, subject, message, _now()),
        )
        self.conn.commit()
        return cur.lastrowid

    def set_routing(self, inquiry_id, category, confidence, queue, needs_human) -> None:
        self.conn.execute(
            "UPDATE inquiries SET category=?, confidence=?, queue=?, needs_human=? WHERE id=?",
            (category, confidence, queue, int(needs_human), inquiry_id),
        )
        self.conn.commit()

    def add_notification(self, inquiry_id, to_address, kind) -> None:
        self.conn.execute(
            "INSERT INTO outbox (inquiry_id, to_address, kind, created_at) VALUES (?, ?, ?, ?)",
            (inquiry_id, to_address, kind, _now()),
        )
        self.conn.commit()

    def get_inquiry(self, inquiry_id) -> dict | None:
        row = self.conn.execute("SELECT * FROM inquiries WHERE id=?", (inquiry_id,)).fetchone()
        return dict(row) if row else None

    def list_inquiries(self, queue: str | None = None) -> list[dict]:
        if queue:
            rows = self.conn.execute("SELECT * FROM inquiries WHERE queue=? ORDER BY id DESC", (queue,))
        else:
            rows = self.conn.execute("SELECT * FROM inquiries ORDER BY id DESC")
        return [dict(r) for r in rows.fetchall()]

    def list_outbox(self) -> list[dict]:
        return [dict(r) for r in self.conn.execute("SELECT * FROM outbox ORDER BY id").fetchall()]


def _now() -> str:
    return datetime.now(UTC).isoformat()
