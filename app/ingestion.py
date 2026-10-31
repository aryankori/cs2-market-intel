from __future__ import annotations

import os
from datetime import datetime, timezone
from typing import Any

from app.adapters.csfloat import CSFloatAdapter
from app.adapters.skinport import SkinportAdapter
from app.db import connect, insert_observation, upsert_asset


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _tracked_names() -> list[str]:
    with connect() as conn:
        rows = conn.execute("SELECT canonical_name FROM assets ORDER BY canonical_name").fetchall()
    return [r["canonical_name"] for r in rows]


def _save_run(source: str, status: str, seen: int, saved: int, started: str,
              error: str | None = None) -> None:
    with connect() as conn:
        conn.execute(
            "INSERT INTO ingestion_runs(source,status,records_seen,records_saved,error,started_at,finished_at) VALUES(?,?,?,?,?,?,?)",
            (source, status, seen, saved, error, started, _now()),
        )


async def run_ingestion(source: str, limit: int = 50) -> dict[str, Any]:
    source_key = source.lower()
    started = _now()
    seen = saved = 0
    try:
        if source_key == "csfloat":
            adapter = CSFloatAdapter(api_key=os.getenv("CSFLOAT_API_KEY") or None)
            records = await adapter.fetch_listings(limit=limit)
            seen = len(records)
            with connect() as conn:
                for record in records:
                    asset_id = upsert_asset(conn, record["market_hash_name"], attributes=record.get("metadata"))
                    saved += int(insert_observation(
                        conn, asset_id=asset_id, marketplace="CSFloat", observation_type="listing",
                        external_id=record.get("external_id") or None, price=record["price"],
                        currency=record["currency"], observed_at=record["observed_at"],
                        metadata=record.get("metadata"), data_mode="live", source_url=record.get("source_url"),
                    ))
        elif source_key == "skinport":
            names = [x.strip() for x in os.getenv("SKINPORT_MARKET_HASH_NAMES", "").split(",") if x.strip()] or _tracked_names()
            if not names:
                raise ValueError("No tracked assets yet. Import CSFloat listings or create tracked assets before requesting Skinport history.")
            adapter = SkinportAdapter(currency=os.getenv("SKINPORT_CURRENCY", "USD"))
            records = await adapter.fetch_history(names)
            seen = len(records)
            with connect() as conn:
                for record in records:
                    asset_id = upsert_asset(conn, record["market_hash_name"])
                    saved += int(insert_observation(
                        conn, asset_id=asset_id, marketplace="Skinport", observation_type="sales_stat",
                        external_id=f"{record['period']}:{record['observed_at']}", price=record["price"],
                        currency=record["currency"], observed_at=record["observed_at"], period=record["period"],
                        sales_volume=record.get("sales_volume"), metadata=record.get("metadata"),
                        data_mode="live", source_url=record.get("source_url"),
                    ))
        else:
            raise ValueError("Unsupported source. Use 'csfloat' or 'skinport'.")
        _save_run(source_key, "success", seen, saved, started)
        return {"source": source_key, "status": "success", "records_seen": seen, "records_saved": saved}
    except Exception as exc:
        _save_run(source_key, "error", seen, saved, started, str(exc)[:1000])
        return {"source": source_key, "status": "error", "records_seen": seen, "records_saved": saved, "error": str(exc)}


def ingestion_status() -> list[dict[str, Any]]:
    with connect() as conn:
        rows = conn.execute("SELECT * FROM ingestion_runs ORDER BY id DESC LIMIT 20").fetchall()
    return [dict(r) for r in rows]
