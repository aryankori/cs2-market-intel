from __future__ import annotations

import json
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

from dotenv import load_dotenv

load_dotenv()

DEFAULT_DB = Path(os.getenv("DATABASE_PATH", "./data/market_intel.db"))

SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS assets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    game TEXT NOT NULL DEFAULT 'cs2',
    canonical_name TEXT NOT NULL UNIQUE,
    attributes_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS observations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    asset_id INTEGER NOT NULL REFERENCES assets(id),
    marketplace TEXT NOT NULL,
    observation_type TEXT NOT NULL CHECK (observation_type IN ('listing','sales_stat','reference_price')),
    external_id TEXT,
    price REAL NOT NULL CHECK (price >= 0),
    currency TEXT NOT NULL DEFAULT 'USD',
    observed_at TEXT NOT NULL,
    period TEXT,
    sales_volume INTEGER,
    metadata_json TEXT NOT NULL DEFAULT '{}',
    data_mode TEXT NOT NULL DEFAULT 'live' CHECK (data_mode IN ('live','demo','imported')),
    source_url TEXT,
    UNIQUE(marketplace, observation_type, external_id, observed_at)
);
CREATE INDEX IF NOT EXISTS idx_observations_asset_time ON observations(asset_id, observed_at DESC);
CREATE INDEX IF NOT EXISTS idx_observations_market_type ON observations(marketplace, observation_type, observed_at DESC);
CREATE TABLE IF NOT EXISTS fee_schedules (
    marketplace TEXT PRIMARY KEY,
    buy_fee_rate REAL,
    sell_fee_rate REAL,
    withdrawal_fee_rate REAL,
    fixed_cost REAL NOT NULL DEFAULT 0,
    currency TEXT NOT NULL DEFAULT 'USD',
    status TEXT NOT NULL DEFAULT 'unconfigured',
    is_assumption INTEGER NOT NULL DEFAULT 0,
    notes TEXT NOT NULL DEFAULT '',
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS alerts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    asset_id INTEGER NOT NULL REFERENCES assets(id),
    alert_type TEXT NOT NULL,
    severity TEXT NOT NULL,
    message TEXT NOT NULL,
    evidence_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    acknowledged INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS ingestion_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source TEXT NOT NULL,
    status TEXT NOT NULL,
    records_seen INTEGER NOT NULL DEFAULT 0,
    records_saved INTEGER NOT NULL DEFAULT 0,
    error TEXT,
    started_at TEXT NOT NULL,
    finished_at TEXT
);
"""


@contextmanager
def connect(db_path: str | Path | None = None) -> Iterator[sqlite3.Connection]:
    path = Path(db_path) if db_path else DEFAULT_DB
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=20)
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


def init_db(db_path: str | Path | None = None) -> None:
    with connect(db_path) as conn:
        conn.executescript(SCHEMA)


def row_to_dict(row: sqlite3.Row | None) -> dict[str, Any] | None:
    return dict(row) if row is not None else None


def upsert_asset(conn: sqlite3.Connection, canonical_name: str, game: str = "cs2", attributes: dict[str, Any] | None = None) -> int:
    conn.execute(
        "INSERT INTO assets(game, canonical_name, attributes_json) VALUES (?, ?, ?) "
        "ON CONFLICT(canonical_name) DO UPDATE SET attributes_json=excluded.attributes_json",
        (game, canonical_name, json.dumps(attributes or {}, ensure_ascii=False)),
    )
    row = conn.execute("SELECT id FROM assets WHERE canonical_name = ?", (canonical_name,)).fetchone()
    return int(row["id"])


def insert_observation(conn: sqlite3.Connection, *, asset_id: int, marketplace: str,
                       observation_type: str, external_id: str | None, price: float,
                       currency: str, observed_at: str, period: str | None = None,
                       sales_volume: int | None = None, metadata: dict[str, Any] | None = None,
                       data_mode: str = "live", source_url: str | None = None) -> bool:
    cur = conn.execute(
        """INSERT OR IGNORE INTO observations
        (asset_id, marketplace, observation_type, external_id, price, currency,
         observed_at, period, sales_volume, metadata_json, data_mode, source_url)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (asset_id, marketplace, observation_type, external_id, float(price), currency,
         observed_at, period, sales_volume, json.dumps(metadata or {}, ensure_ascii=False),
         data_mode, source_url),
    )
    return cur.rowcount > 0


def get_setting_fees(conn: sqlite3.Connection) -> dict[str, dict[str, Any]]:
    rows = conn.execute("SELECT * FROM fee_schedules ORDER BY marketplace").fetchall()
    return {r["marketplace"]: dict(r) for r in rows}


def save_fee_schedule(conn: sqlite3.Connection, marketplace: str, values: dict[str, Any]) -> None:
    conn.execute(
        """INSERT INTO fee_schedules
        (marketplace, buy_fee_rate, sell_fee_rate, withdrawal_fee_rate, fixed_cost,
         currency, status, is_assumption, notes, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
        ON CONFLICT(marketplace) DO UPDATE SET
        buy_fee_rate=excluded.buy_fee_rate, sell_fee_rate=excluded.sell_fee_rate,
        withdrawal_fee_rate=excluded.withdrawal_fee_rate, fixed_cost=excluded.fixed_cost,
        currency=excluded.currency, status=excluded.status,
        is_assumption=excluded.is_assumption, notes=excluded.notes,
        updated_at=CURRENT_TIMESTAMP""",
        (marketplace, values.get("buy_fee_rate"), values.get("sell_fee_rate"),
         values.get("withdrawal_fee_rate"), values.get("fixed_cost", 0),
         values.get("currency", "USD"), values.get("status", "unconfigured"),
         int(bool(values.get("is_assumption", False))), values.get("notes", "")),
    )
