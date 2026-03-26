"""
database.py — SQLite persistence for reservations and history.

Tables:
  reservations  — active / expired / cancelled item holds
"""

import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "smartcart.db"


def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create tables if they don't exist."""
    conn = get_db()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS reservations (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            item_name   TEXT    NOT NULL,
            store_name  TEXT    NOT NULL,
            store_id    TEXT    NOT NULL,
            item_price  REAL    NOT NULL,
            fee_paid    REAL    NOT NULL,
            expiry      TEXT    NOT NULL,
            status      TEXT    NOT NULL DEFAULT 'active',
            created_at  TEXT    NOT NULL DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS shopping_history (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            items_json  TEXT    NOT NULL,
            best_store  TEXT    NOT NULL,
            total_cost  REAL    NOT NULL,
            savings     REAL    NOT NULL,
            created_at  TEXT    NOT NULL DEFAULT (datetime('now'))
        );
    """)
    conn.commit()
    conn.close()
