"""SQLite state, atomic events and outbox; runtime DB is local, never committed to Git."""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path

from .common import MAEFError, dump_json, now, under

_SCHEMA = """
CREATE TABLE IF NOT EXISTS tasks (
 id TEXT PRIMARY KEY, title TEXT NOT NULL, requirement TEXT, status TEXT NOT NULL,
 revision INTEGER NOT NULL, updated TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS leases (
 task_id TEXT PRIMARY KEY REFERENCES tasks(id), token INTEGER NOT NULL,
 owner TEXT NOT NULL, expires_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS knowledge (
 id TEXT PRIMARY KEY, category TEXT NOT NULL, source TEXT NOT NULL,
 source_ref TEXT NOT NULL, sha256 TEXT NOT NULL, rel_path TEXT NOT NULL,
 state TEXT NOT NULL, proposed_target TEXT, created TEXT NOT NULL,
 topic_id TEXT, title TEXT, relations_json TEXT
);
CREATE TABLE IF NOT EXISTS approvals (
 knowledge_id TEXT PRIMARY KEY REFERENCES knowledge(id), actor TEXT NOT NULL,
 evidence TEXT NOT NULL, sha256 TEXT NOT NULL, approved_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS events (
 id INTEGER PRIMARY KEY AUTOINCREMENT, created TEXT NOT NULL, event_type TEXT NOT NULL,
 entity_id TEXT NOT NULL, payload TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS outbox (
 event_id INTEGER PRIMARY KEY REFERENCES events(id), status TEXT NOT NULL DEFAULT 'PENDING',
 attempts INTEGER NOT NULL DEFAULT 0
);
"""


class Store:
    def __init__(self, root: Path):
        cfg = under(root, '.maef/project.json')
        if not cfg.is_file():
            raise MAEFError('项目未初始化，请先执行 maef project init')
        self.db = under(root, '.maef/runtime/state.sqlite3')
        self.db.parent.mkdir(parents=True, exist_ok=True)
        ignore = self.db.parent / '.gitignore'
        if not ignore.exists():
            ignore.write_text('*\n!.gitignore\n', encoding='utf-8')
        self.con = sqlite3.connect(self.db, timeout=20, isolation_level=None)
        self.con.row_factory = sqlite3.Row
        self.con.execute('PRAGMA foreign_keys=ON')
        self.con.execute('PRAGMA journal_mode=WAL')
        self.con.executescript(_SCHEMA)
        # Additive migration: old Knowledge rows remain readable and unassigned
        # to a topic until a maintainer explicitly links them.
        columns = {row['name'] for row in self.con.execute('PRAGMA table_info(knowledge)')}
        if 'topic_id' not in columns:
            self.con.execute('ALTER TABLE knowledge ADD COLUMN topic_id TEXT')
        if 'title' not in columns:
            self.con.execute('ALTER TABLE knowledge ADD COLUMN title TEXT')
        if 'relations_json' not in columns:
            self.con.execute('ALTER TABLE knowledge ADD COLUMN relations_json TEXT')
        self.con.execute('CREATE INDEX IF NOT EXISTS knowledge_topic_idx ON knowledge(topic_id, created, id)')

    @contextmanager
    def transaction(self):
        self.con.execute('BEGIN IMMEDIATE')
        try:
            yield self.con
            self.con.commit()
        except Exception:
            self.con.rollback()
            raise

    @staticmethod
    def event(con, event_type: str, entity_id: str, payload: dict):
        cur = con.execute('INSERT INTO events(created,event_type,entity_id,payload) VALUES(?,?,?,?)',
                          (now(), event_type, entity_id, dump_json(payload)))
        con.execute('INSERT INTO outbox(event_id) VALUES(?)', (cur.lastrowid,))

    def close(self):
        self.con.close()
