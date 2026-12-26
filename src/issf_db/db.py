"""Connection helpers: open a SQLite database and create the schema and views."""

from __future__ import annotations

import sqlite3
from importlib import resources


def _sql(name: str) -> str:
    return resources.files("issf_db").joinpath(name).read_text(encoding="utf-8")


def connect(path: str = ":memory:") -> sqlite3.Connection:
    """Open a database with foreign keys enforced and rows addressable by name."""
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    """Create tables and views (idempotent)."""
    conn.executescript(_sql("schema.sql"))
    conn.executescript(_sql("views.sql"))
