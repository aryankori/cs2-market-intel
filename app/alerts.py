from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from typing import Any

from app.analytics import build_market_view
from app.db import connect


def _is_fresh(timestamp: str | None, max_age: timedelta, now: datetime) -> bool:
    if not timestamp:
        return False
    try:
        parsed = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        age = now - parsed.astimezone(timezone.utc)
        return timedelta(0) <= age <= max_age
    except (TypeError, ValueError):
        return False


def evaluate_opportunity_alerts(min_net_profit: float = 5.0, cooldown_hours: int = 6,
                                db_path: str | None = None) -> dict[str, Any]:
    """Create deduplicated in-app alerts for fee-configured candidates.

    Signals use a 30-day sale median as an exit reference and are therefore explicitly
    indicative; they are not execution or order-book alerts.
    """
    created: list[dict[str, Any]] = []
    skipped = 0
    now = datetime.now(timezone.utc)
    cutoff = (now - timedelta(hours=cooldown_hours)).isoformat()
    with connect(db_path) as conn:
        view = build_market_view(conn)
        for candidate in view["opportunities"]:
            profit = candidate.get("net_profit")
            if not candidate.get("fees_configured") or profit is None or profit < min_net_profit:
                skipped += 1
                continue
            # Avoid issuing alerts from stale listing observations or stale reference snapshots.
            if not _is_fresh(candidate.get("buy_observed_at"), timedelta(minutes=30), now):
                skipped += 1
                continue
            if not _is_fresh(candidate.get("sell_reference_observed_at"), timedelta(hours=24), now):
                skipped += 1
                continue
            asset_id = int(candidate["asset_id"])
            existing = conn.execute(
                """SELECT id FROM alerts WHERE asset_id=? AND alert_type=? AND created_at>=?
                ORDER BY created_at DESC LIMIT 1""",
                (asset_id, "cross_market_reference_candidate", cutoff),
            ).fetchone()
            if existing:
                skipped += 1
                continue
            fee_note = " Fee inputs include illustrative assumptions." if candidate.get("fee_assumptions") else ""
            message = (
                f"Indicative cross-market candidate: modelled net ${profit:.2f} "
                f"({candidate.get('net_roi_pct'):.2f}% ROI) buying on {candidate['buy_marketplace']} "
                f"and referencing {candidate['sell_reference_marketplace']} 30-day median sale data. "
                "The reference is not an executable bid and does not guarantee a sale." + fee_note
            )
            evidence = {**candidate, "min_net_profit_threshold": min_net_profit,
                        "as_of": now.isoformat(), "signal_type": "historical_reference_candidate"}
            cur = conn.execute(
                """INSERT INTO alerts(asset_id,alert_type,severity,message,evidence_json,created_at)
                VALUES(?,?,?,?,?,?)""",
                (asset_id, "cross_market_reference_candidate", "info", message,
                 json.dumps(evidence, ensure_ascii=False), now.isoformat()),
            )
            created.append({"id": cur.lastrowid, "asset": candidate["asset"], "message": message,
                            "net_profit": profit, "data_modes": candidate.get("data_modes", [])})
    return {"created": created, "created_count": len(created), "skipped_count": skipped,
            "min_net_profit": min_net_profit, "cooldown_hours": cooldown_hours}


def list_alerts(limit: int = 50, db_path: str | None = None) -> list[dict[str, Any]]:
    with connect(db_path) as conn:
        rows = conn.execute("SELECT * FROM alerts ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()
    result = []
    for row in rows:
        item = dict(row)
        try:
            item["evidence"] = json.loads(item.pop("evidence_json"))
        except (ValueError, TypeError):
            item["evidence"] = {}
            item.pop("evidence_json", None)
        result.append(item)
    return result


def acknowledge_alert(alert_id: int, db_path: str | None = None) -> bool:
    with connect(db_path) as conn:
        cur = conn.execute("UPDATE alerts SET acknowledged=1 WHERE id=?", (alert_id,))
        return cur.rowcount > 0
