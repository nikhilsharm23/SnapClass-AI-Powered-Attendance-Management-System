"""Small local queue for short-lived phone photo upload sessions."""

from __future__ import annotations

import secrets
import sqlite3
import tempfile
import time
from pathlib import Path


_SESSION_TTL_SECONDS = 60 * 60
_DB_PATH = Path(tempfile.gettempdir()) / "snapclass_photo_hub.sqlite3"


def _connect() -> sqlite3.Connection:
    connection = sqlite3.connect(_DB_PATH, timeout=10)
    connection.execute("PRAGMA busy_timeout = 10000")
    connection.execute(
        "CREATE TABLE IF NOT EXISTS photo_sessions ("
        "token TEXT PRIMARY KEY, subject_id TEXT NOT NULL, expires_at INTEGER NOT NULL)"
    )
    connection.execute(
        "CREATE TABLE IF NOT EXISTS photo_uploads ("
        "upload_id INTEGER PRIMARY KEY AUTOINCREMENT, token TEXT NOT NULL, "
        "filename TEXT NOT NULL, content BLOB NOT NULL, created_at INTEGER NOT NULL, "
        "FOREIGN KEY(token) REFERENCES photo_sessions(token))"
    )
    connection.commit()
    return connection


def create_session(subject_id: str | int) -> str:
    """Create a one-hour token scoped to a subject."""
    token = secrets.token_urlsafe(24)
    now = int(time.time())
    with _connect() as connection:
        connection.execute("DELETE FROM photo_uploads WHERE token IN (SELECT token FROM photo_sessions WHERE expires_at <= ?)", (now,))
        connection.execute("DELETE FROM photo_sessions WHERE expires_at <= ?", (now,))
        connection.execute(
            "INSERT INTO photo_sessions(token, subject_id, expires_at) VALUES (?, ?, ?)",
            (token, str(subject_id), now + _SESSION_TTL_SECONDS),
        )
    return token


def is_valid(token: str | None) -> bool:
    if not token:
        return False
    with _connect() as connection:
        row = connection.execute(
            "SELECT 1 FROM photo_sessions WHERE token = ? AND expires_at > ?",
            (token, int(time.time())),
        ).fetchone()
    return row is not None


def save_upload(token: str, filename: str, content: bytes) -> bool:
    """Queue an image only for a valid, unexpired session."""
    if not content:
        return False
    with _connect() as connection:
        result = connection.execute(
            "INSERT INTO photo_uploads(token, filename, content, created_at) "
            "SELECT token, ?, ?, ? FROM photo_sessions WHERE token = ? AND expires_at > ?",
            (Path(filename).name or "photo.jpg", sqlite3.Binary(content), int(time.time()), token, int(time.time())),
        )
        return result.rowcount == 1


def take_uploads(subject_id: str | int) -> list[tuple[str, bytes]]:
    """Atomically take queued photos for a subject."""
    with _connect() as connection:
        connection.execute("BEGIN IMMEDIATE")
        rows = connection.execute(
            "SELECT u.upload_id, u.filename, u.content FROM photo_uploads AS u "
            "JOIN photo_sessions AS s ON s.token = u.token "
            "WHERE s.subject_id = ? AND s.expires_at > ? ORDER BY u.upload_id",
            (str(subject_id), int(time.time())),
        ).fetchall()
        if rows:
            connection.executemany("DELETE FROM photo_uploads WHERE upload_id = ?", [(row[0],) for row in rows])
        connection.commit()
    return [(filename, bytes(content)) for _, filename, content in rows]
