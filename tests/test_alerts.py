from datetime import datetime, timezone

from app.alerts import evaluate_opportunity_alerts
from app.db import connect, init_db, insert_observation, save_fee_schedule, upsert_asset


def test_alerts_are_generated_for_fresh_configured_candidates_and_deduplicated(tmp_path):
    db_path = tmp_path / "alerts.db"
    init_db(db_path)
    now = datetime.now(timezone.utc).isoformat()
    with connect(db_path) as conn:
        asset_id = upsert_asset(conn, "Fresh Test Asset")
        insert_observation(conn, asset_id=asset_id, marketplace="CSFloat", observation_type="listing",
                           external_id="ask", price=90, currency="USD", observed_at=now)
        insert_observation(conn, asset_id=asset_id, marketplace="Skinport", observation_type="sales_stat",
                           external_id="sale", price=110, currency="USD", observed_at=now,
                           period="30d", sales_volume=100)
        save_fee_schedule(conn, "CSFloat", {"buy_fee_rate": 0.0, "sell_fee_rate": 0.02,
                                             "withdrawal_fee_rate": 0.01})
        save_fee_schedule(conn, "Skinport", {"buy_fee_rate": 0.0, "sell_fee_rate": 0.08,
                                              "withdrawal_fee_rate": 0.02})
    first = evaluate_opportunity_alerts(min_net_profit=5, db_path=str(db_path))
    second = evaluate_opportunity_alerts(min_net_profit=5, db_path=str(db_path))
    with connect(db_path) as conn:
        count = conn.execute("SELECT COUNT(*) AS n FROM alerts").fetchone()["n"]
    assert first["created_count"] == 1
    assert second["created_count"] == 0
    assert count == 1


def test_alerts_suppress_stale_market_data(tmp_path):
    db_path = tmp_path / "stale.db"
    init_db(db_path)
    with connect(db_path) as conn:
        asset_id = upsert_asset(conn, "Stale Test Asset")
        insert_observation(conn, asset_id=asset_id, marketplace="CSFloat", observation_type="listing",
                           external_id="ask", price=90, currency="USD", observed_at="2020-01-01T00:00:00+00:00")
        insert_observation(conn, asset_id=asset_id, marketplace="Skinport", observation_type="sales_stat",
                           external_id="sale", price=110, currency="USD", observed_at="2020-01-01T00:00:00+00:00",
                           period="30d", sales_volume=100)
        save_fee_schedule(conn, "CSFloat", {"buy_fee_rate": 0.0, "sell_fee_rate": 0.02,
                                             "withdrawal_fee_rate": 0.01})
        save_fee_schedule(conn, "Skinport", {"buy_fee_rate": 0.0, "sell_fee_rate": 0.08,
                                              "withdrawal_fee_rate": 0.02})
    result = evaluate_opportunity_alerts(min_net_profit=5, db_path=str(db_path))
    assert result["created_count"] == 0
