'''SQLite persistence for directory size scans.'''
from __future__ import annotations

import sqlite3
from typing import Iterable

SCHEMA = '''
CREATE TABLE IF NOT EXISTS scans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    root TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS entries (
    scan_id INTEGER NOT NULL REFERENCES scans(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    size_bytes INTEGER NOT NULL CHECK (size_bytes >= 0),
    PRIMARY KEY (scan_id, name)
);
'''


def init_db(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA)
    conn.commit()


def record_scan(conn: sqlite3.Connection, root: str, rows: Iterable[tuple[str, int]]) -> int:
    cursor = conn.execute('INSERT INTO scans (root) VALUES (?)', (root,))
    scan_id = int(cursor.lastrowid)
    conn.executemany(
        'INSERT INTO entries (scan_id, name, size_bytes) VALUES (?, ?, ?)',
        [(scan_id, name, size) for name, size in rows],
    )
    conn.commit()
    return scan_id


def latest_scan(conn: sqlite3.Connection, root: str | None = None) -> list[tuple[str, int]]:
    if root is None:
        row = conn.execute('SELECT id FROM scans ORDER BY id DESC LIMIT 1').fetchone()
    else:
        row = conn.execute(
            'SELECT id FROM scans WHERE root = ? ORDER BY id DESC LIMIT 1', (root,)
        ).fetchone()
    if row is None:
        return []
    return [
        (name, size)
        for name, size in conn.execute(
            'SELECT name, size_bytes FROM entries WHERE scan_id = ? ORDER BY name', (row[0],)
        )
    ]
